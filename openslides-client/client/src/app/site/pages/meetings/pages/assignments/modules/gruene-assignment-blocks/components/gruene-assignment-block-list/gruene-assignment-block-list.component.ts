// GRUENE: Wahlblöcke (Weiterentwicklungen III, 1)
import { ChangeDetectionStrategy, ChangeDetectorRef, Component, inject, OnInit } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatCardModule } from '@angular/material/card';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatIconModule } from '@angular/material/icon';
import { MatInputModule } from '@angular/material/input';
import { MatTooltipModule } from '@angular/material/tooltip';
import { RouterModule } from '@angular/router';
import { Permission } from '@app/domain/definitions/permission';
import { GrueneAssignmentBlockRepositoryService } from '@app/gateways/repositories/gruene-assignment-blocks/gruene-assignment-block-repository.service';
import { BaseMeetingComponent } from '@app/site/pages/meetings/base/base-meeting.component';
import { OperatorService } from '@app/site/services/operator.service';
import { HeadBarModule } from '@app/ui/modules/head-bar';
import { TranslatePipe } from '@ngx-translate/core';

import { ViewAssignment } from '../../../../view-models/view-assignment';
import { grueneBlockTitle, grueneCountText } from '../../gruene-assignment-block-logic';
import { grueneMeetingBlocks } from '../../gruene-meeting-blocks';
import { ViewGrueneAssignmentBlock } from '../../view-models/view-gruene-assignment-block';

/** All election blocks of the meeting. Those who manage elections create new ones here. */
@Component({
    selector: `os-gruene-assignment-block-list`,
    templateUrl: `./gruene-assignment-block-list.component.html`,
    styleUrls: [`./gruene-assignment-block-list.component.scss`],
    changeDetection: ChangeDetectionStrategy.OnPush,
    imports: [
        HeadBarModule,
        MatButtonModule,
        MatCardModule,
        MatFormFieldModule,
        MatIconModule,
        MatInputModule,
        MatTooltipModule,
        RouterModule,
        TranslatePipe
    ]
})
export class GrueneAssignmentBlockListComponent extends BaseMeetingComponent implements OnInit {
    public blocks: ViewGrueneAssignmentBlock[] = [];
    public creating = false;
    public newTitle = ``;
    public busy = false;

    public get canManage(): boolean {
        return this.operator.hasPerms(Permission.assignmentCanManage);
    }

    private repo = inject(GrueneAssignmentBlockRepositoryService);
    private operator = inject(OperatorService);
    private cd = inject(ChangeDetectorRef);
    private blocksObservable = grueneMeetingBlocks();

    public ngOnInit(): void {
        super.setTitle(`Election blocks`);
        this.subscriptions.push(
            this.blocksObservable.subscribe(blocks => {
                this.blocks = blocks;
                this.cd.markForCheck();
            })
        );
    }

    public assignments(block: ViewGrueneAssignmentBlock): ViewAssignment[] {
        return block.sortedAssignments;
    }

    public candidateCount(block: ViewGrueneAssignmentBlock): number {
        return block.sortedAssignments.reduce((sum, assignment) => sum + (assignment.candidate_ids?.length ?? 0), 0);
    }

    public electionsText(count: number): string {
        return grueneCountText(this.translate, count, `1 election`, `{{count}} elections`);
    }

    public candidatesText(count: number): string {
        return grueneCountText(this.translate, count, `1 candidate`, `{{count}} candidates`);
    }

    public startCreating(): void {
        this.creating = true;
        this.newTitle = ``;
        this.cd.markForCheck();
    }

    public cancelCreating(): void {
        this.creating = false;
        this.cd.markForCheck();
    }

    public async create(): Promise<void> {
        const title = grueneBlockTitle(this.newTitle);
        if (!title || this.busy) {
            return;
        }
        this.busy = true;
        this.cd.markForCheck();
        try {
            const block = await this.repo.create(title);
            this.creating = false;
            this.router.navigate([this.activeMeetingId, `assignments`, `blocks`, block.id]);
        } catch (e) {
            this.raiseError(e);
        } finally {
            this.busy = false;
            this.cd.markForCheck();
        }
    }
}
