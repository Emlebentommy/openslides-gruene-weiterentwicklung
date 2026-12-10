// GRUENE: Stimmkarte (Wunsch 8)
import { NgTemplateOutlet } from '@angular/common';
import { ChangeDetectionStrategy, ChangeDetectorRef, Component, inject, OnDestroy, OnInit } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatCardModule } from '@angular/material/card';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatIconModule } from '@angular/material/icon';
import { MatInputModule } from '@angular/material/input';
import { MatMenuModule } from '@angular/material/menu';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { MatTooltipModule } from '@angular/material/tooltip';
import { Id } from '@app/domain/definitions/key-types';
import {
    GrueneVoteCard,
    GrueneVoteCardLevel,
    GrueneVoteCardMember,
    GrueneVoteCardPresenterService,
    GrueneVoteCardProblem,
    GrueneVoteCardRole
} from '@app/gateways/presenter/gruene-vote-card-presenter.service';
import { GrueneVoteCardActionService } from '@app/gateways/repositories/gruene-vote-card/gruene-vote-card-action.service';
import { BaseMeetingComponent } from '@app/site/pages/meetings/base/base-meeting.component';
import { ActivePollsService } from '@app/site/pages/meetings/services/active-polls.service';
import { HeadBarModule } from '@app/ui/modules/head-bar';
import { PromptService } from '@app/ui/modules/prompt-dialog';
import { _, TranslatePipe } from '@ngx-translate/core';
import { distinctUntilChanged, map, skip } from 'rxjs';

import {
    grueneFilterLevels,
    grueneFindMember,
    grueneGenderText,
    grueneLevelWarnings,
    grueneNames,
    grueneOwnLevelNames,
    grueneProblemText,
    grueneQuotaMissed,
    grueneQuotaText,
    grueneRoleText,
    grueneSeatsText,
    grueneSubstituteCount,
    GrueneText,
    grueneTransferTargets,
    grueneVoteCardStatus,
    GrueneVoteCardTargetView
} from '../../gruene-vote-card-logic';

/** How often the page asks the backend while it is visible. */
const REFRESH_INTERVAL = 10_000;

/**
 * The page "Vote card": the own vote card with transfer and taking back, and
 * the structure levels with their delegates and substitute delegates. The
 * data comes from the presenter gruene_vote_card, because delegates without
 * the permission to see participants do not get the other people through
 * the autoupdate. The page asks again every few seconds, when a vote starts
 * or ends and after every change.
 */
@Component({
    selector: `os-gruene-vote-card-page`,
    templateUrl: `./gruene-vote-card-page.component.html`,
    styleUrls: [`./gruene-vote-card-page.component.scss`],
    changeDetection: ChangeDetectionStrategy.OnPush,
    imports: [
        HeadBarModule,
        MatButtonModule,
        MatCardModule,
        MatFormFieldModule,
        MatIconModule,
        MatInputModule,
        MatMenuModule,
        MatProgressSpinnerModule,
        MatTooltipModule,
        NgTemplateOutlet,
        TranslatePipe
    ]
})
export class GrueneVoteCardPageComponent extends BaseMeetingComponent implements OnInit, OnDestroy {
    public data: GrueneVoteCard | null = null;
    public loading = true;
    /** Loading failed. The page stops asking until the next click on "Reload". */
    public failed = false;
    public busy = false;
    /** Ä2 (Weiterentwicklungen II): the search for structure levels. */
    public levelSearch = ``;

    private presenter = inject(GrueneVoteCardPresenterService);
    private actions = inject(GrueneVoteCardActionService);
    private prompt = inject(PromptService);
    private activePolls = inject(ActivePollsService);
    private cd = inject(ChangeDetectorRef);

    private timer: ReturnType<typeof setInterval> | null = null;
    private requesting = false;
    /** Somebody asked while a request was running: ask again afterwards. */
    private askAgain = false;
    private loadedMeetingId: Id | null = null;

    private readonly onVisibilityChange = (): void => {
        if (!document.hidden) {
            this.refresh();
        }
    };

    public get own(): GrueneVoteCardMember | null {
        return this.data ? grueneFindMember(this.data, this.data.own_meeting_user_id) : null;
    }

    public get levels(): GrueneVoteCardLevel[] {
        return this.data?.structure_levels ?? [];
    }

    public get withoutLevel(): GrueneVoteCardMember[] {
        return this.data?.without_structure_level ?? [];
    }

    /** Ä2: The search appears for those who see all structure levels, if there are several. */
    public get showLevelSearch(): boolean {
        return !!this.data?.can_see_all && this.levels.length > 1;
    }

    /** Ä2: The structure levels that match the search. */
    public get filteredLevels(): GrueneVoteCardLevel[] {
        return this.showLevelSearch ? grueneFilterLevels(this.levels, this.levelSearch) : this.levels;
    }

    public get searching(): boolean {
        return this.showLevelSearch && !!this.levelSearch.trim();
    }

    public ngOnInit(): void {
        super.setTitle(`Vote card`);
        this.subscriptions.push(
            this.activeMeetingIdService.meetingIdObservable.subscribe(meetingId => {
                if (meetingId !== this.loadedMeetingId) {
                    this.data = null;
                    this.loading = true;
                    this.failed = false;
                    this.refresh();
                }
            }),
            // A vote starts or ends: ask at once, not only with the next interval.
            this.activePolls.activePollsObservable
                .pipe(
                    map(polls => (polls ?? []).map(poll => poll.id).join(`,`)),
                    distinctUntilChanged(),
                    skip(1)
                )
                .subscribe(() => this.refresh())
        );
        this.timer = setInterval(() => {
            if (!document.hidden) {
                this.refresh();
            }
        }, REFRESH_INTERVAL);
        document.addEventListener(`visibilitychange`, this.onVisibilityChange);
    }

    public override ngOnDestroy(): void {
        if (this.timer) {
            clearInterval(this.timer);
        }
        document.removeEventListener(`visibilitychange`, this.onVisibilityChange);
        super.ngOnDestroy();
    }

    public async refresh(): Promise<void> {
        const meetingId = this.activeMeetingId;
        if (!meetingId || this.failed) {
            return;
        }
        if (this.requesting) {
            this.askAgain = true;
            return;
        }
        this.requesting = true;
        try {
            this.data = await this.presenter.get(meetingId);
            this.loadedMeetingId = meetingId;
        } catch {
            // The error message was shown; do not repeat it every few seconds.
            this.failed = true;
        } finally {
            this.requesting = false;
            this.loading = false;
            this.cd.markForCheck();
        }
        if (this.askAgain) {
            this.askAgain = false;
            await this.refresh();
        }
    }

    public async reload(): Promise<void> {
        this.failed = false;
        this.loading = true;
        this.cd.markForCheck();
        await this.refresh();
    }

    public async transfer(delegate: GrueneVoteCardMember, substitute: GrueneVoteCardMember): Promise<void> {
        const own = delegate.meeting_user_id === this.data?.own_meeting_user_id;
        const title = own
            ? this.translate.instant(`Transfer your vote card to {{name}}?`, { name: substitute.name })
            : this.translate.instant(`Transfer the vote card of {{delegate}} to {{name}}?`, {
                  delegate: delegate.name,
                  name: substitute.name
              });
        const content = this.translate.instant(
            `{{name}} votes with the vote card until it is taken back. To vote, {{name}} must be present.`,
            { name: substitute.name }
        );
        if (await this.prompt.open(title, content, _(`Transfer`))) {
            await this.act(() => this.actions.transfer(delegate.meeting_user_id, substitute.meeting_user_id));
        }
    }

    public async revoke(delegate: GrueneVoteCardMember): Promise<void> {
        await this.act(() => this.actions.revoke(delegate.meeting_user_id));
    }

    public onLevelSearch(value: string): void {
        this.levelSearch = value;
        this.cd.markForCheck();
    }

    public levelSearchResultText(): string {
        return this.translate.instant(`{{count}} of {{total}} structure levels`, {
            count: this.filteredLevels.length,
            total: this.levels.length
        });
    }

    public text(text: GrueneText): string {
        return this.translate.instant(text.key, text.params);
    }

    public problemText(problem: GrueneVoteCardProblem | null | undefined): string {
        return problem ? this.translate.instant(grueneProblemText(problem)) : ``;
    }

    public roleText(role: GrueneVoteCardRole | null): string {
        return grueneRoleText(role);
    }

    public genderText(member: GrueneVoteCardMember): string {
        return grueneGenderText(member);
    }

    public statusText(member: GrueneVoteCardMember): string {
        return this.text(grueneVoteCardStatus(member));
    }

    public seatsText(level: GrueneVoteCardLevel): string {
        return this.text(grueneSeatsText(level));
    }

    public quotaText(level: GrueneVoteCardLevel): string {
        return this.text(grueneQuotaText(level));
    }

    public quotaMissed(level: GrueneVoteCardLevel): boolean {
        return grueneQuotaMissed(level);
    }

    public substituteCount(level: GrueneVoteCardLevel): number {
        return grueneSubstituteCount(level);
    }

    public levelWarnings(level: GrueneVoteCardLevel): string[] {
        return grueneLevelWarnings(level, !!this.data?.gender_quota);
    }

    public ownLevelNames(): string {
        return this.data ? grueneOwnLevelNames(this.data).join(`, `) : ``;
    }

    public targets(delegate: GrueneVoteCardMember): GrueneVoteCardTargetView[] {
        return this.data ? grueneTransferTargets(this.data, delegate) : [];
    }

    public holderText(member: GrueneVoteCardMember): string {
        return this.translate.instant(`Your vote card is with {{name}}. {{name}} votes for you.`, {
            name: member.vote_delegated_to?.name ?? ``
        });
    }

    public heldCardsText(member: GrueneVoteCardMember): string {
        return this.translate.instant(`You hold the vote card of {{name}} and vote for them.`, {
            name: grueneNames(member.vote_delegations_from)
        });
    }

    public isOwn(member: GrueneVoteCardMember): boolean {
        return member.meeting_user_id === this.data?.own_meeting_user_id;
    }

    private async act(action: () => Promise<void>): Promise<void> {
        this.busy = true;
        this.cd.markForCheck();
        try {
            await action();
        } catch {
            // The error message was shown.
        } finally {
            this.busy = false;
            this.cd.markForCheck();
            await this.refresh();
        }
    }
}
