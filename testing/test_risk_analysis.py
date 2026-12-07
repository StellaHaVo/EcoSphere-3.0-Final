"""Tests for population-based status, historical risk, stories, and predictions."""

import unittest

from simulation import (
    DISEASE_OUTBREAK,
    DROUGHT,
    FOOD_SHORTAGE,
    NORMAL_CONDITIONS,
    build_learning_explanation,
    build_tutor_context,
    classify_ecosystem_status,
    classify_extinction_risk,
    classify_prey_trend,
    evaluate_prediction,
    run_simulation,
)


class RiskClassificationTests(unittest.TestCase):
    def test_risk_levels_follow_minimum_to_start_thresholds(self):
        self.assertEqual(classify_extinction_risk(80, 18, 100, 20), "Low")
        self.assertEqual(classify_extinction_risk(49, 20, 100, 20), "Moderate")
        self.assertEqual(classify_extinction_risk(19, 20, 100, 20), "High")
        self.assertEqual(classify_extinction_risk(0, 20, 100, 20), "Critical")

    def test_final_status_uses_only_ending_population_values(self):
        self.assertEqual(classify_ecosystem_status(280, 120, 300, 30), "Stable")
        self.assertEqual(classify_ecosystem_status(40, 12, 100, 20), "Unstable")
        self.assertEqual(classify_ecosystem_status(0, 100, 100, 20), "Critical")
        self.assertEqual(classify_ecosystem_status(0, 0, 100, 20), "Collapsed")

    def test_status_does_not_depend_on_historical_minimum(self):
        self.assertEqual(classify_ecosystem_status(60, 12, 100, 20), "Stable")
        self.assertEqual(classify_ecosystem_status(40, 12, 100, 20), "Unstable")


class PredictionTests(unittest.TestCase):
    def test_five_percent_tolerance(self):
        self.assertEqual(classify_prey_trend(100, 106), "Increase")
        self.assertEqual(classify_prey_trend(100, 105), "Increase")
        self.assertEqual(classify_prey_trend(100, 94), "Decrease")
        self.assertEqual(classify_prey_trend(100, 95), "Decrease")
        self.assertEqual(classify_prey_trend(100, 104), "Stay about the same")
        self.assertEqual(classify_prey_trend(100, 96), "Stay about the same")

    def test_prediction_outcomes(self):
        self.assertEqual(evaluate_prediction("Decrease", 300, 280)["outcome"], "correct")
        self.assertEqual(evaluate_prediction("Increase", 300, 280)["outcome"], "incorrect")
        self.assertEqual(evaluate_prediction("Not sure yet", 300, 280)["outcome"], "not_evaluated")


class LearningExplanationTests(unittest.TestCase):
    def test_drought_story_explains_the_mechanism_and_prediction(self):
        result = run_simulation(300, 30, 100, DROUGHT)
        story = build_learning_explanation(result, "Decrease")
        self.assertIn("prey-birth calculation", story["event_explanation"])
        self.assertIn("does not directly remove", story["event_explanation"])
        self.assertIn("matched", story["prediction_check"])
        self.assertIn("111", story["prey_story"])

    def test_story_explains_risk_and_population_based_status(self):
        result = run_simulation(300, 30, 100, DROUGHT)
        story = build_learning_explanation(result)
        self.assertIn("Moderate", story["risk_story"])
        self.assertIn("Stable", story["status_story"])
        self.assertIn("lowest point", story["risk_story"])

    def test_population_dynamics_story_explains_curve_causes_with_run_evidence(self):
        result = run_simulation(300, 30, 80, NORMAL_CONDITIONS)
        story = build_learning_explanation(result)
        combined = "\n".join(story["population_dynamics_story"])
        self.assertIn("Prey increased from 300 to a peak of 578", combined)
        self.assertIn("predation deaths exceed births", combined)
        self.assertIn("food support", combined)
        self.assertIn("not proof", combined)

    def test_each_environment_has_a_specific_explanation(self):
        expected_terms = {
            NORMAL_CONDITIONS: "No scheduled environmental disturbance",
            DISEASE_OUTBREAK: "disease mortality rate",
            FOOD_SHORTAGE: "food availability",
        }
        for environment, expected in expected_terms.items():
            with self.subTest(environment=environment):
                story = build_learning_explanation(run_simulation(300, 30, 100, environment))
                self.assertIn(expected, story["event_explanation"])

    def test_tutor_context_has_no_removed_metric_data(self):
        context = build_tutor_context(run_simulation(300, 30, 100, DROUGHT))
        self.assertIn("learning_explanation", context)
        self.assertIn("event_explanation", context["learning_explanation"])
        self.assertEqual(set(context["recorded_history"]), {"time", "prey", "predators", "food_support"})


if __name__ == "__main__":
    unittest.main(verbosity=2)
