# Model Monitoring

ModelOps uses Population Stability Index (PSI) and two-sample Kolmogorov-Smirnov (KS) tests on logged prediction inputs against training baseline histograms.

- `PSI < 0.10`: Stable
- `0.10 <= PSI < 0.25`: Moderate input drift
- `PSI >= 0.25`: Significant input drift

Data drift does **not** prove concept drift or accuracy degradation unless ground-truth labels are collected and evaluated.
