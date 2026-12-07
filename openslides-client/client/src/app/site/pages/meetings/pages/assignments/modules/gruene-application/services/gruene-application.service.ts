// GRUENE (Wunsch 1): Bewerbungen direkt in OpenSlides.
import { inject, Service } from '@angular/core';
import { MatDialog } from '@angular/material/dialog';
import { MatSnackBar } from '@angular/material/snack-bar';
import { Id } from '@app/domain/definitions/key-types';
import { Permission } from '@app/domain/definitions/permission';
import { Identifiable } from '@app/domain/interfaces';
import { AssignmentCandidate } from '@app/domain/models/assignments/assignment-candidate';
import { GrueneApplicationField, grueneNormalizeFields } from '@app/domain/models/assignments/gruene-application';
import { ActionService } from '@app/gateways/actions';
import { largeDialogSettings, mediumDialogSettings } from '@app/infrastructure/utils/dialog-settings';
import { MeetingSettingsService } from '@app/site/pages/meetings/services/meeting-settings.service';
import { CollectionMapperService } from '@app/site/services/collection-mapper.service';
import { OperatorService } from '@app/site/services/operator.service';
import { PromptService } from '@app/ui/modules/prompt-dialog';
import { TranslateService } from '@ngx-translate/core';
import { map, Observable } from 'rxjs';

import { ViewMeetingMediafile } from '../../../../mediafiles/view-models/view-meeting-mediafile';
import { ViewAssignment } from '../../../view-models/view-assignment';
import { ViewAssignmentCandidate } from '../../../view-models/view-assignment-candidate';
import {
    GRUENE_SAVE_APPLICATION_ACTION,
    GrueneApplicationFormDialogData,
    GrueneApplicationPayload,
    GrueneApplicationViewDialogData
} from '../definitions';

@Service()
export class GrueneApplicationService {
    private actions = inject(ActionService);
    private meetingSettings = inject(MeetingSettingsService);
    private translate = inject(TranslateService);
    private dialog = inject(MatDialog);
    private operator = inject(OperatorService);
    private prompt = inject(PromptService);
    private snackBar = inject(MatSnackBar);
    private mapper = inject(CollectionMapperService);

    public readonly enabledObservable: Observable<boolean> = this.meetingSettings
        .get(`gruene_applications_enabled`)
        .pipe(map(enabled => !!enabled));

    public get enabled(): boolean {
        return !!this.meetingSettings.instant(`gruene_applications_enabled`);
    }

    /**
     * The fields of an application in the active meeting. Without an own
     * configuration, the default fields with translated labels.
     */
    public getFields(): GrueneApplicationField[] {
        return grueneNormalizeFields(this.meetingSettings.instant(`gruene_application_fields`), label =>
            this.translate.instant(label)
        );
    }

    public hasApplication(candidate: ViewAssignmentCandidate | null | undefined): boolean {
        return !!candidate?.gruene_application_submitted_at;
    }

    public isOwn(candidate: ViewAssignmentCandidate | null | undefined): boolean {
        return !!candidate && !!this.operator.operatorId && candidate.user_id === this.operator.operatorId;
    }

    public ownCandidate(assignment: ViewAssignment | null | undefined): ViewAssignmentCandidate | undefined {
        return assignment?.candidates?.find(candidate => this.isOwn(candidate));
    }

    /**
     * True if the candidate list shows the button for the application:
     * everyone for submitted applications, election managers and the
     * candidate also before.
     */
    public canShow(candidate: ViewAssignmentCandidate): boolean {
        return this.hasApplication(candidate) || this.isOwn(candidate) || this.isManager;
    }

    /**
     * Opens the form for the own application. canNominateSelf: the operator may
     * add themselves as candidate now (election page, hasPerms('addSelf')).
     */
    public async applyOwn(assignment: ViewAssignment): Promise<void> {
        if (!this.operator.isInMeeting(assignment.meeting_id)) {
            this.snackBar.open(
                this.translate.instant(`Action not possible. You have to be part of the meeting.`),
                this.translate.instant(`Ok`)
            );
            return;
        }
        const candidate = this.ownCandidate(assignment);
        await this.openForm({
            assignment,
            fields: this.getFields(),
            candidate,
            name: candidate?.getTitle() ?? this.operator.shortName
        });
    }

    /**
     * Shows the application of a candidate. canEditOwn: the operator may change
     * the own application now (election page, hasPerms('addSelf')).
     */
    public async show(
        assignment: ViewAssignment,
        candidate: ViewAssignmentCandidate,
        canEditOwn: boolean
    ): Promise<void> {
        const canEdit = !assignment.isFinished && (this.isManager || (this.isOwn(candidate) && canEditOwn));
        const candidateId = candidate.id;
        await this.openView({
            assignment,
            candidate,
            fields: this.getFields(),
            edit: canEdit ? (): Promise<void> => this.edit(assignment, candidateId) : undefined
        });
    }

    public async confirmWithdraw(): Promise<boolean> {
        return !!(await this.prompt.open(
            this.translate.instant(`Withdraw application`),
            this.translate.instant(`Your candidacy with all texts and files of your application will be deleted.`)
        ));
    }

    private get isManager(): boolean {
        return this.operator.hasPerms(Permission.assignmentCanManage);
    }

    private async edit(assignment: ViewAssignment, candidateId: Id): Promise<void> {
        const candidate =
            this.mapper
                .getRepository<ViewAssignmentCandidate, AssignmentCandidate>(AssignmentCandidate.COLLECTION)
                ?.getViewModel(candidateId) ?? assignment.candidates.find(c => c.id === candidateId);
        if (!candidate) {
            return;
        }
        await this.openForm({
            assignment,
            fields: this.getFields(),
            candidate,
            meetingUserId: this.isOwn(candidate) ? undefined : candidate.meeting_user_id,
            name: candidate.getTitle()
        });
    }

    /**
     * The files of the application by field key.
     */
    public getFiles(candidate: ViewAssignmentCandidate | null | undefined): Record<string, ViewMeetingMediafile> {
        const files: Record<string, ViewMeetingMediafile> = {};
        for (const file of candidate?.gruene_application_meeting_mediafiles ?? []) {
            if (file?.gruene_application_field) {
                files[file.gruene_application_field] = file;
            }
        }
        return files;
    }

    /**
     * The texts of the application by field key, private ones included if the
     * operator may see them.
     */
    public getTexts(candidate: ViewAssignmentCandidate | null | undefined): Record<string, string> {
        return {
            ...(candidate?.gruene_application_private ?? {}),
            ...(candidate?.gruene_application ?? {})
        };
    }

    /**
     * Saves the application. Returns false if the backend refused it; the
     * error message is shown by the action service.
     */
    public async save(payload: GrueneApplicationPayload): Promise<boolean> {
        const result = await this.actions
            .create<Identifiable>({ action: GRUENE_SAVE_APPLICATION_ACTION, data: [payload] })
            .resolve();
        return Array.isArray(result) && result.length > 0;
    }

    public async openForm(data: GrueneApplicationFormDialogData): Promise<void> {
        const component = await import(
            `../components/gruene-application-form-dialog/gruene-application-form-dialog.component`
        ).then(m => m.GrueneApplicationFormDialogComponent);
        this.dialog.open(component, { ...largeDialogSettings, data, disableClose: true });
    }

    public async openView(data: GrueneApplicationViewDialogData): Promise<void> {
        const component = await import(
            `../components/gruene-application-view-dialog/gruene-application-view-dialog.component`
        ).then(m => m.GrueneApplicationViewDialogComponent);
        this.dialog.open(component, { ...mediumDialogSettings, data });
    }
}
