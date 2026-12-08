// GRUENE: Frauenvotum (Weiterentwicklungen II). Logic without Angular, see
// gruene-women-vote.spec.ts.
//
// In a women's vote (poll/gruene_women_vote), only women of the entitled
// groups vote. What counts is the person who votes: with a delegated vote, the
// person who holds it. The vote service rejects all other votes
// (openslides-vote-service/vote/gruene_women_vote.go).
import { _ } from '@ngx-translate/core';

/** The name of the gender of women. */
export const GRUENE_FEMALE_GENDER_NAME = `female`;

export const GRUENE_WOMEN_VOTE_LABEL = _(`Women's vote`);

export const GRUENE_WOMEN_VOTE_HINT = _(
    `Only women of the entitled groups count: only those with the gender "female" may vote.`
);

export const GRUENE_WOMEN_VOTE_ANALOG_HINT = _(`Only a label: count the votes of women only.`);

/** Why somebody cannot vote, the same text as in the vote service. */
export const GRUENE_WOMEN_VOTE_PROHIBITION = _(`In a women's vote, only women vote.`);

export function grueneIsFemale(user: { gender_name?: string } | null | undefined): boolean {
    return user?.gender_name === GRUENE_FEMALE_GENDER_NAME;
}

export interface GrueneVoterData {
    present: boolean;
    female: boolean;
}

export interface GrueneCountableInput extends GrueneVoterData {
    /** Vote delegations are switched on in the meeting. */
    delegationEnabled: boolean;
    /** The meeting lets people vote themselves although they delegated their vote. */
    selfVotingAllowedDespiteDelegation: boolean;
    /** The person who holds the vote, if it is delegated. */
    delegate: GrueneVoterData | null;
}

/**
 * Whether a woman can cast the vote of an entitled participant right now. As
 * ViewUser.isVoteCountable, but the person who votes has to be a woman.
 */
export function grueneIsWomenVoteCountable(input: GrueneCountableInput): boolean {
    if (input.selfVotingAllowedDespiteDelegation && input.present && input.female) {
        return true;
    }
    if (input.delegationEnabled && input.delegate) {
        return input.delegate.present && input.delegate.female;
    }
    return input.present && input.female;
}
