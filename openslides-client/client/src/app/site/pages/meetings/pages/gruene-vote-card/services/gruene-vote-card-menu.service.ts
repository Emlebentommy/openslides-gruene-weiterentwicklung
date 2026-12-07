// GRUENE: Stimmkarte (Wunsch 8)
import { inject, Service } from '@angular/core';
import { Permission } from '@app/domain/definitions/permission';
import { OperatorService } from '@app/site/services/operator.service';
import { combineLatest, distinctUntilChanged, map, Observable, shareReplay, startWith } from 'rxjs';

import { MeetingSettingsService } from '../../../services/meeting-settings.service';
import { grueneVoteCardMenuVisible } from '../gruene-vote-card-logic';

/**
 * Whether the menu shows the page "Vote card": the vote card is on, and the
 * operator is a delegate or substitute delegate or may see the participants.
 */
@Service()
export class GrueneVoteCardMenuService {
    private meetingSettings = inject(MeetingSettingsService);
    private operator = inject(OperatorService);

    public readonly visibleObservable: Observable<boolean> = combineLatest([
        this.meetingSettings.get(`gruene_vote_card_enabled`),
        this.meetingSettings.get(`gruene_vote_card_delegate_group_ids`),
        this.meetingSettings.get(`gruene_vote_card_substitute_group_ids`),
        this.operator.operatorUpdated.pipe(startWith(undefined))
    ]).pipe(
        map(([enabled, delegateGroupIds, substituteGroupIds]) =>
            grueneVoteCardMenuVisible(
                !!enabled,
                this.operator.hasPerms(Permission.userCanSee),
                this.operator.isInGroupIds(...(delegateGroupIds ?? []), ...(substituteGroupIds ?? []))
            )
        ),
        distinctUntilChanged(),
        shareReplay({ bufferSize: 1, refCount: true })
    );
}
