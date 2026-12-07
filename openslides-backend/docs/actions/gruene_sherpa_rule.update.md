## Payload
```js
{
// Required
    id: Id;

// Optional
    name: string;
    conditions: Condition[];  // see gruene_sherpa_rule.create
    group_ids: Id[];          // at least one group
}
```

## Action
GRUENE (fork of Bündnis 90/Die Grünen): changes a Sherpa rule. The checks of
`gruene_sherpa_rule.create` apply to the given fields. The change only takes
effect with the next synchronization (`meeting.gruene_sherpa_sync`).

## Permissions
The request user needs `user.can_manage`.
