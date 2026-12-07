// GRUENE: Teilnehmende über den GrünesNetz-Namen hinzufügen (Wunsch 4)
import { Id } from '@app/domain/definitions/key-types';
import { GrueneSherpaMember, GrueneSherpaMemberLookup } from '@app/gateways/presenter/gruene-sherpa-presenter.service';

import {
    GRUENE_NETZ_NAME_NOT_FOUND,
    GRUENE_NETZ_NAME_UNAVAILABLE,
    grueneMemberName,
    GrueneNetzNameLookup
} from './gruene-netz-name-lookup';

const ANNA: GrueneSherpaMember = {
    gruenes_netz_name: `anna.arndt`,
    first_name: `Anna`,
    last_name: `Arndt`,
    email: `anna.arndt@example.org`,
    member_number: `1001`
};

describe(`GrueneNetzNameLookup`, () => {
    let calls: [Id, string][];
    let answer: GrueneSherpaMemberLookup | Error;
    let lookup: GrueneNetzNameLookup;

    beforeEach(() => {
        calls = [];
        answer = { available: true, found: true, member: ANNA };
        lookup = new GrueneNetzNameLookup(async (meetingId, name) => {
            calls.push([meetingId, name]);
            if (answer instanceof Error) {
                throw answer;
            }
            return answer;
        });
    });

    it(`leaves the search to the wizard without a name`, async () => {
        lookup.control.setValue(`   `);
        expect(await lookup.lookup(1)).toBeNull();
        expect(calls).toEqual([]);
        expect(lookup.found).toBeNull();
    });

    it(`finds the member with the trimmed name`, async () => {
        lookup.control.setValue(`  anna.arndt `);
        expect(await lookup.lookup(7)).toBeTrue();
        expect(calls).toEqual([[7, `anna.arndt`]]);
        expect(lookup.found?.member).toEqual(ANNA);
        expect(lookup.control.errors).toBeNull();
    });

    it(`marks an unknown name`, async () => {
        answer = { available: true, found: false };
        lookup.control.setValue(`nobody`);
        expect(await lookup.lookup(1)).toBeFalse();
        expect(lookup.found).toBeNull();
        expect(lookup.control.hasError(GRUENE_NETZ_NAME_NOT_FOUND)).toBeTrue();
        expect(lookup.control.touched).toBeTrue();
        // Typing removes the error again.
        lookup.control.setValue(`anna.arndt`);
        expect(lookup.control.errors).toBeNull();
    });

    it(`marks that Sherpa is not connected`, async () => {
        answer = { available: false };
        lookup.control.setValue(`anna.arndt`);
        expect(await lookup.lookup(1)).toBeFalse();
        expect(lookup.found).toBeNull();
        expect(lookup.control.hasError(GRUENE_NETZ_NAME_UNAVAILABLE)).toBeTrue();
    });

    it(`stays in the first step if the request fails`, async () => {
        // The http service has shown the message already.
        answer = new Error(`The presenter service has returned a wrong format`);
        lookup.control.setValue(`anna.arndt`);
        expect(await lookup.lookup(1)).toBeFalse();
        expect(lookup.found).toBeNull();
        expect(lookup.control.errors).toBeNull();
    });

    it(`forgets the member of the last search`, async () => {
        lookup.control.setValue(`anna.arndt`);
        expect(await lookup.lookup(1)).toBeTrue();
        lookup.control.setValue(``);
        expect(await lookup.lookup(1)).toBeNull();
        expect(lookup.found).toBeNull();
    });

    it(`empties the field without a change event`, () => {
        lookup.control.setValue(`anna.arndt`);
        lookup.control.markAsTouched();
        let changes = 0;
        lookup.control.valueChanges.subscribe(() => changes++);
        lookup.clear();
        expect(lookup.control.value).toBe(``);
        expect(lookup.control.touched).toBeFalse();
        expect(changes).toBe(0);
    });
});

describe(`grueneMemberName`, () => {
    it(`joins given name and surname`, () => {
        expect(grueneMemberName(ANNA)).toBe(`Anna Arndt`);
    });

    it(`works with one name only`, () => {
        expect(grueneMemberName({ ...ANNA, first_name: `` })).toBe(`Arndt`);
    });

    it(`uses the GrünesNetz name if Sherpa has no name`, () => {
        expect(grueneMemberName({ ...ANNA, first_name: ``, last_name: `  ` })).toBe(`anna.arndt`);
    });
});
