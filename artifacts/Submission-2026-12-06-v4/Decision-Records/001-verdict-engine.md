# Keep the verdict engine deterministic

Status: accepted for the initial implementation.

Context: The assignment requires model-backed judgments but prohibits a model from deciding the final verdict. Evidence and feasibility gates must override attractive aggregate scores.

Options: a single model verdict; a model verdict with post-processing; evidence-backed dimension scores followed by a pure rules engine.

Decision: M11 accepts versioned scores, profile constraints and assessed gates, then runs pure Python rules. BORDERLINE is a stability flag. Unknown assessments abstain. Sensitivity uses twelve weight perturbations and two least-confident-score perturbations, following the detailed specification.

Evidence: Unit tests reproduce the 70.5-point portfolio example and cover gate precedence, thresholds, objection caps, missing evidence and duplicate-gate changes under sensitivity.

Cost: Requires explicit schemas, rubric calibration and separate model evaluation. Numerical what-if targets are hypothetical until a changed idea is rescored.

AI use: Drafted and initially implemented by Codex; student review pending.
