// GRUENE: Eigene Seiten (Wunsch 5)
import { CdkDragDrop, DragDropModule } from '@angular/cdk/drag-drop';
import { ChangeDetectionStrategy, Component, inject, OnInit } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatCardModule } from '@angular/material/card';
import { MatIconModule } from '@angular/material/icon';
import { MatMenuModule } from '@angular/material/menu';
import { MatTooltipModule } from '@angular/material/tooltip';
import { RouterModule } from '@angular/router';
import { Permission } from '@app/domain/definitions/permission';
import { GrueneCustomPageRepositoryService } from '@app/gateways/repositories/gruene-custom-pages/gruene-custom-page-repository.service';
import { BaseMeetingComponent } from '@app/site/pages/meetings/base/base-meeting.component';
import { OperatorService } from '@app/site/services/operator.service';
import { HeadBarModule } from '@app/ui/modules/head-bar';
import { PromptService } from '@app/ui/modules/prompt-dialog';
import { TranslatePipe } from '@ngx-translate/core';
import { combineLatest } from 'rxjs';

import {
    grueneExternalUrl,
    grueneMenuIcon,
    grueneMove,
    grueneSortPages,
    grueneUrlHost
} from '../../gruene-custom-page-logic';
import { ViewGrueneCustomPage } from '../../view-models/view-gruene-custom-page';

/**
 * All pages of the meeting. People who manage pages create, sort, publish
 * and delete them here; everybody else sees the pages they may open.
 */
@Component({
    selector: `os-gruene-custom-page-list`,
    templateUrl: `./gruene-custom-page-list.component.html`,
    styleUrls: [`./gruene-custom-page-list.component.scss`],
    changeDetection: ChangeDetectionStrategy.Eager,
    imports: [
        DragDropModule,
        HeadBarModule,
        MatButtonModule,
        MatCardModule,
        MatIconModule,
        MatMenuModule,
        MatTooltipModule,
        RouterModule,
        TranslatePipe
    ]
})
export class GrueneCustomPageListComponent extends BaseMeetingComponent implements OnInit {
    public pages: ViewGrueneCustomPage[] = [];

    public get canManage(): boolean {
        return this.operator.hasPerms(Permission.grueneCustomPageCanManage);
    }

    private repo = inject(GrueneCustomPageRepositoryService);
    private operator = inject(OperatorService);
    private prompt = inject(PromptService);

    public ngOnInit(): void {
        super.setTitle(`Custom pages`);
        this.subscriptions.push(
            combineLatest([
                this.repo.getViewModelListObservable(),
                this.activeMeetingIdService.meetingIdObservable
            ]).subscribe(([pages, meetingId]) => {
                this.pages = grueneSortPages(pages.filter(page => page.meeting_id === meetingId));
            })
        );
    }

    public icon(page: ViewGrueneCustomPage): string {
        return grueneMenuIcon(page.icon);
    }

    /** Ä3: The address if the page is a link. */
    public externalUrl(page: ViewGrueneCustomPage): string | null {
        return grueneExternalUrl(page);
    }

    public urlHost(url: string): string {
        return grueneUrlHost(url);
    }

    public groupNames(page: ViewGrueneCustomPage): string[] {
        return (page.groups ?? []).map(group => this.translate.instant(group.name));
    }

    public create(): void {
        this.router.navigate([this.activeMeetingId, `custom-pages`, `new`]);
    }

    public async onDrop(event: CdkDragDrop<ViewGrueneCustomPage[]>): Promise<void> {
        if (!this.canManage || event.previousIndex === event.currentIndex) {
            return;
        }
        this.pages = grueneMove(this.pages, event.previousIndex, event.currentIndex);
        try {
            await this.repo.sort(this.pages.map(page => page.id));
        } catch (e) {
            this.raiseError(e);
        }
    }

    public async togglePublished(page: ViewGrueneCustomPage): Promise<void> {
        try {
            await this.repo.update(page.id, { published: !page.published });
        } catch (e) {
            this.raiseError(e);
        }
    }

    public async delete(page: ViewGrueneCustomPage): Promise<void> {
        const title = this.translate.instant(`Are you sure you want to delete this page?`);
        if (await this.prompt.open(title, page.title)) {
            try {
                await this.repo.delete(page);
            } catch (e) {
                this.raiseError(e);
            }
        }
    }
}
