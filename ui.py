"""Tkinter desktop interface for EcoSphere – Ecosystem Risk Analyzer."""

from __future__ import annotations

import tkinter as tk
from concurrent.futures import Future, ThreadPoolExecutor
from tkinter import messagebox, ttk
from typing import Any

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure

from ai_tutor import GeminiTutor, TutorConfigurationError, TutorRequestError
from content_loader import load_ecosystem_story, load_knowledge_check
from simulation import (
    CARRYING_CAPACITY,
    ENVIRONMENT_OPTIONS,
    MAX_SIMULATION_STEPS,
    NORMAL_CONDITIONS,
    build_tutor_context,
    build_learning_explanation,
    evaluate_prediction,
    run_simulation,
)

PALETTE = {
    "forest": "#173D32",
    "green": "#2F8059",
    "sage": "#E6EFE8",
    "background": "#F3F6F3",
    "white": "#FFFFFF",
    "slate": "#475569",
    "muted": "#718096",
    "border": "#DCE5DD",
    "amber": "#D69E36",
    "orange": "#E78243",
    "red": "#D65A52",
    "blue": "#66899B",
    "ink": "#1F2933",
    "success_bg": "#E8F4EC",
    "danger_bg": "#FCEDEA",
}

STATUS_COLORS = {
    "Stable": PALETTE["blue"],
    "Unstable": PALETTE["amber"],
    "Critical": PALETTE["red"],
    "Collapsed": PALETTE["red"],
}
RISK_COLORS = {
    "Low": PALETTE["green"],
    "Moderate": PALETTE["amber"],
    "High": PALETTE["orange"],
    "Critical": PALETTE["red"],
}


class EcoSphereApp:
    """Own the application widgets and connect the UI to model functions."""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("EcoSphere – Ecosystem Risk Analyzer")
        self.root.geometry("1360x900")
        self.root.minsize(980, 700)
        self.root.configure(bg=PALETTE["background"])
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.tutor = GeminiTutor()
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="gemini-tutor")
        self.ai_future: Future | None = None
        self.ai_poll_after_id: str | None = None
        self.ai_busy = False
        self.chat_history: list[dict[str, str]] = []
        self.latest_result: dict[str, Any] | None = None
        self.metric_widgets: dict[str, dict[str, tk.Widget]] = {}
        self.metrics_wrapper: tk.Frame | None = None
        self.tutor_panel: tk.Frame | None = None
        self.tutor_description_label: tk.Label | None = None
        self.prediction_prompt_label: tk.Label | None = None
        self.settings_heading_label: tk.Label | None = None
        self.environment_label: tk.Label | None = None
        self.event_combo: ttk.Combobox | None = None
        self.prediction_combo: ttk.Combobox | None = None
        self.reset_button: ttk.Button | None = None
        self.setting_field_widgets: list[tuple[tk.Label, ttk.Widget]] = []
        self.ttk_style: ttk.Style | None = None
        self.quiz_instruction_label: tk.Label | None = None
        self.quiz_question_label: tk.Label | None = None
        self.event_text: tk.Text | None = None
        self.learning_text: tk.Text | None = None
        self.chat_text: tk.Text | None = None
        self.chat_entry: ttk.Entry | None = None
        self.ask_button: ttk.Button | None = None
        self.run_button: ttk.Button | None = None
        self.learning_notebook: ttk.Notebook | None = None
        self.quiz_question_label: tk.Label | None = None
        self.quiz_answer_var = tk.StringVar(value="")
        self.quiz_combo: ttk.Combobox | None = None
        self.quiz_feedback_label: tk.Label | None = None
        self.quiz_correct_answer = ""
        self.quiz_explanation = ""
        self.quiz_item: dict[str, Any] | None = None
        self.quiz_scoring: dict[str, Any] = {}
        self.quiz_score_total = 0
        self.quiz_attempt_count = 0
        self.quiz_scored = False
        self.predictions_correct = 0
        self.predictions_attempted = 0
        self.canvas: FigureCanvasTkAgg | None = None
        self.toolbar: NavigationToolbar2Tk | None = None
        self.toolbar_frame: tk.Frame | None = None
        self.graph_panel: tk.Frame | None = None
        self.figure: Figure | None = None
        self.population_axis = None
        self._last_chart_mode: str | None = None

        self.prey_var = tk.StringVar(value="300")
        self.predator_var = tk.StringVar(value="30")
        self.steps_var = tk.StringVar(value="100")
        self.event_var = tk.StringVar(value="Drought")
        self.prediction_var = tk.StringVar(value="Not sure yet")
        self.header_status_var = tk.StringVar(value="READY")
        self.ai_status_var = tk.StringVar(
            value=("Gemini configured: API key detected" if self.tutor.is_configured
                   else "AI tutor setup: add GEMINI_API_KEY to .env")
        )

        self._configure_styles()
        self._build_window()
        self._show_learning_welcome()
        self._show_welcome_message()
        self.root.bind("<Configure>", self._on_root_resize)
        self.root.after_idle(self._apply_responsive_layout)

    # ------------------------------- Styling ------------------------------
    def _configure_styles(self) -> None:
        """Apply a restrained ttk theme and reusable widget styles."""
        style = ttk.Style(self.root)
        self.ttk_style = style
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Eco.TEntry", padding=8, fieldbackground=PALETTE["white"])
        style.configure("Eco.TCombobox", padding=7)
        style.configure("Eco.TSpinbox", padding=7)
        style.configure(
            "Run.TButton", padding=(10, 8), background=PALETTE["green"],
            foreground=PALETTE["white"], font=("Segoe UI", 10, "bold"),
        )
        style.map("Run.TButton", background=[("active", PALETTE["forest"]), ("disabled", "#A7B9AE")])
        style.configure(
            "Reset.TButton", padding=(10, 7), background="#EDF2ED",
            foreground=PALETTE["forest"], font=("Segoe UI", 9, "bold"),
        )
        style.configure("Ask.TButton", padding=(9, 7), background=PALETTE["forest"], foreground="white")

    def _build_window(self) -> None:
        """Create header, settings, metrics, event/tutor panels, and graphs."""
        self.root.grid_columnconfigure(0, minsize=260, weight=0)
        self.root.grid_columnconfigure(1, weight=1)
        # Give the settings and learning panels enough vertical room; the graph
        # remains large enough to read without pushing the Run button off-screen.
        self.root.grid_rowconfigure(1, weight=3)
        self.root.grid_rowconfigure(2, weight=2)

        self._create_header()
        self._create_settings_panel()

        # Metrics, event log, and tutor occupy the upper-right workspace.
        self.right_top = tk.Frame(self.root, bg=PALETTE["background"])
        self.right_top.grid(row=1, column=1, sticky="nsew", padx=(6, 14), pady=(14, 7))
        self.right_top.grid_columnconfigure(0, weight=1)
        self.right_top.grid_rowconfigure(1, weight=1)
        self._create_metrics_row(self.right_top)
        self._create_event_and_tutor_panels(self.right_top)

        # The graph section is a dedicated bottom panel spanning the window.
        self._create_graph_panel()

    def _create_header(self) -> None:
        header = tk.Frame(self.root, bg=PALETTE["forest"], height=82)
        header.grid(row=0, column=0, columnspan=2, sticky="ew")
        header.grid_propagate(False)
        tk.Label(
            header, text="ECOSPHERE", bg=PALETTE["forest"], fg="white",
            font=("Segoe UI", 19, "bold"),
        ).pack(anchor="w", padx=24, pady=(12, 0))
        tk.Label(
            header, text="Ecosystem Risk Analyzer  |  Educational Simulation & AI Tutor",
            bg=PALETTE["forest"], fg="#C8DDD0", font=("Segoe UI", 9),
        ).pack(anchor="w", padx=25)
        tk.Label(
            header, textvariable=self.header_status_var, bg=PALETTE["forest"],
            fg="#D6EBDD", font=("Segoe UI", 9, "bold"),
        ).place(relx=0.98, rely=0.5, anchor="e")

    def _panel(self, parent: tk.Widget, title: str | None = None) -> tk.Frame:
        panel = tk.Frame(
            parent, bg=PALETTE["white"],
            highlightbackground=PALETTE["border"], highlightthickness=1,
        )
        if title:
            tk.Label(
                panel, text=title.upper(), bg=PALETTE["white"],
                fg=PALETTE["forest"], font=("Segoe UI", 9, "bold"),
            ).pack(anchor="w", padx=13, pady=(11, 5))
        return panel

    def _create_settings_panel(self) -> None:
        panel = self._panel(self.root)
        panel.grid(row=1, column=0, sticky="nsew", padx=(14, 8), pady=(14, 7))

        self.settings_heading_label = tk.Label(
            panel, text="SIMULATION SETTINGS", bg="white", fg=PALETTE["forest"],
            font=("Segoe UI", 10, "bold"),
        )
        self.settings_heading_label.pack(anchor="w", padx=16, pady=(11, 4))
        self._add_field(panel, "Initial prey population", self.prey_var, "entry")
        self._add_field(panel, "Initial predator population", self.predator_var, "entry")
        self._add_field(panel, "Simulation duration (steps)", self.steps_var, "spinbox")

        self.environment_label = tk.Label(
            panel, text="Environmental event", bg="white", fg=PALETTE["slate"],
            font=("Segoe UI", 9, "bold"),
        )
        self.environment_label.pack(anchor="w", padx=16, pady=(8, 3))
        self.event_combo = ttk.Combobox(
            panel, textvariable=self.event_var, values=ENVIRONMENT_OPTIONS,
            state="readonly", style="Eco.TCombobox",
        )
        self.event_combo.pack(fill="x", padx=16, pady=(0, 5))

        self.prediction_prompt_label = tk.Label(
            panel,
            text="BEFORE RUN: predict prey trend",
            bg="white", fg=PALETTE["slate"], font=("Segoe UI", 8, "bold"),
            wraplength=220, justify="left",
        )
        self.prediction_prompt_label.pack(anchor="w", padx=16, pady=(3, 1))
        self.prediction_combo = ttk.Combobox(
            panel,
            textvariable=self.prediction_var,
            values=("Decrease", "Increase", "Stay about the same", "Not sure yet"),
            state="readonly", style="Eco.TCombobox",
        )
        self.prediction_combo.pack(fill="x", padx=16, pady=(0, 3))

        self.run_button = ttk.Button(
            panel, text="▶  RUN SIMULATION", style="Run.TButton", command=self.on_run_simulation,
        )
        self.run_button.pack(fill="x", padx=16, pady=(1, 5))
        self.reset_button = ttk.Button(
            panel, text="↺  RESET", style="Reset.TButton", command=self.on_reset,
        )
        self.reset_button.pack(fill="x", padx=16)


    def _add_field(self, parent: tk.Widget, label: str, variable: tk.StringVar, kind: str) -> None:
        field_label = tk.Label(
            parent, text=label, bg="white", fg=PALETTE["slate"],
            font=("Segoe UI", 9, "bold"),
        )
        field_label.pack(anchor="w", padx=16, pady=(1, 0))
        if kind == "spinbox":
            widget = ttk.Spinbox(parent, from_=1, to=MAX_SIMULATION_STEPS,
                                 textvariable=variable, style="Eco.TSpinbox")
        else:
            widget = ttk.Entry(parent, textvariable=variable, style="Eco.TEntry")
        widget.pack(fill="x", padx=16, pady=(0, 1))
        self.setting_field_widgets.append((field_label, widget))

    def _create_metrics_row(self, parent: tk.Widget) -> None:
        wrapper = tk.Frame(parent, bg=PALETTE["background"])
        self.metrics_wrapper = wrapper
        wrapper.grid(row=0, column=0, sticky="ew", pady=(0, 7))
        for column in range(5):
            wrapper.grid_columnconfigure(column, weight=1, uniform="metric")

        definitions = [
            ("prey", "PREY POPULATION", "—", "Final modeled prey", PALETTE["green"]),
            ("predators", "PREDATOR POPULATION", "—", "Final modeled predators", PALETTE["red"]),
            ("risk", "HISTORICAL EXTINCTION RISK", "—", "Based on lowest populations", PALETTE["amber"]),
            ("status", "ECOSYSTEM STATUS", "—", "Based on ending populations", PALETTE["forest"]),
            ("prediction", "PREDICTION RESULT", "—", "Run a prediction to compare", PALETTE["blue"]),
        ]
        for index, (key, title, value, detail, accent) in enumerate(definitions):
            card = tk.Frame(wrapper, bg="white", highlightbackground=PALETTE["border"], highlightthickness=1)
            card.grid(row=0, column=index, sticky="nsew", padx=(0 if index == 0 else 4, 0 if index == 4 else 4))
            accent_bar = tk.Frame(card, bg=accent, height=4)
            accent_bar.pack(fill="x")
            title_label = tk.Label(card, text=title, bg="white", fg=PALETTE["muted"],
                                   font=("Segoe UI", 7, "bold"), wraplength=160, justify="left")
            title_label.pack(anchor="w", padx=9, pady=(9, 2))
            value_label = tk.Label(card, text=value, bg="white", fg=PALETTE["forest"],
                                   font=("Segoe UI", 14, "bold"), wraplength=165, justify="left")
            value_label.pack(anchor="w", padx=9)
            detail_label = tk.Label(card, text=detail, bg="white", fg=PALETTE["muted"],
                                    font=("Segoe UI", 7), wraplength=165, justify="left")
            detail_label.pack(anchor="w", padx=9, pady=(1, 9))
            self.metric_widgets[key] = {
                "value": value_label, "detail": detail_label, "title": title_label, "card": card,
                "accent": accent_bar,
            }

        self.metric_widgets["risk"]["card"].bind("<Button-1>", self._show_risk_definition)
        self.metric_widgets["status"]["card"].bind("<Button-1>", self._show_status_definition)

    def _create_event_and_tutor_panels(self, parent: tk.Widget) -> None:
        wrapper = tk.Frame(parent, bg=PALETTE["background"])
        wrapper.grid(row=1, column=0, sticky="nsew", pady=(7, 0))
        wrapper.grid_columnconfigure(0, weight=7, uniform="learning_tutor")
        wrapper.grid_columnconfigure(1, weight=3, uniform="learning_tutor")
        wrapper.grid_rowconfigure(0, weight=1)

        insights_panel = self._panel(wrapper, "Learning guide & evidence")
        insights_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        insights_panel.grid_columnconfigure(0, weight=1)
        self.learning_notebook = ttk.Notebook(insights_panel)
        self.learning_notebook.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        story_tab = tk.Frame(self.learning_notebook, bg="white")
        event_tab = tk.Frame(self.learning_notebook, bg="white")
        check_tab = tk.Frame(self.learning_notebook, bg="white")
        self.learning_notebook.add(story_tab, text="Ecosystem Story")
        self.learning_notebook.add(event_tab, text="Event Log")
        self.learning_notebook.add(check_tab, text="Knowledge Check")

        story_container = tk.Frame(story_tab, bg="white")
        story_container.pack(fill="both", expand=True, padx=5, pady=5)
        story_scroll = ttk.Scrollbar(story_container, orient="vertical")
        self.learning_text = tk.Text(
            story_container, height=9, wrap="word", bg="#F7FAF7", fg=PALETTE["slate"],
            relief="flat", font=("Segoe UI", 8), yscrollcommand=story_scroll.set,
            padx=9, pady=8, state="disabled",
        )
        story_scroll.config(command=self.learning_text.yview)
        self.learning_text.pack(side="left", fill="both", expand=True)
        story_scroll.pack(side="right", fill="y")

        event_container = tk.Frame(event_tab, bg="white")
        event_container.pack(fill="both", expand=True, padx=5, pady=5)
        event_scroll = ttk.Scrollbar(event_container, orient="vertical")
        self.event_text = tk.Text(
            event_container, height=9, wrap="word", bg="#F7FAF7", fg=PALETTE["slate"],
            relief="flat", font=("Segoe UI", 8), yscrollcommand=event_scroll.set,
            padx=9, pady=8, state="disabled",
        )
        event_scroll.config(command=self.event_text.yview)
        self.event_text.pack(side="left", fill="both", expand=True)
        event_scroll.pack(side="right", fill="y")
        self.event_text.tag_configure("warning", foreground="#A66B08")
        self.event_text.tag_configure("critical", foreground=PALETTE["red"])
        self.event_text.tag_configure("success", foreground=PALETTE["green"])

        self.quiz_instruction_label = tk.Label(
            check_tab,
            text=load_ecosystem_story()["knowledge_check_instruction"],
            bg="white", fg=PALETTE["muted"], font=("Segoe UI", 8),
            wraplength=430, justify="left",
        )
        self.quiz_instruction_label.pack(anchor="w", padx=12, pady=(12, 8))
        self.quiz_question_label = tk.Label(
            check_tab, text=load_ecosystem_story()["knowledge_check_empty_prompt"],
            bg="white", fg=PALETTE["forest"], font=("Segoe UI", 9, "bold"),
            wraplength=430, justify="left", anchor="w",
        )
        self.quiz_question_label.pack(fill="x", padx=12, pady=(0, 8))
        self.quiz_combo = ttk.Combobox(
            check_tab, textvariable=self.quiz_answer_var, values=(),
            state="readonly", style="Eco.TCombobox",
        )
        self.quiz_combo.pack(fill="x", padx=12, pady=(0, 8))
        ttk.Button(
            check_tab, text="CHECK ANSWER", style="Ask.TButton",
            command=self._check_knowledge_answer,
        ).pack(anchor="w", padx=12)
        self.quiz_feedback_label = tk.Label(
            check_tab, text="", bg="white", fg=PALETTE["slate"],
            font=("Segoe UI", 8), wraplength=430, justify="left", anchor="w",
        )
        self.quiz_feedback_label.pack(fill="x", padx=12, pady=8)

        tutor_panel = self._panel(wrapper, "Gemini AI Tutor")
        self.tutor_panel = tutor_panel
        tutor_panel.grid(row=0, column=1, sticky="nsew", padx=(5, 0))
        tutor_panel.grid_rowconfigure(1, weight=1)
        tutor_panel.grid_columnconfigure(0, weight=1)
        self.tutor_description_label = tk.Label(
            tutor_panel,
            text=load_ecosystem_story()["tutor_panel_description"],
            bg="white", fg=PALETTE["muted"], font=("Segoe UI", 8),
            wraplength=270, justify="left",
        )
        self.tutor_description_label.pack(anchor="w", padx=13, pady=(0, 7))
        chat_container = tk.Frame(tutor_panel, bg="white")
        chat_container.pack(fill="both", expand=True, padx=13)
        chat_scroll = ttk.Scrollbar(chat_container, orient="vertical")
        self.chat_text = tk.Text(
            chat_container, height=5, wrap="word", bg="#F7FAF7", fg=PALETTE["slate"],
            relief="flat", font=("Segoe UI", 8), yscrollcommand=chat_scroll.set,
            padx=8, pady=7, state="disabled",
        )
        chat_scroll.config(command=self.chat_text.yview)
        self.chat_text.pack(side="left", fill="both", expand=True)
        chat_scroll.pack(side="right", fill="y")
        self.chat_text.tag_configure("user", foreground=PALETTE["forest"], font=("Segoe UI", 8, "bold"))
        self.chat_text.tag_configure("tutor", foreground=PALETTE["blue"], font=("Segoe UI", 8, "bold"))
        self.chat_text.tag_configure("system", foreground=PALETTE["muted"], font=("Segoe UI", 8, "italic"))

        input_row = tk.Frame(tutor_panel, bg="white")
        input_row.pack(fill="x", padx=13, pady=(7, 12))
        self.chat_entry = ttk.Entry(input_row, style="Eco.TEntry")
        self.chat_entry.pack(side="left", fill="x", expand=True, padx=(0, 7))
        self.chat_entry.bind("<Return>", self.on_ask_ai)
        self.ask_button = ttk.Button(input_row, text="ASK AI", style="Ask.TButton", command=self.on_ask_ai)
        self.ask_button.pack(side="right")

    def _create_graph_panel(self) -> None:
        panel = self._panel(self.root, "Population Trends")
        self.graph_panel = panel
        panel.grid(row=2, column=0, columnspan=2, sticky="nsew", padx=14, pady=(7, 14))
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(1, weight=1)

        self.figure = Figure(figsize=(13.0, 2.6), dpi=95, facecolor="white")
        self.population_axis = self.figure.add_subplot(1, 1, 1)
        self.canvas = FigureCanvasTkAgg(self.figure, master=panel)
        self.canvas.get_tk_widget().pack(fill="both", expand=True, padx=8)
        self.toolbar_frame = tk.Frame(panel, bg="white")
        self.toolbar_frame.pack(fill="x", padx=8, pady=(0, 5))
        self.toolbar = NavigationToolbar2Tk(self.canvas, self.toolbar_frame, pack_toolbar=False)
        self.toolbar.update()
        self.toolbar.pack(side="left")
        self._draw_empty_graph()

    def _on_root_resize(self, event: tk.Event) -> None:
        """Reflow text and chart height for compact desktop/tablet windows."""
        if event.widget is self.root:
            self._apply_responsive_layout()

    def _apply_responsive_layout(self) -> None:
        """Keep controls readable and visible at narrower or shorter sizes."""
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        if width < 2 or self.figure is None:
            return

        compact = width < 1120 or height < 760
        settings_width = 220 if width < 1120 else 260
        self.root.grid_columnconfigure(0, minsize=settings_width)

        if self.metrics_wrapper is not None:
            available = self.metrics_wrapper.winfo_width()
            card_width = max(92, available // 5 if available > 2 else (width - settings_width - 44) // 5)
            wrap = max(78, card_width - 18)
            title_font = ("Segoe UI", 6 if compact else 7, "bold")
            value_font = ("Segoe UI", 11 if compact else 14, "bold")
            detail_font = ("Segoe UI", 6 if compact else 7)
            for widgets in self.metric_widgets.values():
                widgets["title"].config(wraplength=wrap, font=title_font)
                widgets["value"].config(wraplength=wrap, font=value_font)
                widgets["detail"].config(wraplength=wrap, font=detail_font)

        if self.prediction_prompt_label is not None:
            self.prediction_prompt_label.config(
                wraplength=max(150, settings_width - 38),
                font=("Segoe UI", 7 if compact else 8, "bold"),
            )
        if self.tutor_panel is not None and self.tutor_description_label is not None:
            panel_width = self.tutor_panel.winfo_width()
            self.tutor_description_label.config(
                wraplength=max(105, panel_width - 28 if panel_width > 2 else 190)
            )
        if self.quiz_instruction_label is not None and self.learning_notebook is not None:
            learning_width = self.learning_notebook.winfo_width()
            self.quiz_instruction_label.config(
                wraplength=max(180, learning_width - 40 if learning_width > 2 else 380)
            )
        if self.quiz_question_label is not None and self.learning_notebook is not None:
            learning_width = self.learning_notebook.winfo_width()
            self.quiz_question_label.config(
                wraplength=max(180, learning_width - 40 if learning_width > 2 else 380)
            )

        # At tablet sizes, reduce only the chart's minimum height so the
        # complete settings panel (including Run and Reset) remains visible.
        if compact:
            chart_height = 1.7 if height < 730 else 1.8
        else:
            chart_height = 2.6

        if compact:
            # Reserve enough vertical space for the full settings form while
            # allowing the chart frame to compress; hide its optional toolbar.
            self.root.grid_rowconfigure(1, minsize=360)
            self.root.grid_rowconfigure(2, minsize=200)
            if self.graph_panel is not None:
                self.graph_panel.grid_propagate(False)
            if self.toolbar_frame is not None:
                self.toolbar_frame.pack_forget()
        else:
            self.root.grid_rowconfigure(1, minsize=0)
            self.root.grid_rowconfigure(2, minsize=0)
            if self.graph_panel is not None:
                self.graph_panel.grid_propagate(True)
            if self.toolbar_frame is not None:
                self.toolbar_frame.pack(fill="x", padx=8, pady=(0, 5))

        if self.ttk_style is not None:
            self.ttk_style.configure("Eco.TEntry", padding=1 if compact else 8, fieldbackground=PALETTE["white"])
            self.ttk_style.configure("Eco.TCombobox", padding=1 if compact else 7)
            self.ttk_style.configure("Eco.TSpinbox", padding=1 if compact else 7)
            self.ttk_style.configure("Run.TButton", padding=(5, 1) if compact else (10, 8))
            self.ttk_style.configure("Reset.TButton", padding=(5, 1) if compact else (10, 7))

        if compact:
            if self.settings_heading_label is not None:
                self.settings_heading_label.pack_configure(pady=(4, 1))
            if self.environment_label is not None:
                self.environment_label.pack_configure(pady=(0, 0))
            if self.event_combo is not None:
                self.event_combo.pack_configure(pady=(0, 1))
            if self.prediction_prompt_label is not None:
                self.prediction_prompt_label.pack_configure(pady=(0, 0))
            if self.prediction_combo is not None:
                self.prediction_combo.pack_configure(pady=(0, 1))
            if self.run_button is not None:
                self.run_button.pack_configure(pady=(0, 1))
            if self.reset_button is not None:
                self.reset_button.pack_configure(pady=(0, 0))
            for field_label, widget in self.setting_field_widgets:
                field_label.config(font=("Segoe UI", 7, "bold"))
                widget.pack_configure(pady=(0, 0))
        else:
            if self.settings_heading_label is not None:
                self.settings_heading_label.pack_configure(pady=(11, 4))
            if self.environment_label is not None:
                self.environment_label.pack_configure(pady=(8, 3))
            if self.event_combo is not None:
                self.event_combo.pack_configure(pady=(0, 5))
            if self.prediction_prompt_label is not None:
                self.prediction_prompt_label.pack_configure(pady=(3, 1))
            if self.prediction_combo is not None:
                self.prediction_combo.pack_configure(pady=(0, 3))
            if self.run_button is not None:
                self.run_button.pack_configure(pady=(1, 5))
            if self.reset_button is not None:
                self.reset_button.pack_configure(pady=0)
            for field_label, widget in self.setting_field_widgets:
                field_label.config(font=("Segoe UI", 9, "bold"))
                widget.pack_configure(pady=(0, 1))

        current_width = float(self.figure.get_size_inches()[0])
        current_height = float(self.figure.get_size_inches()[1])
        chart_mode = "compact" if compact else "desktop"
        if chart_mode != self._last_chart_mode or abs(current_height - chart_height) > 0.05:
            self.figure.set_size_inches(current_width, chart_height, forward=True)
            self._finish_graph_layout()
            self._last_chart_mode = chart_mode

    def _finish_graph_layout(self) -> None:
        """Use compact margins on tablets and normal Matplotlib spacing on desktop."""
        if self.figure is None or self.population_axis is None:
            return
        compact = self.root.winfo_width() < 1120 or self.root.winfo_height() < 760
        if compact:
            self.population_axis.title.set_fontsize(9)
            self.population_axis.xaxis.label.set_fontsize(8)
            self.population_axis.yaxis.label.set_fontsize(8)
            self.population_axis.tick_params(axis="both", labelsize=7, pad=1)
            self.figure.subplots_adjust(left=0.09, right=0.99, bottom=0.27, top=0.80)
        else:
            self.population_axis.title.set_fontsize(12)
            self.population_axis.xaxis.label.set_fontsize(10)
            self.population_axis.yaxis.label.set_fontsize(10)
            self.population_axis.tick_params(axis="both", labelsize=9, pad=3)
            self.figure.tight_layout(pad=2.0)
        if self.canvas is not None:
            self.canvas.draw_idle()

    # ------------------------------- Actions ------------------------------
    def _parse_inputs(self) -> tuple[int, int, int, str]:
        """Validate GUI entries before calling the independent simulation."""
        try:
            prey = int(self.prey_var.get().strip())
            predators = int(self.predator_var.get().strip())
            steps = int(self.steps_var.get().strip())
        except ValueError as exc:
            raise ValueError("Populations and simulation duration must be whole numbers.") from exc
        if prey < 0 or predators < 0:
            raise ValueError("Starting populations cannot be negative.")
        if prey > CARRYING_CAPACITY:
            raise ValueError(f"Prey population cannot exceed the carrying capacity ({CARRYING_CAPACITY:,}).")
        if predators > 100_000:
            raise ValueError("Predator population cannot exceed 100,000.")
        if not 1 <= steps <= MAX_SIMULATION_STEPS:
            raise ValueError(f"Simulation duration must be between 1 and {MAX_SIMULATION_STEPS} steps.")
        event = self.event_var.get().strip()
        if event not in ENVIRONMENT_OPTIONS:
            raise ValueError("Choose a valid environmental event.")
        return prey, predators, steps, event

    def on_run_simulation(self) -> None:
        """Validate settings, run the model, and refresh every dashboard panel."""
        try:
            prey, predators, steps, event = self._parse_inputs()
            self.header_status_var.set("SIMULATION COMPLETE")
            self.root.config(cursor="watch")
            self.root.update_idletasks()
            result = run_simulation(prey, predators, steps, event)
            self.latest_result = result
            self._update_metrics(result)
            self._update_prediction_card(result, self.prediction_var.get())
            self._update_insights(result, self.prediction_var.get())
            self._update_event_log(result["event_log"])
            self._draw_result_graph(result)
            self.header_status_var.set("ANALYSIS COMPLETE")
        except (TypeError, ValueError) as exc:
            messagebox.showerror("Invalid simulation settings", str(exc), parent=self.root)
            self.header_status_var.set("INPUT REQUIRED")
        except Exception as exc:
            messagebox.showerror("Simulation error", f"EcoSphere could not complete the simulation.\n\n{exc}", parent=self.root)
            self.header_status_var.set("ERROR")
        finally:
            self.root.config(cursor="")

    def _update_metrics(self, result: dict[str, Any]) -> None:
        summary = result["summary"]
        self._set_metric(
            "prey", f"{summary['final_prey']:,}",
            f"Start {summary['initial_prey']:,} · change {summary['prey_change']:+,}", PALETTE["green"]
        )
        self._set_metric(
            "predators", f"{summary['final_predators']:,}",
            f"Start {summary['initial_predators']:,} · change {summary['predator_change']:+,}", PALETTE["red"]
        )
        self._set_metric(
            "risk", result["extinction_risk"], "Based on lowest populations",
            RISK_COLORS[result["extinction_risk"]]
        )
        self._set_metric(
            "status", result["ecosystem_status"], "Based on ending populations",
            STATUS_COLORS[result["ecosystem_status"]]
        )

    def _update_prediction_card(self, result: dict[str, Any], prediction: str) -> None:
        summary = result["summary"]
        evaluation = evaluate_prediction(
            prediction, summary["initial_prey"], summary["final_prey"]
        )
        if evaluation["outcome"] == "not_evaluated":
            detail = (
                f"Prey {evaluation['actual_word']} from {summary['initial_prey']:,} "
                f"to {summary['final_prey']:,}. Prediction not scored. "
                f"Session: {self.predictions_correct}/{self.predictions_attempted} correct."
            )
            self._set_metric("prediction", "NOT EVALUATED", detail, PALETTE["muted"])
            self._style_prediction_card(PALETTE["blue"], "white")
            return

        self.predictions_attempted += 1
        if evaluation["correct"]:
            self.predictions_correct += 1
            label, color, icon = "✅ CORRECT PREDICTION", PALETTE["green"], "✅"
        else:
            label, color, icon = "❌ INCORRECT PREDICTION", PALETTE["red"], "❌"
        accuracy = 100 * self.predictions_correct / self.predictions_attempted
        detail = (
            f"{icon} You predicted {evaluation['predicted'].lower()}. Prey "
            f"{evaluation['actual_word']} from {summary['initial_prey']:,} "
            f"to {summary['final_prey']:,}.\n"
            f"Session: {self.predictions_correct}/{self.predictions_attempted} "
            f"({accuracy:.0f}%) correct."
        )
        self._set_metric("prediction", label, detail, color)
        background = PALETTE["success_bg"] if evaluation["correct"] else PALETTE["danger_bg"]
        self._style_prediction_card(color, background)

    def _style_prediction_card(self, color: str, background: str) -> None:
        widgets = self.metric_widgets["prediction"]
        widgets["accent"].config(bg=color)
        widgets["card"].config(bg=background, highlightbackground=color)
        for name in ("title", "value", "detail"):
            widgets[name].config(bg=background)

    def _set_metric(self, key: str, value: str, detail: str, color: str) -> None:
        widgets = self.metric_widgets[key]
        widgets["value"].config(text=value, fg=color)
        widgets["detail"].config(text=detail)

    def _update_insights(self, result: dict[str, Any], prediction: str) -> None:
        """Display the editable story content and evidence for this run."""
        explanation = build_learning_explanation(result, prediction)
        sections = [
            load_ecosystem_story()["section_titles"]["learning_goals"],
            *[f"• {goal}" for goal in explanation["learning_goals"]],
            load_ecosystem_story()["section_titles"]["prediction"],
            explanation["prediction_check"],
            load_ecosystem_story()["section_titles"]["event"],
            explanation["event_explanation"],
            load_ecosystem_story()["section_titles"]["populations"],
            explanation["prey_story"],
            explanation["predator_story"],
            load_ecosystem_story()["section_titles"]["population_dynamics"],
            *[f"• {item}" for item in explanation["population_dynamics_story"]],
            load_ecosystem_story()["section_titles"]["carrying_capacity"],
            explanation["carrying_capacity_story"],
            load_ecosystem_story()["section_titles"]["risk"],
            explanation["risk_story"],
            load_ecosystem_story()["section_titles"]["status"],
            explanation["status_story"],
            load_ecosystem_story()["section_titles"]["reflection"],
            *[f"• {question}" for question in explanation["reflection_questions"]],
            load_ecosystem_story()["section_titles"]["limitation"],
            explanation["model_limitation"],
        ]
        self.learning_text.config(state="normal")
        self.learning_text.delete("1.0", "end")
        self.learning_text.insert("1.0", "\n\n".join(sections))
        self.learning_text.config(state="disabled")
        self.learning_text.see("1.0")
        self._configure_knowledge_check(result["environmental_event"])
        self.learning_notebook.select(0)

    def _configure_knowledge_check(self, environment: str) -> None:
        """Load scenario questions and scoring settings from editable JSON."""
        content = load_knowledge_check()
        item = content["questions"].get(environment)
        if not isinstance(item, dict):
            raise ValueError(f"No Knowledge Check question is configured for {environment!r}.")
        options = item.get("options", [])
        correct_index = item.get("correct")
        if not options or not isinstance(correct_index, int) or not 0 <= correct_index < len(options):
            raise ValueError(f"The Knowledge Check data for {environment!r} is invalid.")
        self.quiz_item = item
        self.quiz_scoring = content["scoring"]
        self.quiz_question_label.config(text=item["question"])
        self.quiz_combo.config(values=options, state="readonly")
        self.quiz_answer_var.set("")
        self.quiz_correct_answer = options[correct_index]
        self.quiz_explanation = item["explanation"]
        self.quiz_feedback_label.config(text="")
        self.quiz_scored = False

    def _check_knowledge_answer(self) -> None:
        """Check the selected JSON-defined answer and apply JSON-defined scoring."""
        selected = self.quiz_answer_var.get().strip()
        if not selected or self.quiz_item is None:
            self.quiz_feedback_label.config(
                text=self.quiz_scoring.get("no_answer_feedback", "Choose an answer first."),
                fg=PALETTE["muted"],
            )
            return
        correct = selected == self.quiz_correct_answer
        points = int(self.quiz_scoring["correct_points"] if correct else self.quiz_scoring["incorrect_points"])
        if not self.quiz_scored:
            self.quiz_score_total += points
            self.quiz_attempt_count += 1
            self.quiz_scored = True
        template_key = "correct_feedback" if correct else "incorrect_feedback"
        message = self.quiz_scoring[template_key].format(
            explanation=self.quiz_explanation, answer=self.quiz_correct_answer, points=points
        )
        message += f"\nSession quiz points: {self.quiz_score_total}/{self.quiz_attempt_count}."
        self.quiz_feedback_label.config(
            text=message, fg=PALETTE["green"] if correct else PALETTE["orange"]
        )
        self.quiz_combo.config(state="disabled")

    def _update_event_log(self, events: list[dict[str, Any]]) -> None:
        self.event_text.config(state="normal")
        self.event_text.delete("1.0", "end")
        for event in events:
            line = f"Step {event['step']:>3}  {event['message']}\n"
            tag = event.get("category", "info")
            if tag in {"warning", "critical", "success"}:
                self.event_text.insert("end", line, tag)
            else:
                self.event_text.insert("end", line)
        self.event_text.config(state="disabled")
        self.event_text.see("end")

    def _draw_empty_graph(self) -> None:
        self.population_axis.clear()
        self.population_axis.set_title("Population Dynamics", color=PALETTE["forest"], fontsize=12, fontweight="bold")
        self.population_axis.set_xlabel("Model time step (not calendar time)")
        self.population_axis.set_ylabel("Population")
        self.population_axis.text(
            0.5, 0.5, "Run a simulation to view prey and predator trends",
            ha="center", va="center", transform=self.population_axis.transAxes,
            color=PALETTE["muted"], fontsize=10,
        )
        self._finish_graph_layout()

    def _draw_result_graph(self, result: dict[str, Any]) -> None:
        time_values = result["time"]
        self.population_axis.clear()
        self.population_axis.plot(
            time_values, result["prey"], color=PALETTE["green"], linewidth=2.4, label="Prey"
        )
        self.population_axis.plot(
            time_values, result["predators"], color=PALETTE["red"], linewidth=2.4, label="Predators"
        )
        self.population_axis.axhline(
            CARRYING_CAPACITY, color=PALETTE["muted"], linewidth=1,
            linestyle="--", label=f"Prey carrying capacity ({CARRYING_CAPACITY:,})",
        )
        self.population_axis.set_title(
            "Population Dynamics Over Time", color=PALETTE["forest"],
            fontsize=12, fontweight="bold",
        )
        self.population_axis.set_xlabel("Simulation step")
        self.population_axis.set_ylabel("Population")
        self.population_axis.grid(True, alpha=0.20)
        event_window = result.get("event_window")
        if event_window:
            start, end = event_window
            self.population_axis.axvspan(
                start - 0.5, end + 0.5, color=PALETTE["amber"], alpha=0.14,
                label="Environmental event",
            )
        self.population_axis.legend(frameon=False, fontsize=9, loc="best", ncol=3)
        self._finish_graph_layout()

    def on_reset(self) -> None:
        """Reset inputs and the current run without clearing session totals."""
        self.prey_var.set("300")
        self.predator_var.set("30")
        self.steps_var.set("100")
        self.event_var.set("Drought")
        self.latest_result = None
        self.header_status_var.set("READY")
        self._set_metric("prey", "—", "Awaiting simulation", PALETTE["green"])
        self._set_metric("predators", "—", "Awaiting simulation", PALETTE["red"])
        self._set_metric("risk", "—", "Based on lowest populations", PALETTE["amber"])
        self._set_metric("status", "—", "Based on ending populations", PALETTE["forest"])
        self._set_metric("prediction", "—", "Run a prediction to compare", PALETTE["muted"])
        self._style_prediction_card(PALETTE["blue"], "white")
        self.prediction_var.set("Not sure yet")
        self._show_learning_welcome()
        self._update_event_log([])
        self._draw_empty_graph()

    def _show_learning_welcome(self) -> None:
        """Load welcome goals from ecosystem_story.json."""
        content = load_ecosystem_story()
        sections = [
            content["section_titles"]["learning_goals"],
            *[f"• {goal}" for goal in content["learning_goals"]],
            *content["welcome_instructions"],
        ]
        self.learning_text.config(state="normal")
        self.learning_text.delete("1.0", "end")
        self.learning_text.insert("1.0", "\n\n".join(sections))
        self.learning_text.config(state="disabled")
        self.quiz_question_label.config(
            text=content["knowledge_check_empty_prompt"]
        )
        self.quiz_combo.config(values=(), state="readonly")
        self.quiz_answer_var.set("")
        self.quiz_feedback_label.config(text="")
        self.quiz_correct_answer = ""
        self.quiz_explanation = ""
        self.quiz_item = None
        self.quiz_scored = False
        self.learning_notebook.select(0)

    # ------------------------------- AI tutor -----------------------------
    def _show_welcome_message(self) -> None:
        self._append_chat(
            "Tutor",
            load_ecosystem_story()["tutor_welcome"],
            "tutor",
        )
        if not self.tutor.is_configured:
            self._append_chat(
                "Setup",
                "Gemini is not connected yet. Copy .env.example to .env, add your API key, "
                "and restart EcoSphere. The simulator works without an API key.",
                "system",
            )

    def _append_chat(self, speaker: str, message: str, tag: str) -> None:
        self.chat_text.config(state="normal")
        self.chat_text.insert("end", f"{speaker}\n", tag)
        self.chat_text.insert("end", f"{message}\n\n")
        self.chat_text.config(state="disabled")
        self.chat_text.see("end")

    def on_ask_ai(self, _event=None) -> None:
        """Submit the question to Gemini without blocking Tkinter's event loop."""
        question = self.chat_entry.get().strip()
        if not question:
            return
        if self.ai_busy:
            return
        if not self.tutor.is_configured:
            self._append_chat(
                "Setup",
                "Gemini is not configured. Copy .env.example to .env, add your Google AI Studio API key as GEMINI_API_KEY, then restart the application.",
                "system",
            )
            return

        previous_history = list(self.chat_history)
        self.chat_history.append({"role": "user", "text": question})
        self._append_chat("You", question, "user")
        self.chat_entry.delete(0, "end")
        self.ask_button.config(state="disabled", text="ASKING...")
        self.ai_busy = True
        self.header_status_var.set("GEMINI TUTOR IS THINKING")

        context = build_tutor_context(self.latest_result)
        if self.latest_result is not None:
            context["student_prediction"] = self.prediction_var.get()
            context["learning_explanation"] = build_learning_explanation(
                self.latest_result, self.prediction_var.get()
            )
        self.ai_future = self.executor.submit(
            self.tutor.answer, question, context, previous_history
        )
        self.ai_poll_after_id = self.root.after(150, self._poll_ai_response)

    def _poll_ai_response(self) -> None:
        """Check for a completed background Gemini request on the UI thread."""
        if self.ai_future is None or not self.ai_future.done():
            self.ai_poll_after_id = self.root.after(150, self._poll_ai_response)
            return
        try:
            response = self.ai_future.result()
            self.chat_history.append({"role": "model", "text": response})
            self._append_chat("EcoSphere Tutor", response, "tutor")
        except (TutorConfigurationError, TutorRequestError, ValueError) as exc:
            self._append_chat("Tutor connection", str(exc), "system")
        except Exception as exc:
            self._append_chat("Tutor connection", f"Unexpected error: {exc}", "system")
        finally:
            self.ai_future = None
            self.ai_busy = False
            self.ask_button.config(state="normal", text="ASK AI")
            self.header_status_var.set("ANALYSIS COMPLETE" if self.latest_result else "READY")
            self.ai_poll_after_id = None

    # ------------------------------ Utilities -----------------------------
    def _show_risk_definition(self, _event=None) -> None:
        if self.latest_result is None:
            message = "After a simulation, this card explains the lowest population ratio and the threshold used."
        else:
            explanation = build_learning_explanation(self.latest_result)
            message = explanation["risk_story"]
        messagebox.showinfo("How is historical extinction risk classified?", message, parent=self.root)

    def _show_status_definition(self, _event=None) -> None:
        if self.latest_result is None:
            message = "After a simulation, this card explains the final-state classification rule."
        else:
            explanation = build_learning_explanation(self.latest_result)
            message = explanation["status_story"]
        messagebox.showinfo("How is final ecosystem status classified?", message, parent=self.root)

    def on_close(self) -> None:
        """Stop background resources and close the desktop application."""
        if self.ai_poll_after_id is not None:
            try:
                self.root.after_cancel(self.ai_poll_after_id)
            except tk.TclError:
                pass
        # Flush pending Matplotlib after-idle draws before destroying Tk widgets.
        # This prevents callbacks from targeting a canvas that no longer exists.
        try:
            if self.canvas is not None:
                self.canvas.draw()
            self.root.update_idletasks()
        except tk.TclError:
            pass
        self.executor.shutdown(wait=False, cancel_futures=True)
        # Do not close the HTTP client while a worker may still be using it.
        if not self.ai_busy:
            try:
                self.tutor.close()
            except Exception:
                pass
        self.root.destroy()


def launch_application() -> None:
    """Create the root window and launch the EcoSphere desktop interface."""
    root = tk.Tk()
    EcoSphereApp(root)
    root.mainloop()
