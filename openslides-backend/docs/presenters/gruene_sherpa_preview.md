## Payload
```js
{
    meeting_id: Id;
    // Optional: permission groups as on the page, otherwise the stored ones
    rules?: { unit: string; sherpa_group: string; group_ids: Id[] }[];
}
```

## Returns
```js
{
    members: number; created: number; added: number;
    changed: number; removed: number; unchanged: number;
    vote_running: boolean;
    rule_members: number[];  // members per permission group, in their order
    created_persons: { name: string; member_number: string; added_group_ids: Id[] }[];
    added_persons: Person[];
    changed_persons: Person[];
    removed_persons: Person[];
}

Person: { user_id: Id; name: string; added_group_ids: Id[]; removed_group_ids: Id[] }
```

## Logic
GRUENE (fork of Bündnis 90/Die Grünen): what `meeting.gruene_sherpa_sync`
would change, without changing anything. Permission groups in the payload may
have no groups of the meeting; they only count their members. A group that
the Sherpa catalog does not contain has no members. Groups of other meetings, the admin
group and the group for anonymous users are ignored. Fails with
`Sherpa is not connected.` if Sherpa is not connected.

## Permissions
The request user needs `user.can_manage` in the meeting.
