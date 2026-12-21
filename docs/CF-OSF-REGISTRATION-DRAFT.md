# CF-OSF-Registration-Draft

**Version:** 0.1 Draft  
**Status:** Preparation draft; not submitted and not ready for submission

## Study identity

- Title: To be finalized.
- Observational status: confirmatory study with D-01 through D-03, D-04
  exploratory.
- Principal scientific question: whether prespecified survey observables
  differ from a specified, identically processed mock baseline.
- Scope: this study tests observable signatures; it does not directly
  certify NGR or the broader Cold Fold causal chain.

## Scientific predictions

| Prediction | Status | Operational wording |
|---|---|---|
| D-01 | Proposed | `abs(H_hat) >= 0.01` is the existing smallest effect of interest. Magnitude and classifier/survey controls remain unresolved. |
| D-02 | Candidate | `B_obs - mean(B_mock) <= -0.2`, subject to freezing the profile estimator and mock baseline. |
| D-03 | Proposed | `Q_s_hat >= 1.10`, subject to freezing features and normalization and choosing a mock trace convention. |
| D-04 | Exploratory | A normalized cross-scale profile metric is proposed, but no discriminating physical prediction or acceptance criterion is frozen. |

The original D-01-D-04 Prediction Register CSV remains unverified. Its
absence or future discovery must be recorded in the deviation log and archive
manifest.

## D-01 analysis

Compute `(N_R - N_L) / (N_R + N_L)` only after freezing the classification
orientation, classifier, confidence threshold, sample selection, and
mirror-flip procedure. The proposed binomial standard-error approximation is
`sqrt((1 - H_hat^2) / N)` and is not an adequate substitute for a
survey-validated uncertainty estimate.

## D-02 analysis

The preregistered D-02 procedure must define group selection, richness bins,
the primary confirmatory bin, radial interval, density estimator, smoothing,
empty-bin behavior, boundary corrections, and mock ensemble. The draft
centered finite-difference estimator is not frozen.

## D-03 analysis

Use a four-feature covariance sample estimate only after feature selection and
normalization are frozen. The proposed estimand is the mock covariance trace
divided by the observed covariance trace. The denominator must be positive.
Mock uncertainty and the exact mock-versus-observed comparison must be
specified before unblinding.

## D-04 analysis

D-04 may be documented and implemented for exploratory inspection, but it must
not be promoted to a confirmatory finding until scales, profiles,
characteristic lengths, normalization, baseline, and an acceptance criterion
are prespecified.

## Statistical rules

- Record null and alternative hypotheses for each confirmatory observable.
- Freeze mock generation and resampling units.
- Define plus-one or otherwise exact Monte Carlo p-value rules.
- Freeze the multiple-testing correction.
- Define effect-size support rules separately from statistical significance.
- Report all outcomes, including non-significant and non-supporting results.
- Preserve a deviation log for any post-registration change.
- Treat mock adequacy and reproducibility as prerequisite validity checks.

## Blinding and unblinding

Before target-catalog analysis, freeze and hash the analysis files, data
manifest, mock configuration, and preregistration. Validate the pipeline on
scrambled inputs and mocks. Archive those validation outputs before examining
confirmatory target-catalog estimates.

## Interpretation

A statistically supported discrepancy may indicate disagreement with the
specified mock baseline. It does not establish that NGR or Cold Fold is correct
and does not independently validate the broader causal framework.
OSF preregistration is not scientific certification.
