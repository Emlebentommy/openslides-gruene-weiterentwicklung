// GRUENE: Redeboxen (Weiterentwicklungen II)
import { Service } from '@angular/core';
import { Id } from '@app/domain/definitions/key-types';
import { GrueneSpeechBox, GrueneSpeechBoxEntry } from '@app/domain/models/gruene-speech-box/gruene-speech-box-entry';
import { ViewGrueneSpeechBoxEntry } from '@app/site/pages/meetings/modules/list-of-speakers-content/modules/gruene-speech-box/view-models/view-gruene-speech-box-entry';

import { BaseMeetingRelatedRepository } from '../base-meeting-related-repository';
import { GrueneSpeechBoxEntryAction } from './gruene-speech-box-entry.action';

/** Result of a draw: the drawn participants in the order of the draw. */
interface GrueneDrawResult {
    id: Id;
    drawn_meeting_user_ids: Id[];
}

@Service()
export class GrueneSpeechBoxEntryRepositoryService extends BaseMeetingRelatedRepository<
    ViewGrueneSpeechBoxEntry,
    GrueneSpeechBoxEntry
> {
    public baseModelCtor = GrueneSpeechBoxEntry;

    public getVerboseName = (plural?: boolean): string => (plural ? `Speech box entries` : `Speech box entry`);

    public getTitle = (viewModel: ViewGrueneSpeechBoxEntry): string => viewModel.name;

    /** Puts a participant into the speech box of a list of speakers. */
    public async enter(listOfSpeakersId: Id, meetingUserId: Id, box: GrueneSpeechBox): Promise<void> {
        await this.sendActionToBackend(GrueneSpeechBoxEntryAction.CREATE, {
            list_of_speakers_id: listOfSpeakersId,
            meeting_user_id: meetingUserId,
            box
        });
    }

    /** Takes an entry out of the speech box. */
    public async leave(entryId: Id): Promise<void> {
        await this.sendActionToBackend(GrueneSpeechBoxEntryAction.DELETE, { id: entryId });
    }

    /**
     * Draws up to count participants at random. They go to the end of the list
     * of speakers. Returns the drawn participants in the order of the draw.
     */
    public async draw(listOfSpeakersId: Id, count: number): Promise<Id[]> {
        const result: GrueneDrawResult | undefined = await this.sendActionToBackend(GrueneSpeechBoxEntryAction.DRAW, {
            id: listOfSpeakersId,
            count
        });
        return result?.drawn_meeting_user_ids ?? [];
    }

    /** Removes all entries from the speech box of a list of speakers. */
    public async clear(listOfSpeakersId: Id): Promise<void> {
        await this.sendActionToBackend(GrueneSpeechBoxEntryAction.CLEAR, { id: listOfSpeakersId });
    }
}
