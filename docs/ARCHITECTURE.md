# Architecture and access policy

## From Lab 9 to a single deployment

One Next.js process and one FastAPI process serve one installation. The browser never needs an API bearer token. The Next.js process holds the JWT under a random opaque session ID. The API resolves the user from the verified subject for each authenticated HTTP request. Only public course metadata is returned on guest reads. The one authenticated browser connection directly to FastAPI is the WebSocket.

```mermaid
flowchart TD
    Browser -->|HTTPS and cookie| Next[Next.js App Router]
    Next -->|REST and GraphQL| API[FastAPI]
    Next -->|stream plus Range| API
    Browser -->|WSS ticket| API
    API --> Services[Domain services]
    Services --> DB[(PostgreSQL 18)]
    API --> Files[(Video volume)]
    API --> AI[AI adapter]
    AI --> Mock[Local mock]
    AI --> Live[OpenAI SDK]
    AI --> DB
    API --> Tutor["Tutor and chat history"]
    Tutor --> DB
    Tutor --> Adapter["Server-selected Tutor provider"]
```

Lab 9's metadata naming scheme, ORM relationships, migration chain 0001–0003, token issuer, SQL query counter, Strawberry permissions and per-request loaders remain recognizable. The old public student and enrollment operations now enforce the table below. User-specific paths resolve the student ID via /me. Raw session tokens, direct mutation fetches in the browser, destructive seed SQL and hard-coded student 2 were removed. Public catalog filtering uses client navigation and a fresh Server Component read. The legacy /filter path links to the elective catalog.

## Entity relationships

```mermaid
erDiagram
    INSTALLATION {
        int id PK
        text mode
        boolean tracks_loaded
    }
    STUDENTS ||--o{ CERTIFICATES : earns
    COURSES o|--o{ CERTIFICATES : recognizes
    USERS ||--o{ CHATS : owns
    LESSONS o|--o{ CHATS : contextualizes
    CHATS ||--o{ CHAT_MESSAGES : contains
    USERS o|--o| STUDENTS : "optional unique student_id"
    STUDENTS ||--o{ ENROLLMENTS : owns
    COURSES ||--o{ ENROLLMENTS : restricts
    COURSES ||--o{ LESSONS : publishes
    COURSES ||--o| COURSE_EMBEDDINGS : indexes
    COURSES ||--o{ FAVORITES : appears
    STUDENTS ||--o{ FAVORITES : saves
    STUDENTS ||--o{ LESSON_PROGRESS : completes
    LESSONS ||--o{ LESSON_PROGRESS : tracks
    STUDENTS ||--o{ PLAYBACK : resumes
    LESSONS ||--o{ PLAYBACK : times
    COURSES {
        text id PK
        text title
        int credits
        text level
        boolean is_elective
        int likes
    }
    STUDENTS {
        bigint id PK
        text email UK
        text name
    }
    USERS {
        bigint id PK
        text email UK
        text password_hash
        int token_version
        text admin_name
        text bio
        text avatar
        int avatar_version
        bytea avatar_data
        text role
        bigint student_id FK
    }
    CERTIFICATES {
        text code PK
        bigint student_id FK
        text course_id FK
        text student_name
        text course_title
        timestamptz issued_at
        timestamptz revoked_at
    }
    ENROLLMENTS {
        bigint id PK
        text course_id FK
        bigint student_id FK
        timestamptz enrolled_at
    }
    LESSONS {
        bigint id PK
        text course_id FK
        int position
        text title
        int duration_seconds
        boolean is_preview
        text video_key UK
        text video_type
        bigint video_size
        text_array resources
    }
    CHATS {
        bigint id PK
        bigint owner_id FK
        bigint lesson_id FK
        text title
        int revision
        timestamptz updated_at
    }
    CHAT_MESSAGES {
        bigint id PK
        bigint chat_id FK
        text role
        text content
        timestamptz created_at
    }
    LESSON_PROGRESS {
        bigint student_id PK,FK
        bigint lesson_id PK,FK
        timestamptz completed_at
    }
    PLAYBACK {
        bigint student_id PK,FK
        bigint lesson_id PK,FK
        int position_seconds
        timestamptz updated_at
    }
    FAVORITES {
        bigint student_id PK,FK
        text course_id PK,FK
    }
    COURSE_EMBEDDINGS {
        text course_id PK,FK
        text model
        text content_hash
        real_array embedding
        timestamptz updated_at
    }
```

Both courses and lessons also have a text description capped at 2,000 characters. A singleton installation row records which environment seeded the database. Enrollments use UNIQUE(course_id, student_id) and restrict course deletion. Deleting a course without members cascades to lessons, embeddings and favorites. Lesson deletion cascades to progress and playback. Enrollment cancellation preserves progress. A check on lessons requires all three video columns to be present together or absent together. A new file uses a unique storage key. A lesson change clamps existing positions when the duration decreases. Filter, sort and foreign-key access paths use indexes including leading columns of composite keys.

## REST and socket access

All paths below are on FastAPI. Missing credentials on protected HTTP routes return 401. Insufficient authority returns 403. Unless stated, missing resources return 404 and invalid inputs 422. REST errors use application/problem+json, a type under https://example.com/problems/ and field messages for 422. GET collections that use pages accept page ≥ 1 and page_size 1–100, default 20. Course lesson lists expose the complete ordered curriculum. Catalog and favorites send X-Total-Count.

| Method and path | Access | Success | Other significant outcomes |
|---|---|---|---|
| GET /health | Public | 200 | 503 database unavailable |
| POST /auth/register | Public | 201 and bearer | 409 email-taken, 422 |
| POST /auth/login | Public, OAuth2 form username and password | 200 and bearer | 401 uniform rejection, 429 rate-limited |
| GET /me | Signed in | 200 | 401 |
| GET /account | Current user | 200 profile and counts | No arbitrary ID |
| PUT /account | Current user | 200 name, bio and optional preset | 422 including unknown fields |
| GET /account/avatar | Current user | 200 private WebP | 404 if using initials or preset |
| PUT /account/avatar | Current user, raw body | 200 avatar and version | 413 bytes, 415 corrupt or unsupported, 422 dimensions or animation, 429 limit |
| PUT /account/password | Current user | 204 and invalidate prior sessions | 403 incorrect current value, 422 reuse or invalid value, 429 limit |
| GET /account/certificates | Student owner | 200 history including revoked, optional course_id | 403 for admin |
| GET /admin/certificates | Admin | 200 paged records, X-Total-Count | 403 for student |
| DELETE /certificates/{code} | Admin | 204 idempotent revocation | 403 for student, 404 unknown |
| GET /certificates/{code} | Public with code | 200 studentName, courseTitle, issuedOn | 404 malformed, missing or revoked |
| GET /certificates/{code}/pdf | Student owner | 200 application/pdf attachment | 403 for admin, 404 other student, missing or revoked |
| GET /courses, /courses/{id} | Public | 200 | 422 filters, 404 course-not-found |
| POST /courses/{id}/like | Signed in | 200 | 404 |
| POST /courses | Admin | 201 | 409 course-id-taken, 422 |
| PUT /courses/{id} | Admin | 200 | 404, 422, immutable ID |
| DELETE /courses/{id} | Admin | 204 | 404, 409 course-has-enrollments |
| GET /courses/{id}/lessons | Public summaries, admin sees drafts and file metadata | 200 | 404 |
| POST /courses/{id}/lessons | Admin | 201 draft | 404, 422 |
| GET /lessons/{id} | Enrolled student, admin, signed-in preview | 200 | 404 lesson-not-found |
| PUT /lessons/{id} | Admin | 200 | 404, 422 |
| DELETE /lessons/{id} | Admin | 204 | 404 |
| PUT /lessons/{id}/video | Admin, raw body | 200 | 404, 413 video-too-large, 415 unsupported-video-type |
| GET /lessons/{id}/video | Same as details | 200, 206 | 404 video-not-found or lesson-not-found, 416 |
| PUT /lessons/{id}/progress | Enrolled student | 200 | 404, 422 |
| GET /courses/{id}/progress | Signed in, zeros without enrollment | 200 | 404 |
| POST /enrollments | Owner or admin | 201 | 404 course or student, 409 already-enrolled, 422 |
| DELETE /enrollments/{id} | Owner or admin | 204 | 404 enrollment-not-found |
| GET /enrollments | Admin | 200 | 422 |
| GET /students/{id}, /students/{id}/enrollments | Owner or admin | 200 | 404 student-not-found |
| POST /students | Admin | 201 | 409 email-taken, 422 |
| GET /stats/courses | Public | 200 | Aggregate counts |
| GET /search | Signed in | 200 | 422, 429, 503 ai-unavailable |
| POST /ai/recommend, /ai/ask | Signed in | 200 | 422, 429, 502 ai-bad-response, 503 ai-unavailable |
| POST /ws/ticket | Signed in | 200 | 401 |
| GET /ws via upgrade | Exact Origin and one-use ticket | 101 | 403 or 4401, 1008, 4429 |
| GET /favorites | Student, derived owner | 200 | 401, 403, 422 |
| PUT and DELETE /favorites/{id} | Student, derived owner | 204 | 401, 403, 404 |
| GET /courses/{id}/similar | Public | 200 | 404, 422 limit 1–10 |
| GET and PUT /lessons/{id}/position | Enrolled student, derived owner | 200 | 401, 403, 404, 422 |

GET /lessons/{id}, video and learning operations hide a draft from a signed-in student with 404. Public summaries contain just id, position, title, durationSeconds and isPreview. Admin summaries add hasVideo, videoSize and videoType. The key never leaves the server. Missing lessons and missing video files have distinct codes. Upload permission is checked before the body is consumed.

## GraphQL and application pages

POST /graphql is deliberately outside the REST OpenAPI scan. Its operations are checked separately. No file mutation, IDE, GET or subscription socket is registered.

| Operation | Authorization and result |
|---|---|
| courses, course, Course.enrolledCount | Public, aggregate count |
| Course.lessons, lessonsCount, durationSeconds | Public fields only, even for admin, drafts excluded |
| Course.enrollments | Admin |
| me | Signed in |
| students, enrollments | Admin, limit 1–100 |
| student(id), Student.enrollments | Owner or admin, denied queries raise a GraphQL error |
| Student.email | Owner or admin, nullable field |
| Enrollment.progress | Owner or admin, resume data only for the owner |
| enroll | Owner or admin through can_access_student |
| likeCourse | Signed in |

Business conflicts and missing records in mutations use userErrors with REST slugs. Permission problems use GraphQL errors. MaskErrors hides unexpected exceptions. The schema limits depth to 5, aliases to 10, and disables introspection in production.

The home, about, course catalog and course detail pages are public. /login and /register redirect authenticated users to /my-courses. Account, both enrollment views and assistant require a session. Favorites are student-only. Lesson pages require sign-in, offer enrollment if required and return a 404 for a missing or unrelated lesson. Admin course and lesson tools enforce the admin role in the DAL and API. The web handler at /api/[...path] is an allowlist, with no login, registration or arbitrary proxy target. Auth actions communicate directly with FastAPI on the server.

## Engineering decisions

| Choice | Reason | Alternative considered |
|---|---|---|
| Return 403 consistently for other students’ existing records | Matches the role matrix and simplifies debugging. It discloses the existence of an enrollment, a deliberate tradeoff. Drafts stay hidden. | Conceal every foreign object with 404 |
| Random opaque session ID, JWT held in one Next process | JavaScript and the browser cookie never contain a bearer. A restart ends sessions. | Store a JWT in the cookie, increasing exposure if copied |
| In-memory rolling limits under a lock | Five failed sign-ins per normalized email over 15 minutes and 10 AI requests per user over one minute are straightforward in one process. An attacker can lock out one email or rotate addresses. Another worker doubles capacity and loses shared state. | For a scaled deployment use an atomic Redis window, plus IP and risk-based throttling |
| Thirty-second one-use socket ticket bound to a user and exact Origin | Browser WebSocket handshakes cannot set a custom bearer header. A JWT in a URL can leak to logs and remain useful for its full lifetime. Uvicorn access logging is disabled. | Long-lived URL token or broad cookie-based socket auth |
| Broadcast only after commit in one process | Nothing is sent for a rollback. Dead peers are removed and sends have independent deadlines. With two instances each sees only local sockets. | Redis publish/subscribe or PostgreSQL LISTEN/NOTIFY for fan-out, shared tickets and connection counters before scaling |
| PostgreSQL real[] and exact cosine | Small catalogs fit a linear scan. The vector length, model and content fingerprint prevent stale comparisons. | pgvector and an approximate index when the catalog grows |
| Raw PUT routed outside proxy.ts | Server Actions have a small body limit and proxy buffering can truncate a large upload. The Node handler forwards a stream with duplex half. API counts bytes, checks the signature and writes a UUID temporary file. Rename and DB commit precede old-file cleanup. | Buffered multipart or public static video URLs |
| Single-range response from a private volume | A bounded reader handles explicit, open and suffix ranges, returns 416 for invalid input and keeps the original media type. Multiple API instances with separate disks lose access to other uploads. | Shared persistent filesystem or object storage with authorization for future scale |
| Request-scoped DataLoaders plus grouped SQL | The REST catalog uses count and grouped data queries. GraphQL My Courses uses user, student, enrollments, course batch and progress batch. The number is constant for 1 and 5 records. | Repeated lazy loads |
| Separate installation marker and generated local secrets | Repeated starts preserve changed lessons and prevent accidental conversion of a seeded installation into production. | Fixed credentials in an image or destructive reseeding |

Server Actions use Next.js origin verification against Host or X-Forwarded-Host. Cookie-authenticated mutations in Route Handlers explicitly compare Origin with FRONTEND_ORIGIN, including video uploads. Missing and foreign origins are denied. A trusted proxy must strip spoofed forwarded headers. The proxy supplies a per-request nonce in request and response CSP. React escapes user content, including assistant output. Sessions are HttpOnly, Secure and SameSite=Lax. The return-path parser rejects foreign origins, backslashes, protocol-relative URLs and dangerous encoded separators.

## Retrieval experiment

Mock indexing hashes normalized word counts into 512 signed buckets. A small, explicit vocabulary map groups terms such as browser and frontend. This approximates only known synonyms. Live mode embeds the original text and does not depend on the map. Index input is title, description and level. Use python reindex.py to update missing or stale records. Recommendations exclude enrolled courses before constructing the public context. Structured responses are checked, retried once if invalid and rejected with 502 after a second failure. The provider timeout is 18 seconds per call. Transport failures map to 503. An empty eligible catalog gives 422 with a field explanation.

| Query | Top seeded result | Measured mock cosine |
|---|---|---|
| browser interfaces | modern-frontend | 0.727607 |
| tables queries | databases-postgresql | 0.707107 |
| services endpoints | backend-fastapi | 0.603023 |
| intrusion defense | web-security | 0.208514 |
| arctic penguin migration | No accepted course | Below threshold |

The 22-course recalibration is in [seed.log](evidence/seed.log). Hash collisions now give secondary matches for browser interfaces, including anime-sakuga at 0.242536. The correct top result remains 0.727607. SEARCH_MIN_SCORE=0.12 retains the weaker security match while filtering most unrelated vectors. The server also returns a weak second hit for services endpoints (0.121268). This is a starting point on a small corpus, not a measured live-model threshold. Re-evaluate after model or dataset changes. Similar Courses ranks the other stored vectors without a model call. RAG retrieves at most four above threshold and intersects reported references with server results.

## Libraries, scope and limits

FastAPI and Pydantic handle contracts. email-validator normalizes email and accepts the specified .test QA domain. python-multipart parses the existing OAuth2 form. PyJWT and pwdlib with Argon2id implement Lab 9 sign-in. SQLAlchemy, psycopg, Alembic and Strawberry cover storage and GraphQL. AnyIO writes upload chunks without buffering an entire body. Uvicorn uses its websockets-sansio backend. The official OpenAI client is imported only for live calls. React 19, Next.js 16, Tailwind, Lab 9 UI primitives and Lucide provide the interface. The SVG generator is limited to the existing home banner. The 22 course covers are local WebP files. Pillow processes profile photos. ReportLab and embedded Inter render PDFs and the verification QR locally. Playwright is optional for browser QA. FFmpeg is needed only to regenerate the supplied demo asset.

Email verification, password recovery, MFA, refresh tokens and per-device revocation, one-like-per-user enforcement, billing, email delivery, translations, a mobile app, uploads beyond video and profile photos, transcoding, HLS, CDN and multi-instance deployment are out of scope. The server trusts the declared duration, and signature checks do not guarantee browser codec support. Playback progress is self-reported. The local user map, limiter and ticket store do not survive restart. A hard process crash between filesystem and database changes can require administrative cleanup. Back up the database and media as one unit. No exception to the dependency audit is granted without an actual advisory and review.


## Tutor and additional materials

Revision 0005 is additive. Every chat belongs to a user, including chats belonging to administrators. The optional lesson reference becomes null on lesson deletion. User or chat deletion cascades to its children. Owner and message order use composite indexes. Development seed changes run behind a transaction-scoped advisory lock. A single committed installation flag records the additional seed. Media files created by a failed seed are removed. A crash spanning the filesystem and database still needs reconciliation.

| Operation | Access and effect | Refusals |
|---|---|---|
| GET /chats | Current user's summaries, newest first, with the configured provider name | 401 |
| POST /chats | Current user, title of 1–90 characters, optional lesson ID checked through access_lesson | 401, 403, 404, 409, 422, 429 |
| GET /chats/{id} | Owner only, ordered messages | 401, 404, 422 |
| PUT /chats/{id} | Owner only, rename | 401, 404, 422 |
| DELETE /chats/{id} | Owner only, cascade, 204 | 401, 404, 422 |
| POST /chats/{id}/messages | Owner only, content of 1–2000 characters, language and allowed provider | 401, 403, 404, 409, 422, 429, 503 |
| POST /chats/{id}/regenerate | Same owner, last complete pair required | Same failures, 409 if no pair exists |
| Lesson POST / PUT and GET detail | Admin writes a maximum of five distinct learning URLs. Admin or authorized viewer reads resources. Neither the guest list nor GraphQL summaries expose them. | Original lesson rules and 422 for unsafe URLs |

**Private history.** Ownership comes from the verified JWT subject, never a user ID in JSON. A foreign chat returns 404 even for administrators. The server rechecks current lesson access before each generation and when saving. Previously saved history belongs to its author. Revoking enrollment prevents further private lesson requests. Store at most 100 chats per user and 100 messages per chat. The rolling windows permit 20 creations and 10 generations per user per minute, independently of the original Advisor budget. These counters are local to the single worker.

**Streaming.** Next Route Handlers check the session and exact Origin on mutating requests and stream application/x-ndjson to fetch. Each UTF-8 line carries a delta, done or error field. Initial problems use HTTP Problem Details. After the first bytes, the status is fixed and a terminal error event replaces a second HTTP status. The reader treats a truncated stream as a failure. The backend releases its connection before network I/O. A fresh transaction locks the owned row and compares the revision before appending the question and answer together or replacing the last assistant message. Losing a concurrent race discards the late write. Failed output never replaces a completed answer. Reload a conversation after an ambiguous disconnect. Disable proxy buffering and response compression for this stream.

**Context and safety.** The model sees a fixed system instruction, at most three ranked course records drawn from up to 1000 courses, at most 700 characters of lesson notes and three recent pairs capped at 6000 characters, plus the current question. Ranking uses local topic aliases and token overlap. The selected lesson has priority. No user profile, chat title, JWT, e-mail field, media URL, credentials or enrollment object enters the payload. The privacy filter also screens prior text and catalog fields. This heuristic can produce false positives and miss free-form personal data. History is stored as application text, so use encrypted storage and controlled backups. Markdown uses a restricted React renderer with text escaping, fenced code and internal course links only. No HTML execution or remote image loading. External course materials are never fetched by FastAPI. Check destination content manually before publication.

**Provider boundary.** api/providers.py reads server settings only. An enum and Literal constrain choices. OpenRouter uses exactly openrouter/free with no lists of alternative models. HTTP redirects and retries are disabled. Native Ollama is restricted to configured local hosts and rejects cloud model names. The OpenAI Tutor adapter requires a separate explicit paid flag. The original Advisor uses its own AI_MODE switch. The Tutor caps generation at 1000 tokens, 8000 characters and a 20-second total provider deadline. Slow local models may need preloading. The browser can switch to mock explicitly. It cannot request arbitrary endpoints, models or keys. Provider errors expose only short messages, with a specific quota notice.

## Profile and certificate lifecycle

Revision 0006 adds the private profile columns and the certificate table. /account reads identity from the server session. The account payload accepts a name of 2–120 characters, a bio of at most 280 and an optional preset. Students keep a single source of truth in students.name. Administrators can edit their own display name. The server never accepts role, owner or email as an edit. Origin checks on web mutations and the FastAPI user dependency apply to uploads and password changes too.

A photo is streamed with a 3 MiB byte limit. Pillow verifies and decodes a single JPEG, PNG or WebP frame with 32–4800 pixels per side and at most 12 million pixels. It handles EXIF rotation, center-crops, removes metadata, composites on white and encodes one 256 × 256 quality-84 WebP. The deferred BYTEA column has a 128 KiB database cap. Switching to a preset discards the bytes. A per-user window permits ten upload attempts per minute. No avatar filenames or external URLs are accepted.

Password rotation allows five attempts per 15 minutes per user. The API verifies the previous Argon2id hash, requires a distinct password, locks the row and compares the old hash again before commit. Incrementing token_version rejects all earlier JWTs at the API even if another browser still holds a session cookie. Legacy tokens use version zero. The server discards pending WebSocket tickets and closes the user's live sockets in this single-process deployment. The originating web session is cleared. A forgotten password requires separate recovery procedures.

### Counting and issuance

Only currently enrolled courses contribute to dashboard totals. An active course has remaining work or no published lessons. A completed course has at least one published lesson and all such lessons marked complete. The percentage is floor(100 × completed published lessons / published lessons), with zero for an empty denominator. Drafts, watch time and previews viewed as a guest never grant credit.

`api/awards.py` computes eligibility inside the transaction for completion, re-enrollment or removal of an outstanding lesson. Course row locks serialize changes to the lesson set and progress. Startup also evaluates eligible existing enrollments. Historical completions first qualified during migration use the new issuance date. The database guarantees one row per (student_id, course_id) and a primary-key code generated with `secrets.token_urlsafe(16)`. Conflict handling absorbs simultaneous attempts for the same pair.

The award captures name, course title and UTC date at issue. Later renames, unmarking a lesson, changing the syllabus or cancelling enrollment do not rewrite this record. Deleting a course clears its foreign key, retaining the historical proof. Reusing the slug creates a new course. Deleting the student removes their certificates. A revoked record remains in the unique pair and cannot be reissued. The student can see revoked status. Verification and download both return 404.

The course and profile expose the same owner-only PDF. The API renders a single landscape A4 page on demand. QR and clickable link use FRONTEND_ORIGIN, never the request Host. The three proof values are rendered by /certificates/[code] without a session requirement. Treat the URL as shareable personal information. The page requests no indexing and no referrer. Verification relies on the server record. It does not authenticate a locally edited PDF offline. Compare the displayed name, course and date with the online result.
