// GRUENE: Eigene Seiten (Wunsch 5)
import { ChangeDetectionStrategy, Component, inject, OnInit } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatCardModule } from '@angular/material/card';
import { MatIconModule } from '@angular/material/icon';
import { ActivatedRoute } from '@angular/router';
import { Permission } from '@app/domain/definitions/permission';
import { GrueneCustomPageRepositoryService } from '@app/gateways/repositories/gruene-custom-pages/gruene-custom-page-repository.service';
import { BaseMeetingComponent } from '@app/site/pages/meetings/base/base-meeting.component';
import { OperatorService } from '@app/site/services/operator.service';
import { HeadBarModule } from '@app/ui/modules/head-bar';
import { TranslatePipe } from '@ngx-translate/core';
import { distinctUntilChanged, map, switchMap } from 'rxjs';

import { grueneExternalUrl } from '../../gruene-custom-page-logic';
import { GRUENE_CUSTOM_PAGES_SUBSCRIPTION } from '../../gruene-custom-pages.subscription';
import { ViewGrueneCustomPage } from '../../view-models/view-gruene-custom-page';
import { GrueneCustomPageBlocksComponent } from '../gruene-custom-page-blocks/gruene-custom-page-blocks.component';

/**
 * A custom page as the participants see it.
 */
@Component({
    selector: `os-gruene-custom-page-detail`,
    templateUrl: `./gruene-custom-page-detail.component.html`,
    styleUrls: [`./gruene-custom-page-detail.component.scss`],
    changeDetection: ChangeDetectionStrategy.Eager,
    imports: [
        HeadBarModule,
        MatButtonModule,
        MatCardModule,
        MatIconModule,
        TranslatePipe,
        GrueneCustomPageBlocksComponent
    ]
})
export class GrueneCustomPageDetailComponent extends BaseMeetingComponent implements OnInit {
    public page: ViewGrueneCustomPage | null = null;

    /**
     * True as soon as the pages are loaded, so that a missing page is not
     * reported too early.
     */
    public loaded = false;

    /** Ä3: The address if the page is a link. */
    public get externalUrl(): string | null {
        return grueneExternalUrl(this.page);
    }

    public get canManage(): boolean {
        return this.operator.hasPerms(Permission.grueneCustomPageCanManage);
    }

    private route = inject(ActivatedRoute);
    private repo = inject(GrueneCustomPageRepositoryService);
    private operator = inject(OperatorService);

    public ngOnInit(): void {
        this.subscriptions.push(
            this.route.paramMap
                .pipe(
                    map(params => Number(params.get(`id`))),
                    distinctUntilChanged(),
                    switchMap(id => this.repo.getViewModelObservable(id))
                )
                .subscribe(page => {
                    this.page = page ?? null;
                    if (page) {
                        super.setTitle(page.title, true);
                    }
                })
        );
        this.modelRequestService
            .waitSubscriptionReady(GRUENE_CUSTOM_PAGES_SUBSCRIPTION)
            .catch(() => null)
            .finally(() => (this.loaded = true));
    }

    public edit(): void {
        this.router.navigate([`edit`], { relativeTo: this.route });
    }
}
