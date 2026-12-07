## Payload
```js
{
    meeting_id: Id;
    // Optional: rules as in the editor, otherwise the stored rules
    rules?: { conditions: Condition[]; group_ids: Id[] }[];
}
```

## Returns
```js
{
    members: number; created: number; added: number;
    changed: number; removed: number; unchanged: number;
    vote_running: boolean;
    rule_members: number[];  // members per rule, in the order of the rules
    created_persons: { name: string; member_number: string; added_group_ids: Id[] }[];
    added_persons: Person[];
    changed_persons: Person[];
    removed_persons: Person[];
}

Person: { user_id: Id; name: string; added_group_ids: Id[]; removed_group_ids: Id[] }
```

## Logic
GRUENE (fork of Bündnis 90/Die Grünen): what `meeting.gruene_sherpa_sync`
would change, without changing anything. Rules in the payload may have no
groups; they only count their members. Groups of other meetings, the admin
group and the group for anonymous users are ignored. Fails with
`Sherpa is not connected.` if Sherpa is not connected.

## Permissions
The request user needs `user.can_manage` in the meeting.
