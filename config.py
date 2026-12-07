"""Central configuration for the EcoSphere educational ecosystem model.

All rates are simplified classroom assumptions, not measured ecological data.
Keeping them here makes the model easier to inspect and tune.
"""

# Simulation length. The initial state is time step 0, followed by at most
# MAX_STEPS updates (therefore a full run has MAX_STEPS + 1 history values).
MAX_STEPS = 100

# Prey growth slows as the population approaches this carrying capacity.
CARRYING_CAPACITY = 1_000

# Per-step population parameters.
PREY_BIRTH_RATE = 0.20
PREY_NATURAL_DEATH_RATE = 0.02
PREDATION_RATE = 0.001
PREDATOR_BIRTH_RATE = 0.08
PREDATOR_NATURAL_DEATH_RATE = 0.03
STARVATION_RATE = 0.12

# One predator is considered fully food-supported when this many prey are
# available per predator. Below the threshold, reproduction decreases and
# starvation deaths increase.
MIN_PREY_PER_PREDATOR = 3
FULL_FOOD_REPRODUCTION_THRESHOLD = 0.75

# Deterministic environmental disturbance. The event affects updates 35–44.
DROUGHT_START_STEP = 35
DROUGHT_DURATION = 10
DROUGHT_GROWTH_FACTOR = 0.25

# The model calls a population balanced only if both species have a recent
# relative range <= BALANCE_TOLERANCE over BALANCE_WINDOW intervals.
BALANCE_WINDOW = 5
BALANCE_TOLERANCE = 0.10
