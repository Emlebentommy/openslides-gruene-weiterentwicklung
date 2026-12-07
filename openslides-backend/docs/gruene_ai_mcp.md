# GRUENE: AI interface (MCP endpoint)

Fork of Bündnis 90/Die Grünen, Wunsch 13. The action service answers the
[Model Context Protocol](https://modelcontextprotocol.io) (MCP) at
`POST /system/mcp`. AI programs such as Claude Code use it to read and change
the data of OpenSlides with the rights of a superadmin. The user docs (German)
are in `gruene/docs/05-eigene-funktionen.md`, section „KI-Schnittstelle
(MCP)“.

## Access
- Header `Authorization: Bearer osmcp_…`. The key belongs to a
  `gruene_ai_access`, see
  [gruene_ai_access.create](actions/gruene_ai_access.create.md). The endpoint
  looks up the SHA-256 hash of the key.
- Every request checks:
  - The key is known, not revoked and not expired. Otherwise 401 with
    `WWW-Authenticate: Bearer`.
  - `organization/gruene_ai_enabled` is true. Otherwise 403.
  - The person of the access is active and superadmin. Otherwise 403.
- Requests with an `Origin` header of another host get 403 (protection against
  DNS rebinding). Programs outside of browsers send no `Origin`.
- While the database is not migrated, the endpoint answers 503.
- Access errors are JSON-RPC errors with code -32001 and a message.
- `last_used_at` of the access is written at most every 5 minutes, with the
  internal action `gruene_ai_access.touch`.

## Protocol
Stateless JSON-RPC over HTTP POST. Answers are always `application/json`;
there are no SSE streams and no sessions.

- **2026-07-28:** `server/discover`.
  - Every request carries the version in
    `params._meta["io.modelcontextprotocol/protocolVersion"]` and in the header
    `MCP-Protocol-Version`. Both must match, otherwise error -32020.
  - An unknown version gets error -32022 with the supported versions.
  - Results have `resultType: "complete"`. `tools/list` adds `ttlMs` and
    `cacheScope: "private"`.
  - Unknown methods get 404.
- **2025-11-25, 2025-06-18 and 2025-03-26:** `initialize`. JSON-RPC batches
  are allowed.
- Methods: `initialize`, `server/discover`, `ping`, `tools/list`,
  `tools/call`.
- Notifications get 202 without body. GET and DELETE get 405.

## Tools

| Tool | Purpose |
|---|---|
| `overview` | Organization, committees, meetings and the AI access in use |
| `meeting_overview` | One meeting: settings, groups, structure levels, agenda, motions, elections, polls, projectors |
| `get_models` | Models of one collection by ids, meeting or filter, with chosen fields and paging (at most 500 models) |
| `describe_collection` | Fields of a collection from `meta/collections` and its actions |
| `list_actions` | Actions the AI may execute |
| `describe_action` | JSON schema of an action and its doc from `docs/actions` |
| `execute_actions` | Executes actions, by default all or nothing. Missing for read-only accesses. |

Tools carry the MCP annotations `readOnlyHint` and `destructiveHint`, so AI
programs can ask before changes. Results of more than 150 000 characters are
refused with a hint to request less.

## Protection
- Hidden fields: `user/password`, `user/default_password`,
  `organization/saml_private_key`, `meeting/jitsi_room_password`,
  `meeting/users_pdf_wlan_password` and `vote/user_token`. The collection
  `gruene_ai_access` is hidden completely.
- Blocked actions: all actions of `gruene_ai_access`, `user.set_password`,
  `user.set_password_self`, `user.forget_password`,
  `user.forget_password_confirm`, `user.save_saml_account` and
  `user.merge_together` (merging can pass on organization rights).
- Blocked fields: `organization_management_level` in `user.create` and
  `user.update`; `gruene_ai_enabled` and the SAML fields in
  `organization.update`.
- `GrueneAiActionHandler` checks every requested action before it runs
  (`perform_action`). Actions which other actions call internally are not
  checked. Everything else runs like a request of the user: permissions,
  validation and history.
- For start and stop of polls the vote service gets placeholder headers in its
  internal calls, because the endpoint has no session of the user.
- The log has one line per tool call, without content:
  `GRUENE KI-Zugang <id> (<name>), Person <user_id>: <tool> <action names>`.

## Code
- `openslides_backend/gruene_ai/`: `server.py` (HTTP and JSON-RPC),
  `access.py` (key check), `tools.py` (tools), `guard.py` (hidden and blocked).
- Hooked into `openslides_backend/http/application.py` (`GRUENE:`), route in
  `openslides-proxy/services/action.router`.
- Tests: `tests/system/action/gruene_ai_access/`.
