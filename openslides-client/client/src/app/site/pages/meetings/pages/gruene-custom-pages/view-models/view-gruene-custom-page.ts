// GRUENE: Eigene Seiten (Wunsch 5)
import { GrueneCustomPage } from '@app/domain/models/gruene-custom-pages/gruene-custom-page';
import { BaseViewModel } from '@app/site/base/base-view-model';

import { HasMeeting } from '../../../view-models/has-meeting';
import { ViewMeetingMediafile } from '../../mediafiles/view-models/view-meeting-mediafile';
import { ViewGroup } from '../../participants/modules/groups/view-models/view-group';

export class ViewGrueneCustomPage extends BaseViewModel<GrueneCustomPage> {
    public static readonly COLLECTION = GrueneCustomPage.COLLECTION;

    public get gruene_custom_page(): GrueneCustomPage {
        return this._model;
    }

    public override getDetailStateUrl(): string {
        return `/${this.meeting_id}/custom-pages/${this.id}`;
    }
}

interface IGrueneCustomPageRelations extends HasMeeting {
    groups: ViewGroup[];
    meeting_mediafiles: ViewMeetingMediafile[];
}

export interface ViewGrueneCustomPage extends GrueneCustomPage, IGrueneCustomPageRelations {}
