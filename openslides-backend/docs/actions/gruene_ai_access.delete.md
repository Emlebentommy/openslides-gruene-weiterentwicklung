## Payload
```js
{
    id: Id;
}
```

## Action
GRUENE (fork of Bündnis 90/Die Grünen, Wunsch 13): revokes an AI access, see
[gruene_ai_access.create](gruene_ai_access.create.md). Its key stops working
from the next request.

## Permissions
The request user needs the OML `superadmin`. Every superadmin can revoke every
AI access.
