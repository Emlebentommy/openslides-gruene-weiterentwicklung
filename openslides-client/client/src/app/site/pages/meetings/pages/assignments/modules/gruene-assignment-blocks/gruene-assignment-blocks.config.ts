// GRUENE: Wahlblöcke (Weiterentwicklungen III, 1)
import { GrueneAssignmentBlock } from '@app/domain/models/gruene-assignment-blocks/gruene-assignment-block';
import { GrueneAssignmentBlockRepositoryService } from '@app/gateways/repositories/gruene-assignment-blocks/gruene-assignment-block-repository.service';
import { AppConfig } from '@app/infrastructure/definitions/app-config';

import { ViewGrueneAssignmentBlock } from './view-models/view-gruene-assignment-block';

/** The blocks are reached from the list of elections, so there is no menu entry. */
export const GrueneAssignmentBlocksAppConfig: AppConfig = {
    name: `gruene_assignment_blocks`,
    models: [
        {
            model: GrueneAssignmentBlock,
            viewModel: ViewGrueneAssignmentBlock,
            repository: GrueneAssignmentBlockRepositoryService
        }
    ]
};
