"""Regression tests for the active EcoSphere simulation engine."""

import unittest

from simulation import (
    CARRYING_CAPACITY,
    DROUGHT,
    DROUGHT_GROWTH_MODIFIER,
    calculate_prey_births,
    calculate_predator_births,
    calculate_predator_deaths,
    get_environment_effects,
    run_simulation,
    update_populations,
)


class EcosystemCalculationTests(unittest.TestCase):
    def test_logistic_growth_is_zero_at_carrying_capacity(self):
        self.assertEqual(calculate_prey_births(CARRYING_CAPACITY), 0)

    def test_drought_reduces_calculated_prey_births(self):
        normal_births = calculate_prey_births(300)
        drought_births = calculate_prey_births(300, DROUGHT_GROWTH_MODIFIER)
        self.assertEqual(normal_births, 42)
        self.assertEqual(drought_births, 10)
        self.assertLess(drought_births, normal_births)

    def test_predator_births_depend_on_food_support(self):
        self.assertGreater(calculate_predator_births(30, 1.0), 0)
        self.assertLess(
            calculate_predator_births(30, 0.25),
            calculate_predator_births(30, 1.0),
        )

    def test_starvation_deaths_increase_when_food_support_is_low(self):
        without_food = calculate_predator_deaths(30, 0.0)
        with_full_food = calculate_predator_deaths(30, 1.0)
        self.assertGreater(without_food["starvation"], with_full_food["starvation"])

    def test_population_updates_never_go_negative_or_exceed_prey_capacity(self):
        update = update_populations(1, 100_000)
        self.assertGreaterEqual(update["prey"], 0)
        self.assertGreaterEqual(update["predators"], 0)
        capped = update_populations(CARRYING_CAPACITY, 0)
        self.assertLessEqual(capped["prey"], CARRYING_CAPACITY)

    def test_invalid_growth_modifier_is_rejected(self):
        with self.assertRaises(ValueError):
            calculate_prey_births(300, 1.5)


class EnvironmentalEventTests(unittest.TestCase):
    def test_drought_window_starts_and_ends_on_documented_steps(self):
        window = (35, 44)
        self.assertFalse(get_environment_effects(34, DROUGHT, window)["active"])
        active = get_environment_effects(35, DROUGHT, window)
        self.assertTrue(active["active"])
        self.assertEqual(active["prey_growth_modifier"], DROUGHT_GROWTH_MODIFIER)
        self.assertFalse(get_environment_effects(45, DROUGHT, window)["active"])

    def test_full_drought_scenario_has_expected_reference_points(self):
        result = run_simulation(300, 30, 100, DROUGHT)
        self.assertEqual(result["prey"][result["time"].index(44)], 111)
        self.assertEqual(result["summary"]["final_prey"], 280)
        self.assertEqual(result["summary"]["final_predators"], 120)
        self.assertEqual(result["event_window"], (35, 44))

    def test_histories_remain_synchronized(self):
        result = run_simulation(300, 30, 25, DROUGHT)
        lengths = {
            len(result["time"]), len(result["prey"]), len(result["predators"]),
            len(result["food_support"]),
        }
        self.assertEqual(len(lengths), 1)
        self.assertLessEqual(len(result["time"]), 26)

    def test_zero_populations_are_handled(self):
        result = run_simulation(0, 0, 50)
        self.assertEqual(result["ecosystem_status"], "Collapsed")
        self.assertEqual(result["ecosystem_status"], "Collapsed")
        self.assertEqual(result["time"], [0])


if __name__ == "__main__":
    unittest.main(verbosity=2)
