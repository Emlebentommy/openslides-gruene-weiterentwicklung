// GRUENE: Sherpa-Import (Wunsch 3, Änderungswunsch Ä7)
import { inject, Service } from '@angular/core';
import { Id } from '@app/domain/definitions/key-types';
import { GrueneSherpaSyncResult } from '@app/domain/models/gruene-sherpa/gruene-sherpa-rule';

import { Presenter } from './presenter';
import { PresenterService } from './presenter.service';

// Our presenters are not part of the upstream enum.
const GRUENE_SHERPA_CATALOG = `gruene_sherpa_catalog` as unknown as Presenter;
const GRUENE_SHERPA_PREVIEW = `gruene_sherpa_preview` as unknown as Presenter;
const GRUENE_SHERPA_COMMITTEE = `gruene_sherpa_committee` as unknown as Presenter; // Wunsch 6
const GRUENE_SHERPA_MEMBER = `gruene_sherpa_member` as unknown as Presenter; // Wunsch 4

export interface GrueneSherpaCatalogEntry {
    key: string;
    name: string;
    /** Units: type of the unit, e.g. "Kreisverband". */
    type?: string;
    /** Units: key of the parent unit. */
    parent?: string;
    /** Roles: category, e.g. "Vorstände". */
    category?: string;
}

/**
 * Änderungswunsch Ä7: a group of members of a unit, e.g. the Kreisvorstand of
 * a Kreisverband. The key is unique within the unit.
 */
export interface GrueneSherpaGroup {
    unit: string;
    key: string;
    name: string;
    /** For grouping, e.g. "Bundesarbeitsgemeinschaften". */
    category?: string;
}

export interface GrueneSherpaCatalog {
    available: boolean;
    genders?: GrueneSherpaCatalogEntry[];
    units?: GrueneSherpaCatalogEntry[];
    roles?: GrueneSherpaCatalogEntry[];
    /** The groups of the Sherpa import. Only units with groups can be chosen. */
    groups?: GrueneSherpaGroup[];
}

export interface GrueneSherpaPreviewPerson {
    user_id?: Id;
    member_number?: string;
    name: string;
    added_group_ids: Id[];
    removed_group_ids?: Id[];
}

export interface GrueneSherpaPreview extends GrueneSherpaSyncResult {
    vote_running: boolean;
    /** Number of members per permission group, in the order of the permission groups. */
    rule_members: number[];
    created_persons: GrueneSherpaPreviewPerson[];
    added_persons: GrueneSherpaPreviewPerson[];
    changed_persons: GrueneSherpaPreviewPerson[];
    removed_persons: GrueneSherpaPreviewPerson[];
}

export interface GrueneSherpaPreviewRule {
    unit: string;
    sherpa_group: string;
    group_ids: Id[];
}

/** Wunsch 6: the numbers of a synchronization of committee admins. */
export interface GrueneSherpaCommitteeSyncResult {
    members: number;
    created: number;
    added: number;
    removed: number;
    unchanged: number;
}

/**
 * Wunsch 6: a member with one of the roles. admin: already admin, added:
 * becomes admin, created: gets an account and becomes admin.
 */
export interface GrueneSherpaCommitteePerson {
    member_number: string;
    name: string;
    status: `admin` | `added` | `created`;
    user_id?: Id;
}

export interface GrueneSherpaCommitteePreview extends GrueneSherpaCommitteeSyncResult {
    available: boolean;
    persons?: GrueneSherpaCommitteePerson[];
    removed_persons?: { user_id: Id; name: string }[];
    /** With catalog: the roles of Sherpa. */
    roles?: GrueneSherpaCatalogEntry[];
}

/** Wunsch 4: a member of Sherpa, found by GrünesNetz name. */
export interface GrueneSherpaMember {
    gruenes_netz_name: string;
    first_name: string;
    last_name: string;
    email: string | null;
    member_number: string;
}

/** Wunsch 4: the account of a member, if it already exists. */
export interface GrueneSherpaMemberAccount {
    id: Id;
    username: string;
    first_name?: string;
    last_name?: string;
    email?: string;
    member_number?: string;
    /** The account belongs to a group of the meeting. */
    in_meeting: boolean;
}

export interface GrueneSherpaMemberLookup {
    /** False if Sherpa is not connected. */
    available: boolean;
    /** Only with a GrünesNetz name. */
    found?: boolean;
    member?: GrueneSherpaMember;
    user?: GrueneSherpaMemberAccount;
}

@Service()
export class GrueneSherpaPresenterService {
    private presenter = inject(PresenterService);

    public async catalog(meetingId: Id): Promise<GrueneSherpaCatalog> {
        return await this.presenter.call<GrueneSherpaCatalog>(GRUENE_SHERPA_CATALOG, { meeting_id: meetingId });
    }

    /**
     * What a synchronization would change. Without rules the backend uses the
     * stored rules of the meeting.
     */
    public async preview(meetingId: Id, rules?: GrueneSherpaPreviewRule[]): Promise<GrueneSherpaPreview> {
        return await this.presenter.call<GrueneSherpaPreview>(GRUENE_SHERPA_PREVIEW, {
            meeting_id: meetingId,
            ...(rules ? { rules } : {})
        });
    }

    /**
     * Wunsch 6: who becomes committee admin through the roles. Without
     * committeeId for a new committee, without roles with the stored roles.
     */
    public async committee(
        committeeId: Id | null,
        roles?: string[],
        catalog = false
    ): Promise<GrueneSherpaCommitteePreview> {
        return await this.presenter.call<GrueneSherpaCommitteePreview>(GRUENE_SHERPA_COMMITTEE, {
            ...(committeeId ? { committee_id: committeeId } : {}),
            ...(roles ? { roles } : {}),
            ...(catalog ? { catalog } : {})
        });
    }

    /**
     * Wunsch 4: the member with this GrünesNetz name and its account. Only the
     * full name matches. Without a name: only whether Sherpa is connected.
     */
    public async member(meetingId: Id, gruenesNetzName?: string): Promise<GrueneSherpaMemberLookup> {
        return await this.presenter.call<GrueneSherpaMemberLookup>(GRUENE_SHERPA_MEMBER, {
            meeting_id: meetingId,
            ...(gruenesNetzName ? { gruenes_netz_name: gruenesNetzName } : {})
        });
    }
}
