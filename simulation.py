"""EcoSphere's predator-prey model, environmental events, and population analysis.

All rates are simplified classroom assumptions, not field-calibrated biology.
A simulation step is an abstract time unit.
"""

from __future__ import annotations

from typing import Any

from content_loader import load_ecosystem_story, load_event_templates, render_template

# ----------------------------- Model settings -----------------------------
MAX_SIMULATION_STEPS = 100
CARRYING_CAPACITY = 1_000
PREY_BIRTH_RATE = 0.20
PREY_NATURAL_DEATH_RATE = 0.02
PREDATION_RATE = 0.001
PREDATOR_BIRTH_RATE = 0.08
PREDATOR_NATURAL_DEATH_RATE = 0.03
STARVATION_RATE = 0.12
DISEASE_MORTALITY_RATE = 0.08
MIN_PREY_PER_PREDATOR = 3
FULL_FOOD_REPRODUCTION_THRESHOLD = 0.75
FOOD_SHORTAGE_MODIFIER = 0.65
DROUGHT_GROWTH_MODIFIER = 0.25
EVENT_START_STEP = 35
EVENT_DURATION = 10
RISK_HIGH_THRESHOLD = 0.20
RISK_MODERATE_THRESHOLD = 0.50

NORMAL_CONDITIONS = "Normal conditions"
DROUGHT = "Drought"
DISEASE_OUTBREAK = "Disease outbreak"
FOOD_SHORTAGE = "Food shortage"
ENVIRONMENT_OPTIONS = (NORMAL_CONDITIONS, DROUGHT, DISEASE_OUTBREAK, FOOD_SHORTAGE)


# ------------------------------ Validation --------------------------------
def validate_population(value: Any, name: str = "population") -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be a whole number.")
    if value < 0:
        raise ValueError(f"{name} cannot be negative.")
    return value


def validate_steps(steps: Any) -> int:
    if isinstance(steps, bool) or not isinstance(steps, int):
        raise TypeError("Simulation duration must be a whole number.")
    if not 1 <= steps <= MAX_SIMULATION_STEPS:
        raise ValueError(f"Simulation duration must be between 1 and {MAX_SIMULATION_STEPS}.")
    return steps


def normalize_environment(environment: str) -> str:
    if not isinstance(environment, str):
        raise TypeError("Environmental scenario must be text.")
    for option in ENVIRONMENT_OPTIONS:
        if environment.strip().casefold() == option.casefold():
            return option
    raise ValueError(f"Choose one of: {', '.join(ENVIRONMENT_OPTIONS)}.")


# -------------------------- Environmental events -------------------------
def get_event_window(steps: int) -> tuple[int, int]:
    steps = validate_steps(steps)
    if steps >= EVENT_START_STEP + EVENT_DURATION:
        return EVENT_START_STEP, EVENT_START_STEP + EVENT_DURATION - 1
    start = max(1, min(EVENT_START_STEP, steps // 3))
    duration = min(EVENT_DURATION, steps - start + 1)
    return start, start + duration - 1


def get_environment_effects(
    step: int, environment: str, event_window: tuple[int, int]
) -> dict[str, float | bool]:
    if isinstance(step, bool) or not isinstance(step, int) or step < 1:
        raise ValueError("Step must be a positive whole number.")
    environment = normalize_environment(environment)
    start, end = event_window
    active = environment != NORMAL_CONDITIONS and start <= step <= end
    effects: dict[str, float | bool] = {
        "active": active,
        "prey_growth_modifier": 1.0,
        "disease_mortality_rate": 0.0,
        "food_availability_modifier": 1.0,
    }
    if active and environment == DROUGHT:
        effects["prey_growth_modifier"] = DROUGHT_GROWTH_MODIFIER
    elif active and environment == DISEASE_OUTBREAK:
        effects["disease_mortality_rate"] = DISEASE_MORTALITY_RATE
    elif active and environment == FOOD_SHORTAGE:
        effects["food_availability_modifier"] = FOOD_SHORTAGE_MODIFIER
    return effects


# --------------------------- Ecosystem formulas ---------------------------
def calculate_food_support(
    prey: int, predators: int, food_availability_modifier: float = 1.0
) -> float:
    prey = validate_population(prey, "Prey population")
    predators = validate_population(predators, "Predator population")
    if not 0 <= food_availability_modifier <= 1:
        raise ValueError("Food availability modifier must be between 0 and 1.")
    if predators == 0:
        return 0.0
    base = min(1.0, prey / (MIN_PREY_PER_PREDATOR * predators))
    return max(0.0, min(1.0, base * food_availability_modifier))


def calculate_prey_births(prey: int, growth_modifier: float = 1.0) -> int:
    prey = validate_population(prey, "Prey population")
    if not 0 <= growth_modifier <= 1:
        raise ValueError("Growth modifier must be between 0 and 1.")
    if prey == 0 or prey >= CARRYING_CAPACITY or growth_modifier == 0:
        return 0
    available_capacity = max(0.0, 1 - prey / CARRYING_CAPACITY)
    return max(0, round(prey * PREY_BIRTH_RATE * available_capacity * growth_modifier))


def calculate_prey_deaths(
    prey: int, predators: int, disease_mortality_rate: float = 0.0
) -> dict[str, int]:
    prey = validate_population(prey, "Prey population")
    predators = validate_population(predators, "Predator population")
    if not 0 <= disease_mortality_rate <= 1:
        raise ValueError("Disease mortality rate must be between 0 and 1.")
    if prey == 0:
        return {"natural": 0, "predation": 0, "disease": 0, "total": 0}
    natural = max(1, round(prey * PREY_NATURAL_DEATH_RATE))
    predation = round(PREDATION_RATE * prey * predators)
    disease = round(prey * disease_mortality_rate)
    total = min(prey, natural + predation + disease)
    return {"natural": natural, "predation": predation, "disease": disease, "total": total}


def calculate_predator_births(predators: int, food_support: float) -> int:
    predators = validate_population(predators, "Predator population")
    if not 0 <= food_support <= 1:
        raise ValueError("Food support must be between 0 and 1.")
    if predators == 0 or food_support == 0:
        return 0
    expected = predators * PREDATOR_BIRTH_RATE * food_support
    births = round(expected)
    if food_support >= FULL_FOOD_REPRODUCTION_THRESHOLD and expected > 0:
        births = max(1, births)
    return max(0, births)


def calculate_predator_deaths(predators: int, food_support: float) -> dict[str, int]:
    predators = validate_population(predators, "Predator population")
    if not 0 <= food_support <= 1:
        raise ValueError("Food support must be between 0 and 1.")
    if predators == 0:
        return {"natural": 0, "starvation": 0, "total": 0}
    natural = max(1, round(predators * PREDATOR_NATURAL_DEATH_RATE))
    shortage = max(0.0, 1.0 - food_support)
    starvation = max(1, round(predators * STARVATION_RATE * shortage)) if shortage > 0 else 0
    total = min(predators, natural + starvation)
    return {"natural": natural, "starvation": starvation, "total": total}


def update_populations(
    prey: int, predators: int, effects: dict[str, float | bool] | None = None
) -> dict[str, Any]:
    prey = validate_population(prey, "Prey population")
    predators = validate_population(predators, "Predator population")
    effects = effects or {}
    prey_births = calculate_prey_births(prey, float(effects.get("prey_growth_modifier", 1.0)))
    prey_deaths = calculate_prey_deaths(prey, predators, float(effects.get("disease_mortality_rate", 0.0)))
    food_support = calculate_food_support(prey, predators, float(effects.get("food_availability_modifier", 1.0)))
    predator_births = calculate_predator_births(predators, food_support)
    predator_deaths = calculate_predator_deaths(predators, food_support)
    return {
        "prey": min(CARRYING_CAPACITY, max(0, prey + prey_births - prey_deaths["total"])),
        "predators": max(0, predators + predator_births - predator_deaths["total"]),
        "prey_births": prey_births,
        "prey_deaths": prey_deaths,
        "predator_births": predator_births,
        "predator_deaths": predator_deaths,
        "food_support": food_support,
    }


# --------------------------- Population analysis --------------------------
def classify_extinction_risk(
    prey_minimum: int, predator_minimum: int, initial_prey: int, initial_predators: int
) -> str:
    """Classify historical risk using the lowest population reached in the run."""
    values = (prey_minimum, predator_minimum, initial_prey, initial_predators)
    names = ("Prey minimum", "Predator minimum", "Initial prey", "Initial predators")
    checked = [validate_population(value, name) for value, name in zip(values, names)]
    prey_minimum, predator_minimum, initial_prey, initial_predators = checked
    if prey_minimum == 0 or predator_minimum == 0:
        return "Critical"
    prey_ratio = prey_minimum / initial_prey if initial_prey else 0.0
    predator_ratio = predator_minimum / initial_predators if initial_predators else 0.0
    lowest_ratio = min(prey_ratio, predator_ratio)
    if lowest_ratio < RISK_HIGH_THRESHOLD:
        return "High"
    if lowest_ratio < RISK_MODERATE_THRESHOLD:
        return "Moderate"
    return "Low"


def classify_ecosystem_status(
    final_prey: int, final_predators: int, initial_prey: int, initial_predators: int
) -> str:
    """Classify the final state using ending populations only (no composite score)."""
    for value, name in (
        (final_prey, "Final prey"), (final_predators, "Final predators"),
        (initial_prey, "Initial prey"), (initial_predators, "Initial predators"),
    ):
        validate_population(value, name)
    if final_prey == 0 and final_predators == 0:
        return "Collapsed"
    if final_prey == 0 or final_predators == 0:
        return "Critical"
    prey_retention = final_prey / initial_prey if initial_prey else 1.0
    predator_retention = final_predators / initial_predators if initial_predators else 1.0
    if min(prey_retention, predator_retention) < 0.50:
        return "Unstable"
    return "Stable"


def classify_prey_trend(initial_prey: int, final_prey: int) -> str:
    """Classify final prey change using the requested +/-5% tolerance."""
    initial_prey = validate_population(initial_prey, "Initial prey")
    final_prey = validate_population(final_prey, "Final prey")
    if initial_prey == 0:
        if final_prey == 0:
            return "Stay about the same"
        return "Increase"
    change_ratio = (final_prey - initial_prey) / initial_prey
    if change_ratio >= 0.05:
        return "Increase"
    if change_ratio <= -0.05:
        return "Decrease"
    return "Stay about the same"


def evaluate_prediction(prediction: str, initial_prey: int, final_prey: int) -> dict[str, Any]:
    """Compare the student's prediction with the final trend under the +/-5% rule."""
    actual = classify_prey_trend(initial_prey, final_prey)
    normalized = str(prediction or "").strip().casefold()
    mapping = {
        "increase": "Increase",
        "decrease": "Decrease",
        "stay about the same": "Stay about the same",
        "stable": "Stay about the same",
    }
    predicted = mapping.get(normalized)
    if normalized in {"", "not sure yet"} or predicted is None:
        correct = None
        outcome = "not_evaluated"
    else:
        correct = predicted == actual
        outcome = "correct" if correct else "incorrect"
    actual_word = {
        "Increase": "increased",
        "Decrease": "fell",
        "Stay about the same": "stayed about the same",
    }[actual]
    return {
        "outcome": outcome,
        "correct": correct,
        "predicted": predicted or "Not sure yet",
        "actual": actual,
        "actual_word": actual_word,
        "initial_prey": initial_prey,
        "final_prey": final_prey,
    }


# ------------------------------ Event logging -----------------------------
def _add_event(
    event_log: list[dict[str, Any]], step: int, category: str, message: str
) -> None:
    event_log.append({"step": step, "category": category, "message": message})


def _summarize_history(
    time_history: list[int], prey_history: list[int], predator_history: list[int]
) -> dict[str, int]:
    prey_peak = max(prey_history)
    predator_peak = max(predator_history)
    return {
        "prey_peak": prey_peak,
        "prey_peak_step": time_history[prey_history.index(prey_peak)],
        "predator_peak": predator_peak,
        "predator_peak_step": time_history[predator_history.index(predator_peak)],
        "prey_minimum": min(prey_history),
        "predator_minimum": min(predator_history),
        "final_prey": prey_history[-1],
        "final_predators": predator_history[-1],
        "steps_completed": time_history[-1],
    }


# ----------------------------- Main simulation ----------------------------
def run_simulation(
    initial_prey: int,
    initial_predators: int,
    steps: int = MAX_SIMULATION_STEPS,
    environmental_event: str = NORMAL_CONDITIONS,
) -> dict[str, Any]:
    """Run the population model and return population histories, risk, and events."""
    initial_prey = validate_population(initial_prey, "Initial prey population")
    initial_predators = validate_population(initial_predators, "Initial predator population")
    steps = validate_steps(steps)
    environmental_event = normalize_environment(environmental_event)
    initial_prey = min(initial_prey, CARRYING_CAPACITY)
    event_window = get_event_window(steps)
    templates = load_event_templates()

    time_history = [0]
    prey_history = [initial_prey]
    predator_history = [initial_predators]
    food_support_history = [calculate_food_support(initial_prey, initial_predators)]
    event_log: list[dict[str, Any]] = []

    _add_event(event_log, 0, "info", render_template(
        templates, "simulation_started", prey=initial_prey, predators=initial_predators
    ))
    if initial_prey == 0 and initial_predators == 0:
        _add_event(event_log, 0, "critical", templates["both_populations_zero"])
        return _build_result(
            environmental_event, event_window, time_history, prey_history,
            predator_history, food_support_history, event_log,
            initial_prey, initial_predators,
        )

    event_start, event_end = event_window
    previous_food_support = food_support_history[-1]
    prey_extinction_logged = initial_prey == 0
    predator_extinction_logged = initial_predators == 0
    prey_was_below_half = False
    predator_was_below_half = False

    for step in range(1, steps + 1):
        effects = get_environment_effects(step, environmental_event, event_window)
        active = bool(effects["active"])
        if active and step == event_start:
            start_key = {
                DROUGHT: "drought_start",
                DISEASE_OUTBREAK: "disease_start",
                FOOD_SHORTAGE: "food_shortage_start",
            }[environmental_event]
            percent = round(float(
                effects["prey_growth_modifier"] if environmental_event == DROUGHT
                else effects["disease_mortality_rate"] if environmental_event == DISEASE_OUTBREAK
                else effects["food_availability_modifier"]
            ) * 100)
            _add_event(event_log, step, "warning", render_template(
                templates, start_key, percent=percent
            ))

        update = update_populations(prey_history[-1], predator_history[-1], effects)
        next_prey = update["prey"]
        next_predators = update["predators"]
        time_history.append(step)
        prey_history.append(next_prey)
        predator_history.append(next_predators)
        food_support_history.append(update["food_support"])

        if active and step == event_end:
            _add_event(event_log, step, "info", render_template(
                templates, "event_end", event_name=environmental_event
            ))
        if previous_food_support >= 0.50 and update["food_support"] < 0.50:
            _add_event(event_log, step, "warning", templates["food_support_low"])
        previous_food_support = update["food_support"]

        if next_prey == 0 and not prey_extinction_logged:
            _add_event(event_log, step, "critical", templates["prey_extinction"])
            prey_extinction_logged = True
        if next_predators == 0 and not predator_extinction_logged:
            _add_event(event_log, step, "critical", templates["predator_extinction"])
            predator_extinction_logged = True

        if initial_prey > 0 and next_prey < initial_prey * 0.50:
            prey_was_below_half = True
        elif prey_was_below_half and next_prey >= initial_prey * 0.50:
            _add_event(event_log, step, "success", templates["prey_recovered"])
            prey_was_below_half = False
        if initial_predators > 0 and next_predators < initial_predators * 0.50:
            predator_was_below_half = True
        elif predator_was_below_half and next_predators >= initial_predators * 0.50:
            _add_event(event_log, step, "success", templates["predator_recovered"])
            predator_was_below_half = False
        if next_prey == 0 and next_predators == 0:
            _add_event(event_log, step, "critical", templates["both_extinct_stop"])
            break

    _add_event(event_log, time_history[-1], "info", templates["simulation_completed"])
    return _build_result(
        environmental_event, event_window, time_history, prey_history,
        predator_history, food_support_history, event_log,
        initial_prey, initial_predators,
    )


def _build_result(
    environment: str,
    event_window: tuple[int, int],
    time_history: list[int],
    prey_history: list[int],
    predator_history: list[int],
    food_support_history: list[float],
    event_log: list[dict[str, Any]],
    initial_prey: int,
    initial_predators: int,
) -> dict[str, Any]:
    summary = _summarize_history(time_history, prey_history, predator_history)
    status = classify_ecosystem_status(
        summary["final_prey"], summary["final_predators"], initial_prey, initial_predators
    )
    risk = classify_extinction_risk(
        summary["prey_minimum"], summary["predator_minimum"], initial_prey, initial_predators
    )
    summary.update({
        "initial_prey": initial_prey,
        "initial_predators": initial_predators,
        "ecosystem_status": status,
        "extinction_risk": risk,
        "prey_change": summary["final_prey"] - initial_prey,
        "predator_change": summary["final_predators"] - initial_predators,
    })
    return {
        "environmental_event": environment,
        "event_window": event_window if environment != NORMAL_CONDITIONS else None,
        "time": time_history,
        "prey": prey_history,
        "predators": predator_history,
        "food_support": food_support_history,
        "summary": summary,
        "ecosystem_status": status,
        "extinction_risk": risk,
        "event_log": event_log,
        "model_parameters": {
            "carrying_capacity": CARRYING_CAPACITY,
            "prey_birth_rate": PREY_BIRTH_RATE,
            "prey_natural_death_rate": PREY_NATURAL_DEATH_RATE,
            "predation_rate": PREDATION_RATE,
            "predator_birth_rate": PREDATOR_BIRTH_RATE,
            "predator_natural_death_rate": PREDATOR_NATURAL_DEATH_RATE,
            "starvation_rate": STARVATION_RATE,
            "disease_mortality_rate": DISEASE_MORTALITY_RATE,
            "minimum_prey_per_predator": MIN_PREY_PER_PREDATOR,
            "drought_growth_modifier": DROUGHT_GROWTH_MODIFIER,
            "food_shortage_modifier": FOOD_SHORTAGE_MODIFIER,
            "food_shortage_detection_threshold": 0.50,
            "risk_high_threshold": RISK_HIGH_THRESHOLD,
            "risk_moderate_threshold": RISK_MODERATE_THRESHOLD,
        },
    }


def _minimum_step(time_history: list[int], values: list[int]) -> int:
    minimum = min(values)
    return time_history[values.index(minimum)]


def _build_population_dynamics_explanation(
    result: dict[str, Any], content: dict[str, Any]
) -> list[str]:
    """Explain the observed curve shapes using the model rules and recorded values."""
    templates = content["population_dynamics"]
    summary = result["summary"]
    times = result["time"]
    prey = result["prey"]
    predators = result["predators"]

    prey_peak_index = prey.index(summary["prey_peak"])
    predator_peak_index = predators.index(summary["predator_peak"])
    prey_minimum_step = _minimum_step(times, prey)
    predator_minimum_step = _minimum_step(times, predators)
    predators_at_prey_peak = predators[prey_peak_index]

    story: list[str] = []
    if summary["prey_peak"] > summary["initial_prey"]:
        story.append(templates["prey_growth"].format(
            initial=summary["initial_prey"], peak=summary["prey_peak"],
            peak_step=summary["prey_peak_step"],
        ))
    else:
        story.append(templates["prey_no_growth"].format(
            initial=summary["initial_prey"], peak=summary["prey_peak"],
        ))

    if summary["final_prey"] < summary["prey_peak"]:
        if prey_minimum_step > summary["prey_peak_step"]:
            prey_decline_key = (
                "prey_decline_with_predators_rising"
                if predators_at_prey_peak > summary["initial_predators"]
                else "prey_decline_without_predators_rising"
            )
        else:
            prey_decline_key = "prey_decline_min_before_peak"
        story.append(templates[prey_decline_key].format(
            peak=summary["prey_peak"], minimum=summary["prey_minimum"],
            minimum_step=prey_minimum_step, final=summary["final_prey"],
            predator_start=summary["initial_predators"],
            predators_at_prey_peak=predators_at_prey_peak,
        ))
    else:
        story.append(templates["prey_no_decline"].format(peak=summary["prey_peak"]))

    if prey_minimum_step > 0 and summary["final_prey"] > summary["prey_minimum"]:
        story.append(templates["prey_recovery"].format(
            minimum=summary["prey_minimum"], minimum_step=prey_minimum_step,
            final=summary["final_prey"],
        ))

    if summary["predator_peak"] > summary["initial_predators"]:
        story.append(templates["predator_growth"].format(
            initial=summary["initial_predators"], peak=summary["predator_peak"],
            peak_step=summary["predator_peak_step"],
        ))
    else:
        story.append(templates["predator_no_growth"].format(
            initial=summary["initial_predators"],
        ))

    if summary["final_predators"] < summary["predator_peak"]:
        predator_decline_key = (
            "predator_decline"
            if predator_minimum_step > summary["predator_peak_step"]
            else "predator_decline_min_before_peak"
        )
        story.append(templates[predator_decline_key].format(
            peak=summary["predator_peak"], minimum=summary["predator_minimum"],
            minimum_step=predator_minimum_step, final=summary["final_predators"],
            initial=summary["initial_predators"],
            peak_step=summary["predator_peak_step"],
        ))
    else:
        story.append(templates["predator_no_decline"].format(peak=summary["predator_peak"]))

    if predator_minimum_step > 0 and summary["final_predators"] > summary["predator_minimum"]:
        story.append(templates["predator_recovery"].format(
            minimum=summary["predator_minimum"], minimum_step=predator_minimum_step,
            final=summary["final_predators"],
        ))

    story.append(templates["interaction"])
    story.append(templates["model_caution"])
    return story


def build_learning_explanation(
    result: dict[str, Any], prediction: str | None = None
) -> dict[str, Any]:
    """Create the current run's story using editable UTF-8 JSON templates."""
    if not isinstance(result, dict) or not result.get("time"):
        raise ValueError("A completed simulation result is required.")
    content = load_ecosystem_story()
    summary = result["summary"]
    times, prey, predators = result["time"], result["prey"], result["predators"]
    event = result["environmental_event"]
    window = result.get("event_window")
    if window:
        start, end = window
    else:
        start = end = 0

    event_explanation = content["event_explanations"][event].format(
        start=start, end=end,
        percent=round(DROUGHT_GROWTH_MODIFIER * 100) if event == DROUGHT
        else round(DISEASE_MORTALITY_RATE * 100) if event == DISEASE_OUTBREAK
        else round(FOOD_SHORTAGE_MODIFIER * 100),
    )

    initial_prey = summary["initial_prey"]
    final_prey = summary["final_prey"]
    prediction_result = evaluate_prediction(prediction or "Not sure yet", initial_prey, final_prey)
    template_key = {
        "not_evaluated": "not_sure",
        "correct": "matched",
        "incorrect": "not_matched",
    }[prediction_result["outcome"]]
    prediction_check = content["prediction_templates"][template_key].format(
        actual=prediction_result["actual"],
        actual_word=prediction_result["actual_word"],
        predicted=prediction_result["predicted"],
        initial=initial_prey,
        final=final_prey,
    )

    prey_story = content["prey_story"]["base"].format(
        start=initial_prey, minimum=summary["prey_minimum"],
        minimum_step=_minimum_step(times, prey), final=final_prey,
    )
    if final_prey > summary["prey_minimum"]:
        prey_story += content["prey_story"]["rebound"].format(
            increase=final_prey - summary["prey_minimum"]
        )
    elif final_prey == summary["prey_minimum"]:
        prey_story += content["prey_story"]["ended_at_minimum"]
    else:
        prey_story += content["prey_story"]["above_minimum"]

    predator_story = content["predator_story"].format(
        start=summary["initial_predators"], minimum=summary["predator_minimum"],
        minimum_step=_minimum_step(times, predators), final=summary["final_predators"],
        food_support=min(result["food_support"]),
    )
    carrying_capacity_story = content["carrying_capacity_story"].format(
        capacity=CARRYING_CAPACITY, peak=summary["prey_peak"]
    )
    population_dynamics_story = _build_population_dynamics_explanation(result, content)

    prey_min_ratio = summary["prey_minimum"] / initial_prey if initial_prey else 0.0
    predator_start = summary["initial_predators"]
    predator_min_ratio = summary["predator_minimum"] / predator_start if predator_start else 0.0
    if prey_min_ratio <= predator_min_ratio:
        lowest_species, lowest_ratio = "prey", prey_min_ratio
    else:
        lowest_species, lowest_ratio = "predators", predator_min_ratio
    risk_story = content["risk_stories"][result["extinction_risk"]].format(
        species=lowest_species, ratio=lowest_ratio
    )

    if result["ecosystem_status"] == "Critical":
        status_species = "prey" if final_prey == 0 else "predators"
    else:
        status_species = "prey and predators"
    status_story = content["status_stories"][result["ecosystem_status"]].format(
        species=status_species
    )

    return {
        "learning_goals": content["learning_goals"],
        "event_explanation": event_explanation,
        "prediction_check": prediction_check,
        "prediction_result": prediction_result,
        "prey_story": prey_story,
        "predator_story": predator_story,
        "carrying_capacity_story": carrying_capacity_story,
        "population_dynamics_story": population_dynamics_story,
        "risk_story": risk_story,
        "status_story": status_story,
        "reflection_questions": content["reflection_questions"],
        "model_limitation": content["model_limitation"],
    }


def build_tutor_context(result: dict[str, Any] | None) -> dict[str, Any]:
    """Build the recorded population snapshot sent to the AI tutor."""
    if result is None:
        return {
            "simulation_completed": False,
            "message": "No simulation has been run in this session.",
            "available_data": [],
        }
    return {
        "simulation_completed": True,
        "environmental_event": result["environmental_event"],
        "event_window": result["event_window"],
        "summary": result["summary"],
        "ecosystem_status": result["ecosystem_status"],
        "extinction_risk": result["extinction_risk"],
        "learning_explanation": build_learning_explanation(result),
        "model_parameters": result["model_parameters"],
        "recent_environmental_events": result["event_log"][-15:],
        "recorded_history": {
            "time": result["time"],
            "prey": result["prey"],
            "predators": result["predators"],
            "food_support": [round(value, 3) for value in result["food_support"]],
        },
        "data_note": (
            "These values are the program's actual recorded outputs. A step is an abstract model time unit. "
            "Do not infer missing measurements or replace these values with estimates."
        ),
    }
