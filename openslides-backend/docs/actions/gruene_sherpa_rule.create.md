## Payload
```js
{
// Required
    meeting_id: Id;
    unit: string;          // key of a unit in the Sherpa catalog
    sherpa_group: string;  // key of a group of this unit in the Sherpa catalog
    group_ids: Id[];       // at least one group
}
```

## Action
GRUENE (fork of Bündnis 90/Die Grünen): creates a permission group
("Berechtigungsgruppe") of the Sherpa import of the meeting. Members of the
member database Sherpa who belong to the group `sherpa_group` of the unit
`unit` (e.g. the Kreisvorstand of a Kreisverband, or `mitglieder`: all members
of the unit) get the groups `group_ids` in the meeting. A member who belongs
to several permission groups gets the groups of all of them.

The permission group only takes effect with the next synchronization
(`meeting.gruene_sherpa_sync`).

Checks:
- Sherpa must be connected (environment variable `GRUENE_SHERPA`), otherwise
  `Sherpa is not connected.`
- The catalog must contain the group of the unit
  (`The Sherpa group {{group}} of the unit {{unit}} does not exist.`).
- The groups must belong to the meeting and must not be its admin group or its
  group for anonymous users.
- A meeting has at most 100 permission groups.

## Permissions
The request user needs `user.can_manage`.

## Restriction
Permission groups can be seen by users with `user.can_manage` in the meeting
or `can_manage_users` in the organization.
