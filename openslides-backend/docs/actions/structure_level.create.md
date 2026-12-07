## Payload

```js
{
    // required
    name: string;  // unique in the meeting
    meeting_id: Id;
    
    // optional
    color: color;
    default_time: number;
    gruene_delegate_seats: number | null;  // GRUENE (Wunsch 8): seats for delegates, at least 0
}
```

## Action

This action creates a new structure level with the given name and adds it to the collection of `structure_level_ids` in a meeting given by the `meeting_id`.

The `name` must be unique in the meeting.

## Permissions

The request user needs `user.can_manage`.