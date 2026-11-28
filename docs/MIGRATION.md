# Caliper technical migration

This migration upgrades the application, not its final graphic design. The original logo, machine workbook, sewing mechanics and original visual reference assets remain in the repository. The previous HTML/CSS/JS are retained as reference, but FastAPI serves the built React application. The new interface is an interim functional skin using all five approved palettes and Young Serif, Literata and La Belle Aurore. No new final Figma artwork is invented.

## Run locally

Python 3.11 and Node 22.16+ (22 LTS) are recommended. The migration installer creates `requirements-lock.txt` and `frontend/package-lock.json` and commits it and the built `static/app/` files after validation. This deliberate build snapshot also supports an existing Render service that has not yet synced its new Blueprint build command.

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements-lock.txt -r requirements-dev.txt
npm ci --prefix frontend --include=dev
npm run build --prefix frontend
.venv/bin/python -m uvicorn app:app --host 127.0.0.1 --port 7860
```

Open http://127.0.0.1:7860. For frontend development run the backend command above, then in another terminal `npm run dev --prefix frontend` and open http://127.0.0.1:5173 (Vite proxies API and logo requests). Run `bash scripts/verify.sh` for the offline acceptance suite. In Linux CI Playwright also needs browser system dependencies; the workflow installs them.

## Architecture

- `caliper/`: existing domain logic, provider client configuration, explicit six-step agent loop, typed tool metadata, validated artifacts and cooperative activity/cancellation hooks.
- `app.py`: typed FastAPI request/response boundary; same-origin frontend; `/api/calibrate` compatibility endpoint, `/api/agent/stream` newline-delimited JSON events, `/api/pattern`, `/api/fabric`, `/api/yardage`, `/api/health`, catalog and provider status.
- `frontend/src/`: React/TypeScript state, markdown-rendered conversation without raw HTML, streamed tool activity, contextual sewing tools, keyboard/pointer dials, explicit user review, project persistence via IndexedDB, SVG pattern preview and download, palette tokens.
- `evals/`: deterministic and model-specific evaluations; model fallback is not counted as model success.

## Important limits

The event stream exposes real tool lifecycle events and the final result, not token-by-token generated answer text or hidden model reasoning. Cancellation is cooperative: the browser stops accepting results immediately; an in-flight provider call may continue until it returns or times out. No provider keys are saved in IndexedDB. Local project saves retain up to six accepted conversation turns, current dial values, selected machine, palette and artifacts; they do not restore an old safety approval. The hosted API has an in-process global request limit and concurrency cap, not a full account-based abuse prevention system. Public use of a server-funded model key still needs monitoring and budget limits.

The initial geometry remains limited to quarter, half and full circle skirts; the export is actual-size SVG, not a tiled PDF. Yardage remains a conservative rectangular estimator rather than an optimized cutting layout. Expanded local fabric profiles are advisory, not an exhaustive fabric database. There is no photographic stitch classifier, hardware control or cloud project database. Physical fitting, a toile, matching scrap tests and manufacturer instructions remain essential. The machine catalog is retained, not independently manufacturer-verified by this migration.

CI verifies deterministic mode without paid keys. Live Gemini/Ollama behavior requires the relevant service or key; run `python evals/run_passk_eval.py --provider gemini --k 3` with `GEMINI_API_KEY` set privately if you choose to incur model usage. A pass in deterministic mode does not establish model performance. A successful GitHub merge also does not establish Render deployment success.

## Hosting

Retain the existing Render Python service. Render supports Node/npm in native runtimes. The updated Blueprint uses a combined build command and exact Node version, then launches Uvicorn. If this service is managed manually rather than via Blueprint sync, verify its dashboard build command and health check; set them to `bash scripts/render-build.sh` and `/api/health` if needed. The checked-in build snapshot lets the original Python-only build serve the migrated frontend even before a dashboard change. Future frontend changes should regenerate the build snapshot (`npm run build --prefix frontend`) and commit it. No hosting secrets are included in this package.

## Design handoff

The code migration deliberately precedes detailed interface composition. Figma Design remains a design-only workspace. Use native editable assets and components; do not run the repository or create code layers. Preserve the original Caliper logo, use the approved three fonts and exact color tokens, and continue from the approved reference boards. `frontend/src/palettes.ts` is the current machine-readable palette source.
