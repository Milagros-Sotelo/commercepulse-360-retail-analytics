from __future__ import annotations

from math import erf, erfc, exp, log, sqrt

import pandas as pd


def _normal_cdf(value: float) -> float:
    return .5 * (1 + erf(value / sqrt(2)))


def required_sample_size(baseline: float, minimum_detectable_effect: float, alpha: float = .05, power: float = .8) -> int:
    z_alpha = 1.959963984540054
    z_power = .8416212335729143
    p2 = baseline + minimum_detectable_effect
    pooled = (baseline + p2) / 2
    numerator = (z_alpha * sqrt(2 * pooled * (1 - pooled)) + z_power * sqrt(baseline * (1 - baseline) + p2 * (1 - p2))) ** 2
    return int(numerator / max(minimum_detectable_effect ** 2, 1e-12)) + 1


def analyze_experiment(assignments: pd.DataFrame, experiment_id: int) -> tuple[pd.DataFrame, dict[str, float | str | bool]]:
    sample = assignments.loc[assignments["experiment_id"].eq(experiment_id)].copy()
    if sample.empty:
        raise ValueError(f"Experiment {experiment_id} has no assignments")
    summary = sample.groupby("variant", as_index=False).agg(
        participants=("customer_id", "size"), conversions=("converted", "sum"),
        conversion_rate=("converted", "mean"), average_revenue=("revenue", "mean"), return_rate=("returned", "mean")
    )
    if set(summary["variant"]) != {"control", "treatment"}:
        raise ValueError("Experiment requires control and treatment variants")
    control = summary.set_index("variant").loc["control"]
    treatment = summary.set_index("variant").loc["treatment"]
    n1, n2 = int(control["participants"]), int(treatment["participants"])
    p1, p2 = float(control["conversion_rate"]), float(treatment["conversion_rate"])
    pooled = (int(control["conversions"]) + int(treatment["conversions"])) / max(1, n1 + n2)
    se = sqrt(max(pooled * (1 - pooled) * (1 / max(1, n1) + 1 / max(1, n2)), 1e-12))
    z_score = (p2 - p1) / se
    p_value = 2 * (1 - _normal_cdf(abs(z_score)))
    diff_se = sqrt(max(p1 * (1 - p1) / max(1, n1) + p2 * (1 - p2) / max(1, n2), 1e-12))
    absolute_lift = p2 - p1
    ci_low, ci_high = absolute_lift - 1.96 * diff_se, absolute_lift + 1.96 * diff_se
    expected = (n1 + n2) / 2
    chi_square = ((n1 - expected) ** 2 + (n2 - expected) ** 2) / max(expected, 1)
    srm_p_value = erfc(sqrt(chi_square / 2))
    relative_lift = absolute_lift / max(p1, 1e-12)
    commercially_relevant = absolute_lift >= .005
    guardrail_ok = float(treatment["return_rate"]) <= float(control["return_rate"]) + .01
    statistically_significant = p_value < .05
    if srm_p_value < .01:
        recommendation = "Investigate assignment imbalance before making a decision"
    elif statistically_significant and commercially_relevant and guardrail_ok:
        recommendation = "Consider a controlled rollout; monitor guardrails after launch"
    elif statistically_significant and not commercially_relevant:
        recommendation = "Do not roll out yet: statistical signal is below the business threshold"
    else:
        recommendation = "Continue the experiment or redesign it; evidence is not decision-ready"
    decision = {
        "absolute_lift": absolute_lift, "relative_lift": relative_lift, "p_value": p_value,
        "ci_low": ci_low, "ci_high": ci_high, "srm_p_value": srm_p_value,
        "statistically_significant": statistically_significant,
        "commercially_relevant": commercially_relevant, "guardrail_ok": guardrail_ok,
        "recommendation": recommendation,
    }
    return summary, decision


def analyze_all_experiments(assignments: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for experiment_id in sorted(assignments["experiment_id"].unique()):
        summary, decision = analyze_experiment(assignments, int(experiment_id))
        rows.append({"experiment_id": int(experiment_id), "experiment_name": assignments.loc[assignments["experiment_id"].eq(experiment_id), "experiment_name"].iloc[0], **decision})
    return pd.DataFrame(rows)

