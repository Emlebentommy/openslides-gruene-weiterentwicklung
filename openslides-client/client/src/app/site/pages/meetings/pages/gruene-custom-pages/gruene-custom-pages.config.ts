// GRUENE: Eigene Seiten (Wunsch 5)
import { Permission } from '@app/domain/definitions/permission';
import { GrueneCustomPage } from '@app/domain/models/gruene-custom-pages/gruene-custom-page';
import { GrueneCustomPageRepositoryService } from '@app/gateways/repositories/gruene-custom-pages/gruene-custom-page-repository.service';
import { AppConfig } from '@app/infrastructure/definitions/app-config';

import { ViewGrueneCustomPage } from './view-models/view-gruene-custom-page';

/**
 * The pages themselves appear in the menu through GrueneCustomPageMenuService.
 * This entry is the management of all pages.
 */
export const GrueneCustomPagesAppConfig: AppConfig = {
    name: `gruene_custom_pages`,
    models: [
        {
            model: GrueneCustomPage,
            viewModel: ViewGrueneCustomPage,
            repository: GrueneCustomPageRepositoryService
        }
    ],
    meetingMenuMentries: [
        {
            route: `custom-pages`,
            displayName: `Custom pages`,
            icon: `dashboard_customize`,
            weight: 1250,
            permission: Permission.grueneCustomPageCanManage
        }
    ]
};
