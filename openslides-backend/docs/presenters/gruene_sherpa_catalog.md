## Payload
```js
{ meeting_id: Id; }
```

## Returns
```js
{ available: false }
// or
{
    available: true;
    genders: { key: string; name: string }[];
    units: { key: string; name: string; type: string; parent?: string }[];
    roles: { key: string; name: string; category: string }[];
    groups: { unit: string; key: string; name: string; category?: string }[];
}
```

## Logic
GRUENE (fork of Bündnis 90/Die Grünen): the catalog of the member database
Sherpa: genders, organizational units, roles (functions and mandates) and
the groups of the units for the Sherpa import (`groups`). The group with the
key `mitglieder` contains all members of its unit. Only units with groups can
be chosen in the Sherpa import. The catalog contains no members. `available`
is false if Sherpa is not connected (environment variable `GRUENE_SHERPA`).

## Permissions
The request user needs `user.can_manage` in the meeting.
