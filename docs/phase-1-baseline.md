# Phase 1 offline baseline

Verified workflow: https://github.com/alii42/band-studio/actions/runs/51840473601

All seven jobs completed successfully: Modern, Future, Zumrut, Chronograph, Orbit, Editorial, Terminal.

Baseline workflow: `.github/workflows/collection-design-v5.yml`.

Checks: compilation, unique embedded IDs, preview bounds, extraction, preview RGB MAE <= 8, asset dimension counts, source widget bounds. These checks do not establish pixel fidelity of every asset, runtime widget behavior, or physical compatibility.

Target: Xiaomi Smart Band 8 M2239B1, firmware 2.3.14. No installation approval. No firmware modification, pairing change, or credential collection.

Use this workflow as the regression baseline for future design changes rather than creating separate workflows for each individual check. Phase 2 focuses on distinct visual designs and supported dynamic widgets. Physical validation remains a separate gate.
