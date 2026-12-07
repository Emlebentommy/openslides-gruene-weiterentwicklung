// GRUENE: Teilnehmende über Sherpa-Regeln (Wunsch 3)
//
// Logic of the rule editor without Angular, so that it can be tested alone.
import { Id } from '@app/domain/definitions/key-types';
import {
    GrueneSherpaCondition,
    GrueneSherpaConditionType,
    GrueneSherpaRule,
    GrueneSherpaSyncResult
} from '@app/domain/models/gruene-sherpa/gruene-sherpa-rule';
import type {
    GrueneSherpaCatalog,
    GrueneSherpaCatalogEntry,
    GrueneSherpaPreviewRule
} from '@app/gateways/presenter/gruene-sherpa-presenter.service';
import type { GrueneSherpaRuleChanges } from '@app/gateways/repositories/gruene-sherpa/gruene-sherpa-rule-repository.service';

export const GRUENE_SHERPA_CONDITION_TYPES: GrueneSherpaConditionType[] = [`unit`, `role`, `gender`];

export const GRUENE_SHERPA_CONDITION_LABELS: Record<GrueneSherpaConditionType, string> = {
    unit: `Organizational unit`,
    role: `Role, function or mandate`,
    gender: `Gender`
};

/** Number of search results that the editor shows at most. */
export const GRUENE_SHERPA_MAX_SEARCH_RESULTS = 50;

/** Limits of the backend (conditions.py). */
export const GRUENE_SHERPA_MAX_RULES = 100;
export const GRUENE_SHERPA_MAX_CONDITIONS = 20;

/** The numbers of a synchronization with their labels, in this order. */
export const GRUENE_SHERPA_RESULT_LABELS: [keyof GrueneSherpaSyncResult, string][] = [
    [`members`, `Members found`],
    [`created`, `New accounts`],
    [`added`, `Existing accounts added`],
    [`changed`, `Groups changed`],
    [`removed`, `Removed from the meeting`],
    [`unchanged`, `Unchanged`]
];

/**
 * A rule as the editor holds it. Stored rules have an id, new ones not. The key
 * stays the same while editing, also for new rules.
 */
export interface GrueneSherpaRuleDraft {
    key: number;
    id?: Id;
    name: string;
    conditions: GrueneSherpaCondition[];
    group_ids: Id[];
}

export function grueneDraftFromRule(
    rule: Pick<GrueneSherpaRule, `id` | `name` | `conditions` | `group_ids`>,
    key: number
): GrueneSherpaRuleDraft {
    return {
        key,
        id: rule.id,
        name: rule.name ?? ``,
        conditions: (rule.conditions ?? []).map(condition => ({
            type: condition.type,
            values: [...condition.values]
        })),
        group_ids: [...(rule.group_ids ?? [])]
    };
}

export function grueneEmptyDraft(key: number, groupIds: Id[] = []): GrueneSherpaRuleDraft {
    return { key, name: ``, conditions: [{ type: `unit`, values: [] }], group_ids: [...groupIds] };
}

/** A rule can be saved with at least one condition, all with values, and a group. */
export function grueneIsDraftComplete(draft: GrueneSherpaRuleDraft): boolean {
    return (
        draft.conditions.length > 0 &&
        draft.conditions.every(condition => condition.values.length > 0) &&
        draft.group_ids.length > 0
    );
}

function normalizedRule(rule: Pick<GrueneSherpaRuleDraft, `name` | `conditions` | `group_ids`>): string {
    return JSON.stringify({
        name: (rule.name ?? ``).trim(),
        conditions: (rule.conditions ?? []).map(condition => ({
            type: condition.type,
            values: [...condition.values].sort()
        })),
        group_ids: [...(rule.group_ids ?? [])].sort((a, b) => a - b)
    });
}

function payload(draft: GrueneSherpaRuleDraft): Pick<GrueneSherpaRule, `name` | `conditions` | `group_ids`> {
    return {
        name: draft.name.trim() || null,
        conditions: draft.conditions.map(condition => ({ type: condition.type, values: [...condition.values] })),
        group_ids: [...draft.group_ids]
    };
}

/** The actions that turn the stored rules into the drafts. */
export function grueneRuleChanges(
    drafts: GrueneSherpaRuleDraft[],
    rules: Pick<GrueneSherpaRule, `id` | `name` | `conditions` | `group_ids`>[]
): GrueneSherpaRuleChanges {
    const draftIds = new Set(drafts.filter(draft => draft.id).map(draft => draft.id));
    const rulesById = new Map(rules.map(rule => [rule.id, rule]));
    return {
        delete: rules.filter(rule => !draftIds.has(rule.id)).map(rule => rule.id),
        update: drafts
            .filter(draft => draft.id && rulesById.has(draft.id))
            .filter(draft => normalizedRule(draft) !== normalizedRule(grueneDraftFromRule(rulesById.get(draft.id)!, 0)))
            .map(draft => ({ id: draft.id!, ...payload(draft) })),
        create: drafts.filter(draft => !draft.id || !rulesById.has(draft.id)).map(payload)
    };
}

/**
 * True if the drafts and the rules have the same contents, ignoring ids and
 * order. After saving, the drafts are taken over from the stored rules as soon
 * as they have arrived.
 */
export function grueneSameRuleContents(
    drafts: GrueneSherpaRuleDraft[],
    rules: Pick<GrueneSherpaRule, `id` | `name` | `conditions` | `group_ids`>[]
): boolean {
    const a = drafts.map(draft => normalizedRule(draft)).sort();
    const b = rules.map(rule => normalizedRule(grueneDraftFromRule(rule, 0))).sort();
    return a.length === b.length && a.every((value, index) => value === b[index]);
}

export function grueneHasRuleChanges(
    drafts: GrueneSherpaRuleDraft[],
    rules: Pick<GrueneSherpaRule, `id` | `name` | `conditions` | `group_ids`>[]
): boolean {
    const changes = grueneRuleChanges(drafts, rules);
    return !!(changes.create.length || changes.update.length || changes.delete.length);
}

/**
 * The rules for the preview: all drafts whose conditions all have values, also
 * without groups (they only count their members). keys are the keys of these
 * drafts, in the order of the rules.
 */
export function gruenePreviewRules(drafts: GrueneSherpaRuleDraft[]): {
    rules: GrueneSherpaPreviewRule[];
    keys: number[];
} {
    const rules: GrueneSherpaPreviewRule[] = [];
    const keys: number[] = [];
    for (const draft of drafts) {
        if (draft.conditions.length && draft.conditions.every(condition => condition.values.length)) {
            rules.push({ conditions: payload(draft).conditions!, group_ids: [...draft.group_ids] });
            keys.push(draft.key);
        }
    }
    return { rules, keys };
}

export function grueneCatalogEntries(
    catalog: GrueneSherpaCatalog | null,
    type: GrueneSherpaConditionType
): GrueneSherpaCatalogEntry[] {
    if (!catalog?.available) {
        return [];
    }
    switch (type) {
        case `gender`:
            return catalog.genders ?? [];
        case `unit`:
            return catalog.units ?? [];
        case `role`:
            return catalog.roles ?? [];
    }
}

/** Lower case without diacritics, so that "thuringen" finds "Thüringen". */
export function grueneSearchText(text: string): string {
    return text.normalize(`NFD`).replace(/[̀-ͯ]/g, ``).toLowerCase();
}

/**
 * Catalog entries whose name contains all words of the query, without the
 * already chosen ones.
 */
export function grueneSearchEntries(
    entries: GrueneSherpaCatalogEntry[],
    query: string,
    chosen: string[] = [],
    max = GRUENE_SHERPA_MAX_SEARCH_RESULTS
): GrueneSherpaCatalogEntry[] {
    const words = grueneSearchText(query)
        .split(/\s+/)
        .filter(word => word);
    const exclude = new Set(chosen);
    const result: GrueneSherpaCatalogEntry[] = [];
    for (const entry of entries) {
        if (exclude.has(entry.key)) {
            continue;
        }
        const text = grueneSearchText(`${entry.name} ${entry.type ?? ``} ${entry.category ?? ``}`);
        if (words.every(word => text.includes(word))) {
            result.push(entry);
            if (result.length >= max) {
                break;
            }
        }
    }
    return result;
}

/** The name of a key; unknown keys (e.g. removed from Sherpa) stay visible. */
export function grueneEntryName(entries: GrueneSherpaCatalogEntry[], key: string): string {
    return entries.find(entry => entry.key === key)?.name ?? key;
}

export function grueneIsUnknownKey(entries: GrueneSherpaCatalogEntry[], key: string): boolean {
    return !entries.some(entry => entry.key === key);
}
