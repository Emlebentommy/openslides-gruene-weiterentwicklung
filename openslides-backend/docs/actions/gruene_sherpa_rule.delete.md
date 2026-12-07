## Payload
```js
{ id: Id; }
```

## Action
GRUENE (fork of Bündnis 90/Die Grünen): deletes a Sherpa rule. Participants
stay in the meeting until the next synchronization (`meeting.gruene_sherpa_sync`)
removes those who came through rules and no longer meet any rule.

## Permissions
The request user needs `user.can_manage`.
