## Payload
```js
{
    id: Id;  // meeting_user of the delegate
}
```

## Action
GRUENE (fork of Bündnis 90/Die Grünen, Wunsch 8): takes back the vote card of
a delegate, see
[meeting_user.gruene_vote_card_transfer](meeting_user.gruene_vote_card_transfer.md).
`meeting_user/vote_delegated_to_id` of the delegate is set to `null` through
`meeting_user.set_data`.

Taking back is always possible, regardless of the gender quota, except while
a poll of the meeting is started. It is also refused if the vote card is not
enabled, if `id` is not a delegate or if the vote card is not transferred.

## Permissions
The request user is the user of `id`, or has `user.can_manage` in the meeting.
