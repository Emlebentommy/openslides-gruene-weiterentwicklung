## Payload
```js
{
    meeting_id: Id;
    gruene_custom_page_ids: Id[];
}
```

## Action
GRUENE (fork of Bündnis 90/Die Grünen): sorts the custom pages of the meeting,
which is their order in the menu. All `gruene_custom_page_ids` of the meeting
must be given in the new order. Sets the `weight` field accordingly.

## Permissions
The request user needs `gruene_custom_page.can_manage`.
