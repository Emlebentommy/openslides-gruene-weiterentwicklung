// GRUENE: Teilnehmende über Sherpa-Regeln (Wunsch 3)
import { ChangeDetectionStrategy, Component, inject, OnInit } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { MatAutocompleteModule, MatAutocompleteSelectedEvent } from '@angular/material/autocomplete';
import { MatButtonModule } from '@angular/material/button';
import { MatCardModule } from '@angular/material/card';
import { MatChipsModule } from '@angular/material/chips';
import { MatDialog } from '@angular/material/dialog';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatIconModule } from '@angular/material/icon';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { MatTooltipModule } from '@angular/material/tooltip';
import { Id } from '@app/domain/definitions/key-types';
import {
    GrueneSherpaCondition,
    GrueneSherpaConditionType,
    GrueneSherpaSyncResult
} from '@app/domain/models/gruene-sherpa/gruene-sherpa-rule';
import {
    GrueneSherpaCatalog,
    GrueneSherpaCatalogEntry,
    GrueneSherpaPresenterService,
    GrueneSherpaPreview
} from '@app/gateways/presenter/gruene-sherpa-presenter.service';
import { GroupRepositoryService } from '@app/gateways/repositories/groups/group-repository.service';
import { GrueneSherpaRuleRepositoryService } from '@app/gateways/repositories/gruene-sherpa/gruene-sherpa-rule-repository.service';
import { mediumDialogSettings } from '@app/infrastructure/utils/dialog-settings';
import { BaseMeetingComponent } from '@app/site/pages/meetings/base/base-meeting.component';
import { ViewMeeting } from '@app/site/pages/meetings/view-models/view-meeting';
import { HeadBarModule } from '@app/ui/modules/head-bar';
import { PromptService } from '@app/ui/modules/prompt-dialog';
import { PipesModule } from '@app/ui/pipes';
import { TranslatePipe } from '@ngx-translate/core';
import {
    catchError,
    combineLatest,
    debounceTime,
    firstValueFrom,
    from,
    map,
    Observable,
    of,
    Subject,
    switchMap
} from 'rxjs';

import { ViewGroup } from '../../../../modules/groups/view-models/view-group';
import { GRUENE_SHERPA_SUBSCRIPTION } from '../../gruene-sherpa.subscription';
import {
    GRUENE_SHERPA_CONDITION_LABELS,
    GRUENE_SHERPA_CONDITION_TYPES,
    GRUENE_SHERPA_MAX_CONDITIONS,
    GRUENE_SHERPA_MAX_RULES,
    GRUENE_SHERPA_RESULT_LABELS,
    grueneCatalogEntries,
    grueneDraftFromRule,
    grueneEmptyDraft,
    grueneEntryName,
    grueneHasRuleChanges,
    grueneIsDraftComplete,
    grueneIsUnknownKey,
    gruenePreviewRules,
    grueneRuleChanges,
    grueneSameRuleContents,
    grueneSearchEntries,
    GrueneSherpaRuleDraft
} from '../../gruene-sherpa-logic';
import { ViewGrueneSherpaRule } from '../../view-models/view-gruene-sherpa-rule';
import {
    GrueneSherpaPreviewChoice,
    GrueneSherpaPreviewDialogComponent,
    GrueneSherpaPreviewDialogData
} from '../gruene-sherpa-preview-dialog/gruene-sherpa-preview-dialog.component';

interface SearchState {
    query: string;
    signature: string;
    results: GrueneSherpaCatalogEntry[];
}

interface LivePreview {
    preview: GrueneSherpaPreview | null;
    keys: number[];
}

/**
 * Edits the Sherpa rules of a meeting and synchronizes the participants.
 *
 * The rules are edited as drafts. Saving sends all changes of the rules and
 * the synchronization in one request, after a preview of the changes. While
 * nothing is edited, the drafts follow the stored rules.
 */
@Component({
    selector: `os-gruene-sherpa-rules`,
    templateUrl: `./gruene-sherpa-rules.component.html`,
    styleUrls: [`./gruene-sherpa-rules.component.scss`],
    changeDetection: ChangeDetectionStrategy.Eager,
    imports: [
        FormsModule,
        HeadBarModule,
        MatAutocompleteModule,
        MatButtonModule,
        MatCardModule,
        MatChipsModule,
        MatFormFieldModule,
        MatIconModule,
        MatInputModule,
        MatSelectModule,
        MatTooltipModule,
        PipesModule,
        TranslatePipe
    ]
})
export class GrueneSherpaRulesComponent extends BaseMeetingComponent implements OnInit {
    public readonly conditionTypes = GRUENE_SHERPA_CONDITION_TYPES;
    public readonly maxRules = GRUENE_SHERPA_MAX_RULES;
    public readonly maxConditions = GRUENE_SHERPA_MAX_CONDITIONS;
    public readonly resultLabels: [keyof GrueneSherpaSyncResult, string][] = GRUENE_SHERPA_RESULT_LABELS;

    /** null while loading. */
    public catalog: GrueneSherpaCatalog | null = null;
    public catalogFailed = false;

    /** True as soon as the stored rules are there. Before, nothing can be edited. */
    public rulesLoaded = false;

    public drafts: GrueneSherpaRuleDraft[] = [];
    public rules: ViewGrueneSherpaRule[] = [];
    public meeting: ViewMeeting | null = null;

    /** The groups that rules can give: all groups without admins and anonymous. */
    public groups: ViewGroup[] = [];

    /** The numbers if the drafts were saved now. */
    public livePreview: GrueneSherpaPreview | null = null;

    public busy = false;

    public get available(): boolean {
        return !!this.catalog?.available;
    }

    public get editable(): boolean {
        return this.available && this.rulesLoaded && !this.busy;
    }

    public get hasChanges(): boolean {
        return grueneHasRuleChanges(this.drafts, this.rules);
    }

    public get allComplete(): boolean {
        return this.drafts.every(draft => grueneIsDraftComplete(draft));
    }

    public get canSave(): boolean {
        return this.editable && this.hasChanges && this.allComplete;
    }

    public get canSyncNow(): boolean {
        return this.editable && !this.hasChanges && this.rules.length > 0;
    }

    private ruleRepo = inject(GrueneSherpaRuleRepositoryService);
    private groupRepo = inject(GroupRepositoryService);
    private presenter = inject(GrueneSherpaPresenterService);
    private dialog = inject(MatDialog);
    private prompt = inject(PromptService);

    private allGroups: ViewGroup[] = [];
    private ruleMembers = new Map<number, number>();
    private nextKey = 1;
    private followStored = true;
    private searchStates = new WeakMap<GrueneSherpaCondition, SearchState>();
    private previewTrigger = new Subject<void>();

    public ngOnInit(): void {
        super.setTitle(`Sherpa rules`);
        this.loadCatalog();

        this.subscriptions.push(
            combineLatest([
                this.ruleRepo.getViewModelListObservable(),
                this.activeMeetingIdService.meetingIdObservable
            ]).subscribe(([rules, meetingId]) => {
                this.rules = rules.filter(rule => rule.meeting_id === meetingId).sort((a, b) => a.id - b.id);
                this.onRulesChanged();
            }),
            combineLatest([
                this.groupRepo.getViewModelListObservable(),
                this.activeMeetingService.meetingObservable
            ]).subscribe(([groups, meeting]) => {
                this.meeting = meeting ?? null;
                this.allGroups = groups
                    .filter(group => group.meeting_id === meeting?.id)
                    .sort((a, b) => (a.weight ?? 0) - (b.weight ?? 0) || a.id - b.id);
                const hidden = new Set([meeting?.admin_group_id, meeting?.anonymous_group_id]);
                this.groups = this.allGroups.filter(group => !hidden.has(group.id));
            }),
            this.previewTrigger
                .pipe(
                    debounceTime(400),
                    switchMap(() => this.loadLivePreview())
                )
                .subscribe(result => this.applyLivePreview(result))
        );

        this.modelRequestService
            .waitSubscriptionReady(GRUENE_SHERPA_SUBSCRIPTION)
            .then(() => {
                this.rulesLoaded = true;
                this.onRulesChanged();
            })
            .catch(() => null);
    }

    // Conditions

    public conditionLabel(type: GrueneSherpaConditionType): string {
        return GRUENE_SHERPA_CONDITION_LABELS[type];
    }

    public entries(type: GrueneSherpaConditionType): GrueneSherpaCatalogEntry[] {
        return grueneCatalogEntries(this.catalog, type);
    }

    public entryName(condition: GrueneSherpaCondition, key: string): string {
        return grueneEntryName(this.entries(condition.type), key);
    }

    public isUnknown(condition: GrueneSherpaCondition, key: string): boolean {
        return this.available && grueneIsUnknownKey(this.entries(condition.type), key);
    }

    /**
     * The search results of a condition. The same list comes back as long as
     * nothing changed, so that the autocomplete keeps its options.
     */
    public searchResults(condition: GrueneSherpaCondition): GrueneSherpaCatalogEntry[] {
        const state = this.searchState(condition);
        const signature = [this.available, condition.type, state.query, ...condition.values].join(`\u0000`);
        if (state.signature !== signature) {
            state.signature = signature;
            state.results = grueneSearchEntries(this.entries(condition.type), state.query, condition.values);
        }
        return state.results;
    }

    public setQuery(condition: GrueneSherpaCondition, query: string): void {
        this.searchState(condition).query = query ?? ``;
    }

    public addValue(condition: GrueneSherpaCondition, event: MatAutocompleteSelectedEvent): void {
        const key = event.option.value as string;
        event.option.deselect();
        this.setQuery(condition, ``);
        if (key && !condition.values.includes(key)) {
            condition.values = [...condition.values, key];
            this.edited();
        }
    }

    public removeValue(condition: GrueneSherpaCondition, key: string): void {
        condition.values = condition.values.filter(value => value !== key);
        this.edited();
    }

    public setValues(condition: GrueneSherpaCondition, values: string[]): void {
        condition.values = [...(values ?? [])];
        this.edited();
    }

    public setType(condition: GrueneSherpaCondition, type: GrueneSherpaConditionType): void {
        if (condition.type !== type) {
            condition.type = type;
            condition.values = [];
            this.setQuery(condition, ``);
            this.edited();
        }
    }

    public addCondition(draft: GrueneSherpaRuleDraft): void {
        const used = new Set(draft.conditions.map(condition => condition.type));
        const type = this.conditionTypes.find(candidate => !used.has(candidate)) ?? `role`;
        draft.conditions = [...draft.conditions, { type, values: [] }];
        this.edited();
    }

    public removeCondition(draft: GrueneSherpaRuleDraft, index: number): void {
        draft.conditions = draft.conditions.filter((_, conditionIndex) => conditionIndex !== index);
        this.edited();
    }

    // Rules

    public addRule(): void {
        const defaultGroupId = this.meeting?.default_group_id;
        const groupIds = this.groups.some(group => group.id === defaultGroupId) ? [defaultGroupId!] : [];
        this.drafts = [...this.drafts, grueneEmptyDraft(this.nextKey++, groupIds)];
        this.edited();
    }

    public removeRule(draft: GrueneSherpaRuleDraft): void {
        this.drafts = this.drafts.filter(candidate => candidate !== draft);
        this.edited();
    }

    public setGroups(draft: GrueneSherpaRuleDraft, groupIds: Id[]): void {
        draft.group_ids = [...(groupIds ?? [])];
        this.edited();
    }

    /** Call after every change of a draft. Names do not change the preview. */
    public edited(preview = true): void {
        this.followStored = false;
        if (preview) {
            this.previewTrigger.next();
        }
    }

    public placeholderName(index: number): string {
        return `${this.translate.instant(`Rule`)} ${index + 1}`;
    }

    /** The number of members of a draft, or null if unknown. */
    public memberCount(draft: GrueneSherpaRuleDraft): number | null {
        return this.ruleMembers.get(draft.key) ?? null;
    }

    public memberText(count: number): string {
        return count === 1
            ? this.translate.instant(`1 member of Sherpa meets all conditions.`)
            : this.translate.instant(`{{count}} members of Sherpa meet all conditions.`, { count });
    }

    public missingValues(draft: GrueneSherpaRuleDraft): boolean {
        return !draft.conditions.length || draft.conditions.some(condition => !condition.values.length);
    }

    public resultValue(result: GrueneSherpaSyncResult | null | undefined, key: keyof GrueneSherpaSyncResult): number {
        return result?.[key] ?? 0;
    }

    // Saving and synchronizing

    public async discardChanges(): Promise<void> {
        const title = this.translate.instant(`Discard all unsaved changes of the rules?`);
        if (await this.prompt.open(title)) {
            this.followStored = true;
            this.rebuildDrafts();
        }
    }

    public async saveAndSync(): Promise<void> {
        const meetingId = this.activeMeetingId;
        if (!this.canSave || !meetingId) {
            return;
        }
        this.busy = true;
        try {
            const preview = await this.presenter.preview(meetingId, gruenePreviewRules(this.drafts).rules);
            const choice = await this.confirm(
                preview,
                `Save rules and synchronize`,
                `Save and synchronize`,
                `Only save`
            );
            if (!choice) {
                return;
            }
            const sync = choice === `sync`;
            await this.ruleRepo.saveRules(grueneRuleChanges(this.drafts, this.rules), sync, meetingId);
            // The drafts take over the stored rules (with their ids) as soon as
            // they are there; they may already have arrived.
            this.followStored = true;
            if (grueneSameRuleContents(this.drafts, this.rules)) {
                this.rebuildDrafts();
            }
            this.matSnackBar.open(
                this.translate.instant(
                    sync
                        ? `The rules have been saved and the participants synchronized.`
                        : `The rules have been saved. The participants change with the next synchronization.`
                ),
                `Ok`,
                {
                    duration: 4000
                }
            );
        } catch (e) {
            this.raiseError(e);
        } finally {
            this.busy = false;
        }
    }

    public async syncNow(): Promise<void> {
        const meetingId = this.activeMeetingId;
        if (!this.canSyncNow || !meetingId) {
            return;
        }
        this.busy = true;
        try {
            const preview = await this.presenter.preview(meetingId);
            if ((await this.confirm(preview, `Synchronize with Sherpa`, `Synchronize`)) !== `sync`) {
                return;
            }
            await this.ruleRepo.sync(meetingId);
            this.matSnackBar.open(this.translate.instant(`The participants have been synchronized.`), `Ok`, {
                duration: 4000
            });
        } catch (e) {
            this.raiseError(e);
        } finally {
            this.busy = false;
        }
    }

    private async confirm(
        preview: GrueneSherpaPreview,
        title: string,
        confirmLabel: string,
        saveOnlyLabel?: string
    ): Promise<GrueneSherpaPreviewChoice | null> {
        const data: GrueneSherpaPreviewDialogData = {
            title,
            confirmLabel,
            saveOnlyLabel,
            preview,
            groupNames: Object.fromEntries(this.allGroups.map(group => [group.id, this.translate.instant(group.name)]))
        };
        const dialogRef = this.dialog.open<
            GrueneSherpaPreviewDialogComponent,
            GrueneSherpaPreviewDialogData,
            GrueneSherpaPreviewChoice | null
        >(GrueneSherpaPreviewDialogComponent, { ...mediumDialogSettings, data });
        return (await firstValueFrom(dialogRef.afterClosed())) ?? null;
    }

    // Loading

    private loadCatalog(): void {
        const meetingId = this.activeMeetingId;
        if (!meetingId) {
            return;
        }
        this.presenter
            .catalog(meetingId)
            .then(catalog => {
                this.catalog = catalog;
                this.previewTrigger.next();
            })
            .catch(e => {
                this.catalogFailed = true;
                this.catalog = { available: false };
                this.raiseError(e);
            });
    }

    private onRulesChanged(): void {
        if (this.rulesLoaded && this.followStored) {
            this.rebuildDrafts();
        }
    }

    /** Takes over the stored rules; drafts of the same rule keep their key. */
    private rebuildDrafts(): void {
        const keys = new Map(this.drafts.filter(draft => draft.id).map(draft => [draft.id, draft.key]));
        this.drafts = this.rules.map(rule => grueneDraftFromRule(rule, keys.get(rule.id) ?? this.nextKey++));
        this.previewTrigger.next();
    }

    private searchState(condition: GrueneSherpaCondition): SearchState {
        let state = this.searchStates.get(condition);
        if (!state) {
            state = { query: ``, signature: ``, results: [] };
            this.searchStates.set(condition, state);
        }
        return state;
    }

    private loadLivePreview(): Observable<LivePreview> {
        const meetingId = this.activeMeetingId;
        if (!meetingId || !this.available || !this.rulesLoaded) {
            return of({ preview: null, keys: [] });
        }
        const { rules, keys } = gruenePreviewRules(this.drafts);
        return from(this.presenter.preview(meetingId, rules)).pipe(
            map(preview => ({ preview, keys })),
            catchError(() => of({ preview: null, keys: [] }))
        );
    }

    private applyLivePreview(result: LivePreview): void {
        this.livePreview = result.preview;
        this.ruleMembers = new Map(
            result.preview ? result.keys.map((key, index) => [key, result.preview!.rule_members[index]]) : []
        );
    }
}
