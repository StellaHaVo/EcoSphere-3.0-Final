# EcoSphere 3.0 — Implementation Notes

## Active application architecture

The active launch path is `main.py → ui.py → simulation.py / ai_tutor.py`.

- `ui.py` owns the Tkinter dashboard, five summary cards, Learning Guide tabs, compact Gemini panel, and the single full-width population graph.
- `simulation.py` calculates prey/predator births and deaths, environmental effects, population histories, historical extinction risk, final population-based status, and prediction outcomes.
- `ai_tutor.py` sends a recorded population snapshot and student question to Gemini. The tutor does not change or rerun the simulation.
- `content_loader.py` reads UTF-8 JSON content from `content/` whenever the corresponding material is requested.

## Dashboard changes

- Removed the score card, second chart, score calculations, stored series, score-based status thresholds, tutor context fields, and related explanatory text.
- Expanded the population graph to use a single Matplotlib axis across the available chart area.
- Shifted the upper panel layout toward the Learning Guide (70%) and made the AI Tutor narrower (30%). The chat display is shorter while the input and API behavior remain unchanged.
- Kept prey population, predator population, historical extinction risk, and final ecosystem status cards; added a Prediction Result card.

## Population classifications

Historical risk uses minimum-to-start population ratios. Final status uses final-to-start population ratios and is independent of historical minimums. This allows a run to show a serious historical risk even when a population later recovers.

## Prediction evaluation

The final prey trend is classified using a ±5% tolerance. The prediction selector maps to Increase, Decrease, or Stay about the same. Not sure yet is not graded. Session totals count graded prediction attempts only.

## External educational content

- `content/ecosystem_story.json`: learning goals, scenario explanations, prediction feedback, population narratives, risk/status explanations, reflection questions, and model limitations.
- `content/event_templates.json`: simulation-start, scenario-start/end, warning, extinction, recovery, and completion event messages.
- `content/knowledge_check.json`: scenario questions, options, zero-based correct answer index, explanations, and scoring/feedback templates.
- `content/README.md`: documents field names and template placeholders.

The JSON files are read at use time rather than copied into Python constants. A valid text update can be picked up on the next relevant refresh/run without changing source code.

## Scope and limitations

The population equations and environmental scenario rules remain deterministic. The AI Tutor remains optional and depends on a valid local `.env` file. Content JSON must remain valid; malformed JSON produces a clear content-file error rather than silently substituting incorrect material.
