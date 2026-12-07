// GRUENE (Wunsch 10): Dialog für die individuelle Redezeit.
import { CommonModule } from '@angular/common';
import { NgModule } from '@angular/core';
import { ReactiveFormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatDialogModule } from '@angular/material/dialog';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { OpenSlidesTranslationModule } from '@app/site/modules/translations';
import { DirectivesModule } from '@app/ui/directives';

import { GrueneSpeakingTimeDialogComponent } from './components/gruene-speaking-time-dialog/gruene-speaking-time-dialog.component';

@NgModule({
    declarations: [GrueneSpeakingTimeDialogComponent],
    imports: [
        CommonModule,
        MatDialogModule,
        MatFormFieldModule,
        MatButtonModule,
        MatInputModule,
        ReactiveFormsModule,
        OpenSlidesTranslationModule,
        DirectivesModule
    ]
})
export class GrueneSpeakingTimeDialogModule {
    public static getComponent(): typeof GrueneSpeakingTimeDialogComponent {
        return GrueneSpeakingTimeDialogComponent;
    }
}
