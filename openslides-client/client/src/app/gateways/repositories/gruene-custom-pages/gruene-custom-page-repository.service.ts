// GRUENE: Eigene Seiten (Wunsch 5)
import { Service } from '@angular/core';
import { Id } from '@app/domain/definitions/key-types';
import { Identifiable } from '@app/domain/interfaces';
import { GrueneCustomPage } from '@app/domain/models/gruene-custom-pages/gruene-custom-page';
import { ViewGrueneCustomPage } from '@app/site/pages/meetings/pages/gruene-custom-pages/view-models/view-gruene-custom-page';

import { BaseMeetingRelatedRepository } from '../base-meeting-related-repository';
import { GrueneCustomPageAction } from './gruene-custom-page.action';

export type GrueneCustomPagePayload = Partial<
    Pick<GrueneCustomPage, `title` | `icon` | `published` | `content` | `group_ids` | `external_url`> // GRUENE: Ä3
>;

@Service()
export class GrueneCustomPageRepositoryService extends BaseMeetingRelatedRepository<
    ViewGrueneCustomPage,
    GrueneCustomPage
> {
    public baseModelCtor = GrueneCustomPage;

    public getVerboseName = (plural?: boolean): string => (plural ? `Custom pages` : `Custom page`);
    public getTitle = (viewModel: ViewGrueneCustomPage): string => viewModel.title;

    public async create(
        page: GrueneCustomPagePayload,
        meetingId: Id | null = this.activeMeetingId
    ): Promise<Identifiable> {
        const results = await this.createAction<Identifiable[]>(GrueneCustomPageAction.CREATE, {
            ...page,
            meeting_id: meetingId
        }).resolve();
        return results![0];
    }

    public async update(id: Id, page: GrueneCustomPagePayload): Promise<void> {
        await this.createAction(GrueneCustomPageAction.UPDATE, { ...page, id }).resolve();
    }

    public async delete(...pages: Identifiable[]): Promise<void> {
        await this.createAction(
            GrueneCustomPageAction.DELETE,
            pages.map(page => ({ id: page.id }))
        ).resolve();
    }

    public async sort(sortedIds: Id[], meetingId: Id | null = this.activeMeetingId): Promise<void> {
        await this.createAction(GrueneCustomPageAction.SORT, {
            meeting_id: meetingId,
            gruene_custom_page_ids: sortedIds
        }).resolve();
    }
}
