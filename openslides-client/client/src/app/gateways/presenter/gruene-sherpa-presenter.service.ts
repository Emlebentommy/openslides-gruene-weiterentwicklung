// GRUENE: Teilnehmende über Sherpa-Regeln (Wunsch 3)
import { inject, Service } from '@angular/core';
import { Id } from '@app/domain/definitions/key-types';
import { GrueneSherpaCondition, GrueneSherpaSyncResult } from '@app/domain/models/gruene-sherpa/gruene-sherpa-rule';

import { Presenter } from './presenter';
import { PresenterService } from './presenter.service';

// Our presenters are not part of the upstream enum.
const GRUENE_SHERPA_CATALOG = `gruene_sherpa_catalog` as unknown as Presenter;
const GRUENE_SHERPA_PREVIEW = `gruene_sherpa_preview` as unknown as Presenter;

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

export interface GrueneSherpaCatalog {
    available: boolean;
    genders?: GrueneSherpaCatalogEntry[];
    units?: GrueneSherpaCatalogEntry[];
    roles?: GrueneSherpaCatalogEntry[];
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
    /** Number of members per rule, in the order of the rules. */
    rule_members: number[];
    created_persons: GrueneSherpaPreviewPerson[];
    added_persons: GrueneSherpaPreviewPerson[];
    changed_persons: GrueneSherpaPreviewPerson[];
    removed_persons: GrueneSherpaPreviewPerson[];
}

export interface GrueneSherpaPreviewRule {
    conditions: GrueneSherpaCondition[];
    group_ids: Id[];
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
}
