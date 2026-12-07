import { ChangeDetectionStrategy, Component, Inject, inject, OnDestroy, OnInit } from '@angular/core'; // GRUENE: inject für Wunsch 11
import { MAT_DIALOG_DATA, MatDialogRef } from '@angular/material/dialog';
import { Id } from '@app/domain/definitions/key-types';
import { ViewProjector } from '@app/site/pages/meetings/pages/projectors';
import {
    getProjectorListMinimalSubscriptionConfig,
    PROJECTOR_LIST_MINIMAL_SUBSCRIPTION
} from '@app/site/pages/meetings/pages/projectors/projectors.subscription';
import { ProjectorControllerService } from '@app/site/pages/meetings/pages/projectors/services/projector-controller.service';
import { ActiveMeetingService } from '@app/site/pages/meetings/services/active-meeting.service';
import {
    isMultiProjectionBuildDescriptor, // GRUENE: Wunsch 11
    isProjectionBuildDescriptor,
    MultiProjectionBuildDescriptor,
    ProjectionBuildDescriptor
} from '@app/site/pages/meetings/view-models/projection-build-descriptor';
import {
    isSlideChoiceOption,
    isSlideDecisionOption,
    SlideChoiceOption,
    SlideDecisionOption,
    SlideOption,
    SlideOptions
} from '@app/site/pages/meetings/view-models/slide-options';
import { ViewMeeting } from '@app/site/pages/meetings/view-models/view-meeting'; // GRUENE: Wunsch 11
import { CollectionMapperService } from '@app/site/services/collection-mapper.service'; // GRUENE: Wunsch 11
import { ModelRequestService } from '@app/site/services/model-request.service';
import { map, Observable, Subscription } from 'rxjs'; // GRUENE: map, Observable für Wunsch 11

import { ProjectionDialogReturnType } from '../../definitions';
// GRUENE: Antrag Gegenüberstellung (Wunsch 11)
import {
    GRUENE_COMPARE_MOTION_FIELDS,
    grueneCanCompare,
    GrueneComparableMotion,
    grueneCompareCandidates,
    grueneCompareMotionId,
    grueneCompareOptions,
    grueneCompareSort,
    grueneMotionId
} from '../../gruene-compare-options';
// GRUENE: Projektor für Projektion optimieren (Wunsch 12)
import {
    GRUENE_FIT_OPTION,
    grueneCanFit,
    grueneFitOptions,
    grueneLoadFitChoice,
    grueneSaveFitChoice
} from '../../gruene-fit-options';

export interface ProjectionDialogConfig {
    descriptor: ProjectionBuildDescriptor;
    allowReferenceProjector: boolean;
    projector?: ViewProjector;
    hideMainButton?: boolean;
}

@Component({
    selector: `os-projection-dialog`,
    templateUrl: `./projection-dialog.component.html`,
    styleUrls: [`./projection-dialog.component.scss`],
    changeDetection: ChangeDetectionStrategy.Eager,
    standalone: false
})
export class ProjectionDialogComponent implements OnInit, OnDestroy {
    public projectors: ViewProjector[] = [];
    private selectedProjectors: Id[] = null;
    public optionValues: any = {};
    public options!: SlideOptions;
    private _descriptor: ProjectionBuildDescriptor;
    public get descriptor(): ProjectionBuildDescriptor | MultiProjectionBuildDescriptor {
        if (this._descriptor.stableToggle && this.optionValues) {
            return Object.assign({}, this._descriptor, {
                stable: this.optionValues[this._descriptor.stableToggle]
                    ? !this._descriptor.stable
                    : !!this._descriptor.stable
            });
        }

        return this._descriptor;
    }

    public set descriptor(descriptor: ProjectionBuildDescriptor) {
        this._descriptor = descriptor;
    }

    public allowReferenceProjector = true;
    public projectorSelectable = false;
    private currentProjectionOptions: Record<string, any> = {};
    private _projectorSubscription: string;
    private _subscriptions: Subscription[] = [];

    public hideMainButton = false;

    // GRUENE: Projektor für Projektion optimieren (Wunsch 12)
    public grueneFit = grueneLoadFitChoice();
    public get grueneFitAvailable(): boolean {
        return grueneCanFit(this.descriptor);
    }

    // GRUENE: Antrag Gegenüberstellung (Wunsch 11)
    public grueneCompareMotionId: Id | null = null;
    public grueneCompareMotions: Observable<GrueneComparableMotion[]> | null = null;
    public readonly grueneCompareSort = grueneCompareSort;
    public get grueneCompareAvailable(): boolean {
        return grueneCanCompare(this.descriptor);
    }

    private grueneCollectionMapper = inject(CollectionMapperService);
    private grueneMotionSubscription: string | null = null;

    public constructor(
        public dialogRef: MatDialogRef<ProjectionDialogComponent, ProjectionDialogReturnType>,
        @Inject(MAT_DIALOG_DATA) public data: ProjectionDialogConfig | ProjectionBuildDescriptor,
        private projectorService: ProjectorControllerService,
        private activeMeetingService: ActiveMeetingService,
        private modelRequestService: ModelRequestService
    ) {
        this.descriptor = isProjectionBuildDescriptor(data) ? data : data.descriptor;
        this.allowReferenceProjector = !isProjectionBuildDescriptor(data) && data.allowReferenceProjector;
        this.projectorSelectable = isProjectionBuildDescriptor(data) || !data.projector;
        if (!this.projectorSelectable && !isProjectionBuildDescriptor(data)) {
            this.selectedProjectors = [data.projector.id];
        }

        const projector = !isProjectionBuildDescriptor(data) && data.projector;
        if (projector) {
            const projections = this.projectorService.getMatchingProjectionsFromProjector(this.descriptor, projector);

            if (projections.length === 1) {
                this.currentProjectionOptions = projections[0].options || {};
                this.grueneFit = !!this.currentProjectionOptions[GRUENE_FIT_OPTION]; // GRUENE: Wunsch 12
                this.grueneCompareMotionId = grueneCompareMotionId(this.currentProjectionOptions); // GRUENE: Wunsch 11
            }
        }
        if (data && !isProjectionBuildDescriptor(data)) {
            this.hideMainButton = data.hideMainButton;
        }
    }

    public ngOnDestroy(): void {
        this.modelRequestService.closeSubscription(this._projectorSubscription);
        if (this.grueneMotionSubscription) {
            this.modelRequestService.closeSubscription(this.grueneMotionSubscription); // GRUENE: Wunsch 11
        }
        this._subscriptions.forEach(s => s.unsubscribe());
    }

    public ngOnInit(): void {
        this._projectorSubscription = PROJECTOR_LIST_MINIMAL_SUBSCRIPTION + `_${Date.now()}`;
        this.modelRequestService.subscribeTo({
            ...getProjectorListMinimalSubscriptionConfig(this.activeMeetingService.meetingId),
            subscriptionName: this._projectorSubscription
        });
        this.grueneLoadCompareMotions(); // GRUENE: Wunsch 11
        this.modelRequestService.waitSubscriptionReady(this._projectorSubscription).then(() => {
            const projectors = this.projectorService.getViewModelList();
            this.projectors = projectors.filter(p => this.allowReferenceProjector || !p.isReferenceProjector);

            // TODO: Maybe watch. But this may not be necessary for the short living time of this dialog.
            if (this.selectedProjectors === null && this.projectorSelectable) {
                this.selectedProjectors = this.projectorService
                    .getProjectorsWhichAreProjecting(this.descriptor)
                    .map(p => p.id);
            }

            // Add default projector, if the projectable is not projected on it.
            if (this.descriptor?.projectionDefault && this.projectorSelectable) {
                const defaultProjectors: ViewProjector[] = this.activeMeetingService.meeting!.default_projectors(
                    this.descriptor.projectionDefault
                );

                for (const defaultProjector of defaultProjectors) {
                    if (
                        !this.selectedProjectors.includes(defaultProjector.id) &&
                        (this.allowReferenceProjector || !defaultProjector.isReferenceProjector)
                    ) {
                        this.selectedProjectors.push(defaultProjector.id);
                    }
                }
            }

            if (isProjectionBuildDescriptor(this.descriptor)) {
                // Set option defaults
                this.descriptor?.slideOptions?.forEach(option => {
                    this.optionValues[option.key] = this.currentProjectionOptions[option.key] || option.default;
                });

                if (this.descriptor) {
                    this.options = this.descriptor.slideOptions!;
                }
            }

            this._subscriptions.push(
                this.projectorService.getViewModelListObservable().subscribe(projectors => {
                    this.projectors = projectors.filter(p => this.allowReferenceProjector || !p.isReferenceProjector);
                })
            );
        });
    }

    public toggleProjector(projector: ViewProjector): void {
        const index = this.selectedProjectors.indexOf(projector.id);
        if (index < 0) {
            this.selectedProjectors.push(projector.id);
        } else {
            this.selectedProjectors.splice(index, 1);
        }
    }

    public isProjectorSelected(projector: ViewProjector): boolean {
        return this.selectedProjectors.includes(projector.id);
    }

    public isProjectedOn(projector: ViewProjector): boolean {
        return this.projectorService.isProjectedOn(this.descriptor, projector);
    }

    public isDecisionOption(option: SlideOption): option is SlideDecisionOption {
        return isSlideDecisionOption(option);
    }

    public isChoiceOption(option: SlideOption): option is SlideChoiceOption {
        return isSlideChoiceOption(option);
    }

    public onProject(): void {
        this.dialogRef.close({
            action: `project`,
            resultDescriptor: this.descriptor,
            projectors: this.selectedProjectors.map(id => this.projectors.find(p => p.id === id)).filter(p => p),
            options: this.grueneOptions(), // GRUENE: Wunsch 12
            keepActiveProjections: !this.projectorSelectable
        });
    }

    public onAddToPreview(): void {
        this.dialogRef.close({
            action: isProjectionBuildDescriptor(this.descriptor) ? `addToPreview` : `bulkAddToPreview`,
            resultDescriptor: this.descriptor,
            projectors: this.selectedProjectors.map(id => this.projectors.find(p => p.id === id)).filter(p => p),
            options: this.grueneOptions() // GRUENE: Wunsch 12
        });
    }

    public onHide(): void {
        this.dialogRef.close({
            action: `hide`,
            resultDescriptor: this.descriptor,
            projectors: this.selectedProjectors.map(id => this.projectors.find(p => p.id === id)).filter(p => p),
            options: this.optionValues
        });
    }

    public onCancel(): void {
        this.dialogRef.close();
    }

    /**
     * GRUENE: Projektor für Projektion optimieren (Wunsch 12), Antrag Gegenüberstellung (Wunsch 11)
     * The options of the projection with the choice of the checkbox and the compared motion.
     */
    private grueneOptions(): any {
        const options = this.grueneCompareAvailable
            ? grueneCompareOptions(this.optionValues, this.grueneCompareMotionId)
            : this.optionValues;
        if (!this.grueneFitAvailable) {
            return options;
        }
        grueneSaveFitChoice(this.grueneFit);
        const projectors = this.selectedProjectors.map(id => this.projectors.find(p => p.id === id)).filter(p => p);
        return grueneFitOptions(options, this.grueneFit, projectors);
    }

    /**
     * GRUENE: Antrag Gegenüberstellung (Wunsch 11)
     * The other motions of the meeting, to compare the projected motion with one of them.
     */
    private grueneLoadCompareMotions(): void {
        const repository = this.grueneCollectionMapper.getRepository(`motion`);
        if (!repository || !this.grueneCompareAvailable || isMultiProjectionBuildDescriptor(this.descriptor)) {
            return;
        }
        const meetingId = this.activeMeetingService.meetingId;
        const motionId = grueneMotionId(this.descriptor.content_object_id);
        this.grueneMotionSubscription = `gruene_compare_motions_${Date.now()}`;
        this.modelRequestService.subscribeTo({
            modelRequest: {
                viewModelCtor: ViewMeeting,
                ids: [meetingId],
                follow: [{ idField: `motion_ids`, fieldset: GRUENE_COMPARE_MOTION_FIELDS }]
            },
            subscriptionName: this.grueneMotionSubscription
        });
        this.grueneCompareMotions = repository
            .getViewModelListObservable()
            .pipe(
                map(motions =>
                    grueneCompareCandidates(motions as unknown as GrueneComparableMotion[], meetingId, motionId)
                )
            );
    }
}
