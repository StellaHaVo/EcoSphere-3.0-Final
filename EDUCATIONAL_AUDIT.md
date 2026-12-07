# EcoSphere — Educational Design Notes

## Learning flow

EcoSphere uses a short inquiry cycle:

1. **Predict:** The student predicts whether the prey population will increase, decrease, or stay about the same.
2. **Experiment:** The student chooses an environmental scenario and runs the model.
3. **Observe:** The population graph and Event Log show the recorded results.
4. **Explain:** Ecosystem Story connects the selected model rule with population changes.
5. **Check understanding:** The Knowledge Check gives immediate feedback.
6. **Ask:** The optional Gemini Tutor can explain the current recorded run in plain language.

## Intended learning outcomes

- Explain how prey and predator populations affect one another.
- Describe the role of carrying capacity in the prey-growth calculation.
- Compare the modeled effects of drought, disease, and food shortage.
- Identify population peaks, minimums, declines, and rebounds.
- Distinguish historical extinction risk from the final ecosystem state.
- Use a graph and event records as evidence when evaluating a prediction.

## Interpretation safeguards

- The simulation contains two populations and simplified deterministic rates.
- A simulation step is an abstract model time unit, not a calendar day or year.
- Historical risk uses the lowest recorded population compared with its starting value.
- Final status uses the ending populations only.
- A rebound can make final status differ from historical risk.
- Risk and status labels are classroom rules, not field-calibrated scientific classifications.

## Design limitations

The application does not model spatial habitat, genetic diversity, migration, seasonal cycles, multiple prey/predator species, or stochastic ecological variation. The AI Tutor is optional and is not a substitute for checking the recorded data or the simplified model assumptions.
