// GRUENE: Stimmkarte (Wunsch 8)
import type {
    GrueneVoteCard,
    GrueneVoteCardLevel,
    GrueneVoteCardMember
} from '@app/gateways/presenter/gruene-vote-card-presenter.service';

import {
    grueneFilterLevels,
    grueneFindMember,
    grueneGenderText,
    grueneLevelWarnings,
    grueneOwnLevelNames,
    grueneProblemText,
    grueneQuotaText,
    grueneSearchText,
    grueneSeatsText,
    grueneTransferTargets,
    grueneVoteCardMenuVisible,
    grueneVoteCardStatus
} from './gruene-vote-card-logic';

function member(id: number, data: Partial<GrueneVoteCardMember> = {}): GrueneVoteCardMember {
    return {
        meeting_user_id: id,
        user_id: id + 100,
        name: `Person ${id}`,
        role: `delegate`,
        gender: `female`,
        female: true,
        present: true,
        several_structure_levels: false,
        vote_delegated_to: null,
        vote_delegations_from: [],
        can_act: false,
        ...data
    };
}

function level(members: GrueneVoteCardMember[], data: Partial<GrueneVoteCardLevel> = {}): GrueneVoteCardLevel {
    return {
        id: 1,
        name: `KV Erfurt`,
        color: null,
        seats: 4,
        vote_cards: 4,
        female_holders: 2,
        required_female: 2,
        members,
        ...data
    };
}

describe(`gruene vote card logic`, () => {
    const anna = member(1, {
        can_act: true,
        transfer_problem: null,
        transfer_targets: [
            { meeting_user_id: 5, problem: null },
            { meeting_user_id: 6, problem: `quota` },
            { meeting_user_id: 99, problem: null }
        ]
    });
    const frida = member(5, { role: `substitute` });
    const max = member(6, { role: `substitute`, gender: `diverse`, female: false });
    const data: GrueneVoteCard = {
        enabled: true,
        can_manage: false,
        own_meeting_user_id: 1,
        own_role: `delegate`,
        structure_levels: [level([anna, frida, max])],
        without_structure_level: [member(7, { name: `Ohne` })]
    };

    it(`finds members in all structure levels and without one`, () => {
        expect(grueneFindMember(data, 6)).toBe(max);
        expect(grueneFindMember(data, 7)?.name).toBe(`Ohne`);
        expect(grueneFindMember(data, 42)).toBeNull();
        expect(grueneFindMember(data, null)).toBeNull();
        expect(grueneOwnLevelNames(data)).toEqual([`KV Erfurt`]);
    });

    it(`lists the substitute delegates with their problems`, () => {
        // Unknown people are left out.
        expect(grueneTransferTargets(data, anna)).toEqual([
            { member: frida, problem: null },
            { member: max, problem: `quota` }
        ]);
        expect(grueneTransferTargets(data, frida)).toEqual([]);
    });

    it(`describes who holds a vote card`, () => {
        expect(grueneVoteCardStatus(anna)).toEqual({ key: `Holds own vote card` });
        expect(grueneVoteCardStatus(member(2, { vote_delegated_to: { meeting_user_id: 5, name: `Frida` } }))).toEqual({
            key: `Transferred to {{name}}`,
            params: { name: `Frida` }
        });
        expect(
            grueneVoteCardStatus(
                member(5, {
                    role: `substitute`,
                    vote_delegations_from: [
                        { meeting_user_id: 2, name: `Carl` },
                        { meeting_user_id: 3, name: `Dirk` }
                    ]
                })
            )
        ).toEqual({ key: `Holds the vote card of {{name}}`, params: { name: `Carl, Dirk` } });
        expect(grueneVoteCardStatus(frida)).toEqual({ key: `No vote card` });
    });

    it(`names genders and problems`, () => {
        expect(grueneGenderText(max)).toBe(`diverse`);
        expect(grueneGenderText(member(8, { gender: null }))).toBe(`Not stated`);
        expect(grueneProblemText(`quota`)).toBe(`Not possible because of the minimum gender quota`);
        expect(grueneProblemText(`poll_running`)).toBe(
            `While a vote is running, vote cards cannot be transferred or taken back.`
        );
    });

    it(`summarizes a structure level`, () => {
        expect(grueneSeatsText(level([]))).toEqual({
            key: `Delegates: {{count}} of {{seats}} seats`,
            params: { count: 4, seats: 4 }
        });
        expect(grueneSeatsText(level([], { seats: null, vote_cards: 3 }))).toEqual({
            key: `Delegates: {{count}}`,
            params: { count: 3 }
        });
        expect(grueneQuotaText(level([], { female_holders: 1, vote_cards: 3, required_female: 2 }))).toEqual({
            key: `Vote cards with women: {{women}} of {{total}}, at least {{required}}`,
            params: { women: 1, total: 3, required: 2 }
        });
    });

    it(`warns about too many delegates and a missed quota`, () => {
        expect(grueneLevelWarnings(level([]), true)).toEqual([]);
        expect(
            grueneLevelWarnings(level([], { vote_cards: 5, seats: 4, female_holders: 2, required_female: 3 }), true)
        ).toEqual([
            `More delegates than seats.`,
            `Fewer vote cards with women than the minimum gender quota requires.`
        ]);
        // Without the quota only the seats count.
        expect(grueneLevelWarnings(level([], { female_holders: 0 }), false)).toEqual([]);
        expect(grueneLevelWarnings(level([], { seats: null, vote_cards: 9 }), false)).toEqual([]);
    });

    it(`shows the menu entry to delegates and people who see the participants`, () => {
        expect(grueneVoteCardMenuVisible(true, false, true)).toBeTrue();
        expect(grueneVoteCardMenuVisible(true, true, false)).toBeTrue();
        expect(grueneVoteCardMenuVisible(true, false, false)).toBeFalse();
        expect(grueneVoteCardMenuVisible(false, true, true)).toBeFalse();
    });

    // Ä2 (Weiterentwicklungen II): Gliederungen suchen
    describe(`search for structure levels`, () => {
        const levels = [
            level([], { id: 1, name: `KV Erfurt` }),
            level([], { id: 2, name: `KV Weimarer Land` }),
            level([], { id: 3, name: `KV Saale-Holzland-Kreis` }),
            level([], { id: 4, name: `Grüne Jugend Thüringen` })
        ];
        const ids = (result: GrueneVoteCardLevel[]): number[] => result.map(item => item.id);

        it(`finds all levels without a search`, () => {
            expect(ids(grueneFilterLevels(levels, ``))).toEqual([1, 2, 3, 4]);
            expect(ids(grueneFilterLevels(levels, `   `))).toEqual([1, 2, 3, 4]);
            expect(ids(grueneFilterLevels(levels, null))).toEqual([1, 2, 3, 4]);
        });

        it(`finds parts of names regardless of case`, () => {
            expect(ids(grueneFilterLevels(levels, `erf`))).toEqual([1]);
            expect(ids(grueneFilterLevels(levels, `kv`))).toEqual([1, 2, 3]);
            expect(ids(grueneFilterLevels(levels, `HOLZLAND`))).toEqual([3]);
        });

        it(`needs every word, in any order`, () => {
            expect(ids(grueneFilterLevels(levels, `land kv`))).toEqual([2, 3]);
            expect(ids(grueneFilterLevels(levels, `weimar land`))).toEqual([2]);
            expect(ids(grueneFilterLevels(levels, `kv jugend`))).toEqual([]);
        });

        it(`ignores accents`, () => {
            expect(ids(grueneFilterLevels(levels, `grune`))).toEqual([4]);
            expect(ids(grueneFilterLevels(levels, `thüringen`))).toEqual([4]);
            expect(grueneSearchText(`  Grüne   Jugend `)).toBe(`grune jugend`);
        });
    });
});
