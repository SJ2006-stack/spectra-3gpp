# Static demo

A Proof case link uses `?case=<question-id>#proof`. Selecting another case updates the URL, and Copy case link shares the selected case on the current host. If clipboard access fails, the workbench displays a selectable URL. An unknown case ID shows the first recorded case with a notice.

Regenerate the recorded HTML before packaging source changes. From `spectra-v2`, run `npm --prefix web run build`, `python offline.py`, and `python static_bundle.py`. Extract `SPECTRA-static.zip` to the static host's document root or a subdirectory. The archive includes the recorded Review, Proof, Benchmark, Configurator and Pilot views.

TypeScript passed with `cd web && ./node_modules/.bin/tsc --noEmit`. Node assertions over the route helpers covered subdirectory URLs, encoded IDs, switching cases, and resolving the view from the fragment or query. Browser history, clipboard behavior, phone rendering and Lighthouse still need a browser check. The regenerated offline bundle passed a jsdom test for opening a specific case, switching cases and navigating back. The four example views, approval controls and pilot calculator also passed simulated interaction checks. Proof displays the recorded question ID and answer-trace SHA-256. Commit and date labels require verified metadata from the recorded run.
