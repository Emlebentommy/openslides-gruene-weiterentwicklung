// GRUENE: Sherpa-Import (Wunsch 3, Änderungswunsch Ä7)
//
// Logic of the page "Sherpa import" without Angular, so that it can be tested
// alone. A permission group ("Berechtigungsgruppe", model gruene_sherpa_rule)
// consists of a unit and a group of this unit in Sherpa and gives groups of
// the meeting.
import { Id } from '@app/domain/definitions/key-types';
import { GrueneSherpaRule, GrueneSherpaSyncResult } from '@app/domain/models/gruene-sherpa/gruene-sherpa-rule';
import type {
    GrueneSherpaCatalog,
    GrueneSherpaCatalogEntry,
    GrueneSherpaGroup,
    GrueneSherpaPreviewRule
} from '@app/gateways/presenter/gruene-sherpa-presenter.service';
import type { GrueneSherpaRuleChanges } from '@app/gateways/repositories/gruene-sherpa/gruene-sherpa-rule-repository.service';

/** Number of units that the search shows at most. */
export const GRUENE_SHERPA_MAX_SEARCH_RESULTS = 300;

/** Limit of the backend (checks.py). */
export const GRUENE_SHERPA_MAX_RULES = 100;

/** The numbers of a synchronization with their labels, in this order. */
export const GRUENE_SHERPA_RESULT_LABELS: [keyof GrueneSherpaSyncResult, string][] = [
    [`members`, `Members found`],
    [`created`, `New accounts`],
    [`added`, `Existing accounts added`],
    [`changed`, `Groups changed`],
    [`removed`, `Removed from the meeting`],
    [`unchanged`, `Unchanged`]
];

type StoredRule = Pick<GrueneSherpaRule, `id` | `unit` | `sherpa_group` | `group_ids`>;

/**
 * A permission group as the page holds it. Stored ones have an id, new ones
 * not. The key stays the same while editing, also for new ones. unit and
 * sherpa_group are empty until chosen.
 */
export interface GrueneSherpaRuleDraft {
    key: number;
    id?: Id;
    unit: string;
    sherpa_group: string;
    group_ids: Id[];
}

export function grueneDraftFromRule(rule: StoredRule, key: number): GrueneSherpaRuleDraft {
    return {
        key,
        id: rule.id,
        unit: rule.unit ?? ``,
        sherpa_group: rule.sherpa_group ?? ``,
        group_ids: [...(rule.group_ids ?? [])]
    };
}

export function grueneEmptyDraft(key: number, groupIds: Id[] = []): GrueneSherpaRuleDraft {
    return { key, unit: ``, sherpa_group: ``, group_ids: [...groupIds] };
}

/** True if unit and group in Sherpa are chosen. */
export function grueneHasSherpaGroup(draft: Pick<GrueneSherpaRuleDraft, `unit` | `sherpa_group`>): boolean {
    return !!draft.unit && !!draft.sherpa_group;
}

/** A permission group can be saved with a unit, a group in Sherpa and a group of the meeting. */
export function grueneIsDraftComplete(draft: GrueneSherpaRuleDraft): boolean {
    return grueneHasSherpaGroup(draft) && draft.group_ids.length > 0;
}

function normalizedRule(rule: Pick<GrueneSherpaRuleDraft, `unit` | `sherpa_group` | `group_ids`>): string {
    return JSON.stringify({
        unit: rule.unit ?? ``,
        sherpa_group: rule.sherpa_group ?? ``,
        group_ids: [...(rule.group_ids ?? [])].sort((a, b) => a - b)
    });
}

function payload(draft: GrueneSherpaRuleDraft): GrueneSherpaPreviewRule {
    return { unit: draft.unit, sherpa_group: draft.sherpa_group, group_ids: [...draft.group_ids] };
}

/** The actions that turn the stored permission groups into the drafts. */
export function grueneRuleChanges(drafts: GrueneSherpaRuleDraft[], rules: StoredRule[]): GrueneSherpaRuleChanges {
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
 * True if the drafts and the stored permission groups have the same contents,
 * ignoring ids and order. After saving, the drafts are taken over from the
 * stored ones as soon as they have arrived.
 */
export function grueneSameRuleContents(drafts: GrueneSherpaRuleDraft[], rules: StoredRule[]): boolean {
    const a = drafts.map(draft => normalizedRule(draft)).sort();
    const b = rules.map(rule => normalizedRule(grueneDraftFromRule(rule, 0))).sort();
    return a.length === b.length && a.every((value, index) => value === b[index]);
}

export function grueneHasRuleChanges(drafts: GrueneSherpaRuleDraft[], rules: StoredRule[]): boolean {
    const changes = grueneRuleChanges(drafts, rules);
    return !!(changes.create.length || changes.update.length || changes.delete.length);
}

/**
 * The permission groups for the preview: all drafts with unit and group in
 * Sherpa, also without groups of the meeting (they only count their members).
 * keys are the keys of these drafts, in the order of the rules.
 */
export function gruenePreviewRules(drafts: GrueneSherpaRuleDraft[]): {
    rules: GrueneSherpaPreviewRule[];
    keys: number[];
} {
    const rules: GrueneSherpaPreviewRule[] = [];
    const keys: number[] = [];
    for (const draft of drafts) {
        if (grueneHasSherpaGroup(draft)) {
            rules.push(payload(draft));
            keys.push(draft.key);
        }
    }
    return { rules, keys };
}

// Search

/** Lower case without diacritics, so that "thuringen" finds "Thüringen". */
export function grueneSearchText(text: string): string {
    return text.normalize(`NFD`).replace(/[̀-ͯ]/g, ``).toLowerCase();
}

// Catalog entries, for the roles of the committee admins (Wunsch 6)

/** Number of catalog entries that the search of the committee admins shows at most. */
export const GRUENE_SHERPA_MAX_ENTRY_RESULTS = 50;

/**
 * The entries whose name, type or category contains all words of the query,
 * without the chosen ones. At most max entries.
 */
export function grueneSearchEntries(
    entries: GrueneSherpaCatalogEntry[],
    query: string,
    chosen: string[] = [],
    max = GRUENE_SHERPA_MAX_ENTRY_RESULTS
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

/** The name of an entry; unknown keys (e.g. removed from Sherpa) stay visible. */
export function grueneEntryName(entries: GrueneSherpaCatalogEntry[], key: string): string {
    return entries.find(entry => entry.key === key)?.name ?? key;
}

export function grueneIsUnknownKey(entries: GrueneSherpaCatalogEntry[], key: string): boolean {
    return !entries.some(entry => entry.key === key);
}

// Units

function byName(a: { name: string }, b: { name: string }): number {
    return a.name.localeCompare(b.name, `de`);
}

/** The units that the Sherpa import offers: those with groups. */
export function grueneImportUnits(catalog: GrueneSherpaCatalog | null): GrueneSherpaCatalogEntry[] {
    if (!catalog?.available) {
        return [];
    }
    const withGroups = new Set((catalog.groups ?? []).map(group => group.unit));
    return (catalog.units ?? []).filter(unit => withGroups.has(unit.key));
}

/**
 * A section of the unit search. Units at the top (the Bundesverband) have no
 * label. Every Landesverband has its own section with itself and the units
 * below it (the Kreisverbände).
 */
export interface GrueneSherpaUnitSection {
    label: string | null;
    units: GrueneSherpaCatalogEntry[];
}

/**
 * The units whose name, type or Landesverband contains all words of the query,
 * in sections. At most max units.
 */
export function grueneUnitSections(
    catalog: GrueneSherpaCatalog | null,
    query: string,
    max = GRUENE_SHERPA_MAX_SEARCH_RESULTS
): GrueneSherpaUnitSection[] {
    const units = grueneImportUnits(catalog);
    const byKey = new Map(units.map(unit => [unit.key, unit]));
    const isTop = (unit: GrueneSherpaCatalogEntry): boolean => !unit.parent || !byKey.has(unit.parent);
    // The unit right below the top that a unit belongs to, e.g. the Landesverband of a Kreisverband.
    const sectionHead = (unit: GrueneSherpaCatalogEntry): GrueneSherpaCatalogEntry | null => {
        if (isTop(unit)) {
            return null;
        }
        let current = unit;
        const seen = new Set<string>();
        while (!isTop(byKey.get(current.parent!)!) && !seen.has(current.key)) {
            seen.add(current.key);
            current = byKey.get(current.parent!)!;
        }
        return current;
    };
    const words = grueneSearchText(query)
        .split(/\s+/)
        .filter(word => word);
    const top: GrueneSherpaCatalogEntry[] = [];
    const sections = new Map<string, { head: GrueneSherpaCatalogEntry; units: GrueneSherpaCatalogEntry[] }>();
    for (const unit of units) {
        const head = sectionHead(unit);
        const text = grueneSearchText(`${unit.name} ${unit.type ?? ``} ${head?.name ?? ``}`);
        if (!words.every(word => text.includes(word))) {
            continue;
        }
        if (!head) {
            top.push(unit);
        } else {
            if (!sections.has(head.key)) {
                sections.set(head.key, { head, units: [] });
            }
            sections.get(head.key)!.units.push(unit);
        }
    }
    const result: GrueneSherpaUnitSection[] = [];
    let count = 0;
    const add = (label: string | null, sectionUnits: GrueneSherpaCatalogEntry[]): void => {
        const shown = sectionUnits.slice(0, Math.max(0, max - count));
        if (shown.length) {
            result.push({ label, units: shown });
            count += shown.length;
        }
    };
    add(null, top.sort(byName));
    for (const { head, units: sectionUnits } of [...sections.values()].sort((a, b) => byName(a.head, b.head))) {
        // The Landesverband itself first, then the units below it.
        add(
            head.name,
            sectionUnits.sort((a, b) => (a === head ? -1 : b === head ? 1 : byName(a, b)))
        );
    }
    return result;
}

/** The name of a unit; unknown keys (e.g. removed from Sherpa) stay visible. */
export function grueneUnitName(catalog: GrueneSherpaCatalog | null, key: string): string {
    return catalog?.units?.find(unit => unit.key === key)?.name ?? key;
}

export function grueneIsUnknownUnit(catalog: GrueneSherpaCatalog | null, key: string): boolean {
    return !!key && !!catalog?.available && !grueneImportUnits(catalog).some(unit => unit.key === key);
}

// Groups in Sherpa

/** A section of the group selection: groups without category first, without label. */
export interface GrueneSherpaGroupSection {
    label: string | null;
    groups: GrueneSherpaGroup[];
}

export function grueneUnitGroups(catalog: GrueneSherpaCatalog | null, unit: string): GrueneSherpaGroup[] {
    return catalog?.available ? (catalog.groups ?? []).filter(group => group.unit === unit) : [];
}

/** The groups of a unit by category, in the order of the catalog. */
export function grueneGroupSections(catalog: GrueneSherpaCatalog | null, unit: string): GrueneSherpaGroupSection[] {
    const sections = new Map<string, GrueneSherpaGroup[]>();
    for (const group of grueneUnitGroups(catalog, unit)) {
        const label = group.category ?? ``;
        if (!sections.has(label)) {
            sections.set(label, []);
        }
        sections.get(label)!.push(group);
    }
    const uncategorized = sections.get(``);
    sections.delete(``);
    return [
        ...(uncategorized ? [{ label: null, groups: uncategorized }] : []),
        ...[...sections.entries()].map(([label, groups]) => ({ label, groups }))
    ];
}

export function grueneGroupName(catalog: GrueneSherpaCatalog | null, unit: string, key: string): string {
    return grueneUnitGroups(catalog, unit).find(group => group.key === key)?.name ?? key;
}

export function grueneIsUnknownGroup(catalog: GrueneSherpaCatalog | null, unit: string, key: string): boolean {
    return !!key && !!catalog?.available && !grueneUnitGroups(catalog, unit).some(group => group.key === key);
}

/**
 * The group in Sherpa after choosing another unit: the same group if the new
 * unit has it (e.g. "Alle Mitglieder der Gliederung" or the Vorstand), else
 * none.
 */
export function grueneGroupForUnit(catalog: GrueneSherpaCatalog | null, unit: string, group: string): string {
    return grueneUnitGroups(catalog, unit).some(candidate => candidate.key === group) ? group : ``;
}
