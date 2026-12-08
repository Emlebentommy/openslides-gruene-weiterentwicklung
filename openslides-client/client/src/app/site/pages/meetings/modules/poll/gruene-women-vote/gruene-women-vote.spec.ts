// GRUENE: Frauenvotum (Weiterentwicklungen II)
import { GrueneCountableInput, grueneIsFemale, grueneIsWomenVoteCountable } from './gruene-women-vote';

function input(changes: Partial<GrueneCountableInput> = {}): GrueneCountableInput {
    return {
        present: true,
        female: true,
        delegationEnabled: true,
        selfVotingAllowedDespiteDelegation: true,
        delegate: null,
        ...changes
    };
}

describe(`gruene women vote logic`, () => {
    it(`knows women by the name of their gender`, () => {
        expect(grueneIsFemale({ gender_name: `female` })).toBe(true);
        expect(grueneIsFemale({ gender_name: `male` })).toBe(false);
        expect(grueneIsFemale({ gender_name: `` })).toBe(false);
        expect(grueneIsFemale({})).toBe(false);
        expect(grueneIsFemale(null)).toBe(false);
    });

    it(`counts present women`, () => {
        expect(grueneIsWomenVoteCountable(input())).toBe(true);
        expect(grueneIsWomenVoteCountable(input({ female: false }))).toBe(false);
        expect(grueneIsWomenVoteCountable(input({ present: false }))).toBe(false);
    });

    it(`counts the votes women hold`, () => {
        const woman = { present: true, female: true };
        const man = { present: true, female: false };
        expect(grueneIsWomenVoteCountable(input({ female: false, delegate: woman }))).toBe(true);
        expect(grueneIsWomenVoteCountable(input({ female: false, delegate: man }))).toBe(false);
        expect(grueneIsWomenVoteCountable(input({ female: false, delegate: { present: false, female: true } }))).toBe(
            false
        );
        // Without vote delegations, the delegation does not matter.
        expect(grueneIsWomenVoteCountable(input({ female: false, delegate: woman, delegationEnabled: false }))).toBe(
            false
        );
    });

    it(`lets women vote themselves unless the meeting forbids it`, () => {
        const man = { present: true, female: false };
        expect(grueneIsWomenVoteCountable(input({ delegate: man }))).toBe(true);
        expect(grueneIsWomenVoteCountable(input({ delegate: man, selfVotingAllowedDespiteDelegation: false }))).toBe(
            false
        );
    });
});
