// GRUENE (Wunsch 1): Ansicht einer Bewerbung in einer Wahl.
import { ChangeDetectionStrategy, Component, inject } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MAT_DIALOG_DATA, MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { MatIconModule } from '@angular/material/icon';
import { MatTooltipModule } from '@angular/material/tooltip';
import {
    GRUENE_APPLICATION_FILE_TYPES,
    GrueneApplicationField,
    grueneIsEmptyText
} from '@app/domain/models/assignments/gruene-application';
import { OpenSlidesTranslationModule } from '@app/site/modules/translations';
import { PipesModule } from '@app/ui/pipes';

import { ViewMeetingMediafile } from '../../../../../mediafiles/view-models/view-meeting-mediafile';
import { GrueneApplicationViewDialogData } from '../../definitions';
import { GrueneApplicationService } from '../../services/gruene-application.service';

export interface GrueneApplicationEntry {
    field: GrueneApplicationField;
    text?: string;
    file?: ViewMeetingMediafile;
}

/**
 * Shows the application of a candidate: all fields with content that the
 * operator may see. Texts of fields that are no longer configured are not
 * shown.
 */
@Component({
    selector: `os-gruene-application-view-dialog`,
    templateUrl: `./gruene-application-view-dialog.component.html`,
    styleUrls: [`./gruene-application-view-dialog.component.scss`],
    changeDetection: ChangeDetectionStrategy.Eager,
    imports: [
        MatDialogModule,
        MatButtonModule,
        MatIconModule,
        MatTooltipModule,
        PipesModule,
        OpenSlidesTranslationModule
    ]
})
export class GrueneApplicationViewDialogComponent {
    public readonly data = inject<GrueneApplicationViewDialogData>(MAT_DIALOG_DATA);

    private readonly dialogRef = inject(MatDialogRef<GrueneApplicationViewDialogComponent>);
    private readonly service = inject(GrueneApplicationService);

    public get hasApplication(): boolean {
        return this.service.hasApplication(this.data.candidate);
    }

    public get wasChanged(): boolean {
        const candidate = this.data.candidate;
        return (
            !!candidate.gruene_application_updated_at &&
            candidate.gruene_application_updated_at !== candidate.gruene_application_submitted_at
        );
    }

    public get entries(): GrueneApplicationEntry[] {
        const texts = this.service.getTexts(this.data.candidate);
        const files = this.service.getFiles(this.data.candidate);
        const entries: GrueneApplicationEntry[] = [];
        for (const field of this.data.fields) {
            if (GRUENE_APPLICATION_FILE_TYPES.includes(field.type)) {
                if (files[field.key]) {
                    entries.push({ field, file: files[field.key] });
                }
            } else if (!grueneIsEmptyText(texts[field.key], field.type)) {
                entries.push({ field, text: texts[field.key] });
            }
        }
        return entries;
    }

    public fileName(file: ViewMeetingMediafile): string {
        return file.mediafile?.filename || file.getTitle();
    }

    public edit(): void {
        this.dialogRef.close();
        this.data.edit?.();
    }
}
