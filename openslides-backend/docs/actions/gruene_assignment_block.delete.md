## Payload
```js
{
// Required
    id: Id;
}
```

## Action
GRUENE (fork of Bündnis 90/Die Grünen, Weiterentwicklungen III, 1): deletes an
election block. Its elections stay, without block
(`gruene_assignment_block_id` becomes `null`).

## Permissions
The request user needs `assignment.can_manage`.
