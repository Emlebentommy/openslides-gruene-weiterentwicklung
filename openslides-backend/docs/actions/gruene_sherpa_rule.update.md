## Payload
```js
{
// Required
    id: Id;

// Optional
    unit: string;          // see gruene_sherpa_rule.create
    sherpa_group: string;
    group_ids: Id[];       // at least one group
}
```

## Action
GRUENE (fork of Bündnis 90/Die Grünen): changes a permission group of the
Sherpa import. The checks of `gruene_sherpa_rule.create` apply to the given
fields. Unit and group are checked together, with the stored value for the
one that is not given. The change only takes effect with the next
synchronization (`meeting.gruene_sherpa_sync`).

## Permissions
The request user needs `user.can_manage`.
