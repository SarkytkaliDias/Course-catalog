# NEXUS Academy · Project proposal

A student should be able to save an interesting course, find a related topic and return to the exact second of a lesson. These three basic features are scoped at one point each under section 5.10. The additional advanced Completion Certificate meets a separate two-point feature definition. The applicable team cap still governs scoring. Approval and contributors must be recorded by the actual team.

| Feature and purpose | Pages | Contract | Access and acceptance |
|---|---|---|---|
| Favorites for a personal shortlist | /courses, /courses/[id], /favorites | GET /favorites, PUT and DELETE /favorites/{id} | Student only. Repeated saves keep a single pair. Another student sees their own list. |
| Similar courses for discovery | /courses/[id] | GET /courses/{id}/similar?limit=4 | Public. Use stored vectors, omit self, reject invalid limits. |
| Resume for interrupted lessons | /my-courses, /courses/[id]/lessons/[lessonId] | GET and PUT /lessons/{id}/position, Enrollment.progress | Enrolled owner only for personal position. Reject time past duration. Save on pause and at 15-second intervals. |
| Completion Certificate for verifiable achievement | /account, /courses/[id], /certificates/[code], /admin/certificates | GET /account/certificates, GET /certificates/{code} and /pdf, GET /admin/certificates, DELETE /certificates/{code} | One code per student and course, server PDF at 100%, owner-only download, three public fields, permanent admin revocation. Test cross-owner, duplicate, revoked and concurrent completion. |

### Data and delivery

```mermaid
erDiagram
    STUDENTS ||--o{ ENROLLMENTS : joins
    COURSES ||--o{ ENROLLMENTS : includes
    COURSES ||--o{ LESSONS : contains
    LESSONS ||--o{ LESSON_PROGRESS : tracked
    STUDENTS ||--o{ LESSON_PROGRESS : completes
    STUDENTS ||--o{ CERTIFICATES : earns
    COURSES o|--o{ CERTIFICATES : recognizes
    COURSES ||--o| COURSE_EMBEDDINGS : indexed
    COURSES ||--o{ FAVORITES : saved
    STUDENTS ||--o{ FAVORITES : selects
    STUDENTS ||--o{ PLAYBACK : resumes
    LESSONS ||--o{ PLAYBACK : timed
```

```mermaid
flowchart TD
    B[Browser] -->|cookie| N[Next.js]
    N -->|Bearer| A[FastAPI]
    B -->|ticket| A
    A --> P[(PostgreSQL)]
    A --> V[(Videos)]
    A --> M[Local mock or OpenAI]
```

### Proposed work by role

| Week | Frontend | Backend | Data and security | DevOps and AI |
|---|---|---|---|---|
| 10 | Session and catalog | REST and GraphQL rules | Registration and limits | Matrix checker |
| 11 | Admin tools | Video upload | Lesson migration | Compose and CI |
| 12 | Player and counters | WebSocket, Range | Progress, FX schema | Checkpoint tests |
| 13 | Assistant and saves | Favorites and resume | Owner tests | Recommendations |
| 14 | Accessibility and discovery | Finalize FX routes | Review uploads | Search, RAG, audits and freeze |
| 15 | Demo rehearsal | Code review | Production checks | HTTPS and backups |

Main risks include private progress leakage, unstable generated output, a truncated upload and lost data after restart. Resolve identity from the token, validate structured answers, stream outside the Next proxy and verify persistent volumes over two launches. A three-person team shares the data role between the frontend and backend owners.
