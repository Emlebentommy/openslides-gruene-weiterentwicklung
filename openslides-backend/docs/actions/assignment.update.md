## Payload
```js
{
// Required
    id: number;

// Optional
    title: string;
    description: HTML;
    open_posts: number;
    phase: number;
    default_poll_description: string;
    number_poll_candidates: boolean;

    tag_ids: Id[];
    attachment_mediafile_ids: Id[];

    // GRUENE: Wahlblöcke
    gruene_assignment_block_id: Id | null;
    gruene_assignment_block_weight: number | null;
}
```

## Action
Updates an assignment.

If phase is newly set to `voting`, the candidates of the assignment are put in the assignments `list_of_speakers` if they are not already.

GRUENE (Wahlblöcke): An assignment that comes into another election block
without `gruene_assignment_block_weight` goes to the end of the block. Without
block, the weight is removed. See
[gruene_assignment_block.update](gruene_assignment_block.update.md).

## Permissions
The user needs `assignment.can_manage`.
