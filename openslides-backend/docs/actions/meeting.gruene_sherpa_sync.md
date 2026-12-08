## Payload
```js
{ id: Id; }  // the meeting
```

## Action
GRUENE (fork of Bündnis 90/Die Grünen): synchronizes the participants of a
meeting with the permission groups of its Sherpa import
(`gruene_sherpa_rule`). The client calls it after saving the permission groups
(in the same request) and with "Synchronize now". On the server, a cron job
calls it every 15 minutes for each active meeting with permission groups
(`gruene/scripts/instanz.sh sherpa-abgleich`).

For each member of Sherpa who belongs to a permission group:
- The account is found by `saml_id` = SSO-ID, then by `member_number`, then
  by `member_number` = SSO-ID.
- Without an account, a new one is created: username from the GrünesNetz
  name (or the name, made unique), names, email (if valid), gender,
  `member_number` and `saml_id`. `is_active` is true.
- For existing accounts, empty names, email, gender and member number are
  filled. Nothing else of the account is changed.
- The member gets the groups of all permission groups the member belongs to.

`meeting_user.gruene_sherpa_group_ids` records which groups came through
permission groups. Only these groups are removed when the member no longer
belongs to the permission groups; groups that were given by hand stay. A
participant without groups leaves the meeting. Accounts are never deleted. A
group of a permission group that was removed by hand comes back with the next
synchronization.

While a poll of the meeting is running (state `started`), the action changes
nothing: a request from a user fails, an internal request (cron) is skipped.

`meeting.gruene_sherpa_synced_at` and `meeting.gruene_sherpa_sync_result`
(`members, created, added, changed, removed, unchanged`) are set. The action
result contains the same numbers with the `id`, or `skipped: true`.

## Permissions
The request user needs `user.can_manage`.
