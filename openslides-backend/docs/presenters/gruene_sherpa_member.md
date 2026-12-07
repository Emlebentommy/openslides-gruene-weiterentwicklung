## Payload
```js
{
    meeting_id: Id;              // the meeting of the participant wizard
    gruenes_netz_name?: string;  // without: only whether Sherpa is connected
}
```

## Returns
```js
{ available: false }       // Sherpa is not connected
// or
{ available: true }        // without gruenes_netz_name
// or
{ available: true; found: false }
// or
{
    available: true;
    found: true;
    member: {
        gruenes_netz_name: string;
        first_name: string;
        last_name: string;
        email: string | null;
        member_number: string;
    };
    user?: {                     // if the member already has an account
        id: Id;
        username: string;
        first_name?: string;
        last_name?: string;
        email?: string;
        member_number?: string;
        in_meeting: boolean;     // the account belongs to a group of the meeting
    };
}
```

## Logic
GRUENE (fork of Bündnis 90/Die Grünen): finds the member of the member
database Sherpa with this GrünesNetz name and the member's account, without
changing anything. The account is found as in `user.gruene_sherpa_account`.
The participant wizard shows the result before the person is selected, and
shows its section "GrünesNetz" only if `available` is true.

Only the full GrünesNetz name matches (ignoring case and surrounding spaces),
never a part of it, so Sherpa cannot be searched with this presenter.

## Permissions
The request user needs `user.can_manage` in the meeting.
