# CF-EST-001: Proposed Cosmic Quantum Estimator Definitions

**Version:** 0.1 Draft  
**Status:** Proposed, not frozen  
**Date:** 2026-12-21

These definitions are proposed mathematical specifications, not approved or
frozen estimators. The original Prediction Register CSV has not been
independently verified.

## D-01: Galaxy Handedness

The observable is:

```text
H_hat = (N_R - N_L) / (N_R + N_L)
```

`N_R` is the number of galaxies classified right-handed, `N_L` is the number
classified left-handed, and `N = N_R + N_L` is the number of accepted
classifications. The validity condition is `N > 0`.

Under a simple independent-binomial model:

```text
SE_hat(H_hat) = sqrt((1 - H_hat^2) / N)
```

This uncertainty formula assumes independent classifications and does not
account for survey correlations or classifier systematics. The existing
threshold is `abs(H_hat) >= 0.01`, but whether NGR independently predicts this
magnitude is unresolved.

Freeze decisions before confirmation: right/left convention, classifier and
version, confidence threshold, galaxy selection, mirror-flip controls,
mock-generation method, and multiple-testing correction. The proposed null is
`H = 0`, subject to validation against the chosen survey and mock baseline.

## D-02: Boundary Slope

The observable is:

```text
B_hat = min over r in R of d ln(n_gal_hat(r)) / d ln(r)
```

For radial bins `r_j`, define `y_j = ln(n_gal_hat(r_j))`,
`x_j = ln(r_j)`. A centered finite-difference estimate for a valid interior
bin is:

```text
s_hat_j = (y_(j+1) - y_(j-1)) / (x_(j+1) - x_(j-1))
B_hat = min(s_hat_j) over valid interior bins J
```

This is a candidate estimator only. Smoothing, binning, boundary corrections,
empty bins, and fitting behavior remain to be selected. The existing prediction
is `B_obs - mean(B_mock) <= -0.2`. This numerical threshold must be justified
independently of the data used for testing.

Freeze decisions: galaxy-group selection, richness-bin boundaries, primary
confirmatory bin, radial search interval, density estimator, smoothing
procedure, mock ensemble, and survey-boundary corrections.

## D-03: Structural Covariance

For structural-feature vector `z_i = (z_i1, z_i2, z_i3, z_i4)` and `N > 1`,
the sample covariance is:

```text
Sigma_hat = 1 / (N - 1) * sum_i (z_i - z_bar)(z_i - z_bar)^T
tr(Sigma_hat) = sum_k Var_hat(z_k)
Q_s_hat = tr(Sigma_hat_mock) / tr(Sigma_hat_obs)
```

The denominator must be positive. Feature normalization must be frozen before
the covariance matrices are calculated because scaling individual features
changes the covariance trace and `Q_s_hat`.

The existing prediction is `Q_s_hat >= 1.10`. Freeze decisions include the four
structural features, stellar-mass estimator, spin proxy, stellar-to-halo
relation, ellipticity estimator, concentration estimator, feature
normalization, missing-data treatment, and mock covariance uncertainty.
Whether covariance differences are uniquely attributable to Cold Fold remains
unresolved.

The existing repository correlation-discrepancy primitive must not be
substituted for this trace-ratio estimator without a preregistration update.

## D-04: Cross-Scale Geometry

For scale `k`, define `xi_k = r / L_k`, where `L_k` is a characteristic
physical length. For two scales `a` and `b`:

```text
D_ab = 1 / M * sum_j (f_a(xi_j) - f_b(xi_j))^2
```

`M` is the number of prespecified comparison points, and `f_a` and `f_b` are
normalized measured profiles. This metric does not by itself establish physical
scale invariance.

The proposed universal reference is `L0 = 100 m`. It may normalize coordinates,
but a physical prediction must identify a measurable effect that does not
follow automatically from a unit change.

Freeze decisions: physical scales, structural observables, characteristic
lengths, profile normalization, similarity metric, measurement uncertainties,
current-paradigm baseline, and quantitative acceptance criterion. D-04 remains
exploratory until a discriminating quantitative prediction is specified.
