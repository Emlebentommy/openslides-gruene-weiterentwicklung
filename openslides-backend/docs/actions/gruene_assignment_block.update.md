## Payload
```js
{
// Required
    id: Id;

// Optional
    title: string;
    assignment_ids: Id[];  // the elections of the block, in their order
}
```

## Action
GRUENE (fork of Bündnis 90/Die Grünen, Weiterentwicklungen III, 1): updates an
election block. The title is trimmed and must not be empty.

`assignment_ids` are all elections of the block in their order. An election
is in at most one block:

- Elections of the list get `gruene_assignment_block_id` = the block and
  `gruene_assignment_block_weight` = their position (1, 2, …). Elections of
  another block move into this one.
- Elections that were in the block and are not in the list leave it:
  `gruene_assignment_block_id` and `gruene_assignment_block_weight` become
  `null`.
- Every election must exist and belong to the meeting of the block, and may
  only appear once. Otherwise the action fails and changes nothing.

The elections are changed with `assignment.update`, so they get a history
entry like any other change.

## Permissions
The request user needs `assignment.can_manage`.
