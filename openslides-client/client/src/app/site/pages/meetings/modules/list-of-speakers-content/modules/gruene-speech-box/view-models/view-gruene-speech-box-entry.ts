// GRUENE: Redeboxen (Weiterentwicklungen II)
import { GrueneSpeechBoxEntry } from '@app/domain/models/gruene-speech-box/gruene-speech-box-entry';
import { BaseHasMeetingUserViewModel } from '@app/site/pages/meetings/base/base-has-meeting-user-view-model';
import { ViewListOfSpeakers } from '@app/site/pages/meetings/pages/agenda/modules/list-of-speakers/view-models/view-list-of-speakers';
import { HasMeeting } from '@app/site/pages/meetings/view-models/has-meeting';

export class ViewGrueneSpeechBoxEntry extends BaseHasMeetingUserViewModel<GrueneSpeechBoxEntry> {
    public static readonly COLLECTION = GrueneSpeechBoxEntry.COLLECTION;

    public get gruene_speech_box_entry(): GrueneSpeechBoxEntry {
        return this._model;
    }

    /** The full name, empty if the participant is not visible. */
    public get name(): string {
        return this.user?.getFullName() ?? ``;
    }
}

interface IGrueneSpeechBoxEntryRelations extends HasMeeting {
    list_of_speakers: ViewListOfSpeakers;
}

export interface ViewGrueneSpeechBoxEntry extends GrueneSpeechBoxEntry, IGrueneSpeechBoxEntryRelations {}
