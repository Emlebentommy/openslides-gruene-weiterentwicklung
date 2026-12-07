## Payload
```js
{
    meeting_id: Id;
}
```

## Returns
```js
{ enabled: false; can_manage: boolean }   // the vote card is off
// or
{
    enabled: true;
    can_manage: boolean;                // user.can_manage: acts for every delegate
    can_see_all: boolean;               // sees all structure levels
    gender_quota: boolean;
    delegations_enabled: boolean;       // meeting/users_enable_vote_delegations
    forbid_delegator_to_vote: boolean;  // meeting/users_forbid_delegator_to_vote
    groups_configured: boolean;         // a group of delegates is set
    poll_running: boolean;
    own_meeting_user_id: Id | null;     // only if the request user has a role
    own_role: "delegate" | "substitute" | null;
    structure_levels: {                 // own structure levels first, then by name
        id: Id;
        name: string;
        color: string | null;
        seats: number | null;           // structure_level/gruene_delegate_seats
        vote_cards: number;             // number of delegates
        female_holders: number;         // vote cards held by women
        required_female: number;        // half of vote_cards, rounded up
        members: Member[];              // delegates first, then by name
    }[];
    without_structure_level: Member[];  // delegates and substitutes without one
}

Member = {
    meeting_user_id: Id;
    user_id: Id;
    name: string;
    role: "delegate" | "substitute";
    gender: string | null;              // name of the gender
    female: boolean;
    present: boolean;
    several_structure_levels: boolean;
    vote_delegated_to: { meeting_user_id: Id; name: string } | null;
    vote_delegations_from: { meeting_user_id: Id; name: string }[];
    can_act: boolean;                   // the request user may transfer or take back
    // only if can_act:
    revoke_problem?: string | null;     // if transferred
    transfer_problem?: string | null;   // if not transferred
    transfer_targets?: { meeting_user_id: Id; problem: string | null }[];
}
```

## Logic
GRUENE (fork of Bündnis 90/Die Grünen, Wunsch 8): the data of the page "Vote
card". The problems are the keys of the rules in
`openslides_backend/action/actions/gruene_vote_card/logic.py`, for example
`quota`, `poll_running` or `substitute_holds_card`. `transfer_targets` are the
substitute delegates of the structure level of the delegate.

A presenter, because delegates without `user.can_see` do not get the other
people of their structure level through the autoupdate service.

Who sees what:
- `user.can_manage`: all structure levels with people or seats, and acts for
  every delegate.
- `user.can_see` without being a delegate or substitute delegate: all
  structure levels, read only.
- Delegates and substitute delegates: their own structure levels, also if they
  have `user.can_see` (`user.can_edit_own_delegation` includes it). Delegates
  act for themselves.
- Other participants of the meeting: no structure levels.

## Permissions
The request user needs `user.can_see` in the meeting or must belong to a group
of the meeting.
