// GRUENE: KI-Schnittstelle (Wunsch 13)
import { ChangeDetectionStrategy, Component, inject } from '@angular/core';
import { RouterModule } from '@angular/router';
import { Id } from '@app/domain/definitions/key-types';
import { GrueneAiAccessRepositoryService } from '@app/gateways/repositories/gruene-ai/gruene-ai-access-repository.service';
import { BaseModelRequestHandlerComponent } from '@app/site/base/base-model-request-handler.component/base-model-request-handler.component';
import { distinctUntilChanged, map } from 'rxjs';

import { getGrueneAiSubscriptionConfig, getGrueneAiUsersSubscriptionConfig } from '../../gruene-ai.subscription';

/**
 * Loads the switch, the AI accesses and the names of their people for the
 * page below.
 */
@Component({
    selector: `os-gruene-ai-main`,
    imports: [RouterModule],
    template: `
        <router-outlet />
    `,
    changeDetection: ChangeDetectionStrategy.Eager
})
export class GrueneAiMainComponent extends BaseModelRequestHandlerComponent {
    private repo = inject(GrueneAiAccessRepositoryService);

    protected override onShouldCreateModelRequests(): void {
        this.subscribeTo(getGrueneAiSubscriptionConfig(), { hideWhenDestroyed: true });
        this.subscriptions.push(
            this.repo
                .getViewModelListObservable()
                .pipe(
                    map(accesses => Array.from(new Set(accesses.map(access => access.user_id))).sort((a, b) => a - b)),
                    distinctUntilChanged((a: Id[], b: Id[]) => a.join() === b.join())
                )
                .subscribe(userIds => {
                    if (userIds.length) {
                        this.updateSubscribeTo(getGrueneAiUsersSubscriptionConfig(userIds), {
                            hideWhenDestroyed: true
                        });
                    }
                })
        );
    }
}
