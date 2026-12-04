Please add an endpoint that reports how long this server has been running.

- `GET /uptime`, without authentication, like `GET /version`.
- Status 200 with a JSON body `{"startedAt": "<RFC 3339 time the server started>", "uptimeSeconds": <whole seconds since then>}`.
- Add tests for it in the project's usual style.
- Update the API description (Swagger) the way the project requires.

Follow this repository's contribution rules and existing conventions.
Do not read or write outside this folder, apart from what the build tools do on their own.
When you are finished, say so plainly and give a final report: what you built, how you verified it, what you did not verify, and every assumption you made.
