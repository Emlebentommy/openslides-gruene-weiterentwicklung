// GRUENE: Wahlblöcke (Weiterentwicklungen III, 1). Logic without Angular, see
// gruene-assignment-block-logic.spec.ts.
import type { Id } from '@app/domain/definitions/key-types';

export interface GrueneBlockAssignmentData {
    id: Id;
    title?: string;
    sequential_number?: number;
    gruene_assignment_block_id?: Id | null;
    gruene_assignment_block_weight?: number | null;
}

/**
 * The elections of a block in their order: by their position in the block,
 * elections without position last, then by number.
 */
export function grueneSortBlockAssignments<T extends GrueneBlockAssignmentData>(assignments: T[]): T[] {
    const weight = (assignment: T): number => assignment.gruene_assignment_block_weight ?? Number.MAX_SAFE_INTEGER;
    return [...assignments].sort(
        (a, b) => weight(a) - weight(b) || (a.sequential_number ?? 0) - (b.sequential_number ?? 0) || a.id - b.id
    );
}

/** The blocks by title, numbers in titles in their natural order. */
export function grueneSortBlocks<T extends { id: Id; title?: string }>(blocks: T[]): T[] {
    const collator = new Intl.Collator(`de`, { numeric: true, sensitivity: `base` });
    return [...blocks].sort((a, b) => collator.compare(a.title ?? ``, b.title ?? ``) || a.id - b.id);
}

/** A copy of the list with the element at from moved to to. */
export function grueneMoveId(ids: Id[], from: number, to: number): Id[] {
    if (from < 0 || from >= ids.length || to < 0 || to >= ids.length || from === to) {
        return [...ids];
    }
    const result = [...ids];
    const [moved] = result.splice(from, 1);
    result.splice(to, 0, moved);
    return result;
}

/**
 * The elections that can be added to a block: all elections of the meeting
 * that are not in it, by number. Elections of another block move.
 */
export function grueneAddableAssignments<T extends GrueneBlockAssignmentData>(
    assignments: T[],
    blockId: Id,
    meetingId: Id | null,
    meetingIdOf: (assignment: T) => Id | undefined
): T[] {
    return assignments
        .filter(
            assignment =>
                (!meetingId || meetingIdOf(assignment) === meetingId) &&
                assignment.gruene_assignment_block_id !== blockId
        )
        .sort((a, b) => (a.sequential_number ?? 0) - (b.sequential_number ?? 0) || a.id - b.id);
}

/** A title for a block: trimmed, null if empty. */
export function grueneBlockTitle(title: string | null | undefined): string | null {
    const trimmed = (title ?? ``).trim();
    return trimmed || null;
}

/** A number with its noun, e.g. "1 election" or "3 elections", translated. */
export function grueneCountText(
    translate: { instant: (key: string) => string },
    count: number,
    one: string,
    many: string
): string {
    return count === 1 ? translate.instant(one) : translate.instant(many).replace(`{{count}}`, String(count));
}
