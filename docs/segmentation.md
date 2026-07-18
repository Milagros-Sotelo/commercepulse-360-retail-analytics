# Explainable customer segmentation

- **Champions:** top-frequency and top-value customers active within 60 days.
- **Loyal:** high-frequency customers active within 120 days.
- **New:** one purchase and activity within 60 days.
- **Potential Loyalists:** two or more purchases with recent activity, below Loyal thresholds.
- **High-Value At Risk:** top-value customers inactive for more than 180 days.
- **At Risk:** above-median value customers inactive for more than 180 days.
- **Hibernating:** all remaining low-activity profiles.

Rules are deterministic and auditable. Quantile thresholds adapt to the generated customer population.

