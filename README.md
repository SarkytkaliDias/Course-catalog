# NEXUS Academy · Course Catalog

[![NEXUS CI](https://github.com/SarkytkaliDias/Course-catalog/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/SarkytkaliDias/Course-catalog/actions/workflows/ci.yml)

NEXUS Academy brings together computing and creative technology courses on the Lab 9 Next.js and FastAPI foundation. Students watch protected lessons, save courses, resume playback and ask a multilingual tutor about a lesson. Administrators manage the catalog, draft lessons, uploads and supplementary links.

[Инструкция запуска и обновления на русском](docs/START_RU.md) · [Test report](docs/TEST_REPORT.md) · [Requirements](docs/REQUIREMENTS.md)

![Student dashboard with a completed course and certificate](docs/evidence/profile.png)

[Mobile profile](docs/evidence/profile-mobile.png) · [PDF preview](docs/evidence/certificate.png) · [Public proof](docs/evidence/verification.png) · [Course catalog](docs/evidence/catalog.png) · [NEXUS AI Tutor](docs/evidence/tutor.png)

[Collection](docs/evidence/tracks.png) · [Course](docs/evidence/sakuga.png) · [Protected player](docs/evidence/materials.png) · [Mobile Tutor](docs/evidence/tutor-mobile.png) · [Code example](docs/evidence/code.png)

**University final project · Advanced Web Technology · IITU**

| Team member | Defense responsibility |
|---|---|
| Sarkytkali Dias (Саркыткали Диас) | Frontend, BFF and user experience |
| Sissingali Yeldar (Сисингали Елдар) | Backend, PostgreSQL and security |
| Koldas Zhanat (Колдас Жанат) | AI, Docker, QA and CI |

See [team responsibilities and contribution evidence](docs/TEAM.md). Defense roles are not a claim of past individual authorship.

**Submission mode: local Docker demonstration.** No public hosting is planned for this submission. DEP-05 and public-host-only checks remain unverified; the rubric assigns 2 points to the public address. The badge links to the actual CI workflow, but only a successful run proves CI passed. [Historical test reports](docs/TEST_REPORT.md) record two 619/619 local runs in a different environment. See [submission checklist](docs/SUBMISSION.md) for outstanding work. Never use demo accounts on a public site.

## Highlights

- 22 courses, 40 playable demo lessons, creative and computing tracks.
- Enrollment, favorites, progress, playback resume, profile and QR-verifiable PDF certificates.
- Administrative CRUD, protected file upload and HTTP Range playback.
- REST and GraphQL sharing a FastAPI/SQLAlchemy service layer.
- JWT, Argon2id, server-side permissions, Next.js BFF and WebSocket updates.
- AI recommendations, semantic search, grounded answers and multilingual AI Tutor.
- Docker Compose, PostgreSQL 18, Alembic, automated verification and GitHub Actions.

## Architecture

```mermaid
flowchart LR
  Browser -->|HTTP or HTTPS| Web[Next.js BFF :3000]
  Web -->|REST / GraphQL / Bearer| API[FastAPI :8000]
  Browser -->|One-time ticket WebSocket| API
  API --> DB[(PostgreSQL 18)]
  API --> Video[(Video volume)]
  API --> AI[Optional AI providers]
```

See [Architecture](docs/ARCHITECTURE.md) for the ER diagram, permissions and tradeoffs.

## Start

Install Docker with Compose v2 and Linux containers. Free ports 3000 and 8000. Run the following in a POSIX shell after the final-release pull request has been reviewed and merged. The first line also enters the clone.

```sh
git clone https://github.com/SarkytkaliDias/Course-catalog.git course-catalog-team && cd course-catalog-team
cp .env.example .env
docker compose up --build
```

**Windows PowerShell (from the ZIP or cloned repository)** — open `course-catalog-team` in PowerShell, run `Copy-Item .env.example .env` and `docker compose up --build --wait`. With older Compose, omit `--wait` and leave the foreground terminal open. Wait for the web health check. Use [NEXUS](http://localhost:3000), [API documentation](http://localhost:8000/docs), [health](http://localhost:8000/health) and POST [GraphQL](http://localhost:8000/graphql). Use localhost consistently so that the secure cookie and the exact Origin check work. The GraphQL endpoint accepts JSON POST only.

First start needs registry access. Compose builds the API and web images, initializes credentials, starts PostgreSQL 18, migrates, seeds the local database and indexes the catalog. No OpenAI account is needed. The seed contains 22 courses, eight student profiles, 40 playable lessons and 13 previews. The original ten lessons reuse the eight-second sample. Each new lesson has its own silent 18-second concept and exercise video. These are short demonstration lessons. Longer instructor recordings can replace them in Admin.

**Existing installation** — Back up the PostgreSQL database, signing and database credentials, and the video volume together. Preserve your private .env and Compose project name. Add the new Tutor variables from .env.example without replacing existing values. Run `docker compose up --build --wait` and `docker compose exec -T api alembic check`. Revision 0006 extends users and adds completion certificates. The API boot process awards already completed, currently enrolled courses once. The previous revision 0005 adds chats, messages, the lesson resources column and a development seed marker. The extension skips existing course IDs. A later restart respects manual edits and deletions. Production never seeds this collection. Roll back from a matched database and media backup if needed.

### Profile and completion certificates

Open [My account](http://localhost:3000/account) after signing in. Select **Edit profile** to change the name used for future certificates and write a short bio. Select the camera for initials, six illustrations or a JPEG, PNG or WebP photo up to 3 MiB and 12 MP. The server stores one private 256 × 256 WebP. Use **Change password** with the current password and a different 15–128 character password. Sign in again on each device.

The dashboard counts lessons in current enrollments. Mark every published lesson of an enrolled course as completed to earn a certificate. **Download PDF** appears both on the course page and in the profile. Each PDF includes an online verification link and QR code. Anyone with that link can see the student name, course and date. Share it deliberately. The PDF download requires the issuing student's session.

Administrators can open [Issued certificates](http://localhost:3000/admin/certificates) from **Manage courses**. Revocation is permanent. Repeating completion or restarting the service cannot bypass it. Existing PDF copies remain on disk, so always check the online proof.

**QR address** — The API builds links from `FRONTEND_ORIGIN`. Localhost is suitable for tests on the same computer. For scanning from another device, configure the actual reachable HTTPS frontend origin and rebuild before downloading. A previously saved PDF retains its original address.

The twelve original course cards use local 16∶9 WebP photographs generated for this project. Their course IDs and the ten later illustrations are unchanged.

### Explore the collection

Open [Tracks](http://localhost:3000/tracks) for animation, design, filmmaking, games, development, AI and security. The [full catalog](http://localhost:3000/courses) retains pagination and filters. Open Anime Animation & Sakuga, sign in, watch the first preview and choose **Ask AI Tutor**. Only enrolled students can watch the other lessons. Admin can edit the lesson and paste up to five approved HTTPS links, one per line. Use clean links, e.g. `https://www.youtube.com/channel/UCkIccKaHDGA8lYVmUerLhag`. Remove share tracking parameters. The allowlist in api/schemas.py includes Vimeo, MDN, Godot, MIT OpenCourseWare and other learning sites. Links open on the original site in a separate tab. They neither publish a draft nor replace an uploaded video.

### Local-only sign-in

| Email | Password | Starting point |
|---|---|---|
| admin@example.com | nexus-local-admin | Manage courses and lesson files |
| aigerim@example.com | nexus-local-class | Modern Frontend at 25%, lesson two at 00:03 |
| daniyar@example.com | nexus-local-class | Frontend, Backend and AI |
| asel@example.com | nexus-local-class | AI, ready to preview another course |

The three lab students and five additional profiles are fixtures. Passwords in this table are public teaching values. Sessions expire after 15 minutes. For an expiry demo set `ACCESS_TOKEN_MINUTES=1`, recreate the API, sign in again, wait one minute and open a protected page.

### Secrets and state

The explicit local value `generate-local` requests random generation. It is never used as a signing key. The one-shot `init` service creates a signing value and database password from 48 random bytes each, only in development. They persist in separate private volumes. The API resolves them before validating its required settings. Missing or empty SECRET_KEY stops Compose. Running the API directly requires a real secret of 32 or more characters. Production disallows this sentinel. The web service receives no database, signing or OpenAI keys.

`docker compose down` keeps the database, credentials and videos. Restart with `docker compose up --wait`. **Destructive reset on a disposable local project only** — `docker compose down -v` removes all four volumes, including uploaded videos and student data. The next launch creates fresh data. To inspect, run `docker compose ps`, `docker compose logs api` and `docker compose exec api ls -l /data/videos`. The init job should have exited successfully.

## Verify on a local development stack

Use a separate Python 3.13 environment on the host. The two verifier dependencies are independent from the API requirements.

```sh
python -m pip install httpx==0.28.1 websockets==17.4
docker compose exec -T api alembic check
python check_all.py
python check_all.py
```

The checker exits nonzero on any mismatch. It generates unique users, courses and in-memory video fixtures. It removes its enrollments, lessons, files and courses. Synthetic user accounts remain because the contract has no account-deletion operation. Use a disposable database. Host defaults are API_URL=http://localhost:8000 and WEB_URL=http://localhost:3000. Do not source the Compose .env into your shell. The internal service name `api` is not a host address. Pass the same MAX_VIDEO_MB to both the checker and the API if changed. Use the mock mode. See [test evidence](docs/TEST_REPORT.md) for UI tests and the full commands.

## NEXUS AI Tutor

[Chat](http://localhost:3000/chat) and [Catalog Assistant](http://localhost:3000/assistant) have independent settings. The default offline Tutor shows deterministic examples in English, Russian and Kazakh. Use the language selector to override automatic detection. Send with Enter, insert a line with Shift+Enter, and use the history icon on mobile. New chat creates a record at the first send. **Regenerate** replaces only the latest answer. Deleting a chat deletes its message history.

| Server selection in .env | Additional settings | Behavior |
|---|---|---|
| `TUTOR_PROVIDER=mock` | None | No external calls. Limited, scripted teaching examples |
| `TUTOR_PROVIDER=openrouter` | `OPENROUTER_API_KEY` and `OPENROUTER_MODEL=openrouter/free` | Recommended cloud setting. The only accepted OpenRouter model is [openrouter/free](https://openrouter.ai/openrouter/free) |
| `TUTOR_PROVIDER=ollama` | `OLLAMA_BASE_URL=http://host.docker.internal:11434`, `OLLAMA_MODEL=qwen3:4b` | On a host with Ollama, run `ollama pull qwen3:4b` and start the local server. Use a model installed locally. Native API runs can use http://127.0.0.1:11434 |
| `TUTOR_PROVIDER=openai` | `TUTOR_ALLOW_PAID=true`, `OPENAI_API_KEY`, `OPENAI_MODEL` | Optional paid path requiring deliberate server opt-in and browser selection |

For Free, set these in your **private** .env and paste your own newly issued key after the empty assignment.

```dotenv
AI_MODE=mock
TUTOR_PROVIDER=openrouter
OPENROUTER_MODEL=openrouter/free
OPENROUTER_API_KEY=
TUTOR_ALLOW_PAID=false
```

Run `docker compose up -d --force-recreate --no-deps api` on a running stack. Reload /chat. The selectable options are mock and the server-approved provider. No key goes into a web build or browser request. An exhausted quota ends the attempt and shows a message. No automatic fallback or paid retry exists. For local use ensure the Ollama address is reachable from the API container. On Linux you may need an explicit host-gateway mapping or an internal service named ollama. Keep the model server private.

Cloud inference sends the question, limited recent exchanges, selected course summaries and authorized lesson notes. Keep personal data and credentials out of chat. Common sensitive patterns are blocked, but arbitrary personal details cannot be reliably detected. The service stores history in PostgreSQL until a user deletes it. Read [architecture](docs/ARCHITECTURE.md) for limits and failure behavior.

## Catalog AI and deployment

Default search is deterministic. For live operation configure AI_MODE=live, the server-only OPENAI_API_KEY, OPENAI_MODEL and OPENAI_EMBEDDING_MODEL, recreate the containers and run `docker compose exec api python reindex.py`. Rerun after changing dimensions or restoring a missing key. Live operation can incur charges. A missing key leaves the catalog operational and returns 503 from AI routes. New courses remain saved on an indexing failure.

**Public HTTPS deployment** — deliberately not performed for this local submission. [DEPLOYMENT](docs/DEPLOYMENT.md) preserves the production runbook. CI status, review history and remaining requirements are verified separately; no public URL is claimed.

## Project guide

| Need | Document |
|---|---|
| Find each numbered requirement and evidence | [REQUIREMENTS](docs/REQUIREMENTS.md) |
| Explain data flow, trust boundaries and tradeoffs | [ARCHITECTURE](docs/ARCHITECTURE.md) |
| Plan weeks 10–15 and feature scope | [PROPOSAL](docs/PROPOSAL.md) |
| Rehearse the 7 + 5 + 8 minute defense | [DEMO](docs/DEMO.md) |
| Review AI assistance and fill in real team evidence | [AI_USE](docs/AI_USE.md) · [TEAM](docs/TEAM.md) |
| Prepare issues and reviewed changes | [Backlog](docs/ISSUES.md) |
| Prepare locally in Russian | [Памятка](docs/START_RU.md) |
| Final submission without hosting | [SUBMISSION](docs/SUBMISSION.md) |

Lab 9 continuity includes the original migration chain through 0003, metadata naming, issuer and access-token validation, SQL instrumentation, Strawberry loaders, App Router, shadcn-style UI primitives, /filter as a catalog shortcut, and an authenticated /my-courses-rest view. Legacy helpers with fixed IDs or destructive TRUNCATE statements are superseded by bootstrap.py and check_all.py.
