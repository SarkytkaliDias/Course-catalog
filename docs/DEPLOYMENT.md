# Production runbook

No deployment is claimed. The target here is a Linux host with Docker Compose v2, a persistent disk, two DNS names under team control and a TLS reverse proxy. Only expose the proxy to the public network. The names below are examples under the reserved .example domain.

1. Start with a separate project, e.g. `docker compose -p academy-prod ...`. Keep volumes on a persistent disk and restrict Docker access. Do not promote a development database. The installation marker prevents mode changes on the same database.
2. Store configuration on the server outside Git with owner-only read permissions. Set ENV=production, GRAPHQL_INTROSPECTION=false, FRONTEND_ORIGIN=https://learn.example, NEXT_PUBLIC_WS_URL=wss://api.learn.example/ws, API_URL=http://api:8000. Use the real DNS names without a trailing slash. Rebuild when changing the WebSocket URL.
3. Set a random SECRET_KEY of at least 32 characters, POSTGRES_PASSWORD of at least 20 characters, and DATABASE_URL of the form `postgresql+psycopg://nexus:<URL-encoded-password>@db:5432/nexus`. Use a password manager and independent secrets. Set ADMIN_EMAIL and a unique ADMIN_PASSWORD (15–128 characters). Bootstrap creates only this account on a fresh database. The production catalog starts empty. Publish real courses through the admin UI. Credentials for an existing administrator are never reset by a restart.
4. Set AI_MODE=mock initially. For live usage configure the provider key and models in the API environment and run reindex.py. Do not send model inputs to analytics. Budget the cost of each live reindex.
5. Bind API and web ports to loopback on the host, for example by changing the two Compose port mappings to `127.0.0.1:8000:8000` and `127.0.0.1:3000:3000` in the deployment copy. Never publish the PostgreSQL port. Allow only 80 and 443 publicly, plus restricted systems administration. Configure a reverse proxy such as Caddy on the host.

```caddyfile
learn.example {
    request_body {
        max_size 60MB
    }
    reverse_proxy 127.0.0.1:3000
}
api.learn.example {
    request_body {
        max_size 60MB
    }
    reverse_proxy 127.0.0.1:8000
}
```

6. Do not log request URLs containing WebSocket tickets or search terms. Pass the Host, Origin, Range, Content-Range and Upgrade headers. Use streaming, permit a body larger than the configured 50 MiB (52,428,800 bytes), and set any upstream timeouts above the slowest expected upload. Terminate TLS for both hosts. Check certificate renewal. Enable HTTPS-only traffic, verify HSTS and use an exact, trusted origin.
7. Run `docker compose -p academy-prod config -q` and `docker compose -p academy-prod up --build --wait`. Check GET /health, verify /docs, /redoc and /openapi.json give 404, test GraphQL introspection refusal, verify the public demo credentials fail and verify the real administrator can sign in. Test a private 206 seek, two signed-in windows, an upload larger than 10 MiB and a service restart. Confirm that accounts and files persist. Record real URLs in the README and replace the badge placeholder.
8. Take a consistent backup of the database and the videos together before a release. Protect credential volumes and secrets separately. Rehearse restore in a new project. Roll back by restoring a matching image, DB and video snapshot. Changing existing credential files without synchronizing the database will break access. To rotate, stop writes, change the database password through an authenticated administrator, update the secret store and replace the corresponding protected volume file in a maintenance job, then redeploy. Rotate signing material separately and invalidate web sessions. The init job rejects mismatched persisted values.

Do not run check_all.py on production. It creates test records, needs development OpenAPI, expects mock AI and uses public demo logins. Use the isolated CI stack for destructive reset and failure drills.

## Tutor production additions

- Keep TUTOR_PROVIDER=mock and TUTOR_ALLOW_PAID=false until the data processor, quota and key policy are approved. Only the API service receives provider secrets. Rotate any value that was pasted in a conversation or a ticket.
- Back up DB, video and credential volumes before upgrading to 0006. Run migrations once and check that installation.mode is production. The production database has no automatic teaching fixtures.
- Preserve streaming for /api/chats/*, avoid response buffering and compression, and allow at least the upstream response deadline. Disable request-body logging. Set ingress limits for JSON while preserving the larger streaming video allowance.
- Check an owned conversation and reject access from a second account. Verify that neither HTML nor browser storage contains bearer credentials. Agree on a retention policy, encrypted backups and deletion procedures. A hosted model may have separate retention terms.

## Certificate links and profile data

Use the externally reachable HTTPS web origin as FRONTEND_ORIGIN. Verify a disposable certificate from a second device. Keep old verification URLs reachable if the public host changes. Disable caching and redact the full certificate path from reverse proxy logs. A certificate link discloses the name, course and date. Protect backups because PostgreSQL now also holds cropped avatar images, bios and award snapshots. Include these in deletion and retention procedures. Test restore on a private network. For an upgrade, keep the Compose project name, secrets and mounted data. Run Alembic and bootstrap in that order. Downgrading 0006 destroys certificates and profile settings. Prefer restoring a consistent pre-upgrade backup.
