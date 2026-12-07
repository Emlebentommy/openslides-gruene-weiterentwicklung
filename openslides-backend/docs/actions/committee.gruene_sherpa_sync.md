## Payload
```js
{
// Required
    id: Id;  // the committee

// Optional
    gruene_sherpa_manager_roles: string[];  // keys of Sherpa roles, unique, at most 50
}
```

## Action
GRUENE (fork of Bündnis 90/Die Grünen): binds the committee admins to roles
of the member database Sherpa and synchronizes them. With
`gruene_sherpa_manager_roles`, the roles are checked against the catalog and
stored first; without it, the stored roles are used. The client calls the
action after saving the committee and with "Synchronize now". On the server,
a cron job calls it every 15 minutes for each committee with roles or with
admins set through Sherpa (`gruene/scripts/instanz.sh sherpa-abgleich`).

For each member of Sherpa with at least one of the roles:
- The account is found by `saml_id` = SSO-ID, then by `member_number`, then
  by `member_number` = SSO-ID (as in `meeting.gruene_sherpa_sync`).
- Without an account, a new one is created (as in
  `meeting.gruene_sherpa_sync`, but without a meeting).
- For existing accounts, empty names, email, gender and member number are
  filled.
- The account becomes a committee admin (`manager_ids`).

`committee.gruene_sherpa_manager_ids` records which admins the
synchronization has set. Only these admins are removed when they no longer
have one of the roles; admins set by hand stay. An admin with one of the
roles who was an admin before stays an admin set by hand. An admin set
through Sherpa that was removed by hand comes back with the next
synchronization. Accounts are never deleted. Removing all roles removes all
admins set through Sherpa; this also works when Sherpa is not connected.

`committee.gruene_sherpa_synced_at` is set. The action result contains the
`id` and the numbers `members, created, added, removed, unchanged`.

## Permissions
The same as for changing `manager_ids` with `committee.update`: the request
user needs the OML `can_manage_organization`, or the CML `can_manage` for the
committee or one of its parents. If the organization setting
`restrict_editing_same_level_committee_admins` is set, the CML must be for a
parent committee.
