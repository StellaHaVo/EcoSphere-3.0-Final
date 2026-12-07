"""Interactive Matplotlib visualization for EcoSphere.

The graph is a post-simulation analytical stretch goal. It reads the recorded
histories; it does not calculate or update ecosystem populations.
"""

import matplotlib.pyplot as plt

from config import DROUGHT_DURATION, DROUGHT_START_STEP

SPECIES_INFO = {
    "Prey": (
        "PREY (e.g., rabbits)\n"
        "Role: Prey - eaten by predators.\n"
        "Environment: Feeds on plants. Growth is limited by carrying capacity,\n"
        "natural mortality, predation, and the modeled drought event."
    ),
    "Predators": (
        "PREDATORS (e.g., foxes)\n"
        "Role: Predator - hunts prey for food.\n"
        "Environment: Depends on prey availability. Food shortages reduce\n"
        "reproduction and increase starvation deaths in this model."
    ),
}

PREY_COLOR = "tab:green"
PREDATOR_COLOR = "tab:red"
DROUGHT_COLOR = "orange"


def validate_history(time_list, prey_list, predator_list):
    """Return True when histories are aligned, non-empty, and valid."""
    if not all(isinstance(values, (list, tuple)) for values in
               (time_list, prey_list, predator_list)):
        return False
    if not time_list or not (len(time_list) == len(prey_list) == len(predator_list)):
        return False

    for value in time_list:
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            return False
    for population_list in (prey_list, predator_list):
        for value in population_list:
            if (isinstance(value, bool) or not isinstance(value, int)
                    or value < 0):
                return False
    return True


def get_species_info(label):
    """Return educational information for a modeled species."""
    return SPECIES_INFO.get(label, "No information available.")


def build_figure(
    time_list,
    prey_list,
    predator_list,
    status=None,
    drought_start=DROUGHT_START_STEP,
    drought_duration=DROUGHT_DURATION,
):
    """Create the population graph and return figure, axes, and click maps."""
    if not validate_history(time_list, prey_list, predator_list):
        raise ValueError(
            "History lists must contain valid, non-empty, equally sized data "
            "(time, prey, predators)."
        )
    if drought_start is not None and (
        isinstance(drought_start, bool) or not isinstance(drought_start, int)
    ):
        raise TypeError("drought_start must be an integer or None.")
    if isinstance(drought_duration, bool) or not isinstance(drought_duration, int):
        raise TypeError("drought_duration must be an integer.")
    if drought_duration < 0:
        raise ValueError("drought_duration cannot be negative.")

    fig, ax = plt.subplots(figsize=(10, 6))
    fig.subplots_adjust(bottom=0.24)

    (prey_line,) = ax.plot(
        time_list, prey_list, color=PREY_COLOR, linewidth=2.2, label="Prey"
    )
    (predator_line,) = ax.plot(
        time_list,
        predator_list,
        color=PREDATOR_COLOR,
        linewidth=2.2,
        label="Predators",
    )

    drought_visible = (
        drought_start is not None
        and drought_duration > 0
        and time_list[0] <= drought_start + drought_duration - 1
        and time_list[-1] >= drought_start
    )
    if drought_visible:
        # Integer time steps 35 through 44 are centered in the band 34.5–44.5.
        ax.axvspan(
            drought_start - 0.5,
            drought_start + drought_duration - 0.5,
            color=DROUGHT_COLOR,
            alpha=0.18,
            label="Drought period",
            zorder=0,
        )

    title = "EcoSphere: Predator and Prey Populations Over Time"
    if status:
        title += f"\nEcosystem status: {status}"
    ax.set_title(title)
    ax.set_xlabel("Time step")
    ax.set_ylabel("Population size")
    ax.grid(True, alpha=0.3)
    ax.set_xlim(left=min(time_list), right=max(time_list) if len(time_list) > 1 else 1)

    legend = ax.legend(loc="upper right")

    prey_line.set_picker(True)
    prey_line.set_pickradius(6)
    predator_line.set_picker(True)
    predator_line.set_pickradius(6)

    # Legend handles and labels map back to the actual plotted species lines.
    artist_to_species_line = {
        prey_line: prey_line,
        predator_line: predator_line,
    }
    real_lines = [prey_line, predator_line]
    for legend_artist, real_line in zip(legend.get_lines(), real_lines):
        legend_artist.set_picker(True)
        legend_artist.set_pickradius(8)
        artist_to_species_line[legend_artist] = real_line
    for legend_text, real_line in zip(legend.get_texts(), real_lines):
        legend_text.set_picker(True)
        artist_to_species_line[legend_text] = real_line

    info_box = fig.text(
        0.5,
        0.07,
        "Click a species line or legend label to learn about that species.",
        ha="center",
        va="center",
        fontsize=9,
        bbox=dict(boxstyle="round", facecolor="whitesmoke", edgecolor="gray"),
    )
    return fig, ax, info_box, artist_to_species_line


def connect_click_events(fig, info_box, artist_to_species_line):
    """Show species information when a plotted line or legend item is clicked."""
    def on_pick(event):
        species_line = artist_to_species_line.get(event.artist)
        if species_line is None:
            return
        info_box.set_text(get_species_info(species_line.get_label()))
        fig.canvas.draw_idle()

    fig.canvas.mpl_connect("pick_event", on_pick)


def plot_population_graph(
    time_list,
    prey_list,
    predator_list,
    status=None,
    drought_start=DROUGHT_START_STEP,
    drought_duration=DROUGHT_DURATION,
):
    """Display the interactive post-simulation population graph."""
    try:
        fig, ax, info_box, artist_map = build_figure(
            time_list,
            prey_list,
            predator_list,
            status,
            drought_start,
            drought_duration,
        )
    except (TypeError, ValueError) as error:
        print(f"Cannot draw graph: {error}")
        return

    connect_click_events(fig, info_box, artist_map)
    plt.show()


def save_population_graph(
    time_list,
    prey_list,
    predator_list,
    filename="population_graph.png",
    status=None,
    drought_start=DROUGHT_START_STEP,
    drought_duration=DROUGHT_DURATION,
):
    """Save the population graph, including the drought annotation."""
    fig, ax, info_box, artist_map = build_figure(
        time_list,
        prey_list,
        predator_list,
        status,
        drought_start,
        drought_duration,
    )
    fig.savefig(filename, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"Graph saved to {filename}")


if __name__ == "__main__":
    demo_time = list(range(8))
    demo_prey = [100, 105, 108, 110, 104, 98, 101, 106]
    demo_predators = [20, 19, 21, 18, 17, 19, 20, 19]
    plot_population_graph(
        demo_time,
        demo_prey,
        demo_predators,
        status="Unstable",
        drought_start=None,
        drought_duration=0,
    )


def build_population_figure(
    time_list,
    prey_list,
    predator_list,
    environmental_condition="Drought",
    drought_start=DROUGHT_START_STEP,
    drought_duration=DROUGHT_DURATION,
):
    """Return an embeddable Matplotlib figure for the Tkinter dashboard.

    This function only visualizes completed simulation histories. It does not
    calculate population changes. The returned artist map supports clickable
    species lines and legend entries in the desktop interface.
    """
    if not validate_history(time_list, prey_list, predator_list):
        raise ValueError(
            "Cannot plot the graph because the time and population histories "
            "must be valid, non-empty, and equal in length."
        )
    if environmental_condition not in {"Drought", "Normal conditions"}:
        raise ValueError("Unknown environmental condition.")

    from matplotlib.figure import Figure

    fig = Figure(figsize=(8.6, 4.1), dpi=100, facecolor="#FFFFFF")
    ax = fig.add_subplot(111)
    ax.set_facecolor("#FFFFFF")

    (prey_line,) = ax.plot(
        time_list,
        prey_list,
        color="#2F8059",
        linewidth=2.35,
        label="Prey",
        picker=6,
        zorder=3,
    )
    (predator_line,) = ax.plot(
        time_list,
        predator_list,
        color="#D65A52",
        linewidth=2.35,
        label="Predators",
        picker=6,
        zorder=3,
    )

    drought_visible = (
        environmental_condition == "Drought"
        and drought_start is not None
        and drought_duration > 0
        and time_list[0] <= drought_start + drought_duration - 1
        and time_list[-1] >= drought_start
    )
    if drought_visible:
        first_visible_step = max(drought_start, time_list[0])
        last_visible_step = min(
            drought_start + drought_duration - 1, time_list[-1]
        )
        ax.axvspan(
            first_visible_step - 0.5,
            last_visible_step + 0.5,
            color="#D69E36",
            alpha=0.19,
            label="Drought period",
            zorder=1,
        )

    ax.set_title(
        "Population Dynamics Over Time",
        loc="left",
        fontsize=13,
        fontweight="bold",
        color="#173D32",
        pad=12,
    )
    ax.set_xlabel("Simulation step", color="#475569", labelpad=8)
    ax.set_ylabel("Population", color="#475569", labelpad=8)
    ax.tick_params(colors="#64748B", labelsize=8)
    ax.grid(True, color="#E8EEE9", linewidth=0.8, alpha=1.0)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color("#DCE5DE")

    legend = ax.legend(
        loc="upper right",
        frameon=True,
        facecolor="#FFFFFF",
        edgecolor="#E3EAE4",
        fontsize=8,
    )
    artist_to_species = {prey_line: "Prey", predator_line: "Predators"}
    for legend_artist, species in zip(
        legend.get_lines(), ("Prey", "Predators")
    ):
        legend_artist.set_picker(8)
        artist_to_species[legend_artist] = species
    for legend_text, species in zip(
        legend.get_texts(), ("Prey", "Predators")
    ):
        legend_text.set_picker(True)
        artist_to_species[legend_text] = species

    ax.margins(x=0.015)
    fig.tight_layout(pad=2.0)
    return fig, ax, artist_to_species
