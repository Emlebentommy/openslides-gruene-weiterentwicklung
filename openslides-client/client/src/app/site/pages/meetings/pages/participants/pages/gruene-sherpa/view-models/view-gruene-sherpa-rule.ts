// GRUENE: Sherpa-Import (Wunsch 3, Änderungswunsch Ä7)
import { GrueneSherpaRule } from '@app/domain/models/gruene-sherpa/gruene-sherpa-rule';
import { BaseViewModel } from '@app/site/base/base-view-model';

import { HasMeeting } from '../../../../../view-models/has-meeting';
import { ViewGroup } from '../../../modules/groups/view-models/view-group';

export class ViewGrueneSherpaRule extends BaseViewModel<GrueneSherpaRule> {
    public static readonly COLLECTION = GrueneSherpaRule.COLLECTION;

    public get gruene_sherpa_rule(): GrueneSherpaRule {
        return this._model;
    }
}

interface IGrueneSherpaRuleRelations extends HasMeeting {
    groups: ViewGroup[];
}

export interface ViewGrueneSherpaRule extends GrueneSherpaRule, IGrueneSherpaRuleRelations {}
