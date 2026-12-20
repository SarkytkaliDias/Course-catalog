# Requirements and evidence

The final-project specification defines **70 numbered requirements**. These statuses describe local evidence. The instructor assigns exam points. PASS means the stated behavior was observed in the local test environment or verified by direct inspection for code and document requirements. FAIL means an observed unresolved mismatch. NOT VERIFIED indicates a missing environment, external dependency, human review or incomplete acceptance check. A missing workflow or public URL is not a completed submission. No team or defense points have been assumed.

**Local result** — 48 PASS · 22 NOT VERIFIED · 0 unresolved observed functional FAIL. Python 3.14 and PostgreSQL 17 were used locally. The required container pair is Python 3.13 and PostgreSQL 18. The entire deployment still needs a clean run on that pair. See [test report](TEST_REPORT.md) for exact conditions, initial failures and the audit gap.

**References** — Unless a new prefix is present, filenames share the preceding api or web path. Unqualified test labels refer to check_all.py. UI means qa/ui.cjs, flow means qa/flow.cjs, recovery means qa/recovery.cjs, and resilience means qa/resilience.py. The complete [access policy](ARCHITECTURE.md) and [stage plan](PROPOSAL.md) supplement the numbered rows. Check logs [first](evidence/run1.log) and [second](evidence/run2.log) include individual observations.

## FR

| ID | Status | Implementation | Main files | Evidence or remaining check |
|---|---|---|---|---|
| FR-01 | PASS | Client filters, SSR page, totals, sort and paging | web/app/courses/page.tsx, web/components/Filters.tsx, api/services.py | filters, elective + level, API-05, UI catalog |
| FR-02 | PASS | Detail, like, join, cancel, guest return link | web/app/courses/[id]/page.tsx, web/components/Live.tsx, Actions.tsx | like, enrollment, duplicate, flow |
| FR-03 | PASS | Case normalization, transaction, immediate session | api/schemas.py, services.py, auth.py, web/app/actions.ts | register cases, flow |
| FR-04 | PASS | Session, next, expiry and logout | web/lib/session.ts, dal.ts, web/components/Auth.tsx, web/proxy.ts | guest redirects, hostile next, logout and actual one-minute expiry in recovery |
| FR-05 | PASS | Authenticated My Courses, single GraphQL operation | web/app/my-courses/page.tsx, api/graphql_api.py | API-05 N+1, UI mine |
| FR-06 | PASS | Confirmed cancellation with event after commit | api/services.py, main.py, web/components/Actions.tsx | owner, admin, foreign, repeat, WS enrollment.deleted |
| FR-07 | PASS | Immutable slug, validation, CRUD and cascade | api/main.py, services.py, schemas.py, web/components/Admin.tsx | course validation, conflict, cascade, flow |
| FR-08 | PASS | 22 courses, 8 student profiles, 4 logins, 40 clips, partial progress | api/bootstrap.py, seed/tracks.json, seed/sample.mp4, qa/seed_check.py | development bootstrap twice, demo videos, UI mine |

## VID

| ID | Status | Implementation | Main files | Evidence or remaining check |
|---|---|---|---|---|
| VID-01 | PASS | Lesson and completion constraints | api/models.py, alembic/versions/0004_learning.py | migration, check, draft and invalid lessons |
| VID-02 | PASS | Draft, updates, stable order, cascade cleanup | api/services.py, main.py | lesson CRUD, summary shape, progress deletion |
| VID-03 | PASS | Raw stream, byte cap, format and replacement | api/media.py | MP4, WebM, 413, 415, replacement |
| VID-04 | PASS | Protected single range and web streaming | api/media.py, web/app/api/[...path]/route.ts | explicit, suffix, open, 416, missing disk, flow |
| VID-05 | PASS | Idempotent completion and first incomplete lesson | api/services.py | repeated marks, unmark, re-enrollment |
| VID-06 | PASS | Admin order, duration, draft, upload and replace | web/app/admin/courses/[id]/lessons/page.tsx, web/components/Admin.tsx | UI form, flow rejection, upload and edit, API replacement |
| VID-07 | PASS | Player, locks, progress and lesson navigation | web/app/courses/[id], web/components/Player.tsx, Cards.tsx | UI detail, video, mine, flow |

## UI

| ID | Status | Implementation | Main files | Evidence or remaining check |
|---|---|---|---|---|
| UI-01 | NOT VERIFIED | App-wide loading, error with retry, empty and 404 boundaries | web/app/loading.tsx, error.tsx, not-found.tsx, web/components/Cards.tsx | catalog outage and Retry passed, full browser outage walk pending |
| UI-02 | NOT VERIFIED | Labeled forms, local validation and server errors | web/components/Auth.tsx, Admin.tsx, Assistant.tsx | flow invalid file, sign-in, registration, forms. Manual all-field review pending |
| UI-03 | NOT VERIFIED | Responsive grid, mobile controls, focus, alerts and live status | web/app/globals.css, web/components/Nav.tsx, Live.tsx | UI 360 and 1280 passed, Lighthouse and full keyboard audit pending |
| UI-04 | PASS | Strict TypeScript, server-first components, explicit client boundaries | web/tsconfig.json, web/app, web/components | npm ci, lint and production build |
| UI-05 | PASS | Submit-driven suggestions, search, RAG and linked sources | web/app/assistant/page.tsx, web/components/Assistant.tsx | UI results and recovery. All three browser modes exercised |

## API

| ID | Status | Implementation | Main files | Evidence or remaining check |
|---|---|---|---|---|
| API-01 | PASS | REST Problem Details, safe validation and error mapping | api/problem.py, main.py | negative HTTP calls, resilience and DB outage |
| API-02 | PASS | Bounded paging and exposed totals | api/main.py | page 0, size 0 and 101, CORS exposes total |
| API-03 | NOT VERIFIED | Lab 9 chain and migrations 0004–0006 | api/alembic, models.py | clean upgrade and alembic check passed on PostgreSQL 17.4, target 18 pending |
| API-04 | PASS | Domain services shared between REST and GraphQL | api/services.py, main.py, graphql_api.py | source review, matching enrollment and like outcomes |
| API-05 | PASS | Grouped catalog aggregates and batch loaders | api/services.py, graphql_api.py, counter.py | 2 catalog statements and 5 for both 1 and 5 enrollments |
| API-06 | PASS | Foreign keys, checks, unique pairs and indexes | api/db.py, models.py, alembic/versions | schema review, constraints and duplicate tests |

## SEC

| ID | Status | Implementation | Main files | Evidence or remaining check |
|---|---|---|---|---|
| SEC-01 | PASS | Server role and identity gates | api/auth.py, services.py, graphql_api.py, realtime.py, profile_api.py | OpenAPI sweep, GraphQL roles, WS handshake, proof and private PDF access |
| SEC-02 | PASS | Argon2id, 15–128 policy and rotation | api/security.py, schemas.py, profile_api.py, auth.py | password 14, 15, 128, 129, wrong current password, reuse and stale tokens |
| SEC-03 | PASS | Dummy hash and rolling login window | api/security.py, services.py | uniform failure with elapsed times and sixth refusal |
| SEC-04 | PASS | Bound ORM statements and allowlists | api/main.py, services.py, ai.py | injection strings in filters, q and login |
| SEC-05 | PASS | Escaped text and restricted Markdown | web/app/courses/[id]/page.tsx, web/components/Assistant.tsx, Markdown.tsx | SEC-05 escaped text and source review |
| SEC-06 | NOT VERIFIED | Nonce CSP, nosniff, referrer and production HSTS | web/proxy.ts | SEC-06 HTML checks passed, public HSTS pending |
| SEC-07 | PASS | Opaque secure cookie, Origin validation and safe next | web/lib/session.ts, dal.ts, web/app/actions.ts, web/app/api/[...path]/route.ts | CSRF missing and foreign, UI hostile next, flow cookie |
| SEC-08 | PASS | Exact CORS origin without cookies | api/main.py | evil preflight and exposed headers |
| SEC-09 | PASS | Depth, alias, limit and masking extensions | api/graphql_api.py | depth, aliases, 0 and 101, production introspection |
| SEC-10 | NOT VERIFIED | Explicit secret provisioning and ignored .env | .gitignore, .env.example, api/init_keys.py, config.py | missing and empty failures, Git history scan unavailable |
| SEC-11 | NOT VERIFIED | Production bootstrap and documentation lock | api/bootstrap.py, main.py, graphql_api.py | production-mode isolated DB test passed. Public-host check pending |
| SEC-12 | NOT VERIFIED | Masked errors, stdout refusals, no access logs | api/problem.py, auth.py, Dockerfile | local outage and fault injection, container log inspection pending |
| SEC-13 | NOT VERIFIED | Pinned dependencies and audit commands | web/package-lock.json, api/requirements.txt | npm audit DNS failure, pip-audit unavailable |
| SEC-14 | PASS | Authorize before streaming, UUID temp, signature, cleanup | api/media.py, main.py | oversize, forged MIME, filename, failed commit and disconnect |

## RT

| ID | Status | Implementation | Main files | Evidence or remaining check |
|---|---|---|---|---|
| RT-01 | PASS | Post-commit events with exact nonpersonal payloads | api/realtime.py, main.py, graphql_api.py | two-client event checks for five event names |
| RT-02 | PASS | Random 30-second ticket and exact origin | api/realtime.py, web/components/Live.tsx | missing, reused, foreign, valid and source review |
| RT-03 | PASS | Ping, 1 KiB cap, 5 peers per user | api/realtime.py | pong, binary and malformed sends, sixth close |
| RT-04 | PASS | Backoff, reconnect REST refresh and teardown | web/components/Live.tsx | two-window flow and recovery during API restart |

## AI

| ID | Status | Implementation | Main files | Evidence or remaining check |
|---|---|---|---|---|
| AI-01 | NOT VERIFIED | Deterministic mock, optional live SDK | api/config.py, ai.py | mock tests and live missing-key 503 passed, paid call pending |
| AI-02 | PASS | Schema, distinct IDs, eligible courses and retry | api/ai.py, schemas.py | recommendation and enrollment exclusion, malformed replies |
| AI-03 | NOT VERIFIED | File prompt and public data projection | api/prompts/advisor.md, ai.py | mock adversarial text passed, live demonstration pending |
| AI-04 | NOT VERIFIED | Shared budget, deadline, token limit and metadata logs | api/ai.py, services.py | combined 11th refusal, no-key failure. Provider timeout and 429 pending |
| AI-05 | PASS | Hash, model and vector checks, reindex and update | api/reindex.py, ai.py, models.py | 22 indexed, 0 on repeat, updated content and failed-index persistence |
| AI-06 | PASS | Cosine ranking, threshold and limits | api/ai.py, main.py | search order, 1-character q, upper bound, calibration |
| AI-07 | PASS | Retrieval at most four, trusted sources and no-match response | api/ai.py | grounded and no-match RAG |

## DEP

| ID | Status | Implementation | Main files | Evidence or remaining check |
|---|---|---|---|---|
| DEP-01 | NOT VERIFIED | PostgreSQL 18, non-root API and web, readiness checks | docker-compose.yml, api/Dockerfile, web/Dockerfile | Compose configuration valid, engine unavailable |
| DEP-02 | NOT VERIFIED | First launch and persisted installation | docker-compose.yml, api/bootstrap.py, init_keys.py | native seed twice, cold Compose and volume restart pending |
| DEP-03 | NOT VERIFIED | Multi-stage builds and pinned manifests | api/Dockerfile, web/Dockerfile, .dockerignore | source review and npm ci, image users pending |
| DEP-04 | NOT VERIFIED | Service DNS, explicit settings, no DB port | docker-compose.yml, .env.example, api/config.py | config and secret rejection, container networking pending |
| DEP-05 | NOT VERIFIED | Production instructions, HTTPS and persistence plan | docs/DEPLOYMENT.md | no authorized public target |

## FX

| ID | Status | Implementation | Main files | Evidence or remaining check |
|---|---|---|---|---|
| FX-01 | PASS | Favorites, Similar, Resume and Completion Certificate | api/services.py, ai.py, awards.py, profile_api.py, web/app | FX cases, flow and profile.cjs. Instructor approval and team point cap still apply |
| FX-02 | PASS | Owner-scoped APIs, database constraints and UI | api/alembic/versions/0004_learning.py, 0006_profiles_certificates.py, profile_api.py, web/app | negative favorite, similarity limit, position, certificate authorization, duplicate and revocation checks |

## QA

| ID | Status | Implementation | Main files | Evidence or remaining check |
|---|---|---|---|---|
| QA-01 | PASS | Standalone verifier, explicit facts and nonzero failures | check_all.py | 619 checks per successful full run |
| QA-02 | PASS | Random identities, isolated failures, cleanup | check_all.py | two consecutive runs, no demo mutation, 40 media files after cleanup |
| QA-03 | PASS | Deny by default and explicit public set | check_all.py | 53 operations, four GraphQL identities, sockets |
| QA-04 | PASS | HTTP, video, AI, socket and performance cases | check_all.py | two 619/619 executions |
| QA-05 | NOT VERIFIED | PR and main workflow with repeated checks | .github/workflows/ci.yml | no Actions run for this archive |

## DOC

| ID | Status | Implementation | Main files | Evidence or remaining check |
|---|---|---|---|---|
| DOC-01 | NOT VERIFIED | Quick start, accounts and verification | README.md | public URL and repository-specific badge pending |
| DOC-02 | PASS | Feature proposal, diagrams, risks and plan | docs/PROPOSAL.md | document review |
| DOC-03 | PASS | Architecture, ER, permissions, tradeoffs | docs/ARCHITECTURE.md | document review including all six decision topics |
| DOC-04 | PASS | Seven-minute walkthrough and offline evidence | docs/DEMO.md, docs/evidence | script and browser captures, team rehearsal pending |
| DOC-05 | NOT VERIFIED | AI record, role template and OpenAPI route metadata | docs/AI_USE.md, TEAM.md, api/main.py | OpenAPI observed, actual contributors and PR evidence pending |

## GIT

| ID | Status | Implementation | Main files | Evidence or remaining check |
|---|---|---|---|---|
| GIT-01 | NOT VERIFIED | PR template and branch-protection guide | .github/pull_request_template.md, docs/TEAM.md | no reviewed PR history supplied |
| GIT-02 | NOT VERIFIED | Issue template and stage ownership worksheet | .github/ISSUE_TEMPLATE/task.md, docs/TEAM.md | no verified roster, issue board or individual merge history |

## Tutor release audit

The original 70 IDs above are unchanged. The following extensions are tracked separately and do not increase the exam denominator. The cross-check of the extracted specification against this table found 70 unique rows on each side, no omissions and no duplicate IDs.

| Scope | Status | Implementation | Evidence |
|---|---|---|---|
| Ten courses, covers, 30 clips, first-run import | PASS | api/bootstrap.py, seed/tracks.json, seed/clips, web/app/tracks, public/art | qa/seed_check.py, qa/chat.cjs, check_all.py |
| Supplementary HTTPS links, access and publishing | PASS | api/schemas.py, models.py, main.py, components/Admin.tsx, lesson page | link validation, public summary shape, browser edit and player |
| External resource availability and editorial approval | NOT VERIFIED | Curated URL fields | Manual check before public release |
| Private conversations, language selection, context, streaming, Markdown, copy and regeneration | PASS | api/tutor.py, teaching.py, alembic/versions/0005_tutor.py, web/app/chat, components/Tutor.tsx, Markdown.tsx | check_all.py chat_contract and qa/chat.cjs in mock |
| Server-side provider restrictions, no fallback, simulated quota / downstream errors | PASS | api/providers.py, privacy.py, config.py | qa/provider_contract.py and mock authorization tests |
| Inference through real OpenRouter Free, local Ollama and paid OpenAI | NOT VERIFIED | api/providers.py, prompts/tutor.md | No live inference authorized or attempted |
| GitHub issue and review preparation | PASS | docs/ISSUES.md, .github/ISSUE_TEMPLATE, .github/pull_request_template.md | Source review only. GIT-01 and GIT-02 still need actual history. |

## Profile, completion certificate and original catalog

The following rows break down FX-01, FX-02 and the requested profile and image changes. They do not add numbered requirements. PASS below applies to the local stack. The 70-ID summary and deployment limits above remain in force.

| Acceptance criterion | Status | Implementation | Evidence |
|---|---|---|---|
| Account name, private bio, six presets, initials and ownership | PASS | api/profile_api.py, web/app/account, web/components/ProfileCard.tsx | [API checks](evidence/run1.log), [browser](evidence/profile.log) |
| Safe upload, server WebP, invalid input, old image retained on error | PASS | api/avatars.py, models.py, web/app/api/[...path]/route.ts | 413/415/422, metadata removal, 256 px, replacement and access checks |
| Password change, session rotation and CSRF | PASS | api/security.py, auth.py, realtime.py, profile_api.py, web/app/api/[...path]/route.ts | old tokens rejected on REST and GraphQL, sign-in with the new password, missing origin rejected |
| Course and lesson totals, weighted progress and certificates | PASS | api/awards.py, web/app/account | empty enrollment, partial, complete and draft cases, [mobile](evidence/profile-mobile.png) |
| 100% of a nonempty published curriculum, one code per student and course | PASS | api/awards.py, services.py, bootstrap.py, alembic/versions/0006_profiles_certificates.py | parallel completions, re-marking, rejoining, [0005 upgrade and revocation](evidence/upgrade.log) |
| secrets.token_urlsafe(16), server-generated landscape PDF and two private download links | PASS | api/certificate_pdf.py, profile_api.py, web/components/Certificates.tsx, web/app/courses/[id] | [PDF tests](evidence/pdf.log), profile.cjs, foreign PDF 404 |
| Public page shows exactly name, course and date, admin-only revocation | PASS | web/app/certificates/[code], web/app/admin/certificates, api/profile_api.py | public JSON key equality, three fields in anonymous page, 403, 404 and 204 tests |
| QR modules, quiet zone, clickable URL and text match | PASS | api/certificate_pdf.py, qa/verify_pdf.py | [four rendered downloads](evidence/pdf.log) |
| Scan from a separate physical device over public HTTPS | NOT VERIFIED | FRONTEND_ORIGIN in deployed environment | Localhost used for tests |
| 12 distinct 16∶9 WebP replacements, later ten and home hero unchanged | PASS | web/lib/art.ts, web/public/art | [file comparison](evidence/art.log), [browser](evidence/catalog.png) |
