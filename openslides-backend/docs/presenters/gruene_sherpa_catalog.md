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
}
```

## Logic
GRUENE (fork of Bündnis 90/Die Grünen): the catalog of the member database
Sherpa for the rule editor: genders, organizational units and roles,
functions and mandates. It contains no members. `available` is false if
Sherpa is not connected (environment variable `GRUENE_SHERPA`).

## Permissions
The request user needs `user.can_manage` in the meeting.
