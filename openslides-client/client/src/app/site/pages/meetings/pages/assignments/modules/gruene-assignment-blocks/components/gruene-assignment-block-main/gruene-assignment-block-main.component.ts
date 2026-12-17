// GRUENE: Wahlblöcke (Weiterentwicklungen III, 1)
import { ChangeDetectionStrategy, Component } from '@angular/core';
import { RouterOutlet } from '@angular/router';
import { Id } from '@app/domain/definitions/key-types';
import { BaseModelRequestHandlerComponent } from '@app/site/base/base-model-request-handler.component';

import { getGrueneAssignmentBlocksSubscriptionConfig } from '../../gruene-assignment-blocks.subscription';

/** Loads the election blocks and the elections with their candidates. */
@Component({
    selector: `os-gruene-assignment-block-main`,
    template: `
        <router-outlet />
    `,
    changeDetection: ChangeDetectionStrategy.Eager,
    imports: [RouterOutlet]
})
export class GrueneAssignmentBlockMainComponent extends BaseModelRequestHandlerComponent {
    protected override onShouldCreateModelRequests(_params: any, meetingId: Id | null): void {
        this.load(meetingId);
    }

    protected override onNextMeetingId(meetingId: Id | null): void {
        this.load(meetingId);
    }

    private load(meetingId: Id | null): void {
        if (meetingId) {
            this.updateSubscribeTo(getGrueneAssignmentBlocksSubscriptionConfig(meetingId), {
                hideWhenDestroyed: true
            });
        }
    }
}
