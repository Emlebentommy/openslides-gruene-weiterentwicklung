## Payload
```js
{
// Required
    name: string;           // up to 256 characters
    token_hash: string;     // SHA-256 of the secret key, 64 lowercase hex characters

// Optional
    token_hint: string;     // the last characters of the key, 1 to 8 of [A-Za-z0-9_-]
    read_only: boolean;     // default false
    expires_at: timestamp;  // must lie in the future; missing: no expiry
}
```

## Action
GRUENE (fork of Bündnis 90/Die Grünen, Wunsch 13): creates an AI access for
the request user. With its key an AI program can use the MCP endpoint
`/system/mcp` with the rights of this user, see
[the AI interface](../gruene_ai_mcp.md). With `read_only` the AI can read, but
not execute actions.

The client creates the secret key (`osmcp_` and 32 random bytes in base64url)
and sends only its SHA-256 hash. So the key appears neither in the database
nor in action results, the history or logs. The client shows the key once.

The action sets `user_id` to the request user, `created_at` to now and
`organization_id` to 1. `token_hash`, `token_hint`, `user_id` and
`created_at` cannot be changed later.

Checks:
- The hash must not exist yet (`This key already exists. Please create a new
  one.`).
- `expires_at` must lie in the future (`The expiry date must be in the
  future.`).

## Permissions
The request user needs the OML `superadmin`.
