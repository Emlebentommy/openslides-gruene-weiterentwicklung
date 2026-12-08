// GRUENE: Sherpa-Import (Wunsch 3, Änderungswunsch Ä7)
import { ChangeDetectionStrategy, Component } from '@angular/core';
import { RouterModule } from '@angular/router';
import { Id } from '@app/domain/definitions/key-types';
import { SubscriptionConfig } from '@app/domain/interfaces/subscription-config';
import { BaseMeetingModelRequestHandler } from '@app/site/pages/meetings/base/base-meeting-model-request-handler.component';

import { getGrueneSherpaSubscriptionConfig } from '../../gruene-sherpa.subscription';

@Component({
    selector: 'os-gruene-sherpa-main',
    imports: [RouterModule],
    template: `
        <router-outlet />
    `,
    changeDetection: ChangeDetectionStrategy.Eager
})
export class GrueneSherpaMainComponent extends BaseMeetingModelRequestHandler {
    protected getSubscriptions(id: Id): SubscriptionConfig<any>[] {
        return [getGrueneSherpaSubscriptionConfig(id)];
    }
}
