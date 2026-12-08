// GRUENE: Sherpa-Import (Wunsch 3, Änderungswunsch Ä7)
import { ChangeDetectionStrategy, Component, inject } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MAT_DIALOG_DATA, MatDialogModule } from '@angular/material/dialog';
import { MatIconModule } from '@angular/material/icon';
import { MatTooltipModule } from '@angular/material/tooltip';
import { Id } from '@app/domain/definitions/key-types';
import { GrueneSherpaSyncResult } from '@app/domain/models/gruene-sherpa/gruene-sherpa-rule';
import {
    GrueneSherpaPreview,
    GrueneSherpaPreviewPerson
} from '@app/gateways/presenter/gruene-sherpa-presenter.service';
import { TranslatePipe, TranslateService } from '@ngx-translate/core';

import { GRUENE_SHERPA_RESULT_LABELS } from '../../gruene-sherpa-logic';

export interface GrueneSherpaPreviewDialogData {
    title: string;
    confirmLabel: string;
    /** If set, the dialog also offers to only save the permission groups, without synchronizing. */
    saveOnlyLabel?: string;
    preview: GrueneSherpaPreview;
    /** Translated names of the groups of the meeting. */
    groupNames: Record<Id, string>;
}

/** What the user chose in the dialog. Cancelling closes it with null. */
export type GrueneSherpaPreviewChoice = `sync` | `save`;

interface PersonSection {
    key: string;
    label: string;
    persons: GrueneSherpaPreviewPerson[];
    shown: GrueneSherpaPreviewPerson[];
}

/** Persons per section that the dialog lists at most. */
const MAX_SHOWN_PERSONS = 200;

/**
 * Shows what a synchronization would change before it runs. Closes with a
 * GrueneSherpaPreviewChoice, or null if the user cancels. While a vote is
 * running, the synchronization cannot be confirmed; only saving is possible.
 */
@Component({
    selector: `os-gruene-sherpa-preview-dialog`,
    templateUrl: `./gruene-sherpa-preview-dialog.component.html`,
    styleUrls: [`./gruene-sherpa-preview-dialog.component.scss`],
    changeDetection: ChangeDetectionStrategy.Eager,
    imports: [MatButtonModule, MatDialogModule, MatIconModule, MatTooltipModule, TranslatePipe]
})
export class GrueneSherpaPreviewDialogComponent {
    public readonly data = inject<GrueneSherpaPreviewDialogData>(MAT_DIALOG_DATA);

    public readonly numbers: [keyof GrueneSherpaSyncResult, string][] = GRUENE_SHERPA_RESULT_LABELS;

    public readonly sections: PersonSection[];

    public readonly hasChanges: boolean;

    private translate = inject(TranslateService);

    public constructor() {
        const preview = this.data.preview;
        const section = (key: string, label: string, persons: GrueneSherpaPreviewPerson[]): PersonSection => ({
            key,
            label,
            persons: persons ?? [],
            shown: (persons ?? []).slice(0, MAX_SHOWN_PERSONS)
        });
        this.sections = [
            section(`created`, `New accounts`, preview.created_persons),
            section(`added`, `Existing accounts added`, preview.added_persons),
            section(`changed`, `Groups changed`, preview.changed_persons),
            section(`removed`, `Removed from the meeting`, preview.removed_persons)
        ];
        this.hasChanges = !!(preview.created || preview.added || preview.changed || preview.removed);
    }

    public groupName(id: Id): string {
        return this.data.groupNames[id] ?? `#${id}`;
    }

    public moreText(section: PersonSection): string {
        return this.translate.instant(`and {{count}} more`, {
            count: section.persons.length - section.shown.length
        });
    }
}
