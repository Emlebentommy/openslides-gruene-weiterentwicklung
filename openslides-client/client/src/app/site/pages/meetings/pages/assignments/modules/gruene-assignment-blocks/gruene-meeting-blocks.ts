// GRUENE: Wahlblöcke (Weiterentwicklungen III, 1)
import { inject } from '@angular/core';
import { GrueneAssignmentBlockRepositoryService } from '@app/gateways/repositories/gruene-assignment-blocks/gruene-assignment-block-repository.service';
import { ActiveMeetingIdService } from '@app/site/pages/meetings/services/active-meeting-id.service';
import { combineLatest, map, Observable } from 'rxjs';

import { grueneSortBlocks } from './gruene-assignment-block-logic';
import { ViewGrueneAssignmentBlock } from './view-models/view-gruene-assignment-block';

/**
 * The election blocks of the active meeting, sorted by title. Call it in an
 * injection context, e.g. as a field initializer of a component. The active
 * meeting subscription loads the titles of all blocks.
 */
export function grueneMeetingBlocks(): Observable<ViewGrueneAssignmentBlock[]> {
    const repo = inject(GrueneAssignmentBlockRepositoryService);
    const activeMeetingIdService = inject(ActiveMeetingIdService);
    return combineLatest([repo.getViewModelListObservable(), activeMeetingIdService.meetingIdObservable]).pipe(
        map(([blocks, meetingId]) => grueneSortBlocks(blocks.filter(block => block.meeting_id === meetingId)))
    );
}
