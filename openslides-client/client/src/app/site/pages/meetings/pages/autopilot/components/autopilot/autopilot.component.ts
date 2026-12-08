import { LiveAnnouncer } from '@angular/cdk/a11y';
import { BreakpointObserver, BreakpointState } from '@angular/cdk/layout';
import {
    ChangeDetectionStrategy,
    Component,
    ElementRef, // GRUENE: Änderungswunsch Ä1
    inject, // GRUENE: Änderungswunsch Ä1
    OnInit,
    Renderer2, // GRUENE: Änderungswunsch Ä1
    ViewChild // GRUENE: Änderungswunsch Ä1
} from '@angular/core';
import { MatDialog } from '@angular/material/dialog';
import { Router } from '@angular/router'; // GRUENE: Änderungswunsch Ä1
import { Id } from '@app/domain/definitions/key-types'; // GRUENE: Änderungswunsch Ä1
import { HasProjectorTitle } from '@app/domain/interfaces';
import { DetailNavigable, isDetailNavigable } from '@app/domain/interfaces/detail-navigable';
import { Mediafile } from '@app/domain/models/mediafiles/mediafile';
import { MeetingMediafile } from '@app/domain/models/meeting-mediafile/meeting-mediafile';
import { BaseViewModel } from '@app/site/base/base-view-model';
import { ModelRequestService } from '@app/site/services/model-request.service'; // GRUENE: Änderungswunsch Ä1
import { OperatorService } from '@app/site/services/operator.service';
import { TranslateService } from '@ngx-translate/core';
import { BehaviorSubject, distinctUntilChanged } from 'rxjs';

import { BaseMeetingComponent } from '../../../../base/base-meeting.component';
// GRUENE: Gegenüberstellung (Änderungswunsch Ä1)
import {
    GRUENE_COMPARE_MOTION_FIELDS,
    grueneCompareMotionId
} from '../../../../modules/meetings-component-collector/projection-dialog/gruene-compare-options';
import { CurrentListOfSpeakersService } from '../../../agenda/modules/list-of-speakers/services/current-list-of-speakers.service';
import { ListOfSpeakersControllerService } from '../../../agenda/modules/list-of-speakers/services/list-of-speakers-controller.service';
import { ViewListOfSpeakers } from '../../../agenda/modules/list-of-speakers/view-models/view-list-of-speakers';
import { MotionControllerService } from '../../../motions/services/common/motion-controller.service/motion-controller.service'; // GRUENE: Ä1
import { ViewMotion } from '../../../motions/view-models/view-motion'; // GRUENE: Änderungswunsch Ä1
import { HasPolls } from '../../../polls/view-models/has-polls';
import { ProjectorControllerService } from '../../../projectors/services/projector-controller.service';
import { ViewProjection } from '../../../projectors/view-models/view-projection';
import { ViewProjector } from '../../../projectors/view-models/view-projector';
import { AutopilotService } from '../../services/autopilot.service';
import { AutopilotSettingsComponent } from '../autopilot-settings/autopilot-settings.component';
import { GRUENE_AUTOPILOT_COMPARE_SUBSCRIPTION, grueneComparisonSideOf } from './gruene-autopilot-compare'; // GRUENE: Ä1

@Component({
    selector: `os-autopilot`,
    templateUrl: `./autopilot.component.html`,
    styleUrls: [`./autopilot.component.scss`],
    changeDetection: ChangeDetectionStrategy.Eager,
    standalone: false
})
export class AutopilotComponent extends BaseMeetingComponent implements OnInit {
    public listOfSpeakers: ViewListOfSpeakers | null = null;
    public projector: ViewProjector | null = null;
    public projectedViewModel: (BaseViewModel & HasProjectorTitle & Partial<HasPolls>) | null = null;

    /**
     * filled by child component
     */
    public canReaddLastSpeaker = false;

    public get title(): string {
        if (this._currentProjection) {
            return this._currentProjection.getTitle();
        } else {
            return ``;
        }
    }

    public get showPollCollection(): boolean {
        return this._currentProjection?.type !== `wifi_access_data`;
    }

    public get projectorTitle(): string {
        return this.projector?.getTitle() || ``;
    }

    public get closUrl(): string {
        if (this.listOfSpeakers && this.operator.hasPerms(this.permission.listOfSpeakersCanManage)) {
            return this.listOfSpeakers?.listOfSpeakersUrl;
        } else {
            return ``;
        }
    }

    public get isLosClosed(): boolean {
        return this.listOfSpeakers?.closed || false;
    }

    public get viewModelUrl(): string {
        if (this.projectedViewModel && isDetailNavigable(this.projectedViewModel)) {
            return (this.projectedViewModel as DetailNavigable).getDetailStateUrl();
        } else {
            return ``;
        }
    }

    public get projectorUrl(): string {
        if (this.projector) {
            if (this.operator.hasPerms(this.permission.projectorCanManage)) {
                return `/${this.activeMeetingId}/projectors/detail/${this.projector.sequential_number}`;
            } else {
                return `/${this.activeMeetingId}/projectors/${this.projector.sequential_number}`;
            }
        } else {
            return ``;
        }
    }

    public get projectionTarget(): `_blank` | `_self` {
        if (this.operator.hasPerms(this.permission.projectorCanManage)) {
            return `_self`;
        } else {
            return `_blank`;
        }
    }

    public get lowerProjectionTarget(): `_blank` | `_self` {
        if ([Mediafile.COLLECTION, MeetingMediafile.COLLECTION].includes(this.projectedViewModel?.COLLECTION)) {
            return `_blank`;
        } else {
            return `_self`;
        }
    }

    public get numDisabledElements(): number {
        return Object.values(this.disabledContentElements).filter(v => v).length;
    }

    public get isAgendaListProjection(): boolean {
        return this._currentProjection?.type === `agenda_item_list`;
    }

    public structureLevelCountdownEnabled = false;

    public disabledContentElements: Record<string, boolean> = {};

    public showRightCol = new BehaviorSubject<boolean>(false);

    private _currentProjection: ViewProjection | null = null;

    /**
     * GRUENE (Änderungswunsch Ä1): The id of the second motion, if the projected motion is
     * compared with another one. The autopilot subscribes to this motion, see
     * grueneUpdateCompareMotion().
     */
    public grueneCompareMotionId: Id | null = null;

    public get grueneCompareMotion(): ViewMotion | null {
        return this.grueneCompareMotionId
            ? (this.grueneMotionRepo.getViewModel(this.grueneCompareMotionId) ?? null)
            : null;
    }

    /**
     * GRUENE (Änderungswunsch Ä1): The element around the projector. Its click listener runs after
     * the listeners of the interactive projector inside the shadow root and before the link around
     * the projector, see grueneOnProjectorClick(). Keyboard users reach both motions through the
     * links of the title card.
     */
    @ViewChild(`grueneProjector`)
    public set grueneProjectorElement(element: ElementRef<HTMLElement> | undefined) {
        this.grueneRemoveProjectorListener?.();
        this.grueneRemoveProjectorListener = element
            ? this.grueneRenderer.listen(element.nativeElement, `click`, (event: MouseEvent) =>
                  this.grueneOnProjectorClick(event)
              )
            : null;
    }

    private grueneRemoveProjectorListener: (() => void) | null = null;
    private grueneSubscribedCompareMotionId: Id | null = null;
    private readonly grueneRenderer = inject(Renderer2);
    private readonly grueneMotionRepo = inject(MotionControllerService);
    private readonly grueneModelRequestService = inject(ModelRequestService);
    private readonly grueneRouter = inject(Router);

    public constructor(
        protected override translate: TranslateService,
        private operator: OperatorService,
        private autopilotService: AutopilotService,
        projectorRepo: ProjectorControllerService,
        closService: CurrentListOfSpeakersService,
        private listOfSpeakersRepo: ListOfSpeakersControllerService,
        breakpoint: BreakpointObserver,
        private dialog: MatDialog,
        private liveAnnouncer: LiveAnnouncer
    ) {
        super();

        this.subscriptions.push(
            this.autopilotService.disabledContentElements.subscribe(keys => {
                this.disabledContentElements = keys || {};
            }),
            projectorRepo
                .getReferenceProjectorObservable()
                .pipe(distinctUntilChanged((prev, curr) => prev.getTitle() != curr.getTitle()))
                .subscribe(_ => this.announcer()),
            projectorRepo.getReferenceProjectorObservable().subscribe(refProjector => {
                if (refProjector) {
                    this.projector = refProjector;
                    const currentProjections = refProjector.nonStableCurrentProjections;
                    this._currentProjection =
                        currentProjections.length > 0 && !!currentProjections[0].meeting_id
                            ? currentProjections[0]
                            : null;
                    this.projectedViewModel = this._currentProjection?.content_object || null;
                    if (this.projectedViewModel?.collection === `list_of_speakers`) {
                        this.listOfSpeakers = this.projectedViewModel as ViewListOfSpeakers;
                    }
                    this.grueneUpdateCompareMotion(); // GRUENE: Änderungswunsch Ä1
                }
            }),
            closService.currentListOfSpeakersObservable.subscribe(clos => {
                if (this.projectedViewModel?.collection !== `list_of_speakers`) {
                    this.listOfSpeakers = clos;
                }
            }),
            this.meetingSettingsService
                .get(`list_of_speakers_default_structure_level_time`)
                .subscribe(time => (this.structureLevelCountdownEnabled = time > 0)),
            breakpoint.observe([`(min-width: 1050px)`]).subscribe((state: BreakpointState) => {
                this.showRightCol.next(state.matches);
            })
        );
    }

    public ngOnInit(): void {
        super.setTitle(`Autopilot`);
    }

    // GRUENE: Änderungswunsch Ä1
    public override ngOnDestroy(): void {
        this.grueneRemoveProjectorListener?.();
        if (this.grueneSubscribedCompareMotionId) {
            this.grueneModelRequestService.closeSubscription(GRUENE_AUTOPILOT_COMPARE_SUBSCRIPTION);
        }
        super.ngOnDestroy();
    }

    /**
     * GRUENE (Änderungswunsch Ä1): A click on the right motion of a projected comparison opens
     * that motion. Every other click on the projector opens the projected element as before,
     * through the link around the projector.
     */
    public grueneOnProjectorClick(event: MouseEvent): void {
        const motion = this.grueneCompareMotion;
        if (!motion || event.defaultPrevented || grueneComparisonSideOf(event.composedPath()) !== `right`) {
            return;
        }
        event.preventDefault();
        event.stopPropagation();
        const url = motion.getDetailStateUrl();
        if (event.ctrlKey || event.metaKey || event.shiftKey) {
            window.open(url, `_blank`);
        } else {
            this.grueneRouter.navigateByUrl(url, { state: { back: `true` } });
        }
    }

    /**
     * GRUENE (Änderungswunsch Ä1): Follows the second motion of a projected comparison. The
     * content subscription of the autopilot only loads the projected motion.
     */
    private grueneUpdateCompareMotion(): void {
        const motionId =
            this.projectedViewModel?.collection === ViewMotion.COLLECTION
                ? grueneCompareMotionId(this._currentProjection?.options)
                : null;
        this.grueneCompareMotionId = motionId;
        if (motionId === this.grueneSubscribedCompareMotionId) {
            return;
        }
        if (this.grueneSubscribedCompareMotionId) {
            this.grueneModelRequestService.closeSubscription(GRUENE_AUTOPILOT_COMPARE_SUBSCRIPTION);
        }
        this.grueneSubscribedCompareMotionId = motionId;
        if (motionId) {
            this.grueneModelRequestService.subscribeTo({
                modelRequest: { viewModelCtor: ViewMotion, ids: [motionId], fieldset: GRUENE_COMPARE_MOTION_FIELDS },
                subscriptionName: GRUENE_AUTOPILOT_COMPARE_SUBSCRIPTION
            });
        }
    }

    private announcer(): void {
        if (this._currentProjection) {
            const liveAnnounceTitle = this.translate.instant(`The projected title is`) + `: `;
            this.liveAnnouncer.announce(liveAnnounceTitle + this._currentProjection.getTitle());
        }
    }

    public async toggleListOfSpeakersOpen(): Promise<void> {
        await this.listOfSpeakersRepo.setClosed(!this.isLosClosed, this.listOfSpeakers!);
    }

    public async readdLastSpeaker(): Promise<void> {
        await this.listOfSpeakersRepo.readdLastSpeaker(this.listOfSpeakers!).catch(this.raiseError);
    }

    public get hasCurrentProjection(): boolean {
        return !!this._currentProjection;
    }

    public customizeAutopilot(): void {
        this.dialog.open(AutopilotSettingsComponent);
    }
}
