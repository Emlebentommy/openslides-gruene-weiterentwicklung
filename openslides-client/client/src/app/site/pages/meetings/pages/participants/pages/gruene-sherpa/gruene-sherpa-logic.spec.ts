// GRUENE: Teilnehmende über Sherpa-Regeln (Wunsch 3)
import type { GrueneSherpaCatalog } from '@app/gateways/presenter/gruene-sherpa-presenter.service';

import {
    grueneCatalogEntries,
    grueneDraftFromRule,
    grueneEmptyDraft,
    grueneEntryName,
    grueneHasRuleChanges,
    grueneIsDraftComplete,
    grueneIsUnknownKey,
    gruenePreviewRules,
    grueneRuleChanges,
    grueneSameRuleContents,
    grueneSearchEntries,
    grueneSearchText,
    GrueneSherpaRuleDraft
} from './gruene-sherpa-logic';

describe(`gruene sherpa logic`, () => {
    const womenTh = {
        id: 1,
        name: `Frauen LV Thüringen`,
        conditions: [
            { type: `gender` as const, values: [`female`] },
            { type: `unit` as const, values: [`lv-th`] }
        ],
        group_ids: [3]
    };
    const bagEuropa = {
        id: 2,
        name: null,
        conditions: [{ type: `role` as const, values: [`bag-europa`, `bag-europa-sprecher`] }],
        group_ids: [3, 4]
    };

    const catalog: GrueneSherpaCatalog = {
        available: true,
        genders: [{ key: `female`, name: `weiblich` }],
        units: [
            { key: `bv`, name: `Bundesverband`, type: `Bundesverband` },
            { key: `lv-th`, name: `LV Thüringen`, type: `Landesverband`, parent: `bv` },
            { key: `kv-erfurt`, name: `KV Erfurt`, type: `Kreisverband`, parent: `lv-th` },
            { key: `kv-jena`, name: `KV Jena`, type: `Kreisverband`, parent: `lv-th` }
        ],
        roles: [{ key: `bag-europa`, name: `BAG Europa`, category: `Arbeitsgemeinschaften` }]
    };

    it(`makes independent drafts of rules`, () => {
        const draft = grueneDraftFromRule(womenTh, 7);
        expect(draft).toEqual({
            key: 7,
            id: 1,
            name: `Frauen LV Thüringen`,
            conditions: womenTh.conditions,
            group_ids: [3]
        });
        draft.conditions[0].values.push(`diverse`);
        draft.group_ids.push(4);
        expect(womenTh.conditions[0].values).toEqual([`female`]);
        expect(womenTh.group_ids).toEqual([3]);
        expect(grueneDraftFromRule(bagEuropa, 1).name).toBe(``);
    });

    it(`checks whether a draft is complete`, () => {
        expect(grueneIsDraftComplete(grueneDraftFromRule(womenTh, 1))).toBeTrue();
        const empty = grueneEmptyDraft(1, [3]);
        expect(empty.conditions).toEqual([{ type: `unit`, values: [] }]);
        expect(grueneIsDraftComplete(empty)).toBeFalse();
        expect(grueneIsDraftComplete({ ...grueneDraftFromRule(womenTh, 1), group_ids: [] })).toBeFalse();
        expect(grueneIsDraftComplete({ ...grueneDraftFromRule(womenTh, 1), conditions: [] })).toBeFalse();
    });

    it(`finds no changes for unchanged drafts`, () => {
        const drafts = [grueneDraftFromRule(womenTh, 1), grueneDraftFromRule(bagEuropa, 2)];
        // The order of values and groups does not matter.
        drafts[1].conditions[0].values.reverse();
        drafts[1].group_ids.reverse();
        expect(grueneHasRuleChanges(drafts, [womenTh, bagEuropa])).toBeFalse();
        expect(grueneRuleChanges(drafts, [womenTh, bagEuropa])).toEqual({ create: [], update: [], delete: [] });
    });

    it(`computes the actions for changed drafts`, () => {
        const changed = grueneDraftFromRule(womenTh, 1);
        changed.name = `  Frauen Thüringen `;
        const created: GrueneSherpaRuleDraft = { ...grueneEmptyDraft(3, [4]), name: ` ` };
        created.conditions[0].values = [`kv-jena`];
        const changes = grueneRuleChanges([changed, created], [womenTh, bagEuropa]);
        expect(changes.delete).toEqual([2]);
        expect(changes.update).toEqual([
            { id: 1, name: `Frauen Thüringen`, conditions: womenTh.conditions, group_ids: [3] }
        ]);
        expect(changes.create).toEqual([
            { name: null, conditions: [{ type: `unit`, values: [`kv-jena`] }], group_ids: [4] }
        ]);
        expect(grueneHasRuleChanges([changed, created], [womenTh, bagEuropa])).toBeTrue();
    });

    it(`creates drafts of rules that were deleted meanwhile again`, () => {
        const changes = grueneRuleChanges([grueneDraftFromRule(bagEuropa, 1)], [womenTh]);
        expect(changes.delete).toEqual([1]);
        expect(changes.update).toEqual([]);
        expect(changes.create.length).toBe(1);
    });

    it(`compares the contents of drafts and rules without ids`, () => {
        const draftA = { ...grueneDraftFromRule(womenTh, 1), id: undefined };
        const draftB = grueneDraftFromRule(bagEuropa, 2);
        expect(grueneSameRuleContents([draftB, draftA], [womenTh, bagEuropa])).toBeTrue();
        expect(grueneSameRuleContents([draftA], [womenTh, bagEuropa])).toBeFalse();
        draftA.group_ids = [4];
        expect(grueneSameRuleContents([draftA, draftB], [womenTh, bagEuropa])).toBeFalse();
    });

    it(`takes only drafts with values into the preview`, () => {
        const incomplete = grueneEmptyDraft(5, [3]);
        const withoutGroups = { ...grueneDraftFromRule(bagEuropa, 6), group_ids: [] };
        const { rules, keys } = gruenePreviewRules([grueneDraftFromRule(womenTh, 4), incomplete, withoutGroups]);
        expect(keys).toEqual([4, 6]);
        expect(rules).toEqual([
            { conditions: womenTh.conditions, group_ids: [3] },
            { conditions: bagEuropa.conditions, group_ids: [] }
        ]);
    });

    it(`returns the catalog entries of a type`, () => {
        expect(grueneCatalogEntries(catalog, `unit`).length).toBe(4);
        expect(grueneCatalogEntries(catalog, `gender`)).toEqual(catalog.genders!);
        expect(grueneCatalogEntries({ available: false }, `role`)).toEqual([]);
        expect(grueneCatalogEntries(null, `role`)).toEqual([]);
    });

    it(`searches without case and diacritics`, () => {
        expect(grueneSearchText(`LV Thüringen`)).toBe(`lv thuringen`);
        const units = grueneCatalogEntries(catalog, `unit`);
        expect(grueneSearchEntries(units, `thuringen`).map(entry => entry.key)).toEqual([`lv-th`]);
        // All words must match, also the type.
        expect(grueneSearchEntries(units, `kreis jena`).map(entry => entry.key)).toEqual([`kv-jena`]);
        // Chosen entries are left out, the number of results is limited.
        expect(grueneSearchEntries(units, ``, [`bv`], 2).map(entry => entry.key)).toEqual([`lv-th`, `kv-erfurt`]);
    });

    it(`shows unknown keys`, () => {
        const units = grueneCatalogEntries(catalog, `unit`);
        expect(grueneEntryName(units, `lv-th`)).toBe(`LV Thüringen`);
        expect(grueneEntryName(units, `kv-weg`)).toBe(`kv-weg`);
        expect(grueneIsUnknownKey(units, `kv-weg`)).toBeTrue();
        expect(grueneIsUnknownKey(units, `bv`)).toBeFalse();
    });
});
