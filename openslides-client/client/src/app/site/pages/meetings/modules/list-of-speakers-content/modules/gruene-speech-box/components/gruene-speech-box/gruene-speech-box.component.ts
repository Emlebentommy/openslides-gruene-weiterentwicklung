// GRUENE: Redeboxen (Weiterentwicklungen II)
import { ChangeDetectionStrategy, ChangeDetectorRef, Component, inject, Input, OnChanges, OnInit } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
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
import { OperatorService } from '@app/site/services/operator.service';
import { PromptService } from '@app/ui/modules/prompt-dialog';
import { _, TranslatePipe } from '@ngx-translate/core';
import { combineLatest } from 'rxjs';

import {
    GRUENE_FEMALE_GENDER_NAME,
    grueneButtonHints,
    grueneCountEntries,
    grueneDrawCount,
    grueneDrawnNames,
    grueneEntriesOfBox,
    GrueneOwnBoxState,
    grueneOwnBoxState,
    grueneOwnEntryText,
    grueneSortEntries
} from '../../gruene-speech-box-logic';
import { ViewGrueneSpeechBoxEntry } from '../../view-models/view-gruene-speech-box-entry';

interface GrueneBoxView {
    box: GrueneSpeechBox;
    label: string;
    entries: ViewGrueneSpeechBoxEntry[];
}

/**
 * The speech box of a list of speakers, shown in the list of speakers and in
 * the autopilot when meeting/gruene_speech_box_enabled is on.
 *
 * Participants go into the box (or one of the two boxes with quoting) and
 * take themselves out again. Everybody sees how many are in each box. Those
 * who manage the list of speakers see the names, remove entries, draw and
 * empty the box.
 */
@Component({
    selector: `os-gruene-speech-box`,
    templateUrl: `./gruene-speech-box.component.html`,
    styleUrls: [`./gruene-speech-box.component.scss`],
    changeDetection: ChangeDetectionStrategy.OnPush,
    imports: [MatButtonModule, MatFormFieldModule, MatIconModule, MatInputModule, MatTooltipModule, TranslatePipe]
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

    public readonly WOMEN = GRUENE_SPEECH_BOX_WOMEN;

    public enabled = false;
    public quoted = false;
    public boxes: GrueneBoxView[] = [];
    public own: GrueneOwnBoxState = { ownEntry: null, buttons: [] };
    public ownText = ``;
    public hints: string[] = [];
    public total = 0;
    public drawCount = 1;
    public busy = false;

    public get canManage(): boolean {
        return this.operator.hasPerms(this.permission.listOfSpeakersCanManage);
    }

    public get womenNext(): boolean {
        return this.listOfSpeakers?.gruene_speech_box_women_next !== false;
    }

    private entries: ViewGrueneSpeechBoxEntry[] = [];
    private allEntries: ViewGrueneSpeechBoxEntry[] = [];
    private allowMultipleSpeakers = false;

    private readonly repo = inject(GrueneSpeechBoxEntryRepositoryService);
    private readonly operator = inject(OperatorService);
    private readonly prompt = inject(PromptService);
    private readonly cd = inject(ChangeDetectorRef);

    public ngOnInit(): void {
        this.subscriptions.push(
            combineLatest([
                this.meetingSettingsService.get(`gruene_speech_box_enabled`),
                this.meetingSettingsService.get(`gruene_speech_box_quoted`),
                this.meetingSettingsService.get(`list_of_speakers_allow_multiple_speakers`)
            ]).subscribe(([enabled, quoted, allowMultiple]) => {
                this.enabled = !!enabled;
                this.quoted = !!quoted;
                this.allowMultipleSpeakers = !!allowMultiple;
                this.update();
            }),
            this.repo.getViewModelListObservable().subscribe(entries => {
                this.allEntries = entries;
                this.update();
            }),
            this.operator.userObservable.subscribe(() => this.update()),
            this.operator.operatorUpdated.subscribe(() => this.update())
        );
    }

    public ngOnChanges(): void {
        this.update();
    }

    public entryName(entry: ViewGrueneSpeechBoxEntry): string {
        return entry.name || this.translate.instant(`Unknown participant`);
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

    private update(): void {
        const listOfSpeakersId = this.listOfSpeakers?.id;
        this.entries = listOfSpeakersId
            ? this.allEntries.filter(entry => entry.list_of_speakers_id === listOfSpeakersId)
            : [];
        this.total = grueneCountEntries(this.entries).total;
        this.drawCount = grueneDrawCount(this.drawCount, this.total);
        // Without quoting, all entries form one box, also those that went
        // into the box for women while quoting was on.
        this.boxes = this.quoted
            ? [
                  {
                      box: GRUENE_SPEECH_BOX_WOMEN,
                      label: _(`Box for women`),
                      entries: grueneEntriesOfBox(this.entries, GRUENE_SPEECH_BOX_WOMEN)
                  },
                  {
                      box: GRUENE_SPEECH_BOX_OPEN,
                      label: _(`Open box`),
                      entries: grueneEntriesOfBox(this.entries, GRUENE_SPEECH_BOX_OPEN)
                  }
              ]
            : [
                  {
                      box: GRUENE_SPEECH_BOX_OPEN,
                      label: _(`In the speech box`),
                      entries: grueneSortEntries(this.entries)
                  }
              ];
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
}
