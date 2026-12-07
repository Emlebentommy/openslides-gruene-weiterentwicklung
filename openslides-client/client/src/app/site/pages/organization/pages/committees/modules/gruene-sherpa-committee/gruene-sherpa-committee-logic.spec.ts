// GRUENE: Gremienadmins aus Sherpa-Rollen (Wunsch 6)
import {
    grueneCommitteeFormSignature,
    grueneSameRoles,
    grueneSherpaManagedIds,
    grueneSyncRolesOnSave,
    grueneUniqueRoles
} from './gruene-sherpa-committee-logic';

describe(`gruene-sherpa-committee-logic`, () => {
    const state = {
        available: true,
        canEditManagers: true,
        roles: [] as string[],
        storedRoles: null as string[] | null,
        storedManagedIds: null as number[] | null
    };

    it(`compares roles without order and duplicates`, () => {
        expect(grueneSameRoles([`a`, `b`], [`b`, `a`, `a`])).toBeTrue();
        expect(grueneSameRoles(null, [])).toBeTrue();
        expect(grueneSameRoles([`a`], [`a`, `b`])).toBeFalse();
        expect(grueneUniqueRoles([`b`, `a`, `b`])).toEqual([`b`, `a`]);
    });

    it(`synchronizes on save when the committee has or had roles`, () => {
        expect(grueneSyncRolesOnSave({ ...state, roles: [`sprecher`, `sprecher`] })).toEqual([`sprecher`]);
        // Removing all roles removes the admins set through Sherpa.
        expect(grueneSyncRolesOnSave({ ...state, storedRoles: [`sprecher`] })).toEqual([]);
        expect(grueneSyncRolesOnSave({ ...state, storedManagedIds: [5] })).toEqual([]);
        // Committees without roles are not synchronized.
        expect(grueneSyncRolesOnSave({ ...state, storedRoles: [], storedManagedIds: [] })).toBeNull();
    });

    it(`does not synchronize without Sherpa or without the right to change the admins`, () => {
        expect(grueneSyncRolesOnSave({ ...state, roles: [`sprecher`], available: false })).toBeNull();
        expect(grueneSyncRolesOnSave({ ...state, roles: [`sprecher`], canEditManagers: false })).toBeNull();
    });

    it(`lists only admins set through Sherpa that still are admins`, () => {
        expect(grueneSherpaManagedIds({ manager_ids: [1, 2, 3], gruene_sherpa_manager_ids: [2, 3, 4] })).toEqual([
            2, 3
        ]);
        expect(grueneSherpaManagedIds({ manager_ids: null as any, gruene_sherpa_manager_ids: [2] })).toEqual([]);
    });

    it(`ignores the time of the last synchronization in the form signature`, () => {
        const committee = { name: `BAG Europa`, manager_ids: [1, 2], gruene_sherpa_manager_roles: [`sprecher`] };
        const signature = grueneCommitteeFormSignature(committee, [1, 2]);
        expect(grueneCommitteeFormSignature({ ...committee, gruene_sherpa_synced_at: 1234 }, [1, 2])).toBe(signature);
        expect(grueneCommitteeFormSignature({ ...committee, manager_ids: [1] }, [1])).not.toBe(signature);
        expect(grueneCommitteeFormSignature({ ...committee, gruene_sherpa_manager_roles: [] }, [1, 2])).not.toBe(
            signature
        );
        expect(grueneCommitteeFormSignature(committee, [1])).not.toBe(signature);
    });
});
