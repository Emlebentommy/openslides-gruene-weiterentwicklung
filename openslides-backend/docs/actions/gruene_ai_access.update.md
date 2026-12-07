## Payload
```js
{
// Required
    id: Id;

// Optional
    name: string;                  // up to 256 characters
    read_only: boolean;
    expires_at: timestamp | null;  // null: no expiry
}
```

## Action
GRUENE (fork of Bündnis 90/Die Grünen, Wunsch 13): changes the name, the
rights or the expiry date of an AI access, see
[gruene_ai_access.create](gruene_ai_access.create.md). The key and the person
of an AI access cannot be changed. A new `expires_at` must lie in the future
(`The expiry date must be in the future.`). Changes apply from the next
request of the AI program.

## Permissions
The request user needs the OML `superadmin`. Every superadmin can change every
AI access.
