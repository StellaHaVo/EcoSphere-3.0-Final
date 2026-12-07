"""Rule-based ecosystem risk analysis and plain-language insights."""

from config import DROUGHT_DURATION, DROUGHT_START_STEP, MIN_PREY_PER_PREDATOR
from simulation import DROUGHT, NORMAL_CONDITIONS

RISK_COLORS = {
    "Low": "#2F8059",
    "Moderate": "#D69E36",
    "High": "#E78243",
    "Critical": "#D65A52",
}


def calculate_ecosystem_risk(
    prey_list, predator_list, initial_prey, initial_predators
):
    """Classify historical risk using the project-defined thresholds.

    Critical: either modeled group reaches extinction during the run.
    High: either minimum falls below 20% of its initial population.
    Moderate: either minimum falls below 50% of its initial population.
    Low: both minimum populations remain at or above 50% of their starts.

    These are transparent classroom thresholds, not calibrated ecological
    population metrics.
    """
    if not prey_list or not predator_list:
        raise ValueError("Population histories cannot be empty.")
    if len(prey_list) != len(predator_list):
        raise ValueError("Population histories must have equal length.")
    for value, name in (
        (initial_prey, "initial_prey"),
        (initial_predators, "initial_predators"),
    ):
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError(f"{name} must be a non-negative whole number.")
    if any(isinstance(v, bool) or not isinstance(v, int) or v < 0
           for v in list(prey_list) + list(predator_list)):
        raise ValueError("Population histories must contain non-negative integers.")

    prey_min = min(prey_list)
    predator_min = min(predator_list)
    prey_ratio = prey_min / initial_prey if initial_prey else 0.0
    predator_ratio = (
        predator_min / initial_predators if initial_predators else 0.0
    )

    if prey_min == 0 or predator_min == 0:
        level = "Critical"
        reason = "At least one modeled population reached extinction."
    elif prey_ratio < 0.20 or predator_ratio < 0.20:
        level = "High"
        reason = "At least one population fell below 20% of its starting value."
    elif prey_ratio < 0.50 or predator_ratio < 0.50:
        level = "Moderate"
        reason = "At least one population fell below 50% of its starting value."
    else:
        level = "Low"
        reason = "Both populations stayed at or above 50% of their starting values."

    return {
        "level": level,
        "color": RISK_COLORS[level],
        "reason": reason,
        "prey_minimum_ratio": prey_ratio,
        "predator_minimum_ratio": predator_ratio,
        "prey_minimum": prey_min,
        "predator_minimum": predator_min,
    }


def generate_ecosystem_insights(
    prey_list,
    predator_list,
    time_list,
    summary,
    risk,
    final_status,
    environmental_condition,
):
    """Generate concise, data-grounded educational observations."""
    if not (len(prey_list) == len(predator_list) == len(time_list)):
        raise ValueError("Population and time histories must have equal length.")

    initial_prey = prey_list[0]
    initial_predators = predator_list[0]
    final_prey = prey_list[-1]
    final_predators = predator_list[-1]

    def change_text(final_value, initial_value):
        if initial_value == 0:
            return "started at zero"
        percentage = ((final_value - initial_value) / initial_value) * 100
        direction = "increased" if percentage >= 0 else "decreased"
        return f"{direction} by {abs(percentage):.1f}%"

    insights = [
        (f"Prey peaked at {summary['prey_peak']:,} on step "
         f"{summary['prey_peak_step']} and {change_text(final_prey, initial_prey)} "
         "by the end."),
        (f"Predators peaked at {summary['predator_peak']:,} on step "
         f"{summary['predator_peak_step']} and "
         f"{change_text(final_predators, initial_predators)} by the end."),
    ]

    if environmental_condition == DROUGHT and time_list[-1] >= DROUGHT_START_STEP:
        drought_last_step = min(
            time_list[-1], DROUGHT_START_STEP + DROUGHT_DURATION - 1
        )
        insights.append(
            f"Drought reduced calculated prey births to 25% during steps "
            f"{DROUGHT_START_STEP}–{drought_last_step}. Predator effects were "
            "indirect through prey availability."
        )
    elif environmental_condition == NORMAL_CONDITIONS:
        insights.append("Normal conditions were selected; no drought modifier was applied.")
    else:
        insights.append("The run ended before the configured drought began.")

    if risk["level"] == "Critical":
        insights.append("Warning: at least one modeled population reached extinction.")
    else:
        insights.append(f"Historical risk is {risk['level'].lower()}: {risk['reason']}")

    if final_status == "Balanced":
        insights.append(
            "The final populations meet EcoSphere's recent five-interval "
            "stability rule; this is a model-specific classification."
        )
    elif final_status == "Collapsed":
        insights.append("Both modeled populations reached zero; the model collapsed.")
    else:
        insights.append(
            "The final populations do not meet EcoSphere's recent five-interval "
            "stability rule."
        )

    return insights


def generate_event_log(
    time_list,
    prey_list,
    predator_list,
    environmental_condition,
    initial_prey,
    initial_predators,
):
    """Build a chronological list of detected simulation events."""
    if not (len(time_list) == len(prey_list) == len(predator_list)):
        raise ValueError("Event-log histories must have equal length.")
    if not time_list:
        raise ValueError("Event-log histories cannot be empty.")

    events = [
        f"Step 0 · Simulation started with {prey_list[0]:,} prey and "
        f"{predator_list[0]:,} predators."
    ]

    if initial_prey == 0:
        events.append("Step 0 · Prey population begins at zero (extinct).")
    if initial_predators == 0:
        events.append("Step 0 · Predator population begins at zero (extinct).")

    if environmental_condition == DROUGHT and time_list[-1] >= DROUGHT_START_STEP:
        events.append(
            f"Step {DROUGHT_START_STEP} · Drought begins; prey reproduction "
            "is reduced to 25% of its normal calculated value."
        )
        drought_end = DROUGHT_START_STEP + DROUGHT_DURATION - 1
        if time_list[-1] >= drought_end + 1:
            events.append(
                f"Step {drought_end + 1} · Drought ends; normal prey growth "
                "conditions resume."
            )
        elif time_list[-1] >= drought_end:
            events.append(
                f"Step {drought_end} · Simulation ends at the end of the "
                "configured drought interval."
            )
        else:
            events.append(
                f"Step {time_list[-1]} · Simulation ends while drought is "
                "still active."
            )

    # Detect the first crossing into food support below 50%.
    previous_shortage = False
    shortage_logged = False
    for index, (step, prey, predators) in enumerate(
        zip(time_list, prey_list, predator_list)
    ):
        if predators == 0:
            shortage = False
        else:
            food_support = min(1.0, prey / (MIN_PREY_PER_PREDATOR * predators))
            shortage = food_support < 0.50
        if shortage and not previous_shortage and not shortage_logged:
            events.append(
                f"Step {step} · Predator food support falls below 50%."
            )
            shortage_logged = True
        previous_shortage = shortage

        if index > 0:
            if prey_list[index - 1] > 0 and prey == 0:
                events.append(f"Step {step} · Prey population reaches extinction.")
            if predator_list[index - 1] > 0 and predators == 0:
                events.append(f"Step {step} · Predator population reaches extinction.")

    # A single recovery event is logged when both populations regain at least
    # half of their initial sizes after either one previously fell below it.
    prey_threshold = initial_prey * 0.50
    predator_threshold = initial_predators * 0.50
    dipped_below = False
    recovery_logged = False
    for index, (step, prey, predators) in enumerate(
        zip(time_list, prey_list, predator_list)
    ):
        below = (
            (initial_prey > 0 and prey < prey_threshold)
            or (initial_predators > 0 and predators < predator_threshold)
        )
        if below:
            dipped_below = True
        recovered = (
            initial_prey > 0
            and initial_predators > 0
            and prey >= prey_threshold
            and predators >= predator_threshold
        )
        if dipped_below and recovered and index > 0 and not recovery_logged:
            events.append(
                f"Step {step} · Both populations are at or above 50% of "
                "their starting values again."
            )
            recovery_logged = True

    events.append(f"Step {time_list[-1]} · Simulation analysis completed.")

    # Sort by simulation step so events discovered by different checks remain
    # chronological in the dashboard log. Python sorting is stable, preserving
    # the original order for events occurring on the same step.
    events.sort(
        key=lambda event: int(event.split("·", 1)[0].replace("Step", "").strip())
    )
    return events
