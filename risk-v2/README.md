# AIHPRA 2.0 — Risk research snapshot

This static prototype explores a frozen model for CISA Known Exploited Vulnerabilities (KEV) catalog addition within 180 days of a snapshot. It uses current EPSS and a 30-day score change. The probability concerns catalog addition, not a probability that a particular system will be compromised.

## Scope and evidence

The page displays held-out results from the bundled artifact. The test split records 239,774 CVEs and 33 catalog additions. With so few positives, precision and recall matter alongside ROC AUC; these results should not be presented as proof of general or operational performance. The sample and metrics are frozen, not a live feed.

The priority index combines model output with user-supplied exposure and impact. It is an illustrative review aid, not a calibrated probability or an automated remediation decision. Check the current KEV catalog independently: known entries should be reviewed directly, and an unknown catalog state is not the same as absence.

## Running locally

From this directory, run `python3 -m http.server 8765 --bind 127.0.0.1` and open `http://127.0.0.1:8765/` in a modern browser. Stop the server with Ctrl-C. JavaScript modules and canvas are required for the interactive view.

Run the dependency-free computational checks with Node.js: `node --test risk-model.test.mjs`. The tests exercise input boundaries, model arithmetic, context ranges and numerical stability. They do not validate predictive performance or the source data.

## Files and reproducibility

`index.html`, `risk.css` and `risk.mjs` provide the interface. `risk-model.mjs` contains the prediction and illustrative assessment functions. The page imports the frozen `results.mjs`; `results.json` is a companion artifact. Check that they agree before publishing an update.

These presentation assets alone do not recreate model training or evaluation. Preserve the exact input snapshots, labeling procedure, temporal split, scripts, dependencies and hashes alongside any release. Verify them before claiming a reproduction. Independent evaluation and review remain future work.
