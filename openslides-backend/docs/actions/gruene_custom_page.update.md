## Payload
```js
{
// Required
    id: Id;

// Optional
    title: string;
    icon: string;
    published: boolean;
    content: Block[];
    group_ids: Id[];
}
```

## Action
GRUENE (fork of Bündnis 90/Die Grünen): updates a custom page. The values are
checked like in [gruene_custom_page.create](gruene_custom_page.create.md).

If `content` is given, `meeting_mediafile_ids` is set to the files of its
blocks. Files the page already shows may stay without a new check of the
request user's permission to see them, so that pages built by another
manager can be edited.

## Permissions
The request user needs `gruene_custom_page.can_manage`.
