import { Permission } from './permission';
import { PERMISSIONS } from './permission.config';
import { permissionChildren, permissionParents } from './permission-relations';

/**
 * GRUENE: permission.ts and permission-relations.ts come from cli/generate-permissions.ts,
 * which does not run in this version of OpenSlides. Our permissions are therefore added by
 * hand. These checks keep the hand-made entries consistent with meta/permission.yml.
 */
describe(`permission relations (GRUENE)`, () => {
    it(`has entries for every permission in both maps`, () => {
        for (const permission of Object.values(Permission)) {
            expect(permissionChildren[permission]).withContext(`children of ${permission}`).toBeDefined();
            expect(permissionParents[permission]).withContext(`parents of ${permission}`).toBeDefined();
        }
    });

    it(`has matching children and parents`, () => {
        for (const permission of Object.values(Permission)) {
            for (const child of permissionChildren[permission]) {
                expect(permissionParents[child]).withContext(`${permission} -> ${child}`).toContain(permission);
            }
            for (const parent of permissionParents[permission]) {
                expect(permissionChildren[parent]).withContext(`${parent} -> ${permission}`).toContain(permission);
            }
        }
    });

    it(`shows our permissions in the group settings`, () => {
        const shown = PERMISSIONS.flatMap(category => category.permissions.map(permission => permission.value));
        const ours = Object.values(Permission).filter(permission => permission.includes(`gruene`));
        expect(ours.length).toBeGreaterThan(0);
        for (const permission of ours) {
            expect(shown).withContext(permission).toContain(permission);
        }
    });

    it(`lets "Can manage list of speakers" include the speaking time permissions (Ä4)`, () => {
        expect(permissionChildren[Permission.listOfSpeakersCanManage]).toEqual(
            jasmine.arrayWithExactContents([
                Permission.listOfSpeakersCanSee,
                Permission.listOfSpeakersGrueneCanManageSpeakingTime,
                Permission.listOfSpeakersGrueneCanSeeSpeakingTime
            ])
        );
    });

    it(`lets managing individual speaking times include seeing them, not the other way round (Ä4)`, () => {
        expect(permissionChildren[Permission.listOfSpeakersGrueneCanManageSpeakingTime]).toEqual([
            Permission.listOfSpeakersGrueneCanSeeSpeakingTime
        ]);
        expect(permissionChildren[Permission.listOfSpeakersGrueneCanSeeSpeakingTime]).toEqual([]);
    });
});
