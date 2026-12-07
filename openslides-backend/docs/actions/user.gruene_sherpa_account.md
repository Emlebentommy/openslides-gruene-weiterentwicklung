## Payload
```js
{
// Required
    meeting_id: Id;              // the meeting of the participant wizard
    gruenes_netz_name: string;   // case and surrounding spaces do not matter
}
```

## Action
GRUENE (fork of Bündnis 90/Die Grünen): gets or creates the account of the
member of the member database Sherpa with this GrünesNetz name. The
participant wizard of the client calls the action when a person found by
GrünesNetz name (see presenter `gruene_sherpa_member`) is selected. The
action does not add the account to the meeting; the last step of the wizard
does that with `user.update`, as for any existing account.

- The account is found by `saml_id` = SSO-ID, then by `member_number`, then
  by `member_number` = SSO-ID (as in `meeting.gruene_sherpa_sync`). Empty
  names, email, gender and member number are filled from Sherpa.
- Without an account, a new one is created internally with `saml_id` = SSO-ID,
  member number, names, email and gender from Sherpa (as in
  `meeting.gruene_sherpa_sync`). The username is the GrünesNetz name (or the
  name without spaces), made unique. `user.create` allows `saml_id` only with
  the OML `can_manage_users`, so a participant manager could not create such
  an account otherwise; without `saml_id`, the person's first single sign-on
  would create a second account.

The action result contains `id`, `created` (whether the account is new),
`username`, `first_name`, `last_name`, `email` and `member_number` of the
account. If there is no member with this GrünesNetz name, the action fails
with "There is no member with the GrünesNetz name {{name}}.". If Sherpa is not
connected, it fails with "Sherpa is not connected.".

## Permissions
The request user needs `user.can_manage` in the meeting. The meeting must not
be archived.
