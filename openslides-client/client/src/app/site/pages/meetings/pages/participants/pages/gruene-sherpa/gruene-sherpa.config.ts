// GRUENE: Sherpa-Import (Wunsch 3, Änderungswunsch Ä7)
import { GrueneSherpaRule } from '@app/domain/models/gruene-sherpa/gruene-sherpa-rule';
import { GrueneSherpaRuleRepositoryService } from '@app/gateways/repositories/gruene-sherpa/gruene-sherpa-rule-repository.service';
import { AppConfig } from '@app/infrastructure/definitions/app-config';

import { ViewGrueneSherpaRule } from './view-models/view-gruene-sherpa-rule';

/**
 * The page is part of the participants (route participants/sherpa), so this
 * config only registers the model.
 */
export const GrueneSherpaAppConfig: AppConfig = {
    name: `gruene_sherpa`,
    models: [
        {
            model: GrueneSherpaRule,
            viewModel: ViewGrueneSherpaRule,
            repository: GrueneSherpaRuleRepositoryService
        }
    ]
};
