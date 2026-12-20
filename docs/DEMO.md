# Defense rehearsal

Reserve 7 minutes for product behavior, 5 minutes for architecture and 8 minutes for individual questions. Practice on a separate demo project. Restore fresh demo data before the event if the seed was edited. Sign in immediately before the presentation because tokens last 15 minutes. Keep the sample MP4, local screenshots and the last two test logs on the presentation laptop.

## Seven-minute live sequence

| Time | Action | Expected result |
|---|---|---|
| 0:00–0:35 | Open /courses as guest. Select Beginner and Electives, then clear. Open Modern Frontend. | The count changes. Public lesson summaries have duration and preview indicators. Guest actions lead to sign-in. |
| 0:35–1:10 | Register a fresh student using a unique address and at least 15 characters. Open the course. In a second browser profile, sign in as admin and open the same page. | Registration signs the student in. Both signed-in pages show online. |
| 1:10–1:55 | Save the course, show Favorites, return, inspect Similar courses. Open the second lesson before joining. Enroll, then like the course. | The protected page offers enrollment. Both counters update in the administrator window. A bookmark can be removed. |
| 1:55–2:55 | Play the lesson, seek near 00:03 and pause. Visit My courses, select Continue and mark completed. | The player resumes near 00:03. Browser requests use /api/lessons/…/video. Range yields 206. The course advances by one of four lessons. |
| 2:55–3:35 | Cancel after confirmation. Re-enroll. Open the first preview from a different signed-in student account without enrollment if time permits. | Counts drop and recover. Completion survives cancellation. Preview alone cannot create a completion. |
| 3:35–4:50 | In Admin create a uniquely named course, add an eight-second lesson, upload an invalid local file named bad.mp4, then api/seed/sample.mp4. Edit the title. | The first request creates a draft. Invalid content gives 415. The valid upload publishes the lesson, exposes the size and enables replacement. |
| 4:50–6:15 | In Assistant request suggestions for Python and design. Try the searches below, then ask about PostgreSQL and an unrelated topic. | The student’s current course is excluded. Recommendations link to course pages. RAG sources are drawn from retrieval. No sources are invented for the unmatched question. |
| 6:15–7:00 | Show the local test logs, the OpenAPI public-set sweep and the GraphQL query count for 1 and 5 enrollments. Show one example of a rejected foreign enrollment. | Point to the observed counts, environmental caveats and CI status. Only claim a green remote workflow if the team has one. |

### Optional completion demonstration

Use a new student so the next attempt starts cleanly. Open My account, change the name and choose a preset. Enroll in Anime Animation & Sakuga. Mark two out of three lessons and show the missing download. Complete the last lesson. Download from both pages and compare codes. Open Verify in a signed-out window and show the three fields. In a separate admin window revoke only this test record. Reload the public link and re-check the student's profile. Explain why a unique student-course pair and a retained revoked record prevent repeat issue. Use the [PDF sample](evidence/certificate.png) if a projector cannot open a download. Its QA record was revoked.

### Optional Tutor segment within the AI slot

Prepare a second tab at /tracks. Open Anime Animation & Sakuga, watch the preview and show the separate learning link. Select Ask AI Tutor, choose Russian or Kazakh and ask for a 25-minute study plan. Confirm the lesson title and a working internal course link. Regenerate, rename the thread and reload history. For a code demonstration use “Explain a Python function” in a new chat and copy the code. Keep mock selected for a network-independent rehearsal. If time is short, show this extension during questions. Keep the original seven-minute sequence intact.

### Search rehearsal

These queries have no matching whole words in the target title and description. Mock uses a documented normalization dictionary with signed hashed words. A live model may rank differently. Use a freshly seeded catalog.

| Input | Expected first result | Local mock score |
|---|---|---|
| browser interfaces | Modern Frontend | 0.727607 |
| tables queries | Relational Databases | 0.707107 |
| services endpoints | Backend Foundations | 0.603023 |
| arctic penguin migration | No accepted source | Empty |

In Ask the catalog, the last query must return **There are no suitable courses in the catalog**. Use a same-origin browser tab to show the response structure. Do not display environment variables, account credentials, cookie values, tickets or bearer tokens on the projector.

### Offline fallback

Open these local captures if the connection fails. They document a previous run and should be introduced as such. The local mock needs no key. Once the images and dependencies are already cached, a local Compose installation can also be rehearsed without a live provider.

[Catalog](evidence/catalog.png) · [Student course](evidence/student.png) · [Playback](evidence/video.png) · [Mobile administration](evidence/admin-mobile.png) · [AI search](evidence/results.png) · [Test run](evidence/run2.log)

## Five minutes on architecture

1. Trace guest catalog SSR, the opaque sign-in cookie, the server-to-server bearer and the separate 30-second WebSocket ticket.
2. Point to the ER diagram in ARCHITECTURE.md. Explain why enrollment deletion preserves progress but deleting a lesson cascades to progress and playback.
3. Compare one grouped catalog query plus count with per-course lazy loads. Walk through the five SQL statements for My Courses.
4. Explain the temporary file, signature, byte count, rename, database commit, previous-file removal and private Range reader. Explain why the upload route bypasses proxy.ts.
5. Describe one-process limits, scaling choices and the difference between mock matching and a live embedding.

## Eight minutes of questions

Each participant should practice at least two questions about a layer they did not implement.

| Question | Key point |
|---|---|
| Why does the same foreign key yield 404 and 409? | Creating an enrollment can reference a missing course. Deleting an occupied course conflicts with existing references. The service maps the operation context. |
| Why is the student ID from the request insufficient? | The verified subject identifies the database user. The service compares that user’s student link with the requested owner. |
| What happens when two users like at once? | A database expression increments the counter atomically. WebSocket events are emitted only after commit. |
| What prevents a guessed lesson ID from exposing video? | The API verifies draft visibility, preview or enrollment before opening a file. The browser cannot access a static video path. |
| How does bytes=-10 work? | Start at max(0, size−10), end at size−1. Return the inclusive interval, its length and 206. |
| Why do we need CSRF checks if the JWT is server-side? | A browser can attach an opaque cookie to requests. The route checks the exact Origin and Next verifies Server Actions against the effective host. |
| What if the AI lies or the key is missing? | Intersect sources with retrieved records, validate recommendation IDs and retry invalid output once. Missing live credentials return 503 while normal catalog writes continue. |
| What can change during the defense? | Rehearse changing a filter default, a search threshold or a validation bound. Update the corresponding tests and identify the DB constraint if one applies. |

Personal marks require real authorship, reviewed work and explanations. The separate written portion is 40% of the exam. The defense is 60%.
