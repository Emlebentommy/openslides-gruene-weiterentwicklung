// GRUENE: KI-Schnittstelle (Wunsch 13)
import { GrueneAiAccess } from '@app/domain/models/gruene-ai/gruene-ai-access';
import { GrueneAiAccessRepositoryService } from '@app/gateways/repositories/gruene-ai/gruene-ai-access-repository.service';
import { AppConfig } from '@app/infrastructure/definitions/app-config';

import { ViewGrueneAiAccess } from './view-models/view-gruene-ai-access';

/** Registers the model. The page has its own route in the organization. */
export const GrueneAiAppConfig: AppConfig = {
    name: `gruene_ai`,
    models: [
        {
            model: GrueneAiAccess,
            viewModel: ViewGrueneAiAccess,
            repository: GrueneAiAccessRepositoryService
        }
    ]
};
