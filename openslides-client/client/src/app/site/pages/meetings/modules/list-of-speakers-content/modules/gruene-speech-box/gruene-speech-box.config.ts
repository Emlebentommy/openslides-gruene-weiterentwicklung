// GRUENE: Redeboxen (Weiterentwicklungen II)
import { GrueneSpeechBoxEntry } from '@app/domain/models/gruene-speech-box/gruene-speech-box-entry';
import { GrueneSpeechBoxEntryRepositoryService } from '@app/gateways/repositories/gruene-speech-box/gruene-speech-box-entry-repository.service';
import { AppConfig } from '@app/infrastructure/definitions/app-config';

import { ViewGrueneSpeechBoxEntry } from './view-models/view-gruene-speech-box-entry';

/** The speech box is part of the list of speakers, so this config only registers the model. */
export const GrueneSpeechBoxAppConfig: AppConfig = {
    name: `gruene_speech_box`,
    models: [
        {
            model: GrueneSpeechBoxEntry,
            viewModel: ViewGrueneSpeechBoxEntry,
            repository: GrueneSpeechBoxEntryRepositoryService
        }
    ]
};
