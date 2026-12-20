# Issue backlog and review plan

These are review work items for [the team repository](https://github.com/SarkytkaliDias/Course-catalog/issues). Use actual issue and PR links. Record the author and a different reviewer after agreement.

| Proposed issue | IDs | Suggested owner / reviewer | Acceptance evidence |
|---|---|---|---|
| Rehearse an upgrade from the Lab 9 database | API-03, API-06, FR-08 | Data / QA | Backup, migration 0006, 22 courses on a clean seed, repeat preserves file names, verify an existing course edit |
| Test the production container pair and restart behavior | DEP-01–04, QA-05 | Operations / API | Python 3.13, PostgreSQL 18, two healthy boots, restored volumes and clean migration diff |
| Review lesson access and publisher workflow | VID-01–07, SEC-01, SEC-14 | API / web | Real upload, replacement and Range, no draft exposure, no external video copies |
| Review Tutor history and provider safety | SEC-01, SEC-05, SEC-07, AI-01–04 plus Tutor extension | API / security | Cross-user refusal, timeout and quota simulation, no client credentials or model override |
| Exercise keyboard navigation, high zoom and Lighthouse | UI-01–05 | Web / QA | /courses, detail, /login and /chat at both widths, report values and fix focus issues |
| Review evidence and dependency advisories | SEC-10, SEC-12–13, QA-01–05 | Security / operations | Scan the repository and history, attach sanitized audit and test logs, document any exceptions |
| Rehearse the synchronized student journey | FR-01–07, RT-01–04, FX-01–02, API-04–05 | Web / API | Two browser contexts, lesson position, like and enrollment events, SQL counts |
| Verify educational material and language accuracy | DOC-04–05, AI-05–07 | Content / QA | Test learning URLs manually, proofread translations, compare references with lesson goals |
| Prepare and defend the local final release | DOC-01–05, GIT-01–02 | Team lead / independent reviewer | CI badge, actual issue and review links, seven-minute rehearsal; DEP-05 and public-host checks explicitly remain unverified |

Use a board with Backlog, In progress, In review and Done. Pick one reviewable change per branch. For three members combine data and API duties. Rotate review responsibility and keep evidence of actual changes. Never claim generated baseline files as a teammate's previous work. The stage schedule is in PROPOSAL.md. Update TEAM.md only from accepted contributions.

## Created GitHub Issues

- [#1 Frontend UX and accessibility](https://github.com/SarkytkaliDias/Course-catalog/issues/1) — Dias.
- [#2 Final submission and review evidence](https://github.com/SarkytkaliDias/Course-catalog/issues/2) — Dias.
- [#3 Backend security and migrations](https://github.com/SarkytkaliDias/Course-catalog/issues/3) — Yeldar (assignment pending access).
- [#4 Live AI and Tutor reliability](https://github.com/SarkytkaliDias/Course-catalog/issues/4) — Zhanat (assignment pending access).
- [#5 Docker and CI](https://github.com/SarkytkaliDias/Course-catalog/issues/5) — Zhanat (assignment pending access).
