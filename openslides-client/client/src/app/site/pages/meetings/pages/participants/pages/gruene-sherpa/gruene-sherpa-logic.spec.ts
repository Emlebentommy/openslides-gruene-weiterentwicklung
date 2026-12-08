// GRUENE: Sherpa-Import (Wunsch 3, Änderungswunsch Ä7)
import type { GrueneSherpaCatalog } from '@app/gateways/presenter/gruene-sherpa-presenter.service';

import {
    grueneDraftFromRule,
    grueneEmptyDraft,
    grueneEntryName,
    grueneGroupForUnit,
    grueneGroupName,
    grueneGroupSections,
    grueneHasRuleChanges,
    grueneHasSherpaGroup,
    grueneImportUnits,
    grueneIsDraftComplete,
    grueneIsUnknownGroup,
    grueneIsUnknownKey,
    grueneIsUnknownUnit,
    gruenePreviewRules,
    grueneRuleChanges,
    grueneSameRuleContents,
    grueneSearchEntries,
    grueneSearchText,
    GrueneSherpaRuleDraft,
    grueneUnitName,
    grueneUnitSections
} from './gruene-sherpa-logic';

describe(`gruene sherpa logic`, () => {
    const vorstandJena = { id: 1, unit: `kv-jena`, sherpa_group: `vorstand`, group_ids: [3] };
    const bagEuropa = { id: 2, unit: `bv`, sherpa_group: `bag-europa`, group_ids: [3, 4] };

    const all = `Alle Mitglieder der Gliederung`;
    const catalog: GrueneSherpaCatalog = {
        available: true,
        genders: [{ key: `female`, name: `weiblich` }],
        units: [
            { key: `bv`, name: `Bundesverband`, type: `Bundesverband` },
            { key: `gj-bv`, name: `Grüne Jugend Bundesverband`, type: `Grüne Jugend` },
            { key: `lv-th`, name: `LV Thüringen`, type: `Landesverband`, parent: `bv` },
            { key: `kv-jena`, name: `KV Jena`, type: `Kreisverband`, parent: `lv-th` },
            { key: `kv-erfurt`, name: `KV Erfurt`, type: `Kreisverband`, parent: `lv-th` },
            { key: `lv-be`, name: `LV Berlin`, type: `Landesverband`, parent: `bv` },
            { key: `kv-pankow`, name: `KV Pankow`, type: `Kreisverband`, parent: `lv-be` }
        ],
        roles: [{ key: `bag-europa`, name: `BAG Europa`, category: `Arbeitsgemeinschaften` }],
        groups: [
            { unit: `bv`, key: `mitglieder`, name: all },
            { unit: `bv`, key: `vorstand`, name: `Bundesvorstand`, category: `Vorstand und Kommissionen` },
            {
                unit: `bv`,
                key: `bag-europa`,
                name: `Mitglieder der BAG Europa`,
                category: `Bundesarbeitsgemeinschaften`
            },
            {
                unit: `bv`,
                key: `bdk-antragskommission`,
                name: `BDK-Antragskommission`,
                category: `Vorstand und Kommissionen`
            },
            { unit: `lv-th`, key: `mitglieder`, name: all },
            { unit: `lv-th`, key: `vorstand`, name: `Landesvorstand`, category: `Vorstand und Kommissionen` },
            { unit: `kv-jena`, key: `mitglieder`, name: all },
            { unit: `kv-jena`, key: `vorstand`, name: `Kreisvorstand`, category: `Vorstand und Kommissionen` },
            { unit: `kv-erfurt`, key: `mitglieder`, name: all },
            { unit: `lv-be`, key: `mitglieder`, name: all },
            { unit: `kv-pankow`, key: `mitglieder`, name: all }
        ]
    };

    it(`makes independent drafts of permission groups`, () => {
        const draft = grueneDraftFromRule(vorstandJena, 7);
        expect(draft).toEqual({ key: 7, id: 1, unit: `kv-jena`, sherpa_group: `vorstand`, group_ids: [3] });
        draft.group_ids.push(4);
        expect(vorstandJena.group_ids).toEqual([3]);
        expect(grueneDraftFromRule({ id: 3, unit: null, sherpa_group: null, group_ids: [] }, 1)).toEqual({
            key: 1,
            id: 3,
            unit: ``,
            sherpa_group: ``,
            group_ids: []
        });
    });

    it(`checks whether a draft is complete`, () => {
        expect(grueneIsDraftComplete(grueneDraftFromRule(vorstandJena, 1))).toBeTrue();
        const empty = grueneEmptyDraft(1, [3]);
        expect(empty).toEqual({ key: 1, unit: ``, sherpa_group: ``, group_ids: [3] });
        expect(grueneIsDraftComplete(empty)).toBeFalse();
        expect(grueneIsDraftComplete({ ...empty, unit: `kv-jena` })).toBeFalse();
        expect(grueneHasSherpaGroup({ ...empty, unit: `kv-jena`, sherpa_group: `mitglieder` })).toBeTrue();
        expect(grueneIsDraftComplete({ ...grueneDraftFromRule(vorstandJena, 1), group_ids: [] })).toBeFalse();
    });

    it(`finds no changes for unchanged drafts`, () => {
        const drafts = [grueneDraftFromRule(vorstandJena, 1), grueneDraftFromRule(bagEuropa, 2)];
        // The order of the groups does not matter.
        drafts[1].group_ids.reverse();
        expect(grueneHasRuleChanges(drafts, [vorstandJena, bagEuropa])).toBeFalse();
        expect(grueneRuleChanges(drafts, [vorstandJena, bagEuropa])).toEqual({ create: [], update: [], delete: [] });
    });

    it(`computes the actions for changed drafts`, () => {
        const changed = grueneDraftFromRule(vorstandJena, 1);
        changed.sherpa_group = `mitglieder`;
        const created: GrueneSherpaRuleDraft = { ...grueneEmptyDraft(3, [4]), unit: `lv-th`, sherpa_group: `vorstand` };
        const changes = grueneRuleChanges([changed, created], [vorstandJena, bagEuropa]);
        expect(changes.delete).toEqual([2]);
        expect(changes.update).toEqual([{ id: 1, unit: `kv-jena`, sherpa_group: `mitglieder`, group_ids: [3] }]);
        expect(changes.create).toEqual([{ unit: `lv-th`, sherpa_group: `vorstand`, group_ids: [4] }]);
        expect(grueneHasRuleChanges([changed, created], [vorstandJena, bagEuropa])).toBeTrue();
    });

    it(`creates drafts of permission groups that were deleted meanwhile again`, () => {
        const changes = grueneRuleChanges([grueneDraftFromRule(bagEuropa, 1)], [vorstandJena]);
        expect(changes.delete).toEqual([1]);
        expect(changes.update).toEqual([]);
        expect(changes.create).toEqual([{ unit: `bv`, sherpa_group: `bag-europa`, group_ids: [3, 4] }]);
    });

    it(`compares the contents of drafts and permission groups without ids`, () => {
        const draftA = { ...grueneDraftFromRule(vorstandJena, 1), id: undefined };
        const draftB = grueneDraftFromRule(bagEuropa, 2);
        expect(grueneSameRuleContents([draftB, draftA], [vorstandJena, bagEuropa])).toBeTrue();
        expect(grueneSameRuleContents([draftA], [vorstandJena, bagEuropa])).toBeFalse();
        draftA.group_ids = [4];
        expect(grueneSameRuleContents([draftA, draftB], [vorstandJena, bagEuropa])).toBeFalse();
    });

    it(`takes only drafts with unit and group into the preview`, () => {
        const incomplete = { ...grueneEmptyDraft(5, [3]), unit: `kv-jena` };
        const withoutGroups = { ...grueneDraftFromRule(bagEuropa, 6), group_ids: [] };
        const { rules, keys } = gruenePreviewRules([grueneDraftFromRule(vorstandJena, 4), incomplete, withoutGroups]);
        expect(keys).toEqual([4, 6]);
        expect(rules).toEqual([
            { unit: `kv-jena`, sherpa_group: `vorstand`, group_ids: [3] },
            { unit: `bv`, sherpa_group: `bag-europa`, group_ids: [] }
        ]);
    });

    it(`offers only units with groups`, () => {
        expect(grueneImportUnits(catalog).map(unit => unit.key)).toEqual([
            `bv`,
            `lv-th`,
            `kv-jena`,
            `kv-erfurt`,
            `lv-be`,
            `kv-pankow`
        ]);
        expect(grueneImportUnits({ available: false })).toEqual([]);
        expect(grueneImportUnits(null)).toEqual([]);
    });

    it(`lists the Kreisverbände under their Landesverband`, () => {
        const sections = grueneUnitSections(catalog, ``);
        expect(sections.map(section => [section.label, section.units.map(unit => unit.key)])).toEqual([
            [null, [`bv`]],
            [`LV Berlin`, [`lv-be`, `kv-pankow`]],
            // The Landesverband first, then its Kreisverbände by name.
            [`LV Thüringen`, [`lv-th`, `kv-erfurt`, `kv-jena`]]
        ]);
    });

    it(`searches units without case and diacritics, also by Landesverband`, () => {
        expect(grueneSearchText(`LV Thüringen`)).toBe(`lv thuringen`);
        const keys = (query: string, max?: number): string[] =>
            grueneUnitSections(catalog, query, max).flatMap(section => section.units.map(unit => unit.key));
        expect(keys(`thuringen`)).toEqual([`lv-th`, `kv-erfurt`, `kv-jena`]);
        // All words must match, also the type.
        expect(keys(`kreis thür`)).toEqual([`kv-erfurt`, `kv-jena`]);
        expect(keys(`JENA`)).toEqual([`kv-jena`]);
        expect(keys(`hamburg`)).toEqual([]);
        // The number of units is limited.
        expect(keys(``, 3)).toEqual([`bv`, `lv-be`, `kv-pankow`]);
    });

    it(`searches catalog entries for the committee admins`, () => {
        const units = catalog.units!;
        expect(grueneSearchEntries(units, `thuringen`).map(entry => entry.key)).toEqual([`lv-th`]);
        // All words must match, also the type.
        expect(grueneSearchEntries(units, `kreis jena`).map(entry => entry.key)).toEqual([`kv-jena`]);
        // Chosen entries are left out, the number of results is limited.
        expect(grueneSearchEntries(units, ``, [`bv`, `gj-bv`], 2).map(entry => entry.key)).toEqual([
            `lv-th`,
            `kv-jena`
        ]);
        expect(grueneEntryName(units, `lv-th`)).toBe(`LV Thüringen`);
        expect(grueneEntryName(units, `kv-weg`)).toBe(`kv-weg`);
        expect(grueneIsUnknownKey(units, `kv-weg`)).toBeTrue();
        expect(grueneIsUnknownKey(units, `bv`)).toBeFalse();
    });

    it(`groups the groups of a unit by category`, () => {
        const sections = grueneGroupSections(catalog, `bv`);
        expect(sections.map(section => [section.label, section.groups.map(group => group.key)])).toEqual([
            [null, [`mitglieder`]],
            [`Vorstand und Kommissionen`, [`vorstand`, `bdk-antragskommission`]],
            [`Bundesarbeitsgemeinschaften`, [`bag-europa`]]
        ]);
        expect(grueneGroupSections(catalog, `kv-erfurt`)).toEqual([
            { label: null, groups: [{ unit: `kv-erfurt`, key: `mitglieder`, name: all }] }
        ]);
        expect(grueneGroupSections(catalog, ``)).toEqual([]);
        expect(grueneGroupSections({ available: false }, `bv`)).toEqual([]);
    });

    it(`keeps the group when choosing another unit if possible`, () => {
        expect(grueneGroupForUnit(catalog, `kv-erfurt`, `mitglieder`)).toBe(`mitglieder`);
        expect(grueneGroupForUnit(catalog, `lv-th`, `vorstand`)).toBe(`vorstand`);
        expect(grueneGroupForUnit(catalog, `kv-erfurt`, `vorstand`)).toBe(``);
        expect(grueneGroupForUnit(catalog, `kv-jena`, `bag-europa`)).toBe(``);
    });

    it(`shows names and unknown keys`, () => {
        expect(grueneUnitName(catalog, `lv-th`)).toBe(`LV Thüringen`);
        expect(grueneUnitName(catalog, `kv-weg`)).toBe(`kv-weg`);
        expect(grueneUnitName(catalog, ``)).toBe(``);
        expect(grueneIsUnknownUnit(catalog, `kv-weg`)).toBeTrue();
        // A unit without groups cannot be chosen either.
        expect(grueneIsUnknownUnit(catalog, `gj-bv`)).toBeTrue();
        expect(grueneIsUnknownUnit(catalog, `bv`)).toBeFalse();
        expect(grueneIsUnknownUnit(catalog, ``)).toBeFalse();
        // Without the catalog nothing is marked as unknown.
        expect(grueneIsUnknownUnit(null, `kv-weg`)).toBeFalse();
        expect(grueneGroupName(catalog, `kv-jena`, `vorstand`)).toBe(`Kreisvorstand`);
        expect(grueneGroupName(catalog, `kv-jena`, `bag-weg`)).toBe(`bag-weg`);
        expect(grueneIsUnknownGroup(catalog, `kv-jena`, `bag-weg`)).toBeTrue();
        expect(grueneIsUnknownGroup(catalog, `kv-erfurt`, `vorstand`)).toBeTrue();
        expect(grueneIsUnknownGroup(catalog, `kv-jena`, `vorstand`)).toBeFalse();
        expect(grueneIsUnknownGroup(catalog, `kv-jena`, ``)).toBeFalse();
    });
});
