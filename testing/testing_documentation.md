# EcoSphere 3.0 — Testing Documentation

## Automated test commands

Non-GUI tests:

```bash
python -m unittest -v test_project.py test_ecosphere.py test_risk_analysis.py test_content_loader.py
```

All tests on a desktop with a Tk display:

```bash
python -m unittest -v
```

Headless Linux with Xvfb:

```bash
xvfb-run -a python -m unittest -v
```

Syntax check:

```bash
python -m py_compile main.py ui.py simulation.py ai_tutor.py content_loader.py
```

## Test coverage

### Simulation engine

- Logistic prey growth stops at carrying capacity.
- Drought changes calculated prey births.
- Predator births and starvation deaths respond to food support.
- Population values remain non-negative.
- Environmental event windows use the expected steps.
- Prey, predator, time, and food-support histories remain synchronized.
- Zero-population collapse is handled.

### Risk, status, and prediction

- Historical risk thresholds: Low, Moderate, High, and Critical.
- Final status uses ending populations only: Stable, Unstable, Critical, and Collapsed.
- Prediction thresholds use the requested ±5% tolerance.
- Correct, incorrect, and Not sure yet prediction outcomes are distinguished.
- Story explanations load from `ecosystem_story.json`.
- Tutor context contains population history and event records without removed metric data.

### External content files

- Event Log messages load from `event_templates.json`.
- Knowledge Check options and correct-answer indexes load from `knowledge_check.json`.
- Knowledge Check point values and feedback templates come from its JSON `scoring` object.
- Story wording, learning goals, and Gemini teaching instructions load from `ecosystem_story.json`.
- Edited JSON is re-read on use; a test verifies a text edit is visible without changing Python code.

### Gemini integration

- Missing and placeholder API keys are handled.
- Requests include the current simulation snapshot and recent conversation.
- Empty responses and unsupported numerical claims are rejected.
- Tests use a mocked Gemini client; they do not send live API requests.

### Tkinter dashboard

- Main dashboard creates the Learning Guide, Event Log, Knowledge Check, and AI Tutor.
- The metrics row contains population, risk, final status, and prediction information only.
- Only one Matplotlib chart axis is created.
- Correct and incorrect prediction states display different colors.
- Knowledge Check answers receive JSON-driven feedback.
- Reset clears the current simulation results.

## Manual acceptance checklist

- [ ] Launch with `python main.py`.
- [ ] Confirm there is no score card or second chart.
- [ ] Confirm the population graph spans the full chart panel.
- [ ] Confirm the Gemini Tutor is narrower than the Learning Guide.
- [ ] Run the default drought scenario (300 prey, 30 predators, 100 steps).
- [ ] Confirm final prey is 280 and final predators is 120.
- [ ] Choose Decrease and confirm the prediction is correct.
- [ ] Choose Increase and confirm the prediction is incorrect.
- [ ] Choose Not sure yet and confirm the result is not graded.
- [ ] Test exact ±5% boundaries with the prediction evaluator's unit tests.
- [ ] Open each Learning Guide tab and confirm story, event and quiz content appear.
- [ ] Edit one JSON story sentence, run again, and confirm the new text appears without Python changes.
- [ ] Edit one event template and verify the Event Log uses the updated text on the next run.
- [ ] Edit a Knowledge Check question or explanation and verify it appears on the next run.
- [ ] Switch through Normal conditions, Drought, Disease outbreak, and Food shortage.
- [ ] Ask Gemini a question if a local API key is configured.
- [ ] Resize the window and verify the panels and graph remain usable.

## Verification in this workspace

All 41 tests pass in the refactor workspace using Xvfb, including six Tkinter smoke tests. Python syntax checks also pass. Gemini requests are mocked in the test suite; a live API request still requires a valid local key.
