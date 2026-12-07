import { CommonModule } from '@angular/common';
import { NgModule } from '@angular/core';
import { ReactiveFormsModule } from '@angular/forms';
import { MatCardModule } from '@angular/material/card';
import { MatCheckboxModule } from '@angular/material/checkbox';
import { MatDividerModule } from '@angular/material/divider';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatIconModule } from '@angular/material/icon';
import { MatListModule } from '@angular/material/list';
import { MatStepperModule } from '@angular/material/stepper';
import { MatTooltipModule } from '@angular/material/tooltip';
import { OpenSlidesTranslationModule } from '@app/site/modules/translations';
import { UserComponentsModule } from '@app/site/modules/user-components';
import { EditorModule } from '@app/ui/modules/editor';
import { HeadBarModule } from '@app/ui/modules/head-bar';
import { SearchSelectorModule } from '@app/ui/modules/search-selector';

import { GrueneNetzNameFieldComponent } from './components/gruene-netz-name/gruene-netz-name-field/gruene-netz-name-field.component'; // GRUENE: Wunsch 4
import { GrueneSherpaMemberCardComponent } from './components/gruene-netz-name/gruene-sherpa-member-card/gruene-sherpa-member-card.component'; // GRUENE: Wunsch 4
import { ParticipantCreateWizardComponent } from './components/participant-create-wizard/participant-create-wizard.component';
import { ParticipantDetailManageRoutingModule } from './participant-detail-manage-routing.module';

@NgModule({
    declarations: [ParticipantCreateWizardComponent],
    imports: [
        CommonModule,
        ParticipantDetailManageRoutingModule,
        HeadBarModule,
        UserComponentsModule,
        SearchSelectorModule,
        EditorModule,
        OpenSlidesTranslationModule,
        MatStepperModule,
        MatCardModule,
        MatCheckboxModule,
        MatTooltipModule,
        MatFormFieldModule,
        MatDividerModule,
        MatListModule,
        MatIconModule,
        ReactiveFormsModule,
        // GRUENE: Teilnehmende über den GrünesNetz-Namen hinzufügen (Wunsch 4)
        GrueneNetzNameFieldComponent,
        GrueneSherpaMemberCardComponent
    ]
})
export class ParticipantDetailManageModule {}
