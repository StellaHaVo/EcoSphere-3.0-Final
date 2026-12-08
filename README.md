# EcoSphere 3.0 — Ecosystem Balance Simulator

EcoSphere is a desktop predator–prey simulator for exploring how environmental disturbances affect population trends, extinction risk, and ecosystem stability. It includes a guided learning area, a scenario-based Knowledge Check, and an optional Gemini AI Tutor.

## Features

- Set starting prey and predator populations and choose 1–100 simulation steps.
- Compare Normal conditions, Drought, Disease outbreak, and Food shortage.
- View prey and predator trends in one expanded Matplotlib graph.
- Inspect carrying capacity and the environmental event window.
- Review population minimums, peaks, event history, and final population changes.
- Classify historical extinction risk from the lowest recorded populations.
- Classify final status from ending populations only.
- Compare a pre-run prey prediction with the final trend using a ±5% tolerance.
- Read editable Ecosystem Story content, Event Log templates, and Knowledge Check questions from JSON files.
- Ask Gemini questions about the recorded simulation data.

## Run the application

1. Install Python 3.10 or newer.
2. Open a terminal in this project folder.
3. Install packages:

   ```bash
   python -m pip install -r requirements.txt
   ```

4. Launch the simulator:

   ```bash
   python main.py
   ```

The simulator and learning content work without a Gemini API key. To enable the AI Tutor, copy `.env.example` to `.env`, add your Google AI Studio key as `GEMINI_API_KEY`, and restart the application. Keep `.env` private and do not commit or distribute it.

## Project structure

| File / folder | Responsibility |
|---|---|
| `main.py` | Application entry point |
| `ui.py` | Tkinter dashboard, cards, tabs, prediction panel, and graph |
| `simulation.py` | Population model, environmental effects, risk/status analysis, and predictions |
| `ai_tutor.py` | Gemini API connection and response checks |
| `content_loader.py` | Loads editable educational JSON content |
| `content/ecosystem_story.json` | Learning goals, story templates, and editable Gemini teaching instructions |
| `content/event_templates.json` | Event Log message templates |
| `content/knowledge_check.json` | Questions, answer indexes, explanations, and scoring settings |
| `content/README.md` | Editable content-file field guide |
| `test_*.py` | Automated tests |

Some earlier prototype modules remain in the archive. The active application starts through `main.py` and follows `main.py → ui.py → simulation.py / ai_tutor.py`.

## Population-based interpretation rules

### Historical extinction risk

Risk uses the lowest population reached at any time compared with its starting population:

- **Low:** both minimum populations remain at or above 50% of their starts.
- **Moderate:** at least one minimum falls below 50%, but neither falls below 20%.
- **High:** at least one minimum falls below 20%.
- **Critical:** at least one population reaches zero.

### Final ecosystem status

Status uses the ending populations only:

- **Collapsed:** both populations finish at zero.
- **Critical:** exactly one population finishes at zero.
- **Unstable:** at least one population finishes below 50% of its starting value.
- **Stable:** both populations finish at or above 50% of their starting values.

Historical risk and final status can differ because a population may rebound after reaching a low point. These labels are transparent classroom rules, not scientifically calibrated ecological classifications.

## Prediction result

Before running a simulation, select **Decrease**, **Increase**, **Stay about the same**, or **Not sure yet**.

The final prey population is compared with its initial value:

- **Increase:** final prey is at least 5% above the starting value.
- **Decrease:** final prey is at least 5% below the starting value.
- **Stay about the same:** the change is less than 5% in either direction.

A selected prediction is marked correct or incorrect against that final trend. **Not sure yet** is not graded. Correct/attempted prediction totals are kept for the current application session only.

## Editing educational content

Edit the JSON files in `content/` using a text editor. Keep valid JSON formatting and preserve the field names described in `content/README.md`. The application reads these files when it displays the welcome story, runs a simulation, creates event messages, and loads a scenario question. You do not need to edit Python files to change the supported wording, question choices, explanations, or point values.

JSON does not support comments; use `content/README.md` to understand each field. Save valid UTF-8 JSON. Changes are loaded on the next relevant refresh or simulation run.

## Tests

Run the non-GUI suites:

```bash
python -m unittest -v test_project.py test_ecosphere.py test_risk_analysis.py test_content_loader.py
```

Run all tests on a desktop with a display:

```bash
python -m unittest -v
```

On headless Linux with Xvfb:

```bash
xvfb-run -a python -m unittest -v
```

Syntax-check Python files:

```bash
python -m py_compile main.py ui.py simulation.py ai_tutor.py content_loader.py
```

## Model limitations

EcoSphere is a deterministic two-population classroom model. A simulation step is an abstract time unit, and the model rates and thresholds are simplified assumptions. Results should not be interpreted as real-world wildlife forecasts or conservation advice.
