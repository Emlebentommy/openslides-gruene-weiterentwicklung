## Payload
```js
{ id: Id; }
```

## Action
GRUENE (fork of Bündnis 90/Die Grünen): deletes a permission group of the
Sherpa import. Participants stay in the meeting until the next synchronization
(`meeting.gruene_sherpa_sync`) removes those who came through permission
groups and no longer belong to any.

## Permissions
The request user needs `user.can_manage`.
