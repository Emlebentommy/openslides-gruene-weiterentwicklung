## Payload
```js
{
    id: Id;             // meeting_user of the delegate
    substitute_id: Id;  // meeting_user of the substitute delegate
}
```

## Action
GRUENE (fork of Bündnis 90/Die Grünen, Wunsch 8): transfers the vote card of
a delegate to a substitute delegate of the same structure level. Technically
this is a vote delegation: `meeting_user/vote_delegated_to_id` of the delegate
is set to the substitute, through `meeting_user.set_data`. The vote service is
unchanged: the substitute votes for the delegate and must be present.

Delegates and substitute delegates are the members of the groups in
`meeting/gruene_vote_card_delegate_group_ids` and
`meeting/gruene_vote_card_substitute_group_ids`. Someone in both counts as a
delegate. The structure level of a person is
`meeting_user/structure_level_ids`.

The transfer is refused (with a message) if
- `meeting/gruene_vote_card_enabled` or `meeting/users_enable_vote_delegations`
  is off,
- a poll of the meeting is started,
- `id` is not a delegate, has already transferred the vote card, holds the
  vote card of another person or does not have exactly one structure level,
- `substitute_id` is not a substitute delegate of that structure level, holds
  a vote card already or has delegated their own vote,
- `meeting/gruene_vote_card_gender_quota` is on and the transfer lowers the
  number of vote cards held by women below half of the vote cards of the
  structure level (rounded up). Vote cards are the delegates of the structure
  level; a vote card counts for the person who holds it. Gender "female"
  (default gender) counts as woman. A transfer that does not lower the number
  of women is always allowed.

The rules are in `openslides_backend/action/actions/gruene_vote_card/logic.py`.
The presenter [gruene_vote_card](../presenters/gruene_vote_card.md) uses the
same rules.

## Permissions
The request user is the user of `id`, or has `user.can_manage` in the meeting.
