// GRUENE: Redeboxen (Weiterentwicklungen II)
import { SpeechState } from '@app/domain/models/speakers/speech-state';

import {
    GRUENE_MAX_DRAW,
    grueneAddLabel,
    GrueneBoxEntryData,
    grueneButtonHints,
    grueneCountEntries,
    grueneDrawCount,
    grueneDrawnNames,
    grueneEntriesOfBox,
    grueneEntriesOfList,
    grueneIsWaiting,
    grueneNextBox,
    grueneNotAddableUserIds,
    GrueneOwnBoxInput,
    grueneOwnBoxState,
    grueneOwnEntryText,
    GrueneParticipantData,
    grueneSkipReason,
    grueneSortEntries
} from './gruene-speech-box-logic';

const ME = 10;

function input(changes: Partial<GrueneOwnBoxInput> = {}): GrueneOwnBoxInput {
    return {
        canEnter: true,
        meetingUserId: ME,
        entries: [],
        speakers: [],
        allowMultipleSpeakers: false,
        closed: false,
        canManage: false,
        present: true,
        quoted: false,
        female: false,
        ...changes
    };
}

describe(`gruene speech box logic`, () => {
    const entries: GrueneBoxEntryData[] = [
        { id: 1, box: `open`, meeting_user_id: 20, created: 300 },
        { id: 2, box: `women`, meeting_user_id: 21, created: 100 },
        { id: 3, box: `open`, meeting_user_id: 22, created: 200 },
        { id: 4, box: `open` }
    ];

    it(`shows only the entries that the list of speakers still names`, () => {
        const stored = [
            { id: 1, box: `open` as const, list_of_speakers_id: 7 },
            { id: 2, box: `women` as const, list_of_speakers_id: 7 },
            { id: 3, box: `open` as const, list_of_speakers_id: 8 },
            { id: 4, box: `open` as const, list_of_speakers_id: 7 }
        ];
        const ids = (list: { id: number }[]): number[] => list.map(entry => entry.id);
        expect(ids(grueneEntriesOfList(stored, 7, [1, 2, 4]))).toEqual([1, 2, 4]);
        // Entry 2 was drawn, the store still has it.
        expect(ids(grueneEntriesOfList(stored, 7, [1, 4]))).toEqual([1, 4]);
        // An id of another list of speakers does not count.
        expect(ids(grueneEntriesOfList(stored, 7, [1, 3]))).toEqual([1]);
        // The box is empty: the autoupdate sends null.
        expect(grueneEntriesOfList(stored, 7, null)).toEqual([]);
        expect(grueneEntriesOfList(stored, undefined, [1, 2])).toEqual([]);
    });

    it(`counts the entries per box`, () => {
        expect(grueneCountEntries(entries)).toEqual({ open: 3, women: 1, total: 4 });
        expect(grueneCountEntries([])).toEqual({ open: 0, women: 0, total: 0 });
    });

    it(`sorts the entries of a box by the time they went in`, () => {
        expect(grueneEntriesOfBox(entries, `open`).map(entry => entry.id)).toEqual([4, 3, 1]);
        expect(grueneEntriesOfBox(entries, `women`).map(entry => entry.id)).toEqual([2]);
        expect(grueneSortEntries(entries).map(entry => entry.id)).toEqual([4, 2, 3, 1]);
    });

    it(`knows who waits with a normal speech`, () => {
        expect(grueneIsWaiting([{ meeting_user_id: ME }], ME)).toBe(true);
        expect(grueneIsWaiting([{ meeting_user_id: ME, begin_time: 5 }], ME)).toBe(false);
        expect(grueneIsWaiting([{ meeting_user_id: ME, point_of_order: true }], ME)).toBe(false);
        expect(grueneIsWaiting([{ meeting_user_id: ME, speech_state: SpeechState.INTERPOSED_QUESTION }], ME)).toBe(
            false
        );
        expect(grueneIsWaiting([{ meeting_user_id: ME, speech_state: SpeechState.INTERVENTION }], ME)).toBe(false);
        expect(grueneIsWaiting([{ meeting_user_id: ME, speech_state: SpeechState.PRO }], ME)).toBe(true);
        expect(grueneIsWaiting([{ meeting_user_id: ME, answer: true }], ME)).toBe(false);
        expect(grueneIsWaiting([{ meeting_user_id: 11 }], ME)).toBe(false);
        expect(grueneIsWaiting([{ meeting_user_id: ME }], null)).toBe(false);
    });

    it(`offers one box without quoting`, () => {
        const state = grueneOwnBoxState(input());
        expect(state.ownEntry).toBeNull();
        expect(state.buttons).toEqual([{ box: `open`, label: `Into the speech box`, disabledReason: null }]);
    });

    it(`offers two boxes with quoting, the box for women only for women`, () => {
        let state = grueneOwnBoxState(input({ quoted: true }));
        expect(state.buttons.map(button => [button.box, button.disabledReason])).toEqual([
            [`open`, null],
            [`women`, `Only women can go into the speech box for women.`]
        ]);
        state = grueneOwnBoxState(input({ quoted: true, female: true }));
        expect(state.buttons.map(button => button.disabledReason)).toEqual([null, null]);
    });

    it(`disables the boxes for closed lists and absent participants`, () => {
        let state = grueneOwnBoxState(input({ closed: true, quoted: true, female: true }));
        expect(state.buttons.map(button => button.disabledReason)).toEqual([
            `The list of speakers is closed.`,
            `The list of speakers is closed.`
        ]);
        state = grueneOwnBoxState(input({ closed: true, canManage: true }));
        expect(state.buttons[0].disabledReason).toBeNull();
        state = grueneOwnBoxState(input({ present: false }));
        expect(state.buttons[0].disabledReason).toBe(`You have to be present to add yourself.`);
    });

    it(`shows each reason once and leaves the presence hint to the list of speakers`, () => {
        expect(grueneButtonHints(grueneOwnBoxState(input({ quoted: true })).buttons)).toEqual([
            `Only women can go into the speech box for women.`
        ]);
        expect(grueneButtonHints(grueneOwnBoxState(input({ quoted: true, closed: true })).buttons)).toEqual([
            `The list of speakers is closed.`
        ]);
        expect(grueneButtonHints(grueneOwnBoxState(input({ quoted: true, present: false })).buttons)).toEqual([]);
        expect(grueneButtonHints(grueneOwnBoxState(input({ quoted: true, female: true })).buttons)).toEqual([]);
    });

    it(`shows the own entry instead of the buttons`, () => {
        const own: GrueneBoxEntryData = { id: 7, box: `women`, meeting_user_id: ME };
        const state = grueneOwnBoxState(input({ entries: [...entries, own], quoted: true, female: true }));
        expect(state.ownEntry).toBe(own);
        expect(state.buttons).toEqual([]);
        expect(grueneOwnEntryText(own, true)).toBe(`You are in the box for women.`);
        expect(grueneOwnEntryText({ id: 8, box: `open` }, true)).toBe(`You are in the open box.`);
        expect(grueneOwnEntryText(own, false)).toBe(`You are in the speech box.`);
    });

    it(`offers no box to those who cannot go in or already wait`, () => {
        expect(grueneOwnBoxState(input({ canEnter: false })).buttons).toEqual([]);
        expect(grueneOwnBoxState(input({ meetingUserId: null })).buttons).toEqual([]);
        const speakers = [{ meeting_user_id: ME }];
        expect(grueneOwnBoxState(input({ speakers })).buttons).toEqual([]);
        expect(grueneOwnBoxState(input({ speakers, allowMultipleSpeakers: true })).buttons.length).toBe(1);
        // A point of order does not keep anybody out of the box.
        expect(
            grueneOwnBoxState(input({ speakers: [{ meeting_user_id: ME, point_of_order: true }] })).buttons.length
        ).toBe(1);
    });

    it(`keeps the number to draw between 1 and the number of entries`, () => {
        expect(grueneDrawCount(2, 5)).toBe(2);
        expect(grueneDrawCount(9, 5)).toBe(5);
        expect(grueneDrawCount(0, 5)).toBe(1);
        expect(grueneDrawCount(`3`, 5)).toBe(3);
        expect(grueneDrawCount(2.7, 5)).toBe(2);
        expect(grueneDrawCount(`abc`, 5)).toBe(1);
        expect(grueneDrawCount(null, 5)).toBe(1);
        expect(grueneDrawCount(3, 0)).toBe(1);
        expect(grueneDrawCount(5000, 5000)).toBe(GRUENE_MAX_DRAW);
    });

    it(`names the drawn participants in the order of the draw`, () => {
        const named = [
            { meeting_user_id: 20, name: `Anna` },
            { meeting_user_id: 22, name: `Carl` },
            { meeting_user_id: 23, name: `` }
        ];
        expect(grueneDrawnNames([22, 20, 23, 99], named, `?`)).toEqual([`Carl`, `Anna`, `?`, `?`]);
    });

    // Ä1 (Weiterentwicklungen II): Personen in die Redebox setzen
    describe(`putting participants into the box`, () => {
        const users: GrueneParticipantData[] = [
            { id: 1, meetingUserId: 11, present: true, female: true },
            { id: 2, meetingUserId: 12, present: true, female: false },
            { id: 3, meetingUserId: 13, present: false, female: true },
            { id: 4, meetingUserId: 14, present: true, female: true },
            { id: 5, meetingUserId: null, present: true, female: true }
        ];
        const base = {
            users,
            entries: [{ id: 1, box: `open` as const, meeting_user_id: 14 }],
            speakers: [{ meeting_user_id: 12 }],
            allowMultipleSpeakers: false,
            presentOnly: false,
            womenBox: false
        };

        it(`leaves out who is in a box, waits or is not in the meeting`, () => {
            expect(grueneNotAddableUserIds(base)).toEqual([2, 4, 5]);
        });

        it(`allows who waits if several speeches are allowed`, () => {
            expect(grueneNotAddableUserIds({ ...base, allowMultipleSpeakers: true })).toEqual([4, 5]);
        });

        it(`allows who waits with a point of order or has spoken`, () => {
            const speakers = [
                { meeting_user_id: 12, point_of_order: true },
                { meeting_user_id: 12, begin_time: 100 }
            ];
            expect(grueneNotAddableUserIds({ ...base, speakers })).toEqual([4, 5]);
        });

        it(`leaves out absent participants if only present ones may speak`, () => {
            expect(grueneNotAddableUserIds({ ...base, presentOnly: true })).toEqual([2, 3, 4, 5]);
        });

        it(`leaves out everybody but women for the box for women`, () => {
            expect(grueneNotAddableUserIds({ ...base, speakers: [], womenBox: true })).toEqual([2, 4, 5]);
        });

        it(`names the box in the label`, () => {
            expect(grueneAddLabel(false, `women`)).toBe(`Put a participant into the speech box`);
            expect(grueneAddLabel(true, `open`)).toBe(`Put a participant into the open box`);
            expect(grueneAddLabel(true, `women`)).toBe(`Put a participant into the box for women`);
        });
    });

    describe(`skipped in the draw`, () => {
        const skip = {
            meetingUserId: 12,
            speakers: [],
            allowMultipleSpeakers: false,
            presentOnly: false,
            present: true as boolean | null
        };

        it(`skips nobody by default`, () => {
            expect(grueneSkipReason(skip)).toBeNull();
        });

        it(`skips who waits on the list of speakers`, () => {
            const speakers = [{ meeting_user_id: 12 }];
            expect(grueneSkipReason({ ...skip, speakers })).toBe(`waiting`);
            expect(grueneSkipReason({ ...skip, speakers, allowMultipleSpeakers: true })).toBeNull();
            expect(grueneSkipReason({ ...skip, speakers: [{ meeting_user_id: 12, begin_time: 5 }] })).toBeNull();
        });

        it(`skips absent participants only if only present ones may speak`, () => {
            expect(grueneSkipReason({ ...skip, present: false })).toBeNull();
            expect(grueneSkipReason({ ...skip, present: false, presentOnly: true })).toBe(`absent`);
            expect(grueneSkipReason({ ...skip, present: null, presentOnly: true })).toBeNull();
        });
    });

    describe(`next box`, () => {
        it(`takes the box whose turn it is`, () => {
            expect(grueneNextBox(true, 2, 3)).toBe(`women`);
            expect(grueneNextBox(false, 2, 3)).toBe(`open`);
        });

        it(`takes the other box if nobody can be drawn from it`, () => {
            expect(grueneNextBox(true, 0, 3)).toBe(`open`);
            expect(grueneNextBox(false, 2, 0)).toBe(`women`);
        });

        it(`has no box if nobody can be drawn`, () => {
            expect(grueneNextBox(true, 0, 0)).toBeNull();
        });
    });
});
