// GRUENE: Stimmkarte (Wunsch 8)
import { inject, Service } from '@angular/core';
import { Id } from '@app/domain/definitions/key-types';

import { Presenter } from './presenter';
import { PresenterService } from './presenter.service';

const GRUENE_VOTE_CARD = `gruene_vote_card` as unknown as Presenter;

export type GrueneVoteCardRole = `delegate` | `substitute`;

/** Why a transfer or taking back is not possible (backend: gruene_vote_card/logic.py). */
export type GrueneVoteCardProblem =
    | `disabled`
    | `delegations_disabled`
    | `poll_running`
    | `not_delegate`
    | `transferred`
    | `not_transferred`
    | `holds_card`
    | `structure_level`
    | `not_substitute`
    | `other_structure_level`
    | `substitute_holds_card`
    | `substitute_delegated`
    | `quota`;

export interface GrueneVoteCardPersonRef {
    meeting_user_id: Id;
    name: string;
}

export interface GrueneVoteCardTarget {
    meeting_user_id: Id;
    problem: GrueneVoteCardProblem | null;
}

export interface GrueneVoteCardMember {
    meeting_user_id: Id;
    user_id: Id;
    name: string;
    role: GrueneVoteCardRole | null;
    /** Name of the gender, e.g. "female", or null. */
    gender: string | null;
    female: boolean;
    present: boolean;
    several_structure_levels: boolean;
    vote_delegated_to: GrueneVoteCardPersonRef | null;
    vote_delegations_from: GrueneVoteCardPersonRef[];
    /** Whether the operator may transfer or take back this vote card. */
    can_act: boolean;
    /** Only with can_act and a vote card that is not transferred. */
    transfer_problem?: GrueneVoteCardProblem | null;
    transfer_targets?: GrueneVoteCardTarget[];
    /** Only with can_act and a transferred vote card. */
    revoke_problem?: GrueneVoteCardProblem | null;
}

export interface GrueneVoteCardLevel {
    id: Id;
    name: string;
    color: string | null;
    seats: number | null;
    vote_cards: number;
    female_holders: number;
    required_female: number;
    members: GrueneVoteCardMember[];
}

export interface GrueneVoteCard {
    enabled: boolean;
    can_manage: boolean;
    can_see_all?: boolean;
    gender_quota?: boolean;
    delegations_enabled?: boolean;
    forbid_delegator_to_vote?: boolean;
    groups_configured?: boolean;
    poll_running?: boolean;
    own_meeting_user_id?: Id | null;
    own_role?: GrueneVoteCardRole | null;
    structure_levels?: GrueneVoteCardLevel[];
    without_structure_level?: GrueneVoteCardMember[];
}

@Service()
export class GrueneVoteCardPresenterService {
    private presenter = inject(PresenterService);

    /** The vote cards the operator may see. On errors, the message is shown and the promise is rejected. */
    public async get(meetingId: Id): Promise<GrueneVoteCard> {
        return await this.presenter.call<GrueneVoteCard>(GRUENE_VOTE_CARD, { meeting_id: meetingId });
    }
}
