import { CommonModule } from '@angular/common';
import { NgModule } from '@angular/core';
import { MatIconModule } from '@angular/material/icon';
import { MatTooltipModule } from '@angular/material/tooltip';
import { OpenSlidesTranslationModule } from '@app/site/modules/translations';
import { MeetingsComponentCollectorModule } from '@app/site/pages/meetings/modules/meetings-component-collector';
import { GrueneWomenVoteLabelComponent } from '@app/site/pages/meetings/modules/poll/gruene-women-vote/gruene-women-vote-label/gruene-women-vote-label.component'; // GRUENE: Frauenvotum
import { HeadBarModule } from '@app/ui/modules/head-bar';

import { PollListComponent } from './components/poll-list/poll-list.component';
import { PollListRoutingModule } from './poll-list-routing.module';
import { PollListServiceModule } from './services/poll-list-service.module';

@NgModule({
    declarations: [PollListComponent],
    imports: [
        CommonModule,
        GrueneWomenVoteLabelComponent, // GRUENE: Frauenvotum
        PollListRoutingModule,
        PollListServiceModule,
        MeetingsComponentCollectorModule,
        HeadBarModule,
        OpenSlidesTranslationModule,
        MatIconModule,
        MatTooltipModule
    ]
})
export class PollListModule {}
