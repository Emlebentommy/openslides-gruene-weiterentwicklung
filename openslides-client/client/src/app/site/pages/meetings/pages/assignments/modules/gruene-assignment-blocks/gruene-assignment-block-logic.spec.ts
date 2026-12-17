// GRUENE: Wahlblöcke (Weiterentwicklungen III, 1)
import {
    grueneAddableAssignments,
    GrueneBlockAssignmentData,
    grueneBlockTitle,
    grueneCountText,
    grueneMoveId,
    grueneSortBlockAssignments,
    grueneSortBlocks
} from './gruene-assignment-block-logic';

type Data = GrueneBlockAssignmentData & { meeting_id: number };

function assignment(id: number, data: Partial<Data> = {}): Data {
    return { id, title: `Wahl ${id}`, sequential_number: id, meeting_id: 1, ...data };
}

const ids = (list: { id: number }[]): number[] => list.map(item => item.id);

describe(`gruene assignment block logic`, () => {
    it(`sorts the elections of a block by position, then by number`, () => {
        const list = [
            assignment(1, { gruene_assignment_block_weight: 3 }),
            assignment(2, { gruene_assignment_block_weight: 1 }),
            assignment(3, { gruene_assignment_block_weight: null }),
            assignment(4, { gruene_assignment_block_weight: 2 }),
            assignment(5)
        ];
        expect(ids(grueneSortBlockAssignments(list))).toEqual([2, 4, 1, 3, 5]);
        expect(ids(list)).toEqual([1, 2, 3, 4, 5]);
    });

    it(`sorts blocks by title with numbers in natural order`, () => {
        const blocks = [
            { id: 1, title: `Wahlgang 10` },
            { id: 2, title: `wahlgang 2` },
            { id: 3, title: `Länderrat` },
            { id: 4, title: `Landesvorstand` }
        ];
        expect(ids(grueneSortBlocks(blocks))).toEqual([3, 4, 2, 1]);
    });

    it(`moves an id`, () => {
        expect(grueneMoveId([1, 2, 3], 2, 0)).toEqual([3, 1, 2]);
        expect(grueneMoveId([1, 2, 3], 0, 1)).toEqual([2, 1, 3]);
        expect(grueneMoveId([1, 2, 3], 0, 3)).toEqual([1, 2, 3]);
        expect(grueneMoveId([1, 2, 3], -1, 0)).toEqual([1, 2, 3]);
    });

    it(`offers the elections of the meeting that are not in the block`, () => {
        const list = [
            assignment(3, { gruene_assignment_block_id: 7 }),
            assignment(1, { gruene_assignment_block_id: 8 }),
            assignment(2),
            assignment(4, { meeting_id: 2 })
        ];
        expect(ids(grueneAddableAssignments(list, 7, 1, item => item.meeting_id))).toEqual([1, 2]);
    });

    it(`cleans block titles`, () => {
        expect(grueneBlockTitle(`  Wahl Landesvorstand `)).toBe(`Wahl Landesvorstand`);
        expect(grueneBlockTitle(`   `)).toBeNull();
        expect(grueneBlockTitle(null)).toBeNull();
    });

    it(`writes counts with their noun`, () => {
        const translate = { instant: (key: string): string => `[${key}]` };
        expect(grueneCountText(translate, 1, `1 election`, `{{count}} elections`)).toBe(`[1 election]`);
        expect(grueneCountText(translate, 3, `1 election`, `{{count}} elections`)).toBe(`[3 elections]`);
        expect(grueneCountText(translate, 0, `1 election`, `{{count}} elections`)).toBe(`[0 elections]`);
    });
});
