// GRUENE: Stimmkarte (Wunsch 8)
// Only type imports, so that the unit tests can load this file without the
// services of the client.
import type { Id } from '@app/domain/definitions/key-types';
import type {
    GrueneVoteCard,
    GrueneVoteCardLevel,
    GrueneVoteCardMember,
    GrueneVoteCardProblem,
    GrueneVoteCardRole
} from '@app/gateways/presenter/gruene-vote-card-presenter.service';
import { _ } from '@ngx-translate/core';

/** A text with the values for its placeholders, translated by the page. */
export interface GrueneText {
    key: string;
    params?: Record<string, string | number>;
}

export interface GrueneVoteCardTargetView {
    member: GrueneVoteCardMember;
    problem: GrueneVoteCardProblem | null;
}

const PROBLEM_TEXTS: Record<GrueneVoteCardProblem, string> = {
    disabled: _(`The vote card is not enabled in this meeting.`),
    delegations_disabled: _(`Vote delegation is not enabled in this meeting.`),
    poll_running: _(`While a vote is running, vote cards cannot be transferred or taken back.`),
    not_delegate: _(`Only delegates have a vote card.`),
    transferred: _(`The vote card is already transferred. Take it back first.`),
    not_transferred: _(`The vote card is not transferred.`),
    holds_card: _(`Delegates who hold the vote card of another person cannot transfer their own.`),
    structure_level: _(`To transfer the vote card, the delegate needs exactly one structure level.`),
    not_substitute: _(`The vote card can only be transferred to a substitute delegate.`),
    other_structure_level: _(`The substitute delegate belongs to another structure level.`),
    // Shorter, next to the name of the substitute delegate:
    substitute_holds_card: _(`Already holds a vote card`),
    substitute_delegated: _(`Has transferred their own vote`),
    quota: _(`Not possible because of the minimum gender quota`)
};

export function grueneProblemText(problem: GrueneVoteCardProblem): string {
    return PROBLEM_TEXTS[problem] ?? problem;
}

export function grueneRoleText(role: GrueneVoteCardRole | null): string {
    switch (role) {
        case `delegate`:
            return _(`Delegate`);
        case `substitute`:
            return _(`Substitute delegate`);
        default:
            return _(`Without role`);
    }
}

/** The name of the gender, translated by the page (e.g. "female"), or "Not stated". */
export function grueneGenderText(member: GrueneVoteCardMember): string {
    return member.gender || _(`Not stated`);
}

export function grueneNames(people: { name: string }[]): string {
    return people.map(person => person.name).join(`, `);
}

/** Who holds the vote card of the person, for the column "Vote card". */
export function grueneVoteCardStatus(member: GrueneVoteCardMember): GrueneText {
    if (member.vote_delegated_to) {
        return { key: _(`Transferred to {{name}}`), params: { name: member.vote_delegated_to.name } };
    }
    if (member.vote_delegations_from.length) {
        return {
            key: _(`Holds the vote card of {{name}}`),
            params: { name: grueneNames(member.vote_delegations_from) }
        };
    }
    if (member.role === `delegate`) {
        return { key: _(`Holds own vote card`) };
    }
    return { key: _(`No vote card`) };
}

export function grueneAllMembers(data: GrueneVoteCard): GrueneVoteCardMember[] {
    return [...(data.structure_levels ?? []).flatMap(level => level.members), ...(data.without_structure_level ?? [])];
}

export function grueneFindMember(
    data: GrueneVoteCard,
    meetingUserId: Id | null | undefined
): GrueneVoteCardMember | null {
    if (!meetingUserId) {
        return null;
    }
    return grueneAllMembers(data).find(member => member.meeting_user_id === meetingUserId) ?? null;
}

/** The structure levels of the operator, by name. */
export function grueneOwnLevelNames(data: GrueneVoteCard): string[] {
    const ownId = data.own_meeting_user_id;
    return (data.structure_levels ?? [])
        .filter(level => level.members.some(member => member.meeting_user_id === ownId))
        .map(level => level.name);
}

/** The substitute delegates a delegate may choose, with the reason if a transfer is not possible. */
export function grueneTransferTargets(
    data: GrueneVoteCard,
    delegate: GrueneVoteCardMember
): GrueneVoteCardTargetView[] {
    return (delegate.transfer_targets ?? [])
        .map(target => ({ member: grueneFindMember(data, target.meeting_user_id), problem: target.problem }))
        .filter((target): target is GrueneVoteCardTargetView => !!target.member);
}

export function grueneSubstituteCount(level: GrueneVoteCardLevel): number {
    return level.members.filter(member => member.role === `substitute`).length;
}

export function grueneSeatsText(level: GrueneVoteCardLevel): GrueneText {
    if (level.seats === null || level.seats === undefined) {
        return { key: _(`Delegates: {{count}}`), params: { count: level.vote_cards } };
    }
    return {
        key: _(`Delegates: {{count}} of {{seats}} seats`),
        params: { count: level.vote_cards, seats: level.seats }
    };
}

export function grueneQuotaText(level: GrueneVoteCardLevel): GrueneText {
    return {
        key: _(`Vote cards with women: {{women}} of {{total}}, at least {{required}}`),
        params: { women: level.female_holders, total: level.vote_cards, required: level.required_female }
    };
}

export function grueneQuotaMissed(level: GrueneVoteCardLevel): boolean {
    return level.female_holders < level.required_female;
}

export function grueneLevelWarnings(level: GrueneVoteCardLevel, genderQuota: boolean): string[] {
    const warnings: string[] = [];
    if (level.seats !== null && level.seats !== undefined && level.vote_cards > level.seats) {
        warnings.push(_(`More delegates than seats.`));
    }
    if (genderQuota && grueneQuotaMissed(level)) {
        warnings.push(_(`Fewer vote cards with women than the minimum gender quota requires.`));
    }
    return warnings;
}

/**
 * Whether the menu shows the page: the vote card is on, and the operator is
 * a delegate or substitute delegate or may see the participants.
 */
export function grueneVoteCardMenuVisible(
    enabled: boolean,
    canSeeParticipants: boolean,
    inRoleGroup: boolean
): boolean {
    return enabled && (canSeeParticipants || inRoleGroup);
}

/** A text for searching: lower case, without accents and surplus spaces. */
export function grueneSearchText(text: string | null | undefined): string {
    return (text ?? ``).normalize(`NFD`).replace(/[̀-ͯ]/g, ``).toLocaleLowerCase(`de`).replace(/\s+/g, ` `).trim();
}

/**
 * Ä2 (Weiterentwicklungen II): The structure levels whose name contains every
 * word of the search, in their order. An empty search finds all levels.
 */
export function grueneFilterLevels(
    levels: GrueneVoteCardLevel[],
    search: string | null | undefined
): GrueneVoteCardLevel[] {
    const words = grueneSearchText(search)
        .split(` `)
        .filter(word => !!word);
    if (!words.length) {
        return levels;
    }
    return levels.filter(level => {
        const name = grueneSearchText(level.name);
        return words.every(word => name.includes(word));
    });
}
