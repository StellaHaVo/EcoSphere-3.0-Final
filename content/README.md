# EcoSphere content files

These UTF-8 JSON files contain the educational wording used by the application. You can edit the text, questions, options, explanations, event descriptions, and feedback without editing Python source code. Save valid JSON and run the next simulation (or restart the app for the welcome text) to load the changes.

## ecosystem_story.json
- `learning_goals`: list of learning-goal strings shown before a simulation.
- `section_titles`: editable Ecosystem Story section headings.
- `welcome_instructions`: short instructions shown before a run.
- `knowledge_check_instruction` / `knowledge_check_empty_prompt`: Knowledge Check helper text.
- `tutor_panel_description` / `tutor_welcome`: introductory text for the AI Tutor panel.
- `tutor_system_instruction`: the editable teaching rules and data-grounding instructions sent to Gemini.
- `event_explanations`: one explanation per exact environmental scenario name. `{start}`, `{end}`, and `{percent}` are replaced with values from the model.
- `prediction_templates`: wording for a correct, incorrect, or unrecorded prediction. Placeholders are filled by the application.
- `prey_story`: base population summary and one ending sentence selected by the recorded trend.
- `population_dynamics`: editable explanation templates for why the prey and predator lines rise, fall, or recover. The application selects templates from the recorded peaks, minimums, final values, and predator count at the prey peak. Placeholders are filled automatically; keep the object keys unchanged unless you also update `simulation.py`.
- `predator_story`: predator population summary. Placeholders: `start`, `minimum`, `minimum_step`, `final`, `food_support`.
- `carrying_capacity_story`: placeholders: `capacity`, `peak`.
- `risk_stories`: text for `Critical`, `High`, `Moderate`, and `Low`. Dynamic placeholders: `species`, `ratio`.
- `status_stories`: text for `Collapsed`, `Critical`, `Unstable`, and `Stable`. `species` is used when one population ends at zero.
- `reflection_questions`: list of prompts shown at the end of the story.
- `model_limitation`: note shown with the story.

## event_templates.json
Each key is an event type emitted by the simulation. Its value is the event-log message template. Python `.format()` placeholders include `prey`, `predators`, `percent`, and `event_name` where relevant. Keep the keys unchanged unless you also change the event types in Python.

## knowledge_check.json
- `scoring`: feedback templates and point values. Templates use `{explanation}`, `{answer}`, and `{points}`.
- `questions`: one object per exact environmental scenario name.
- `question`: question shown to the student.
- `options`: answer choices in display order.
- `correct`: zero-based index of the correct item in `options` (the first choice is index `0`).
- `explanation`: feedback shown after the student checks an answer.

## Editing tips
- JSON requires double quotes around keys and text.
- Separate items with commas; do not add a comma after the last item.
- JSON does not support comments. Use this README as the field guide.
- Keep all scenario names identical to the application labels: `Normal conditions`, `Drought`, `Disease outbreak`, and `Food shortage`.
