## Payload
```js
{
    committee_id?: Id;    // without: a new committee that has no admins yet
    roles?: string[];     // without: the stored roles of the committee
    catalog?: boolean;    // with the roles of the catalog
}
```

## Returns
```js
{ available: false }
// or
{
    available: true;
    members: number;      // members with one of the roles
    created: number;      // members without account
    added: number;        // existing accounts that become admins
    removed: number;      // admins set through Sherpa that lose their rights
    unchanged: number;    // accounts with one of the roles that already are admins
    persons: {
        member_number: string;
        name: string;
        status: "admin" | "added" | "created";
        user_id?: Id;     // if the member has an account
    }[];
    removed_persons: { user_id: Id; name: string }[];
    roles?: { key: string; name: string; category: string }[];  // with catalog
}
```

## Logic
GRUENE (fork of Bündnis 90/Die Grünen): shows what
`committee.gruene_sherpa_sync` would change, without changing anything. The
committee form uses it to show who becomes an admin through the chosen
roles. `available` is false if Sherpa is not connected (environment variable
`GRUENE_SHERPA`).

## Permissions
With `committee_id`: the OML `can_manage_organization`, or the CML
`can_manage` for the committee or one of its parents. Without
`committee_id`: the OML `can_manage_organization`, or the CML `can_manage`
for any committee.
