## Payload
```js
{
// Required
    title: string;
    meeting_id: Id;
}
```

## Action
GRUENE (fork of Bündnis 90/Die Grünen, Weiterentwicklungen III, 1): creates an
election block of the meeting, e.g. "Wahl Landesvorstand". The title is
trimmed and must not be empty.

The elections are put into the block afterwards with
[gruene_assignment_block.update](gruene_assignment_block.update.md) or
[assignment.update](assignment.update.md) (`gruene_assignment_block_id`).

## Permissions
The request user needs `assignment.can_manage`.

## Restriction
An election block can be seen by users with `assignment.can_see` in its
meeting.
