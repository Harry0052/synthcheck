# Changelog

## 0.2.0

- Measure a pinned Synthea 4.0.0 Massachusetts cohort, ages 65–110, against the 2017 CMS Specific Chronic Conditions file for the same state and age band.
- Publish the comparison as a static demo: prevalence, percentage-point gap, mean absolute error, RMSE, and correlation. The clinic CSV checker is unchanged and still refuses real patient rows.
- Serve that demo from GitHub Pages at `/synthcheck/`, with the existing ChatGPT Sites link kept as a second host.

## 0.1.0

First working release.

- Load two local CSV bundles that declare themselves fully synthetic, and check SHA-256 manifests, types, primary keys, and foreign keys.
- Compare distinct visit counts, visit-to-follow-up coverage by month, and distinct assigned task counts with group-level tolerances.
- Write a JSON report and an HTML report. Percentages are rounded only in the text and HTML.
- Reject path traversal, oversized input, unknown query operators, and external-reference instructions.
