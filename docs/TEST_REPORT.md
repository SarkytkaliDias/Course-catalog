# NEXUS Academy profile release · verification report

Test date 20 December 2026. See [requirements](REQUIREMENTS.md) for the distinction between runtime evidence, source inspection and unverified acceptance steps. These results cover a local Windows stack with real PostgreSQL data, Uvicorn and a production-built Next.js standalone server. Docker startup, public deployment, actual team contributions and the grade still require independent confirmation.

## Run environment

| Component | Used locally | Required deployment |
|---|---|---|
| Python | 3.14, cached Windows packages | 3.13 in API Dockerfile |
| PostgreSQL | 17.4, isolated local clusters and databases, loopback only | PostgreSQL 18, named Compose volume |
| Backend | FastAPI 0.165.0, Strawberry 0.341.3, SQLAlchemy 2.1.9, Alembic 1.20.1, psycopg 3.3.9 | Direct dependencies pinned in api/requirements.txt |
| Web | Node 24.12.0, Next 16.4.6, React 19.3.1, TypeScript 5.9.3, Tailwind 4.3.3 | Node 24.12.0 multi-stage build |
| Browser | Local Chrome controlled by Playwright 1.66.0 | Check Lighthouse separately on the target system |
| PDF and images | ReportLab 4.4.10, Pillow 12.3.0, pypdf 6.21.4 and Poppler for QA | Only ReportLab and Pillow are app dependencies |
| AI | Local deterministic mock, live missing-key path and simulated malformed replies | Real provider calls pending |

The Lab 9 ZIP and specification were read from local Downloads copies with the supplied names and matching byte counts (121,625 and 201,441). Direct binary transfer into this Windows workspace did not complete. A byte-for-byte comparison with a second remote copy was unavailable. The DOCX body extraction covered 22 tables and the full text through Appendix A. All 70 numbered requirement rows are mapped.

## Coverage of this update

The current run covers the frontend production build and lint, Compose configuration, two full API runs, the four browser suites, the session expiry and API restart drill, an isolated production-mode API fault test, simulated provider responses, the clean migration and the upgrade rehearsal. The 0005 release supplied the clean offline npm install, original media decoding, separate seed calibration, configuration failure and offline database evidence. These inherited checks are marked **prior**. The web lockfile and the ten creative covers were compared with the previous archive.

## Results

| Check | Observed result | Evidence |
|---|---|---|
| Offline npm ci (prior) | PASS, 361 packages installed after the lockfile update. npm warned that ESLint 9.39.5 is deprecated. | [clean install](evidence/install.log) |
| npm run lint | PASS, exit 0 | [lint](evidence/lint.log) |
| npm run build | PASS, webpack production build, strict types, 2 build workers | [build](evidence/build.log) |
| alembic upgrade head and alembic check | PASS on a clean local PostgreSQL 17.4 database, revisions 0001–0006, no new upgrade operations. Two boots indexed 22 then 0 changes | [migrations](evidence/migrate.log) |
| Upgrade from the previously delivered Tutor ZIP | PASS. Added progress, favorite and chat fixtures to a seeded 0005 database. The new deployment preserved the tested tables and 40 media keys. One eligible course received a certificate. Two more boots preserved the code and the final revocation. | [upgrade](evidence/upgrade.log), [test](../qa/upgrade_profile.py) |
| Repeat seed and reindex (prior) | PASS, 22 courses, 8 demo profiles, 4 demo accounts, 40 video files, 13 previews, 30 lessons with resources and unchanged media keys on second boot. 22 vectors on first index and 0 changed on repeat. The upgrade added 10 new embeddings to 12 current ones | [seed and calibration](evidence/seed.log) |
| python check_all.py twice on the same stack | PASS, 619 of 619 in each run. Both commands returned 0. MAX_VIDEO_MB=50. Test courses were removed. | [first run](evidence/run1.log), [second run](evidence/run2.log) |
| Tutor and lesson contract | PASS in mock. OpenAPI covers 53 operations. Confirmed 404 for cross-user and admin access to a private chat, 403 for a locked lesson, rejected private text, invalid language and model fields, 10 messages or regenerations per minute, no duplicate answer on retry | [contract checks](evidence/run1.log) |
| Provider adapter | PASS on simulated transport only. Unauthorized provider/model selection refused, Free request shape, 402/429/503, truncated stream and Ollama NDJSON exercised. Real provider results NOT VERIFIED | [provider tests](evidence/provider.log) |
| Browser Tutor and collection | PASS at both 360 and 1280 px. Six captures per width. Visible incremental output, Markdown code, clipboard readback, Russian regeneration, history after reload, rename and delete, lesson details and course link | [chat](evidence/chat.log) |
| Lesson video decoding (prior) | PASS. Decoded all 30 local MP4 files with FFmpeg. Chrome loaded an 18-second preview through the protected proxy | [decode log](evidence/decode.log) |
| REST and GraphQL query counts | PASS, catalog 2 queries. GraphQL My Courses 5 with one enrollment and 5 with five. | Look for API-05 in the two logs |
| Personal profile | PASS at 360 and 1280 px. Registered temporary accounts, edited names and bios, selected a preset, rejected a corrupt upload, persisted WebP after reload and changed passwords. Old sessions lost access. | [browser](evidence/profile.log), [preset dialog](evidence/avatar-picker.png) |
| Progress and one certificate per course | PASS. Excluded drafts and empty curricula. Four concurrent writes on two lessons produced one award. No PDF at 33% or 66%. Confirmed owner download, three public fields, rejected other users, retained snapshot, 404 after admin revocation. | [API](evidence/run2.log), [browser](evidence/profile.log), [proof](evidence/verification.png) |
| Certificate layout and QR | PASS. Four actual downloads, same code for both locations per student, A4 landscape, one page, Kazakh name, course, date, clickable URL and every rendered QR module including its quiet zone. The comparison uses the same QR encoder. Physical scanning and an independent scanner are NOT VERIFIED. | [PDF checks](evidence/pdf.log), [sample](evidence/certificate.png) |
| Catalog assets | PASS. Twelve distinct 656 × 369 WebP files, 509,610 bytes combined. All ten later covers and the home illustration matched the Tutor ZIP byte for byte. | [asset checks](evidence/art.log), [catalog](evidence/catalog.png) |
| Browser widths | PASS, 14 states on each width, scrollWidth minus innerWidth was zero at 360 and 1280. An unrelated next URL stayed on site. | [browser](evidence/ui.log) |
| Browser interaction across two profiles | PASS, admin course and draft, supplementary link edit and display, 415 then real upload, 11,731,740-byte replacement and suffix range through the web route, lesson edit, registration, secure opaque cookie, favorites, join, live counts, 206 range, seek, pause, resume, completion and cancellation | [flow](evidence/flow.log) |
| API outage and session expiry | PASS, browser retry, reconnection, recovery after API restart, one-minute expiration and return to account, assistant recommendations and questions | [recovery](evidence/recovery.log) |
| Database unavailable (prior) | PASS, local TestClient with the real database stopped, /courses and /health both returned sanitized 503 Problem Details | [offline DB](evidence/down.log) |
| Production-mode API in a disposable DB | PASS locally, only one admin after two starts, demo credentials rejected, docs and introspection disabled, all three AI routes 503 without key | [production run](evidence/production.log) |
| File and model faults | PASS, induced failed commit, interrupted body, file missing on disk, bad provider replies twice. ERROR markers in the [backend log](evidence/backend.log) are intentional injected exceptions. | [fault tests](../qa/resilience.py) |
| SECRET_KEY omitted and empty (prior) | PASS locally, settings validation exited 1. Compose rejected the missing value. | Configuration smoke test |
| docker compose config -q | PASS, exit 0 using .env.example values | Local Compose CLI |
| docker compose up --build --wait | NOT VERIFIED. The command failed before build. This workspace received permission denied on the Docker Desktop Linux engine pipe. | Rerun with an active Linux engine |
| ruff check api, pip-audit | NOT VERIFIED. Modules unavailable, registry installation could not fetch them. Python compilation and runtime tests are separate evidence. | Install tools on a connected machine |
| npm audit --omit=dev | NOT VERIFIED. Registry lookup failed with ENOTFOUND. No vulnerability clearance is claimed. | Run before freeze |
| Lighthouse, real OpenAI, HTTPS, CI, Git history | NOT VERIFIED. No live provider request, authorized production destination, team repository or recorded reviews for this work. The same-name repository returned by the connected GitHub search was read-only and unrelated to this archive. | [Deployment](DEPLOYMENT.md), [team](TEAM.md) |

The original npm lock pointed to Next 16.0.1 and omitted SWR despite discrepancies in the supplied manifest. Dependencies were reconciled against cached registry data. The new interface uses URL navigation instead of SWR. Offline resolution required omitting bundled dependency metadata on the optional wasm32 Tailwind Oxide entry. Windows native builds were tested. The lock includes native Linux x64 SWC, Oxide and Lightning CSS packages. Verify Linux npm ci in CI. A complete clean Python dependency download, including the OpenAI SDK, is pending network access.

The app runs with the keyless configuration. OpenRouter is fixed to openrouter/free. The Tutor uses deterministic examples in mock. Unrestricted teaching requires a connected model. The live OpenAI SDK was not loaded. Local checks include three language paths but cannot rate live multilingual performance. The resource tests covered local URL validation and browser rendering. Several reference pages were inspected. External availability and course content still need human review. The first draft of the Krita link was replaced with the official channel ID. No third-party videos were copied.

All screenshots use local demonstration or synthetic test accounts. The example certificate was revoked in the browser test. Its verification URL points to localhost. Previously downloaded files remain readable after revocation.

## Reproduction

Run on a development stack. Start with the root README. For an independent web check run the following from the repository root.

```sh
cd web
npm ci
npm run lint
npm run build
npm audit --omit=dev
cd ..
python -m pip install ruff pip-audit
ruff check api
pip-audit -r api/requirements.txt
docker compose exec -T api alembic check
python check_all.py
python check_all.py
```

The optional browser harness is separate from check_all.py and needs Playwright. From the repository root, run `npm install --prefix qa --no-save playwright@1.66.0` and `npx --prefix qa playwright install chromium` or set CHROME_PATH to an installed browser. Run `node qa/ui.cjs` on a clean seed and `node qa/flow.cjs`, then `node qa/chat.cjs` and `node qa/profile.cjs`. Set QA_LARGE_VIDEO=1 only with the default 50 MiB server limit to add a large replacement. Run `python qa/provider_contract.py` with the API dependencies and environment for offline protocol checks. For a new disposable database named nexus_qa_fresh, migrate first and run `python qa/seed_check.py` before any users sign up. Screenshots go to ui-results or SHOTS. Flow creates a new student, uses test-owned records and deletes its course on success. The isolated prod fault suite requires a separate migrated database named nexus_qa_prod with an empty VIDEO_DIR, ENV=production, secure origin, unique admin values and AI_MODE=live without a key. Run `python qa/resilience.py` once against that disposable database. The injected file deletion is confined to its dedicated test directory.

To inspect actual PDFs use the same SHOTS directory as the browser test (default ui-results). Install Poppler with pdftoppm on PATH, pypdf 6.21.4 and the API requirements. Run `python qa/verify_pdf.py` without Python optimization flags. The script reads both saved PDFs for each width.

To rehearse an existing installation, extract the earlier Tutor archive separately. Create an empty local PostgreSQL database named nexus_qa_upgrade, set DATABASE_URL to that exact database on 127.0.0.1, set VIDEO_DIR to a new absolute directory, and use the same isolated development settings as the API with ENV=development and AI_MODE=mock. Run `python qa/upgrade_profile.py /path/to/previous/course-catalog-team/api` with API dependencies installed. The test inserts synthetic records into the disposable database. Never target your team's working data.

For `node qa/recovery.cjs`, set the API lifetime to one minute and use mock mode. To include the restart drill set RESTART_SIGNAL to a new, writable file path. A supervisor should wait for that file, stop the API for five seconds and restart it with the same key and database. The local test used this procedure. Leave RESTART_SIGNAL absent for the session and assistant checks only.

## Defects corrected during testing

- The first account run scored 617/619. Two assertions expected an HTTP 200 GraphQL error envelope for expired credentials. The shared HTTP authentication layer already returned 401 before resolving the operation. The negative tests now require 401 for both old tokens.
- A Playwright return check matched the query string of the sign-in URL before authentication finished. The test now waits for the exact pathname and the profile control. Both viewport sizes passed after the change.
- The first Tutor test found 422 for valid numeric chat paths because strict integers cannot parse URL strings. The routes now accept bounded numeric path parameters and still validate JSON integers strictly. Reruns verified ownership on real chat IDs.
- The conversation initially jumped to the end of a long answer. The UI now follows deltas during generation and returns to the start of the latest response on completion.
- The supplied TypeScript 7 runtime was incompatible with the installed typescript-eslint. TypeScript 5.9.3 passed strict checking and lint.
- GraphQL could commit an enrollment and then raise a KeyError when invalidating a missing DataLoader key. The request-local loaders now clear their caches safely.
- Admin editing initially reached an overly narrow web allowlist. The lesson-detail GET was added, and the browser flow edits a real draft after upload.
- A fast metadata load could precede React hydration. The player now checks readyState at mount and subscribes only when necessary. The pause, resume and completion path passed afterward.
- The initial UI selector and the return-URL assertion were tightened to wait for the correct route and accessible control. Earlier failed test records were cleaned up before the final runs.

## Remaining acceptance work

Re-run Docker on a clean host, verify video ownership on a fresh volume, cold-start timing, two restarts, restoration after volume deletion in a disposable project and protected uploads above 10 MiB through the public deployment proxy. The native Next.js proxy passed this test locally. Review high and critical dependency advisories before publication. Measure Lighthouse accessibility on /courses, a detail page and /login, and complete a manual keyboard-only pass. Confirm real provider outputs, timeout behavior and usage cost with an authorized key. Register the team repository, enforce reviews, run the workflow and deploy only after approval. The templates deliberately contain no invented PRs, accounts belonging to real students or public site URL.
