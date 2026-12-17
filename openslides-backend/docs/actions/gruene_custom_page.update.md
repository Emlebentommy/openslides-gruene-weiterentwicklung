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
    external_url: string;  // Ä3: http(s) address, empty: no link
}
```

## Action
GRUENE (fork of Bündnis 90/Die Grünen): updates a custom page. The values are
checked like in [gruene_custom_page.create](gruene_custom_page.create.md).

If `content` is given, `meeting_mediafile_ids` is set to the files of its
blocks. Files the page already shows may stay without a new check of the
request user's permission to see them, so that pages built by another
manager can be edited.

`external_url` (Weiterentwicklungen II, Ä3) makes the page a link: the menu
entry opens the address in a new tab instead of the page. It must be an
absolute `http` or `https` address without whitespace and at most 2,000
characters. It is trimmed; an empty address is stored as `null`, and the page
shows its content again. The content of a link page is kept but not shown.

## Permissions
The request user needs `gruene_custom_page.can_manage`.
