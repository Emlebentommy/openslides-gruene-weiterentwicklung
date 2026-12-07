## Payload
```js
{
// Required
    meeting_id: Id;
    conditions: Condition[];  // 1 to 20 conditions
    group_ids: Id[];          // at least one group

// Optional
    name: string;
}

Condition: {
    type: "gender" | "unit" | "role";
    values: string[];  // 1 to 500 keys from the Sherpa catalog
}
```

## Action
GRUENE (fork of Bündnis 90/Die Grünen): creates a Sherpa rule of the meeting.
Members of the member database Sherpa who meet all conditions of a rule get
the groups of the rule in the meeting. A member meets a condition if the
member has at least one of its values: the gender, an organizational unit
(e.g. a Kreisverband) or a role, function or mandate. A member who meets
several rules gets the groups of all of them.

The rule only takes effect with the next synchronization
(`meeting.gruene_sherpa_sync`).

Checks:
- Sherpa must be connected (environment variable `GRUENE_SHERPA`), otherwise
  `Sherpa is not connected.`
- Every value must be a key of the catalog of its type
  (`The Sherpa key {{key}} does not exist.`).
- The groups must belong to the meeting and must not be its admin group or its
  group for anonymous users.
- A meeting has at most 100 rules.

## Permissions
The request user needs `user.can_manage`.

## Restriction
Rules can be seen by users with `user.can_manage` in the meeting or
`can_manage_users` in the organization.
