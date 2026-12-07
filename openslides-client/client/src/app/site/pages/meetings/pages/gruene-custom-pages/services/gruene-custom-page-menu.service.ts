// GRUENE: Eigene Seiten (Wunsch 5)
import { inject, Service } from '@angular/core';
import { GrueneCustomPageRepositoryService } from '@app/gateways/repositories/gruene-custom-pages/gruene-custom-page-repository.service';
import { OperatorService } from '@app/site/services/operator.service';
import { combineLatest, map, Observable, shareReplay, startWith } from 'rxjs';

import { ActiveMeetingIdService } from '../../../services/active-meeting-id.service';
import { grueneMenuPages } from '../gruene-custom-page-logic';
import { ViewGrueneCustomPage } from '../view-models/view-gruene-custom-page';

/**
 * The custom pages in the menu of the meeting: published, for everybody or
 * for a group of the operator, sorted. The autoupdate service sends only
 * pages that the operator may see; people who manage pages also get drafts
 * and pages of other groups, which stay out of their menu.
 */
@Service()
export class GrueneCustomPageMenuService {
    private repo = inject(GrueneCustomPageRepositoryService);
    private operator = inject(OperatorService);
    private activeMeetingIdService = inject(ActiveMeetingIdService);

    public readonly pagesObservable: Observable<ViewGrueneCustomPage[]> = combineLatest([
        this.repo.getViewModelListObservable(),
        this.activeMeetingIdService.meetingIdObservable,
        this.operator.operatorUpdated.pipe(startWith(undefined))
    ]).pipe(
        map(([pages, meetingId]) =>
            grueneMenuPages(pages, meetingId, groupIds => this.operator.isInGroupIds(...groupIds))
        ),
        shareReplay({ bufferSize: 1, refCount: true })
    );
}
