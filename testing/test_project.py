"""Unit tests for EcoSphere's simulation and Gemini tutor wrapper."""

import unittest
from unittest.mock import MagicMock, patch

from ai_tutor import GeminiTutor, TutorConfigurationError, TutorRequestError
from simulation import (
    DISEASE_OUTBREAK,
    DROUGHT,
    FOOD_SHORTAGE,
    NORMAL_CONDITIONS,
    build_tutor_context,
    run_simulation,
)


class SimulationTests(unittest.TestCase):
    def test_normal_run_records_synchronized_history(self):
        result = run_simulation(300, 30, 100, NORMAL_CONDITIONS)
        self.assertEqual(len(result["time"]), len(result["prey"]))
        self.assertEqual(len(result["time"]), len(result["predators"]))
        self.assertEqual(len(result["time"]), len(result["food_support"]))
        self.assertEqual(result["time"][0], 0)
        self.assertEqual(result["time"][-1], 100)

    def test_drought_event_is_logged_and_changes_result(self):
        normal = run_simulation(300, 30, 100, NORMAL_CONDITIONS)
        drought = run_simulation(300, 30, 100, DROUGHT)
        self.assertEqual(drought["event_window"], (35, 44))
        self.assertLess(drought["summary"]["prey_minimum"], normal["summary"]["prey_minimum"])
        self.assertTrue(any("Drought began" in event["message"] for event in drought["event_log"]))

    def test_disease_and_food_shortage_scenarios_are_available(self):
        disease = run_simulation(300, 30, 100, DISEASE_OUTBREAK)
        shortage = run_simulation(300, 30, 100, FOOD_SHORTAGE)
        self.assertTrue(any("Disease outbreak began" in e["message"] for e in disease["event_log"]))
        self.assertTrue(any("Food shortage began" in e["message"] for e in shortage["event_log"]))

    def test_invalid_inputs_raise_clear_errors(self):
        with self.assertRaises(ValueError):
            run_simulation(-1, 10)
        with self.assertRaises(ValueError):
            run_simulation(10, 10, 101)
        with self.assertRaises(ValueError):
            run_simulation(10, 10, 20, "Volcano")

    def test_both_populations_zero_collapses(self):
        result = run_simulation(0, 0, 50, NORMAL_CONDITIONS)
        self.assertEqual(result["ecosystem_status"], "Collapsed")

    def test_tutor_context_contains_recorded_history_and_events(self):
        result = run_simulation(300, 30, 100, DROUGHT)
        context = build_tutor_context(result)
        self.assertTrue(context["simulation_completed"])
        self.assertEqual(context["recorded_history"]["prey"], result["prey"])
        self.assertEqual(context["recent_environmental_events"], result["event_log"][-15:])


class GeminiTutorTests(unittest.TestCase):
    def test_missing_key_is_reported_without_importing_sdk(self):
        tutor = GeminiTutor(api_key="")
        with patch.dict("os.environ", {"GEMINI_API_KEY": ""}):
            with self.assertRaises(TutorConfigurationError):
                tutor.answer("Why did prey decrease?", {"simulation_completed": False})

    def test_example_key_is_not_treated_as_a_real_key(self):
        self.assertFalse(GeminiTutor(api_key="YOUR_KEY").is_configured)
        self.assertFalse(GeminiTutor(api_key="your_actual_key_here").is_configured)
        self.assertFalse(GeminiTutor(api_key="YOUR_GOOGLE_AI_STUDIO_API_KEY").is_configured)

    def test_question_is_sent_with_snapshot_to_interactions_api(self):
        tutor = GeminiTutor(api_key="test-key", model="gemini-test")
        fake_interaction = MagicMock()
        fake_interaction.output_text = "Prey decreased because the model recorded lower prey births during the event."
        fake_client = MagicMock()
        fake_client.interactions.create.return_value = fake_interaction
        tutor._client = fake_client

        answer = tutor.answer(
            "Why did prey decrease?",
            {"simulation_completed": True, "summary": {"final_prey": 25}},
            [{"role": "user", "text": "Explain carrying capacity."}],
        )
        self.assertIn("Prey decreased", answer)
        kwargs = fake_client.interactions.create.call_args.kwargs
        self.assertEqual(kwargs["model"], "gemini-test")
        self.assertIn('"final_prey": 25', kwargs["input"])
        self.assertIn("Why did prey decrease?", kwargs["input"])
        self.assertIn("Never invent", kwargs["system_instruction"])

    def test_unsupported_simulation_number_is_rejected(self):
        tutor = GeminiTutor(api_key="test-key")
        fake_interaction = MagicMock()
        fake_interaction.output_text = "The prey count was 12 rabbits."
        fake_client = MagicMock()
        fake_client.interactions.create.return_value = fake_interaction
        tutor._client = fake_client
        with self.assertRaises(TutorRequestError):
            tutor.answer("How many prey were recorded?", {"simulation_completed": True, "final_prey": 25})

    def test_percentage_matches_decimal_model_parameter(self):
        tutor = GeminiTutor(api_key="test-key")
        fake_interaction = MagicMock()
        fake_interaction.output_text = "During the event, prey births used a 25% modifier."
        fake_client = MagicMock()
        fake_client.interactions.create.return_value = fake_interaction
        tutor._client = fake_client
        answer = tutor.answer("Explain the event.", {"simulation_completed": True, "growth_modifier": 0.25})
        self.assertIn("25%", answer)

    def test_empty_gemini_response_is_rejected(self):
        tutor = GeminiTutor(api_key="test-key")
        fake_interaction = MagicMock()
        fake_interaction.output_text = "  "
        fake_client = MagicMock()
        fake_client.interactions.create.return_value = fake_interaction
        tutor._client = fake_client
        with self.assertRaises(TutorRequestError):
            tutor.answer("What happened?", {"simulation_completed": False})


if __name__ == "__main__":
    unittest.main(verbosity=2)
