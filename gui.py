"""Tkinter desktop dashboard for EcoSphere – Ecosystem Risk Analyzer."""

import tkinter as tk
from tkinter import messagebox, ttk

from config import (
    CARRYING_CAPACITY,
    DROUGHT_DURATION,
    DROUGHT_GROWTH_FACTOR,
    DROUGHT_START_STEP,
    MAX_STEPS,
)
from risk_analysis import (
    RISK_COLORS,
    calculate_ecosystem_risk,
    generate_ecosystem_insights,
    generate_event_log,
)
from simulation import DROUGHT, NORMAL_CONDITIONS, run_simulation, summarize_simulation
from visualization import build_population_figure, get_species_info

PALETTE = {
    "forest": "#173D32",
    "green": "#2F8059",
    "sage": "#E6EFE8",
    "background": "#F5F7F5",
    "white": "#FFFFFF",
    "slate": "#475569",
    "muted": "#718096",
    "border": "#DFE7E0",
    "amber": "#D69E36",
    "red": "#D65A52",
    "blue": "#66899B",
}


class EcoSphereApp:
    """Build and coordinate the EcoSphere desktop dashboard."""

    def __init__(self, root):
        self.root = root
        self.root.title("EcoSphere | Ecosystem Risk Analyzer")
        self.root.geometry("1200x800")
        self.root.minsize(1000, 700)
        self.root.configure(bg=PALETTE["background"])

        self.prey_var = tk.StringVar(value="300")
        self.predator_var = tk.StringVar(value="30")
        self.steps_var = tk.StringVar(value=str(MAX_STEPS))
        self.environment_var = tk.StringVar(value=DROUGHT)
        self.header_status_var = tk.StringVar(value="● READY")
        self.graph_info_var = tk.StringVar(
            value="Run a simulation, then click a population line or legend label to learn more."
        )

        self.metric_cards = {}
        self.graph_canvas = None
        self.graph_toolbar = None
        self.graph_figure = None
        self.graph_pick_connection = None
        self.graph_artist_map = {}
        self.last_result = None

        self._configure_styles()
        self.setup_window()
        self.create_header()
        self.create_main_layout()
        self.create_settings_panel()
        self.create_dashboard()

    # ------------------------------------------------------------------
    # Window and styling
    # ------------------------------------------------------------------
    def _configure_styles(self):
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(
            "Eco.TEntry",
            padding=(9, 7),
            fieldbackground=PALETTE["white"],
            foreground=PALETTE["forest"],
            bordercolor=PALETTE["border"],
        )
        style.configure(
            "Eco.TCombobox",
            padding=(8, 6),
            fieldbackground=PALETTE["white"],
            background=PALETTE["white"],
            foreground=PALETTE["forest"],
        )
        style.configure(
            "Eco.TSpinbox",
            padding=(8, 6),
            fieldbackground=PALETTE["white"],
            foreground=PALETTE["forest"],
        )
        style.configure(
            "Run.TButton",
            font=("Segoe UI", 10, "bold"),
            padding=(12, 11),
            background=PALETTE["green"],
            foreground=PALETTE["white"],
        )
        style.map(
            "Run.TButton",
            background=[("active", "#276B4A"), ("disabled", "#A8B9AE")],
            foreground=[("disabled", "#F4F7F4")],
        )
        style.configure(
            "Reset.TButton",
            font=("Segoe UI", 9, "bold"),
            padding=(12, 9),
            background="#EEF3EF",
            foreground=PALETTE["forest"],
        )
        style.map("Reset.TButton", background=[("active", "#E0E9E2")])

    def setup_window(self):
        """Configure root grid behavior and application defaults."""
        self.root.grid_columnconfigure(0, weight=1)
        self.root.grid_rowconfigure(1, weight=1)

    def create_header(self):
        """Create the forest-green product header."""
        header = tk.Frame(self.root, bg=PALETTE["forest"], height=78)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_propagate(False)
        header.grid_columnconfigure(0, weight=1)

        title_area = tk.Frame(header, bg=PALETTE["forest"])
        title_area.grid(row=0, column=0, sticky="w", padx=24, pady=12)
        tk.Label(
            title_area,
            text="EcoSphere",
            bg=PALETTE["forest"],
            fg=PALETTE["white"],
            font=("Segoe UI", 19, "bold"),
        ).pack(anchor="w")
        tk.Label(
            title_area,
            text="ECOSYSTEM RISK ANALYZER  ·  POPULATION BALANCE & RESILIENCE",
            bg=PALETTE["forest"],
            fg="#C9DCCF",
            font=("Segoe UI", 8),
        ).pack(anchor="w", pady=(1, 0))

        tk.Label(
            header,
            textvariable=self.header_status_var,
            bg=PALETTE["forest"],
            fg="#BFE4C8",
            font=("Segoe UI", 9, "bold"),
        ).grid(row=0, column=1, sticky="e", padx=24)

    def create_main_layout(self):
        """Create the left settings column and right dashboard column."""
        self.main_container = tk.Frame(self.root, bg=PALETTE["background"])
        self.main_container.grid(row=1, column=0, sticky="nsew", padx=14, pady=14)
        self.main_container.grid_columnconfigure(0, minsize=255, weight=0)
        self.main_container.grid_columnconfigure(1, weight=1)
        self.main_container.grid_rowconfigure(0, weight=1)

        self.settings_panel = tk.Frame(
            self.main_container,
            bg=PALETTE["white"],
            highlightbackground=PALETTE["border"],
            highlightthickness=1,
        )
        self.settings_panel.grid(
            row=0, column=0, sticky="nsew", padx=(0, 12)
        )

        self.dashboard_panel = tk.Frame(
            self.main_container,
            bg=PALETTE["background"],
        )
        self.dashboard_panel.grid(row=0, column=1, sticky="nsew")
        self.dashboard_panel.grid_columnconfigure(0, weight=1)
        self.dashboard_panel.grid_rowconfigure(1, weight=1)
        self.dashboard_panel.grid_rowconfigure(2, weight=0)

    # ------------------------------------------------------------------
    # Settings sidebar
    # ------------------------------------------------------------------
    def create_settings_panel(self):
        """Create population inputs and simulation controls."""
        panel = self.settings_panel
        pad = 15

        tk.Label(
            panel,
            text="SIMULATION SETTINGS",
            bg=PALETTE["white"],
            fg=PALETTE["forest"],
            font=("Segoe UI", 10, "bold"),
        ).pack(anchor="w", padx=pad, pady=(14, 3))
        tk.Label(
            panel,
            text="Configure the starting ecosystem and environmental conditions.",
            bg=PALETTE["white"],
            fg=PALETTE["muted"],
            font=("Segoe UI", 8),
            wraplength=215,
            justify="left",
        ).pack(anchor="w", padx=pad, pady=(0, 12))

        self._field_label(panel, "Initial prey population")
        self.prey_entry = ttk.Entry(
            panel, textvariable=self.prey_var, style="Eco.TEntry"
        )
        self.prey_entry.pack(fill="x", padx=pad, pady=(4, 9))

        self._field_label(panel, "Initial predator population")
        self.predator_entry = ttk.Entry(
            panel, textvariable=self.predator_var, style="Eco.TEntry"
        )
        self.predator_entry.pack(fill="x", padx=pad, pady=(4, 9))

        self._field_label(panel, "Simulation steps")
        self.steps_spinbox = ttk.Spinbox(
            panel,
            from_=1,
            to=MAX_STEPS,
            increment=1,
            textvariable=self.steps_var,
            style="Eco.TSpinbox",
            wrap=False,
        )
        self.steps_spinbox.pack(fill="x", padx=pad, pady=(4, 9))

        self._field_label(panel, "Environmental condition")
        self.environment_combo = ttk.Combobox(
            panel,
            textvariable=self.environment_var,
            values=(NORMAL_CONDITIONS, DROUGHT),
            state="readonly",
            style="Eco.TCombobox",
        )
        self.environment_combo.pack(fill="x", padx=pad, pady=(4, 4))

        tk.Label(
            panel,
            text=(
                f"Drought reduces calculated prey births to "
                f"{DROUGHT_GROWTH_FACTOR:.0%} during steps "
                f"{DROUGHT_START_STEP}–"
                f"{DROUGHT_START_STEP + DROUGHT_DURATION - 1}."
            ),
            bg=PALETTE["white"],
            fg=PALETTE["muted"],
            font=("Segoe UI", 8),
            wraplength=215,
            justify="left",
        ).pack(anchor="w", padx=pad, pady=(2, 10))

        self.run_button = ttk.Button(
            panel,
            text="▶  RUN SIMULATION",
            style="Run.TButton",
            command=self.run_simulation,
        )
        self.run_button.pack(fill="x", padx=pad, pady=(2, 8))

        self.reset_button = ttk.Button(
            panel,
            text="↺  RESET",
            style="Reset.TButton",
            command=self.reset_dashboard,
        )
        self.reset_button.pack(fill="x", padx=pad)

        tk.Frame(panel, bg=PALETTE["border"], height=1).pack(
            fill="x", padx=pad, pady=(14, 9)
        )
        tk.Label(
            panel,
            text="MODEL NOTES",
            bg=PALETTE["white"],
            fg=PALETTE["forest"],
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w", padx=pad)
        tk.Label(
            panel,
            text=(
                f"Prey carrying capacity: {CARRYING_CAPACITY:,}.\n"
                "Rates are simplified educational assumptions.\n"
                "Risk reflects the lowest population reached, not a scientific "
                "population trend."
            ),
            bg=PALETTE["white"],
            fg=PALETTE["muted"],
            font=("Segoe UI", 8),
            justify="left",
            wraplength=215,
        ).pack(anchor="w", padx=pad, pady=(7, 12))

    @staticmethod
    def _field_label(parent, text):
        tk.Label(
            parent,
            text=text,
            bg=PALETTE["white"],
            fg=PALETTE["slate"],
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w", padx=17)

    # ------------------------------------------------------------------
    # Dashboard sections
    # ------------------------------------------------------------------
    def create_dashboard(self):
        """Create summary cards, graph, insights, and event log."""
        self.create_summary_cards()
        self.create_graph_panel()
        self.create_information_panels()

    def create_summary_cards(self):
        """Create the prey, predator, and risk summary cards."""
        frame = tk.Frame(self.dashboard_panel, bg=PALETTE["background"])
        frame.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        for column in range(3):
            frame.grid_columnconfigure(column, weight=1, uniform="cards")

        self.metric_cards["prey"] = self._create_metric_card(
            frame, 0, "PREY POPULATION", "—", "Awaiting simulation", PALETTE["green"]
        )
        self.metric_cards["predators"] = self._create_metric_card(
            frame, 1, "PREDATOR POPULATION", "—", "Awaiting simulation", PALETTE["red"]
        )
        self.metric_cards["risk"] = self._create_metric_card(
            frame, 2, "HISTORICAL ECOSYSTEM RISK", "NOT ANALYZED", "Run a simulation", PALETTE["muted"]
        )

    def _create_metric_card(self, parent, column, title, value, detail, accent):
        card = tk.Frame(
            parent,
            bg=PALETTE["white"],
            highlightbackground=PALETTE["border"],
            highlightthickness=1,
        )
        card.grid(row=0, column=column, sticky="nsew", padx=(0 if column == 0 else 6, 0 if column == 2 else 6))
        tk.Frame(card, bg=accent, height=4).pack(fill="x")
        tk.Label(
            card,
            text=title,
            bg=PALETTE["white"],
            fg=PALETTE["muted"],
            font=("Segoe UI", 8, "bold"),
        ).pack(anchor="w", padx=13, pady=(11, 3))
        value_label = tk.Label(
            card,
            text=value,
            bg=PALETTE["white"],
            fg=PALETTE["forest"],
            font=("Segoe UI", 19, "bold"),
        )
        value_label.pack(anchor="w", padx=13)
        detail_label = tk.Label(
            card,
            text=detail,
            bg=PALETTE["white"],
            fg=PALETTE["muted"],
            font=("Segoe UI", 8),
            wraplength=190,
            justify="left",
        )
        detail_label.pack(anchor="w", padx=13, pady=(1, 11))
        return {"value": value_label, "detail": detail_label, "card": card}

    def create_graph_panel(self):
        """Create the integrated Matplotlib population-graph area."""
        self.graph_panel = tk.Frame(
            self.dashboard_panel,
            bg=PALETTE["white"],
            highlightbackground=PALETTE["border"],
            highlightthickness=1,
        )
        self.graph_panel.grid(row=1, column=0, sticky="nsew", pady=(0, 12))
        self.graph_panel.grid_rowconfigure(1, weight=1)
        self.graph_panel.grid_rowconfigure(3, minsize=28)
        self.graph_panel.grid_columnconfigure(0, weight=1)

        tk.Label(
            self.graph_panel,
            text="POPULATION TRENDS",
            bg=PALETTE["white"],
            fg=PALETTE["forest"],
            font=("Segoe UI", 10, "bold"),
        ).grid(row=0, column=0, sticky="w", padx=14, pady=(10, 0))

        self.graph_host = tk.Frame(self.graph_panel, bg=PALETTE["white"])
        self.graph_host.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 0))
        self.graph_host.grid_rowconfigure(0, weight=1)
        self.graph_host.grid_columnconfigure(0, weight=1)

        self.graph_placeholder = tk.Label(
            self.graph_host,
            text="Run a simulation to explore prey and predator population trends.",
            bg=PALETTE["white"],
            fg=PALETTE["muted"],
            font=("Segoe UI", 10),
        )
        self.graph_placeholder.grid(row=0, column=0, sticky="nsew")

        self.graph_info_label = tk.Label(
            self.graph_panel,
            textvariable=self.graph_info_var,
            bg="#F7FAF7",
            fg=PALETTE["slate"],
            font=("Segoe UI", 8),
            anchor="w",
            padx=12,
            pady=7,
        )
        self.graph_info_label.grid(row=3, column=0, sticky="ew")

    def create_information_panels(self):
        """Create the educational-insights and event-log panels."""
        bottom = tk.Frame(self.dashboard_panel, bg=PALETTE["background"])
        bottom.grid(row=2, column=0, sticky="ew")
        bottom.grid_columnconfigure(0, weight=1, uniform="bottom")
        bottom.grid_columnconfigure(1, weight=1, uniform="bottom")

        self.insights_panel = tk.Frame(
            bottom,
            bg=PALETTE["white"],
            highlightbackground=PALETTE["border"],
            highlightthickness=1,
        )
        self.insights_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        self.event_panel = tk.Frame(
            bottom,
            bg=PALETTE["white"],
            highlightbackground=PALETTE["border"],
            highlightthickness=1,
        )
        self.event_panel.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

        tk.Label(
            self.insights_panel,
            text="ECOSYSTEM INSIGHTS",
            bg=PALETTE["white"],
            fg=PALETTE["forest"],
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w", padx=12, pady=(10, 5))
        insights_body = tk.Frame(self.insights_panel, bg=PALETTE["white"])
        insights_body.pack(fill="both", expand=True, padx=(3, 5), pady=(0, 5))
        self.insights_text = tk.Text(
            insights_body,
            height=5,
            wrap="word",
            relief="flat",
            bd=0,
            bg=PALETTE["white"],
            fg=PALETTE["slate"],
            font=("Segoe UI", 8),
            padx=12,
            pady=3,
            state="disabled",
        )
        insights_scroll = ttk.Scrollbar(
            insights_body, orient="vertical", command=self.insights_text.yview
        )
        self.insights_text.configure(yscrollcommand=insights_scroll.set)
        self.insights_text.pack(side="left", fill="both", expand=True)
        insights_scroll.pack(side="right", fill="y")

        tk.Label(
            self.event_panel,
            text="EVENT LOG",
            bg=PALETTE["white"],
            fg=PALETTE["forest"],
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w", padx=12, pady=(10, 5))
        events_body = tk.Frame(self.event_panel, bg=PALETTE["white"])
        events_body.pack(fill="both", expand=True, padx=(3, 5), pady=(0, 5))
        self.event_text = tk.Text(
            events_body,
            height=5,
            wrap="word",
            relief="flat",
            bd=0,
            bg=PALETTE["white"],
            fg=PALETTE["slate"],
            font=("Segoe UI", 8),
            padx=12,
            pady=3,
            state="disabled",
        )
        event_scroll = ttk.Scrollbar(
            events_body, orient="vertical", command=self.event_text.yview
        )
        self.event_text.configure(yscrollcommand=event_scroll.set)
        self.event_text.pack(side="left", fill="both", expand=True)
        event_scroll.pack(side="right", fill="y")

    # ------------------------------------------------------------------
    # Input validation and simulation workflow
    # ------------------------------------------------------------------
    @staticmethod
    def _parse_non_negative_integer(value, field_name):
        """Parse a non-negative whole number; consistently allow a leading +."""
        text = value.strip()
        digits = text[1:] if text.startswith("+") else text
        if not digits or not digits.isdecimal():
            raise ValueError(f"{field_name} must be a non-negative whole number.")
        return int(text)

    def validate_inputs(self):
        """Validate GUI fields and return normalized simulation settings."""
        try:
            prey = self._parse_non_negative_integer(
                self.prey_var.get(), "Prey population"
            )
            predators = self._parse_non_negative_integer(
                self.predator_var.get(), "Predator population"
            )
            steps = self._parse_non_negative_integer(
                self.steps_var.get(), "Simulation steps"
            )
            if steps < 1 or steps > MAX_STEPS:
                raise ValueError(
                    f"Simulation steps must be between 1 and {MAX_STEPS}."
                )
            environment = self.environment_var.get().strip()
            if environment not in {NORMAL_CONDITIONS, DROUGHT}:
                raise ValueError("Choose Normal conditions or Drought.")
            return prey, predators, steps, environment
        except ValueError as error:
            messagebox.showerror("Check simulation settings", str(error), parent=self.root)
            return None

    def run_simulation(self):
        """Run the model and refresh every dashboard section."""
        settings = self.validate_inputs()
        if settings is None:
            return

        prey_initial, predators_initial, steps, environment = settings
        self.run_button.configure(state="disabled")
        self.header_status_var.set("● RUNNING ANALYSIS")
        self.root.update_idletasks()

        try:
            result = run_simulation(
                prey_initial,
                predators_initial,
                steps=steps,
                environmental_condition=environment,
            )
            prey_list, predator_list, time_list, status = result
            summary = summarize_simulation(prey_list, predator_list, time_list)
            risk = calculate_ecosystem_risk(
                prey_list,
                predator_list,
                prey_list[0],
                predator_list[0],
            )
            insights = generate_ecosystem_insights(
                prey_list,
                predator_list,
                time_list,
                summary,
                risk,
                status,
                environment,
            )
            events = generate_event_log(
                time_list,
                prey_list,
                predator_list,
                environment,
                prey_list[0],
                predator_list[0],
            )

            self.last_result = {
                "prey": prey_list,
                "predators": predator_list,
                "time": time_list,
                "status": status,
                "risk": risk,
                "summary": summary,
                "environment": environment,
            }
            self.update_summary(summary, risk, prey_list[0], predator_list[0])
            self.update_event_log(events)
            self.update_insights(insights, status)
            self.refresh_graph(time_list, prey_list, predator_list, status, environment)
            self.header_status_var.set("● ANALYSIS COMPLETE")
        except (TypeError, ValueError) as error:
            messagebox.showerror("Simulation error", str(error), parent=self.root)
            self.header_status_var.set("● READY")
        finally:
            self.run_button.configure(state="normal")

    def update_summary(self, summary, risk, initial_prey, initial_predators):
        """Update the prey, predator, and historical-risk cards."""
        prey_delta = self._format_change(summary["final_prey"], initial_prey)
        predator_delta = self._format_change(
            summary["final_predators"], initial_predators
        )
        self.metric_cards["prey"]["value"].configure(
            text=f"{summary['final_prey']:,}"
        )
        self.metric_cards["prey"]["detail"].configure(
            text=f"{prey_delta}  ·  Minimum {summary['prey_minimum']:,}"
        )
        self.metric_cards["predators"]["value"].configure(
            text=f"{summary['final_predators']:,}"
        )
        self.metric_cards["predators"]["detail"].configure(
            text=f"{predator_delta}  ·  Minimum {summary['predator_minimum']:,}"
        )
        risk_card = self.metric_cards["risk"]
        risk_card["value"].configure(
            text=risk["level"].upper(), fg=risk["color"]
        )
        risk_card["detail"].configure(text=risk["reason"])
        accent = risk_card["card"].winfo_children()[0]
        accent.configure(bg=risk["color"])

    @staticmethod
    def _format_change(final_value, initial_value):
        if initial_value == 0:
            return "Started at zero"
        percentage = (final_value - initial_value) / initial_value * 100
        arrow = "↑" if percentage >= 0 else "↓"
        return f"{arrow} {abs(percentage):.1f}% from start"

    def update_insights(self, insights, status):
        """Populate the educational-insights text area."""
        self.insights_text.configure(state="normal")
        self.insights_text.delete("1.0", "end")
        for insight in insights:
            self.insights_text.insert("end", f"• {insight}\n\n")
        self.insights_text.configure(state="disabled")

    def update_event_log(self, events):
        """Populate the chronological event log."""
        self.event_text.configure(state="normal")
        self.event_text.delete("1.0", "end")
        for event in events:
            self.event_text.insert("end", f"• {event}\n\n")
        self.event_text.configure(state="disabled")

    # ------------------------------------------------------------------
    # Matplotlib integration
    # ------------------------------------------------------------------
    def refresh_graph(
        self, time_list, prey_list, predator_list, status, environment
    ):
        """Embed a fresh Matplotlib figure in the dashboard graph frame."""
        from matplotlib.backends.backend_tkagg import (
            FigureCanvasTkAgg,
            NavigationToolbar2Tk,
        )

        if self.graph_toolbar is not None:
            self.graph_toolbar.destroy()
            self.graph_toolbar = None
        if self.graph_canvas is not None:
            self.graph_canvas.get_tk_widget().destroy()
            self.graph_canvas = None
        if self.graph_figure is not None:
            # The canvas is destroyed first; release our figure reference rather
            # than clearing it after Tk toolbar widgets have been torn down.
            self.graph_figure = None
        if self.graph_placeholder is not None:
            self.graph_placeholder.destroy()
            self.graph_placeholder = None

        figure, axes, artist_map = build_population_figure(
            time_list,
            prey_list,
            predator_list,
            environmental_condition=environment,
        )
        self.graph_figure = figure
        self.graph_artist_map = artist_map
        self.graph_canvas = FigureCanvasTkAgg(figure, master=self.graph_host)
        self.graph_canvas.draw()
        widget = self.graph_canvas.get_tk_widget()
        widget.grid(row=0, column=0, sticky="nsew")

        self.graph_toolbar = NavigationToolbar2Tk(
            self.graph_canvas, self.graph_panel, pack_toolbar=False
        )
        self.graph_toolbar.update()
        self.graph_toolbar.grid(
            row=2, column=0, sticky="w", padx=8, pady=(0, 3)
        )

        self.graph_canvas.mpl_connect(
            "pick_event",
            lambda event: self._on_graph_pick(event, artist_map),
        )
        self.graph_info_var.set(
            f"Final status: {status}  ·  Click a prey or predator line/legend to inspect its ecological role."
        )

    def _on_graph_pick(self, event, artist_map):
        """Display species information after a user clicks a graph artist."""
        species = artist_map.get(event.artist)
        if species:
            self.graph_info_var.set(get_species_info(species).replace("\n", "  "))

    # ------------------------------------------------------------------
    # Reset
    # ------------------------------------------------------------------
    def reset_dashboard(self):
        """Restore defaults and clear all previous analysis results."""
        self.prey_var.set("300")
        self.predator_var.set("30")
        self.steps_var.set(str(MAX_STEPS))
        self.environment_var.set(DROUGHT)
        self.header_status_var.set("● READY")
        self.last_result = None

        defaults = {
            "prey": ("—", "Awaiting simulation"),
            "predators": ("—", "Awaiting simulation"),
            "risk": ("NOT ANALYZED", "Run a simulation"),
        }
        for key, (value, detail) in defaults.items():
            self.metric_cards[key]["value"].configure(
                text=value, fg=PALETTE["forest"]
            )
            self.metric_cards[key]["detail"].configure(text=detail)
            if key == "risk":
                self.metric_cards[key]["card"].winfo_children()[0].configure(
                    bg=PALETTE["muted"]
                )

        self.update_insights(["Run a simulation to see population peaks, risk, and ecological explanations."], "")
        self.update_event_log(["No events recorded."])
        self.graph_info_var.set(
            "Run a simulation, then click a population line or legend label to learn more."
        )

        if self.graph_toolbar is not None:
            self.graph_toolbar.destroy()
            self.graph_toolbar = None
        if self.graph_canvas is not None:
            self.graph_canvas.get_tk_widget().destroy()
            self.graph_canvas = None
        if self.graph_figure is not None:
            # The canvas is destroyed first; release our figure reference rather
            # than clearing it after Tk toolbar widgets have been torn down.
            self.graph_figure = None
        self.graph_artist_map = {}
        if self.graph_placeholder is None:
            self.graph_placeholder = tk.Label(
                self.graph_host,
                text="Run a simulation to explore prey and predator population trends.",
                bg=PALETTE["white"],
                fg=PALETTE["muted"],
                font=("Segoe UI", 10),
            )
            self.graph_placeholder.grid(row=0, column=0, sticky="nsew")


def launch_application():
    """Create and launch the EcoSphere Tkinter application."""
    root = tk.Tk()
    EcoSphereApp(root)
    root.mainloop()
