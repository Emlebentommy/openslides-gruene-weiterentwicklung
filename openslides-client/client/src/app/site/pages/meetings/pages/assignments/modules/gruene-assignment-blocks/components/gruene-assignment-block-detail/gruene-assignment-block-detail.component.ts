// GRUENE: Wahlblöcke (Weiterentwicklungen III, 1)
import { ChangeDetectionStrategy, ChangeDetectorRef, Component, inject, OnInit } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatCardModule } from '@angular/material/card';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatIconModule } from '@angular/material/icon';
import { MatInputModule } from '@angular/material/input';
import { MatMenuModule } from '@angular/material/menu';
import { MatSelectModule } from '@angular/material/select';
import { MatTooltipModule } from '@angular/material/tooltip';
import { ActivatedRoute, RouterModule } from '@angular/router';
import { Id } from '@app/domain/definitions/key-types';
import { Permission } from '@app/domain/definitions/permission';
import { AssignmentRepositoryService } from '@app/gateways/repositories/assignments/assignment-repository.service';
import { GrueneAssignmentBlockRepositoryService } from '@app/gateways/repositories/gruene-assignment-blocks/gruene-assignment-block-repository.service';
import { BaseMeetingComponent } from '@app/site/pages/meetings/base/base-meeting.component';
import { OperatorService } from '@app/site/services/operator.service';
import { HeadBarModule } from '@app/ui/modules/head-bar';
import { PromptService } from '@app/ui/modules/prompt-dialog';
import { TranslatePipe } from '@ngx-translate/core';
import { combineLatest, distinctUntilChanged, map, switchMap } from 'rxjs';

import { ViewAssignment } from '../../../../view-models/view-assignment';
import { ViewAssignmentCandidate } from '../../../../view-models/view-assignment-candidate';
import {
    grueneAddableAssignments,
    grueneBlockTitle,
    grueneCountText,
    grueneMoveId
} from '../../gruene-assignment-block-logic';
import { GRUENE_ASSIGNMENT_BLOCKS_SUBSCRIPTION } from '../../gruene-assignment-blocks.subscription';
import { ViewGrueneAssignmentBlock } from '../../view-models/view-gruene-assignment-block';

/**
 * An election block with all its elections and their candidates. Those who
 * manage elections rename and delete the block, add elections, take them out
 * and change their order.
 */
@Component({
    selector: `os-gruene-assignment-block-detail`,
    templateUrl: `./gruene-assignment-block-detail.component.html`,
    styleUrls: [`./gruene-assignment-block-detail.component.scss`],
    changeDetection: ChangeDetectionStrategy.OnPush,
    imports: [
        HeadBarModule,
        MatButtonModule,
        MatCardModule,
        MatFormFieldModule,
        MatIconModule,
        MatInputModule,
        MatMenuModule,
        MatSelectModule,
        MatTooltipModule,
        RouterModule,
        TranslatePipe
    ]
})
export class GrueneAssignmentBlockDetailComponent extends BaseMeetingComponent implements OnInit {
    public block: ViewGrueneAssignmentBlock | null = null;
    public assignments: ViewAssignment[] = [];
    public addable: ViewAssignment[] = [];
    /** True as soon as the blocks are loaded, so that a missing block is not reported too early. */
    public loaded = false;
    public renaming = false;
    public newTitle = ``;
    public busy = false;

    public get canManage(): boolean {
        return this.operator.hasPerms(Permission.assignmentCanManage);
    }

    private route = inject(ActivatedRoute);
    private repo = inject(GrueneAssignmentBlockRepositoryService);
    private assignmentRepo = inject(AssignmentRepositoryService);
    private operator = inject(OperatorService);
    private prompt = inject(PromptService);
    private cd = inject(ChangeDetectorRef);

    public ngOnInit(): void {
        this.subscriptions.push(
            this.route.paramMap
                .pipe(
                    map(params => Number(params.get(`blockId`))),
                    distinctUntilChanged(),
                    switchMap(id =>
                        combineLatest([
                            this.repo.getViewModelObservable(id),
                            this.assignmentRepo.getViewModelListObservable()
                        ])
                    )
                )
                .subscribe(([block, assignments]) => {
                    this.block = block ?? null;
                    this.assignments = block?.sortedAssignments ?? [];
                    this.addable = block
                        ? grueneAddableAssignments(
                              assignments,
                              block.id,
                              block.meeting_id,
                              assignment => assignment.meeting_id
                          )
                        : [];
                    if (block) {
                        super.setTitle(block.title, true);
                    }
                    this.cd.markForCheck();
                })
        );
        this.modelRequestService
            .waitSubscriptionReady(GRUENE_ASSIGNMENT_BLOCKS_SUBSCRIPTION)
            .catch(() => null)
            .finally(() => {
                this.loaded = true;
                this.cd.markForCheck();
            });
    }

    public candidates(assignment: ViewAssignment): ViewAssignmentCandidate[] {
        return assignment.candidates ?? [];
    }

    public candidateName(candidate: ViewAssignmentCandidate): string {
        return candidate.user?.getFullName() || this.translate.instant(`Unknown participant`);
    }

    public electionsText(count: number): string {
        return grueneCountText(this.translate, count, `1 election`, `{{count}} elections`);
    }

    public candidatesText(count: number): string {
        return grueneCountText(this.translate, count, `1 candidate`, `{{count}} candidates`);
    }

    public totalCandidates(): number {
        return this.assignments.reduce((sum, assignment) => sum + (assignment.candidate_ids?.length ?? 0), 0);
    }

    /** The title of another block the election is in, for the selection. */
    public otherBlockTitle(assignment: ViewAssignment): string {
        return assignment.gruene_assignment_block?.title ?? ``;
    }

    public startRenaming(): void {
        this.newTitle = this.block?.title ?? ``;
        this.renaming = true;
        this.cd.markForCheck();
    }

    public cancelRenaming(): void {
        this.renaming = false;
        this.cd.markForCheck();
    }

    public async rename(): Promise<void> {
        const title = grueneBlockTitle(this.newTitle);
        const block = this.block;
        if (!title || !block) {
            return;
        }
        await this.run(async () => {
            await this.repo.rename(block.id, title);
            this.renaming = false;
        });
    }

    public async add(assignmentId: Id | null): Promise<void> {
        if (!assignmentId) {
            return;
        }
        await this.setAssignments([...this.assignmentIds(), assignmentId]);
    }

    public async move(index: number, to: number): Promise<void> {
        await this.setAssignments(grueneMoveId(this.assignmentIds(), index, to));
    }

    public async remove(assignment: ViewAssignment): Promise<void> {
        await this.setAssignments(this.assignmentIds().filter(id => id !== assignment.id));
    }

    public async delete(): Promise<void> {
        const block = this.block;
        if (!block) {
            return;
        }
        const title = this.translate.instant(`Delete the election block?`);
        const content = this.translate.instant(`The elections stay, without election block.`);
        if (await this.prompt.open(title, content)) {
            await this.run(async () => {
                await this.repo.delete(block.id);
                this.router.navigate([this.activeMeetingId, `assignments`, `blocks`]);
            });
        }
    }

    private assignmentIds(): Id[] {
        return this.assignments.map(assignment => assignment.id);
    }

    private async setAssignments(ids: Id[]): Promise<void> {
        const block = this.block;
        if (!block) {
            return;
        }
        await this.run(() => this.repo.setAssignments(block.id, ids));
    }

    private async run(action: () => Promise<void>): Promise<void> {
        this.busy = true;
        this.cd.markForCheck();
        try {
            await action();
        } catch (e) {
            this.raiseError(e);
        } finally {
            this.busy = false;
            this.cd.markForCheck();
        }
    }
}
