"""Smoke tests for the active Tkinter dashboard (run with xvfb-run on CI)."""

import tkinter as tk
import unittest

from ui import EcoSphereApp


class TkinterDashboardSmokeTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(f"A Tk display is not available: {error}")
        self.app = EcoSphereApp(self.root)
        self.root.update_idletasks()

    def tearDown(self):
        if getattr(self, "app", None) is not None:
            try:
                self.app.on_close()
            except tk.TclError:
                pass

    def test_dashboard_builds_the_learning_flow(self):
        self.assertEqual(self.root.title(), "EcoSphere – Ecosystem Risk Analyzer")
        self.assertEqual(len(self.app.learning_notebook.tabs()), 3)
        self.assertIn("LEARNING GOALS", self.app.learning_text.get("1.0", "end"))
        self.assertEqual(self.app.prediction_var.get(), "Not sure yet")

    def test_run_updates_metrics_story_and_quiz(self):
        self.app.prediction_var.set("Decrease")
        self.app.on_run_simulation()
        self.root.update_idletasks()
        self.assertEqual(self.app.metric_widgets["prey"]["value"].cget("text"), "280")
        self.assertIn("CORRECT", self.app.metric_widgets["prediction"]["value"].cget("text"))
        self.assertEqual(set(self.app.metric_widgets), {"prey", "predators", "risk", "status", "prediction"})
        story = self.app.learning_text.get("1.0", "end")
        self.assertIn("YOUR PREDICTION", story)
        self.assertIn("matched", story)
        self.assertIn("WHY THE POPULATION LINES MOVE THIS WAY", story)
        self.assertIn("predation deaths", story)
        self.assertIn("WHY THE EXTINCTION RISK", story)
        self.assertEqual(len(self.app.quiz_combo.cget("values")), 3)


    def test_prediction_tolerance_and_incorrect_outcome(self):
        self.app.prey_var.set("300")
        self.app.prediction_var.set("Increase")
        self.app.on_run_simulation()
        self.assertIn("INCORRECT", self.app.metric_widgets["prediction"]["value"].cget("text"))
        self.assertEqual(len(self.app.figure.axes), 1)

    def test_knowledge_check_gives_corrective_feedback(self):
        self.app.on_run_simulation()
        wrong_answer = self.app.quiz_combo.cget("values")[1]
        self.app.quiz_answer_var.set(wrong_answer)
        self.app._check_knowledge_answer()
        self.assertIn("Not quite", self.app.quiz_feedback_label.cget("text"))
        self.app.quiz_answer_var.set(self.app.quiz_correct_answer)
        self.app._check_knowledge_answer()
        self.assertIn("Correct", self.app.quiz_feedback_label.cget("text"))

    def test_normal_scenario_has_no_event_window(self):
        self.app.event_var.set("Normal conditions")
        self.app.on_run_simulation()
        self.assertIsNone(self.app.latest_result["event_window"])
        story = self.app.learning_text.get("1.0", "end")
        self.assertIn("No scheduled environmental disturbance", story)

    def test_reset_restores_learning_prompt_and_clears_results(self):
        self.app.on_run_simulation()
        self.app.on_reset()
        self.assertIsNone(self.app.latest_result)
        self.assertEqual(self.app.prediction_var.get(), "Not sure yet")
        self.assertIn("LEARNING GOALS", self.app.learning_text.get("1.0", "end"))
        self.assertEqual(self.app.quiz_answer_var.get(), "")

    def test_compact_layout_keeps_controls_visible_and_restores_desktop_toolbar(self):
        self.root.geometry("980x700")
        self.root.update_idletasks()
        self.app._apply_responsive_layout()
        self.root.update_idletasks()
        settings_height = self.app.run_button.master.winfo_height()
        self.assertLessEqual(
            self.app.reset_button.winfo_y() + self.app.reset_button.winfo_height(),
            settings_height,
        )
        self.assertEqual(self.app.toolbar_frame.winfo_manager(), "")

        self.root.geometry("1360x900")
        self.root.update_idletasks()
        self.app._apply_responsive_layout()
        self.root.update_idletasks()
        self.assertEqual(self.app.toolbar_frame.winfo_manager(), "pack")
        self.assertEqual(int(self.app.chat_text.cget("height")), 5)


if __name__ == "__main__":
    unittest.main(verbosity=2)
