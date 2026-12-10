## Payload
```js
{
// Required
    title: string;
    meeting_id: Id;

// Optional
    icon: string;        // name of a Material icon, [a-z0-9_]{1,64}
    published: boolean;  // default false
    content: Block[];    // see below
    group_ids: Id[];     // empty: everybody who can see the meeting
    external_url: string;  // Ä3: http(s) address, empty: no link
}
```

## Action
GRUENE (fork of Bündnis 90/Die Grünen): creates a custom page of the meeting.
Published pages get their own entry in the menu of the meeting. The `weight`
is set to `max(weight)+1` of all custom pages of the meeting, so new pages
come last.

The title is trimmed and must not be empty. An empty icon is stored as `null`.

`content` is a list of at most 100 blocks. Each block has a `type` and only
the properties of its type:

```js
{ type: "text", text: string }  // HTML, sanitized like motion texts
{ type: "media", meeting_mediafile_id: Id, caption?: string }
{ type: "gallery", size?: "small" | "medium" | "large",  // default medium
  items: { meeting_mediafile_id: Id, caption?: string, url?: string }[] }
{ type: "html", code: string, height?: number }  // shown in a sandboxed iframe
{ type: "iframe", url: string, height?: number, title?: string }
```

- Texts and code have at most 200,000 characters, captions at most 500,
  iframe titles at most 200, addresses at most 2,000.
- Addresses (`url`) must be absolute `http` or `https` addresses without
  whitespace.
- Heights are whole pixels from 50 to 5,000. Without a height, html blocks
  adapt to their content.
- A gallery has at most 100 items and takes only pictures (`image/*`).
- Files must belong to the meeting and must not be folders. The request user
  must be allowed to see each file: `mediafile.can_manage`, or
  `mediafile.can_see` and the file is public or the user is in one of its
  `inherited_access_group_ids`. Otherwise a page could make files visible
  that are only meant for some groups.

Empty optional values are left out, texts are trimmed. Errors name the block
by its number and carry `message_args`.

`meeting_mediafile_ids` is set to the files of all blocks. Everybody who can
see the page may see and download these files.

`external_url` (Weiterentwicklungen II, Ä3) makes the page a link: the menu
entry opens the address in a new tab instead of the page. It must be an
absolute `http` or `https` address without whitespace and at most 2,000
characters. It is trimmed; an empty address is stored as `null`, and the page
shows its content again. The content of a link page is kept but not shown.

## Permissions
The request user needs `gruene_custom_page.can_manage`.

## Restriction
A page can be seen by users who can see the meeting and either have
`gruene_custom_page.can_manage` or, if the page is published, are in one of
its `group_ids` (everybody if `group_ids` is empty).
