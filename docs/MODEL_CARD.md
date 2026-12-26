# Model card · station-hour expected departures

**Intended use.** A teaching benchmark and retrospective spatial exploration. Do not use the app to promise dock availability, dispatch fleets, profile riders or infer unmet demand.

**Two separate fits.** The public offline tour is fitted to seed-417 synthetic observations (24 fictional stations). The research model is fitted locally to NJ-origin January 2024 records. Published error metrics apply **only** to the research fit. Neither fit consumes personal identifiers. The trip ID serves only to deduplicate records and never enters the estimator.

**Target and schema.** Nonnegative integer departures per station and civil hour; one row per hour, including zero. In metadata, coordinates use training-period medians and names training-period modes. A new test-only station cannot be known at the forecast origin and is excluded from model scoring; its count is reported in the metrics. None occurred in this benchmark. A new station cannot be mapped from this fit.

**Prediction.** One-hot category indicators feed a scikit-learn PoissonRegressor with log link, L2 regularization alpha=0.0005, tolerance 1e-7 and at most 500 optimizer iterations. Mean predictions can be fractional but are nonnegative. The baseline uses per-station weekday-hour means; when a key is missing it backs off to station mean, then training global mean. Categories unseen during prediction are ignored by the Poisson encoder. Evaluation compares unrounded float predictions; published map profiles are rounded to three decimals.

**Protocol.** Train Jan 1 00:00 through Jan 24 23:00 inclusive; test Jan 25 00:00 through Jan 31 23:00. Busy is the 17 highest-volume training stations (ceil 20% of 83). No parameter sweep or selection on the test week. No random split. The deterministic model uses a single computational thread when fitting.

**Evidence.** [Metrics with program versions and checksum](../results/metrics.json). Overall MAE 0.727302 baseline vs 0.739580 Poisson. Busy MAE 1.194736 vs 1.185940. No uncertainty interval or multi-month validation. Each station-hour weighs equally; zeros are common, so operational impacts may differ from MAE rankings.

**Limits.** One month, one subnetwork; no weather, special events, inventory, exposure-adjusted opening hours or seasonal effects. The evaluation is on known stations only. January has no DST; the SQL assumes ordinary local hours and is deliberately fixed to that month. Unobserved departures are not evidence of zero latent demand. Public shoreline is a cartographic reference, not a street network.
