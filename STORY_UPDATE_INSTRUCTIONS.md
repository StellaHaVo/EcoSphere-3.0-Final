# EcoSphere 3.0 — Ecosystem Story Update

This update adds a dynamic explanation section to the Ecosystem Story. It explains why prey and predator lines rise, fall, or rebound using the recorded results from the current simulation.

## Files changed

Replace these files in your existing `EcoSphere-3.0` project:

| Updated file | Destination in your project | Why it changed |
|---|---|---|
| `simulation.py` | `EcoSphere-3.0/simulation.py` | Builds explanations from actual peaks, minimums, final values, and population relationships. |
| `ui.py` | `EcoSphere-3.0/ui.py` | Displays the new explanation section in the Ecosystem Story tab. |
| `ecosystem_story.json` | `EcoSphere-3.0/content/ecosystem_story.json` | Contains editable explanation wording and section heading. |
| `README.md` | `EcoSphere-3.0/content/README.md` | Documents the new JSON fields. |

The optional updated test files are `test_risk_analysis.py` and `test_gui_smoke.py`. They are included in the update archive to verify the new story section.

## Where the new section appears

Open EcoSphere → run a simulation → open **Learning Guide & Evidence** → **Ecosystem Story**. The new section appears after **WHAT HAPPENED TO THE POPULATIONS** and before **CARRYING CAPACITY**.

## What the story explains

- Why prey initially increases when births exceed natural deaths and predation.
- Why prey declines when total deaths exceed births, including how predator numbers affect predation.
- Why prey may recover after reaching a minimum.
- Why predator numbers increase when food support allows births to exceed deaths.
- Why predators may decline when natural and starvation deaths exceed births.
- How the two populations affect each other.

The wording is editable in `content/ecosystem_story.json` under `population_dynamics`. The application chooses the appropriate explanation using the recorded simulation data. Keep the JSON object keys unchanged unless you also update `simulation.py`.

## Apply the update

1. Extract the update ZIP.
2. Copy the files while preserving their folder paths into your existing `EcoSphere-3.0` project.
3. Allow the updated files to replace the old versions.
4. Restart EcoSphere and run a simulation.

You can edit the explanation wording later by changing only `content/ecosystem_story.json`.

## Test

Run these from the project folder:

```bash
python -m unittest test_project.py test_ecosphere.py test_risk_analysis.py test_content_loader.py
```

On Linux CI with a virtual display, run the GUI tests with:

```bash
xvfb-run -a python -m unittest test_gui_smoke.py
```

On a desktop with a display available, run `python -m unittest test_gui_smoke.py`.

**Model note:** These explanations describe the simplified rules implemented in EcoSphere. They are educational interpretations, not scientific predictions for a real ecosystem.
