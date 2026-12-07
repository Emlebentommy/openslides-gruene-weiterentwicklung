## Payload

```js
{
    id: Id;  // required
    name: string;
    color: color;
    default_time: number;
    gruene_delegate_seats: number | null;  // GRUENE (Wunsch 8): seats for delegates, at least 0
}
```

## Action

This action updates a structure level given by the `id`.

The `name` must be unique in the meeting.

## Permission

The request user needs `user.can_manage`.
