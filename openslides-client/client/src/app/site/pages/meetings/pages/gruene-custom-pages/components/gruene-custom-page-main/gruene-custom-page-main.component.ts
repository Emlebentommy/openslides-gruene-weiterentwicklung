// GRUENE: Eigene Seiten (Wunsch 5)
import { ChangeDetectionStrategy, Component, inject } from '@angular/core';
import { RouterOutlet } from '@angular/router';
import { Id } from '@app/domain/definitions/key-types';
import { Permission } from '@app/domain/definitions/permission';
import { BaseModelRequestHandlerComponent } from '@app/site/base/base-model-request-handler.component';
import { OperatorService } from '@app/site/services/operator.service';

import {
    getGrueneCustomPageFilesSubscriptionConfig,
    getGrueneCustomPagesSubscriptionConfig
} from '../../gruene-custom-pages.subscription';

/**
 * Loads the pages of the meeting, and for people who manage pages also all
 * files for the editor.
 */
@Component({
    selector: `os-gruene-custom-page-main`,
    template: `
        <router-outlet />
    `,
    changeDetection: ChangeDetectionStrategy.Eager,
    imports: [RouterOutlet]
})
export class GrueneCustomPageMainComponent extends BaseModelRequestHandlerComponent {
    private operator = inject(OperatorService);

    protected override onShouldCreateModelRequests(_params: any, meetingId: Id | null): void {
        this.loadPages(meetingId);
    }

    protected override onNextMeetingId(meetingId: Id | null): void {
        this.loadPages(meetingId);
    }

    private loadPages(meetingId: Id | null): void {
        if (!meetingId) {
            return;
        }
        this.updateSubscribeTo(getGrueneCustomPagesSubscriptionConfig(meetingId), { hideWhenDestroyed: true });
        if (this.operator.hasPerms(Permission.grueneCustomPageCanManage)) {
            this.updateSubscribeTo(getGrueneCustomPageFilesSubscriptionConfig(meetingId), {
                hideWhenDestroyed: true
            });
        }
    }
}
