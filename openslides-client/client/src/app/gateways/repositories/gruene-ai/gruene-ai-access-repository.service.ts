// GRUENE: KI-Schnittstelle (Wunsch 13)
import { Service } from '@angular/core';
import { Id } from '@app/domain/definitions/key-types';
import { GrueneAiAccess } from '@app/domain/models/gruene-ai/gruene-ai-access';
import { ViewGrueneAiAccess } from '@app/site/pages/organization/pages/gruene-ai/view-models/view-gruene-ai-access';

import { BaseRepository } from '../base-repository';
import { GrueneAiAccessAction } from './gruene-ai-access.action';

/** What the dialog of an AI access edits. */
export interface GrueneAiAccessSettings {
    name: string;
    read_only: boolean;
    /** Unix seconds, null for no expiry. */
    expires_at: number | null;
}

/** The key itself never leaves the browser, only its hash. */
export interface GrueneAiAccessCreatePayload extends GrueneAiAccessSettings {
    token_hash: string;
    token_hint: string;
}

@Service()
export class GrueneAiAccessRepositoryService extends BaseRepository<ViewGrueneAiAccess, GrueneAiAccess> {
    public baseModelCtor = GrueneAiAccess;

    public getVerboseName = (plural?: boolean): string => (plural ? `AI accesses` : `AI access`);
    public getTitle = (viewModel: ViewGrueneAiAccess): string => viewModel.name;

    public async create({ expires_at, ...payload }: GrueneAiAccessCreatePayload): Promise<void> {
        await this.createAction(GrueneAiAccessAction.CREATE, {
            ...payload,
            ...(expires_at ? { expires_at } : {})
        }).resolve();
    }

    public async update(id: Id, settings: Partial<GrueneAiAccessSettings>): Promise<void> {
        await this.createAction(GrueneAiAccessAction.UPDATE, { id, ...settings }).resolve();
    }

    public async delete(id: Id): Promise<void> {
        await this.createAction(GrueneAiAccessAction.DELETE, { id }).resolve();
    }
}
