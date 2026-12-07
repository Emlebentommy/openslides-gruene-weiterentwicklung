## Payload
Includes workflow_timestamp from Issue2112
```js
{
// Required
    id: Id;

// Optional
    title: string;
    number: string;  // unique in the meeting
    additional_submitter: string;
    text: HTMLStrict;
    reason: HTMLStrict;
    amendment_paragraphs: {
        [paragraph_number: number]: HTMLStrict
    }; // JSON Field
    modified_final_version: HTMLStrict;
    state_extension: string;
    recommendation_extension: string;
    category_id: Id;
    block_id: Id;
    tag_ids: Id[];
    attachment_mediafile_ids: Id[];
    workflow_id: Id;
    start_line_number: int;
    workflow_timestamp: timestamp;
    created: number;
}
```

## Action
The timestamp `last_modified` is updated. If `workflow_id` is given, the state is reset to the first state of the workflow. The same logic as in [motion.set_state](motion.set_state.md) is executed to maybe update the fields `number` or `created`.

## Permissions
The request user must have `motion.can_manage` or `motion.can_manage_metadata` or be a submitter of this motion and the motion's state must have `allow_submitter_edit` set to true.

If the request user does not have `motion.can_manage`, the fields in the payload are restricted with a whitelist. These fields are contained, if:
- the request user is a submitter of this motion and the motion's state has `allow_submitter_edit` set to true:
    * `title`
    * `text`
    * `reason`
    * `amendment_paragraph`
- the request user has `motion.can_manage_metadata`:
    * `category_id`
    * `motion_block_id`
    * `origin`
    * `additional_submitter`
    * `recommendation_extension`
    * `start_line_number`
    * `workflow_timestamp`
    * `created`

## GRUENE: Motion by a party body (Wunsch 2)
Fork of Bündnis 90/Die Grünen. The payload may also contain
`gruene_body_name`, `gruene_body_resolution_date` and `gruene_body_contact`,
see [motion.create](motion.create.md). The rules are checked against the
merged values of the motion and the payload: A motion by a body always needs
a resolution date and contact details. Setting the body name to `null` or a
blank string makes it a motion of a natural person and removes the other two
fields.

Submitters may change the fields if the state has `allow_submitter_edit` set
to true (whitelist above). `motion.can_manage_metadata` alone is not enough.
A change adds the history entry "Motion updated".
