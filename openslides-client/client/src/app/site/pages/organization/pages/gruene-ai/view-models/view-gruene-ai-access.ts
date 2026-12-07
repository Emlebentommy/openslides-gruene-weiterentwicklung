// GRUENE: KI-Schnittstelle (Wunsch 13)
import { GrueneAiAccess } from '@app/domain/models/gruene-ai/gruene-ai-access';
import { BaseViewModel, ViewModelRelations } from '@app/site/base/base-view-model';
import { ViewOrganization } from '@app/site/pages/organization/view-models/view-organization';

export class ViewGrueneAiAccess extends BaseViewModel<GrueneAiAccess> {
    public static readonly COLLECTION = GrueneAiAccess.COLLECTION;
    protected _collection = GrueneAiAccess.COLLECTION;

    public get gruene_ai_access(): GrueneAiAccess {
        return this._model;
    }
}

interface IGrueneAiAccessRelations {
    organization: ViewOrganization;
}
export interface ViewGrueneAiAccess extends GrueneAiAccess, ViewModelRelations<IGrueneAiAccessRelations> {}
