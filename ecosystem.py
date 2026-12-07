"""Population calculations for the EcoSphere predator-prey model.

Both species' births and deaths are calculated from the populations at the
start of a time step. update_populations() then applies both changes together.
"""

from numbers import Real

from config import (
    CARRYING_CAPACITY,
    FULL_FOOD_REPRODUCTION_THRESHOLD,
    MIN_PREY_PER_PREDATOR,
    PREDATION_RATE,
    PREDATOR_BIRTH_RATE,
    PREDATOR_NATURAL_DEATH_RATE,
    PREY_BIRTH_RATE,
    PREY_NATURAL_DEATH_RATE,
    STARVATION_RATE,
)


def _require_population(value, name):
    """Return a valid non-negative integer population or raise an error."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be a whole-number integer.")
    if value < 0:
        raise ValueError(f"{name} cannot be negative.")
    return value


def _require_growth_modifier(value):
    """Validate a proportional environmental growth modifier in [0, 1]."""
    if isinstance(value, bool) or not isinstance(value, Real):
        raise TypeError("growth_modifier must be a number between 0 and 1.")
    if not 0 <= value <= 1:
        raise ValueError("growth_modifier must be between 0 and 1.")
    return float(value)


def calc_prey_birth(prey, growth_modifier=1.0):
    """Calculate logistic prey births after applying environmental effects.

    A modifier of 1.0 represents normal conditions. During the modeled
    drought, a modifier of 0.25 reduces the calculated births to one quarter.
    """
    prey = _require_population(prey, "prey")
    growth_modifier = _require_growth_modifier(growth_modifier)

    if prey == 0 or prey >= CARRYING_CAPACITY or growth_modifier == 0:
        return 0

    available_capacity = max(0.0, 1 - prey / CARRYING_CAPACITY)
    expected_births = (
        prey * PREY_BIRTH_RATE * available_capacity * growth_modifier
    )
    return max(0, round(expected_births))


def calc_prey_death(prey, predators):
    """Calculate total prey deaths from natural causes and predation."""
    prey = _require_population(prey, "prey")
    predators = _require_population(predators, "predators")
    if prey == 0:
        return 0

    # The minimum-one natural-death rule prevents small positive populations
    # from avoiding all deaths solely because a fractional value rounds down.
    natural_deaths = max(1, round(prey * PREY_NATURAL_DEATH_RATE))
    predation_deaths = round(PREDATION_RATE * prey * predators)
    return min(prey, natural_deaths + predation_deaths)


def calc_predator_birth(predators, prey):
    """Calculate food-dependent predator reproduction."""
    predators = _require_population(predators, "predators")
    prey = _require_population(prey, "prey")
    if predators == 0 or prey == 0:
        return 0

    food_needed = MIN_PREY_PER_PREDATOR * predators
    food_support = min(1.0, prey / food_needed)
    expected_births = predators * PREDATOR_BIRTH_RATE * food_support
    births = round(expected_births)

    # Allow a small predator population to reproduce when food is adequate
    # and the expected birth count is positive but rounds to zero.
    if (
        food_support >= FULL_FOOD_REPRODUCTION_THRESHOLD
        and expected_births > 0
    ):
        births = max(1, births)
    return max(0, births)


def calc_predator_death(predators, prey):
    """Calculate predator natural deaths plus additional starvation deaths."""
    predators = _require_population(predators, "predators")
    prey = _require_population(prey, "prey")
    if predators == 0:
        return 0

    natural_deaths = max(1, round(predators * PREDATOR_NATURAL_DEATH_RATE))
    food_needed = MIN_PREY_PER_PREDATOR * predators
    food_support = min(1.0, prey / food_needed)
    food_shortage = max(0.0, 1.0 - food_support)

    starvation_deaths = 0
    if food_shortage > 0 and STARVATION_RATE > 0:
        starvation_deaths = max(
            1,
            round(predators * STARVATION_RATE * food_shortage),
        )

    return min(predators, natural_deaths + starvation_deaths)


def update_populations(prey, predators, growth_modifier=1.0):
    """Return next (prey, predators) populations after one time step.

    All four birth/death calculations use the same starting populations.
    The growth modifier affects prey reproduction only; predator effects are
    indirect through the changed prey availability in subsequent steps.
    """
    prey = _require_population(prey, "prey")
    predators = _require_population(predators, "predators")
    growth_modifier = _require_growth_modifier(growth_modifier)

    prey_births = calc_prey_birth(prey, growth_modifier)
    prey_deaths = calc_prey_death(prey, predators)
    predator_births = calc_predator_birth(predators, prey)
    predator_deaths = calc_predator_death(predators, prey)

    next_prey = prey + prey_births - prey_deaths
    next_predators = predators + predator_births - predator_deaths

    # Keep all populations non-negative and enforce the prey carrying capacity.
    next_prey = min(CARRYING_CAPACITY, max(0, next_prey))
    next_predators = max(0, next_predators)
    return next_prey, next_predators
