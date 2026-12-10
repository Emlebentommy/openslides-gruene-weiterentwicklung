// GRUENE: Redeboxen (Weiterentwicklungen II), überarbeitet mit Ä1
import { ChangeDetectionStrategy, ChangeDetectorRef, Component, inject, Input, OnChanges, OnInit } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatButtonToggleModule } from '@angular/material/button-toggle';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatIconModule } from '@angular/material/icon';
import { MatInputModule } from '@angular/material/input';
import { MatTooltipModule } from '@angular/material/tooltip';
import { Id } from '@app/domain/definitions/key-types';
import {
    GRUENE_SPEECH_BOX_OPEN,
    GRUENE_SPEECH_BOX_WOMEN,
    GrueneSpeechBox
} from '@app/domain/models/gruene-speech-box/gruene-speech-box-entry';
import { GrueneSpeechBoxEntryRepositoryService } from '@app/gateways/repositories/gruene-speech-box/gruene-speech-box-entry-repository.service';
import { BaseMeetingComponent } from '@app/site/pages/meetings/base/base-meeting.component';
import { ViewListOfSpeakers } from '@app/site/pages/meetings/pages/agenda/modules/list-of-speakers/view-models/view-list-of-speakers';
import { ParticipantControllerService } from '@app/site/pages/meetings/pages/participants/services/common/participant-controller.service/participant-controller.service';
import { ViewUser } from '@app/site/pages/meetings/view-models/view-user';
import { OperatorService } from '@app/site/services/operator.service';
import { PromptService } from '@app/ui/modules/prompt-dialog';
import { _, TranslatePipe } from '@ngx-translate/core';
import { combineLatest } from 'rxjs';

import { UserSelectionData } from '../../../../../participant-search-selector';
import { ParticipantSearchSelectorModule } from '../../../../../participant-search-selector/participant-search-selector.module';
import {
    GRUENE_FEMALE_GENDER_NAME,
    GRUENE_SKIP_REASON_TEXTS,
    grueneAddLabel,
    grueneButtonHints,
    grueneDrawCount,
    grueneDrawnNames,
    grueneEntriesOfBox,
    grueneEntriesOfList,
    grueneNextBox,
    grueneNotAddableUserIds,
    GrueneOwnBoxState,
    grueneOwnBoxState,
    grueneOwnEntryText,
    GrueneSkipReason,
    grueneSkipReason,
    grueneSortEntries
} from '../../gruene-speech-box-logic';
import { ViewGrueneSpeechBoxEntry } from '../../view-models/view-gruene-speech-box-entry';

/** An entry as those who manage the list of speakers see it. */
interface GrueneEntryView {
    entry: ViewGrueneSpeechBoxEntry;
    name: string;
    /** When the participant went in, e.g. "14:32". */
    time: string;
    /** Why the participant is skipped in the next draw, or null. */
    skip: GrueneSkipReason | null;
}

interface GrueneBoxView {
    box: GrueneSpeechBox;
    label: string;
    icon: string;
    entries: GrueneEntryView[];
    /** The next draw begins with this box. */
    next: boolean;
}

/**
 * The speech box of a list of speakers, shown in the list of speakers and in
 * the autopilot when meeting/gruene_speech_box_enabled is on.
 *
 * Participants go into the box (or one of the two boxes with quoting) and
 * take themselves out again. Everybody sees how many are in each box. Those
 * who manage the list of speakers see the names in the order in which they
 * went in, see who is skipped in the next draw, put participants into a box
 * (Ä1), take them out, draw and empty the box.
 */
@Component({
    selector: `os-gruene-speech-box`,
    templateUrl: `./gruene-speech-box.component.html`,
    styleUrls: [`./gruene-speech-box.component.scss`],
    changeDetection: ChangeDetectionStrategy.OnPush,
    imports: [
        MatButtonModule,
        MatButtonToggleModule,
        MatFormFieldModule,
        MatIconModule,
        MatInputModule,
        MatTooltipModule,
        ParticipantSearchSelectorModule,
        TranslatePipe
    ]
})
export class GrueneSpeechBoxComponent extends BaseMeetingComponent implements OnInit, OnChanges {
    @Input()
    public listOfSpeakers: ViewListOfSpeakers | null = null;

    /** The operator may put themselves on the list of speakers. */
    @Input()
    public canEnter = false;

    /** The operator is present or does not have to be. */
    @Input()
    public present = true;

    public readonly OPEN = GRUENE_SPEECH_BOX_OPEN;
    public readonly WOMEN = GRUENE_SPEECH_BOX_WOMEN;

    public enabled = false;
    public quoted = false;
    public boxes: GrueneBoxView[] = [];
    public own: GrueneOwnBoxState = { ownEntry: null, buttons: [] };
    public ownText = ``;
    public hints: string[] = [];
    public total = 0;
    /** How many participants in the boxes can be drawn now. */
    public drawable = 0;
    public drawCount = 1;
    public busy = false;

    /** Ä1: The box into which those who manage the list put participants. */
    public addBox: GrueneSpeechBox = GRUENE_SPEECH_BOX_OPEN;
    /** Ä1: The users that cannot be put into that box. */
    public notAddableUserIds: Id[] = [];

    public get canManage(): boolean {
        return this.operator.hasPerms(this.permission.listOfSpeakersCanManage);
    }

    public get addLabel(): string {
        return grueneAddLabel(this.quoted, this.addBox);
    }

    public readonly skipHint = _(`Is skipped in the draw and stays in the speech box.`);

    private entries: ViewGrueneSpeechBoxEntry[] = [];
    private allEntries: ViewGrueneSpeechBoxEntry[] = [];
    private users: ViewUser[] = [];
    private allowMultipleSpeakers = false;
    private presentOnly = false;
    /** The value of the user ids, to give the search a new list only if it changed. */
    private notAddableKey = ``;

    private readonly repo = inject(GrueneSpeechBoxEntryRepositoryService);
    private readonly userRepo = inject(ParticipantControllerService);
    private readonly operator = inject(OperatorService);
    private readonly prompt = inject(PromptService);
    private readonly cd = inject(ChangeDetectorRef);

    public ngOnInit(): void {
        this.subscriptions.push(
            combineLatest([
                this.meetingSettingsService.get(`gruene_speech_box_enabled`),
                this.meetingSettingsService.get(`gruene_speech_box_quoted`),
                this.meetingSettingsService.get(`list_of_speakers_allow_multiple_speakers`),
                this.meetingSettingsService.get(`list_of_speakers_present_users_only`)
            ]).subscribe(([enabled, quoted, allowMultiple, presentOnly]) => {
                this.enabled = !!enabled;
                this.quoted = !!quoted;
                this.allowMultipleSpeakers = !!allowMultiple;
                this.presentOnly = !!presentOnly;
                if (!this.quoted) {
                    this.addBox = GRUENE_SPEECH_BOX_OPEN;
                }
                this.update();
            }),
            this.repo.getViewModelListObservable().subscribe(entries => {
                this.allEntries = entries;
                this.update();
            }),
            // The participant search loads the participants for those who manage the list.
            this.userRepo.getViewModelListObservable().subscribe(users => {
                this.users = users;
                this.update();
            }),
            this.operator.userObservable.subscribe(() => this.update()),
            this.operator.operatorUpdated.subscribe(() => this.update())
        );
    }

    public ngOnChanges(): void {
        this.update();
    }

    public skipText(reason: GrueneSkipReason): string {
        return GRUENE_SKIP_REASON_TEXTS[reason];
    }

    public async enter(box: GrueneSpeechBox): Promise<void> {
        const meetingUserId = this.ownMeetingUserId();
        if (!this.listOfSpeakers || !meetingUserId) {
            this.matSnackBar.open(
                this.translate.instant(`Action not possible. You have to be part of the meeting.`),
                this.translate.instant(`Ok`)
            );
            return;
        }
        const listOfSpeakersId = this.listOfSpeakers.id;
        await this.run(() => this.repo.enter(listOfSpeakersId, meetingUserId, box));
    }

    /** Ä1: Puts the participant chosen in the search into the chosen box. */
    public async add(data: UserSelectionData): Promise<void> {
        const meetingUserId =
            data.user?.meeting_user_id ?? this.userRepo.getViewModel(data.userId)?.getMeetingUser()?.id ?? null;
        if (!this.listOfSpeakers || !meetingUserId) {
            this.matSnackBar.open(
                this.translate.instant(`The participant is not part of this meeting.`),
                this.translate.instant(`Ok`)
            );
            return;
        }
        const listOfSpeakersId = this.listOfSpeakers.id;
        const box = this.quoted ? this.addBox : GRUENE_SPEECH_BOX_OPEN;
        await this.run(() => this.repo.enter(listOfSpeakersId, meetingUserId, box));
    }

    public onAddBoxChange(box: GrueneSpeechBox): void {
        this.addBox = box === GRUENE_SPEECH_BOX_WOMEN ? GRUENE_SPEECH_BOX_WOMEN : GRUENE_SPEECH_BOX_OPEN;
        this.update();
    }

    public async leave(entry: { id: Id }): Promise<void> {
        await this.run(() => this.repo.leave(entry.id));
    }

    public async draw(): Promise<void> {
        if (!this.listOfSpeakers) {
            return;
        }
        const listOfSpeakersId = this.listOfSpeakers.id;
        const count = grueneDrawCount(this.drawCount, this.total);
        // The names before the draw: the drawn entries are gone afterwards.
        const named = this.entries.map(entry => ({ meeting_user_id: entry.meeting_user_id, name: entry.name }));
        await this.run(async () => {
            const drawn = await this.repo.draw(listOfSpeakersId, count);
            if (drawn.length) {
                const names = grueneDrawnNames(drawn, named, this.translate.instant(`Unknown participant`));
                this.matSnackBar.open(
                    this.translate.instant(`Drawn: {{names}}`).replace(`{{names}}`, names.join(`, `)),
                    this.translate.instant(`Ok`),
                    { duration: 10000 }
                );
            }
        });
    }

    public async clear(): Promise<void> {
        if (!this.listOfSpeakers) {
            return;
        }
        const listOfSpeakersId = this.listOfSpeakers.id;
        const title = this.translate.instant(`Empty the speech box?`);
        const content = this.translate.instant(`All participants in the speech box are taken out of it.`);
        if (await this.prompt.open(title, content)) {
            await this.run(() => this.repo.clear(listOfSpeakersId));
        }
    }

    /** Keeps the number to draw between 1 and the number of entries, returns it for the input. */
    public onDrawCountChange(value: string): string {
        this.drawCount = grueneDrawCount(value, this.total);
        return String(this.drawCount);
    }

    public totalText(): string {
        return this.total === 1
            ? this.translate.instant(`1 person`)
            : this.translate.instant(`{{count}} people`).replace(`{{count}}`, String(this.total));
    }

    public drawableText(): string {
        return this.translate
            .instant(`{{drawable}} of {{total}} can be drawn now.`)
            .replace(`{{drawable}}`, String(this.drawable))
            .replace(`{{total}}`, String(this.total));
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

    private ownMeetingUserId(): Id | null {
        return this.operator.user?.getMeetingUser()?.id ?? null;
    }

    private entryName(entry: ViewGrueneSpeechBoxEntry): string {
        return entry.name || this.translate.instant(`Unknown participant`);
    }

    private entryTime(entry: ViewGrueneSpeechBoxEntry): string {
        if (!entry.created) {
            return ``;
        }
        return new Date(entry.created * 1000).toLocaleTimeString(this.translate.getCurrentLang() || undefined, {
            hour: `2-digit`,
            minute: `2-digit`
        });
    }

    /**
     * Whether the participant of an entry is present, null if not known.
     * GRUENE_SPEECH_BOX_FOLLOW loads is_present_in_meeting_ids. The
     * autoupdate leaves the field out for people who are not present
     * anywhere, so a missing field means absent.
     */
    private entryPresent(entry: ViewGrueneSpeechBoxEntry): boolean | null {
        const user = entry.user;
        const meetingId = this.activeMeetingId;
        if (!user || !meetingId) {
            return null;
        }
        return !!user.is_present_in_meeting_ids?.includes(meetingId);
    }

    private entryView(entry: ViewGrueneSpeechBoxEntry): GrueneEntryView {
        return {
            entry,
            name: this.entryName(entry),
            time: this.entryTime(entry),
            skip: grueneSkipReason({
                meetingUserId: entry.meeting_user_id,
                speakers: this.listOfSpeakers?.speakers ?? [],
                allowMultipleSpeakers: this.allowMultipleSpeakers,
                presentOnly: this.presentOnly,
                present: this.entryPresent(entry)
            })
        };
    }

    private boxView(
        box: GrueneSpeechBox,
        label: string,
        icon: string,
        entries: ViewGrueneSpeechBoxEntry[]
    ): GrueneBoxView {
        return { box, label, icon, entries: entries.map(entry => this.entryView(entry)), next: false };
    }

    private update(): void {
        this.entries = grueneEntriesOfList(
            this.allEntries,
            this.listOfSpeakers?.id,
            this.listOfSpeakers?.gruene_speech_box_entry_ids
        );
        this.total = this.entries.length;
        this.drawCount = grueneDrawCount(this.drawCount, this.total);
        // Without quoting, all entries form one box, also those that went
        // into the box for women while quoting was on.
        this.boxes = this.quoted
            ? [
                  this.boxView(
                      GRUENE_SPEECH_BOX_WOMEN,
                      _(`Box for women`),
                      `female`,
                      grueneEntriesOfBox(this.entries, GRUENE_SPEECH_BOX_WOMEN)
                  ),
                  this.boxView(
                      GRUENE_SPEECH_BOX_OPEN,
                      _(`Open box`),
                      `inbox`,
                      grueneEntriesOfBox(this.entries, GRUENE_SPEECH_BOX_OPEN)
                  )
              ]
            : [this.boxView(GRUENE_SPEECH_BOX_OPEN, _(`In the speech box`), `inbox`, grueneSortEntries(this.entries))];
        const drawableIn = (box: GrueneBoxView): number => box.entries.filter(item => !item.skip).length;
        this.drawable = this.boxes.reduce((sum, box) => sum + drawableIn(box), 0);
        if (this.quoted && this.canManage) {
            const [women, open] = this.boxes;
            const next = grueneNextBox(
                this.listOfSpeakers?.gruene_speech_box_women_next !== false,
                drawableIn(women),
                drawableIn(open)
            );
            this.boxes.forEach(box => (box.next = box.box === next));
        }
        this.updateNotAddable();
        this.own = grueneOwnBoxState({
            canEnter: this.canEnter,
            meetingUserId: this.ownMeetingUserId(),
            entries: this.entries,
            speakers: this.listOfSpeakers?.speakers ?? [],
            allowMultipleSpeakers: this.allowMultipleSpeakers,
            closed: !!this.listOfSpeakers?.closed,
            canManage: this.canManage,
            present: this.present,
            quoted: this.quoted,
            female: this.operator.user?.gender_name === GRUENE_FEMALE_GENDER_NAME
        });
        this.ownText = this.own.ownEntry ? grueneOwnEntryText(this.own.ownEntry, this.quoted) : ``;
        this.hints = grueneButtonHints(this.own.buttons);
        this.cd.markForCheck();
    }

    /** Ä1: Who cannot be put into the chosen box, for the participant search. */
    private updateNotAddable(): void {
        if (!this.canManage || !this.enabled) {
            return;
        }
        const meetingId = this.activeMeetingId;
        const ids = grueneNotAddableUserIds({
            users: this.users.map(user => ({
                id: user.id,
                meetingUserId: user.getMeetingUser?.()?.id ?? null,
                present: !!meetingId && !!user.is_present_in_meeting_ids?.includes(meetingId),
                female: user.gender_name === GRUENE_FEMALE_GENDER_NAME
            })),
            entries: this.entries,
            speakers: this.listOfSpeakers?.speakers ?? [],
            allowMultipleSpeakers: this.allowMultipleSpeakers,
            presentOnly: this.presentOnly,
            womenBox: this.quoted && this.addBox === GRUENE_SPEECH_BOX_WOMEN
        });
        const key = ids.join(`,`);
        if (key !== this.notAddableKey) {
            this.notAddableKey = key;
            this.notAddableUserIds = ids;
        }
    }
}
