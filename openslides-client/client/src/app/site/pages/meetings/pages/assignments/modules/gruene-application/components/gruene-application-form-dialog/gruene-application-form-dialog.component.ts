// GRUENE (Wunsch 1): Formular einer Bewerbung in einer Wahl.
import { TextFieldModule } from '@angular/cdk/text-field';
import { ChangeDetectionStrategy, ChangeDetectorRef, Component, inject } from '@angular/core';
import { FormControl, FormGroup, ReactiveFormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MAT_DIALOG_DATA, MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatIconModule } from '@angular/material/icon';
import { MatInputModule } from '@angular/material/input';
import { MatTooltipModule } from '@angular/material/tooltip';
import {
    GRUENE_APPLICATION_FILE_ACCEPT,
    GrueneApplicationField
} from '@app/domain/models/assignments/gruene-application';
import { OpenSlidesTranslationModule } from '@app/site/modules/translations';
import { EditorModule } from '@app/ui/modules/editor';
import { TranslateService } from '@ngx-translate/core';

import { GrueneApplicationFormDialogData } from '../../definitions';
import {
    grueneApplicationPayload,
    grueneCheckFile,
    grueneFileHint,
    GrueneFilePreview,
    grueneFilePreview,
    GrueneFileState,
    GrueneFormMessage,
    grueneIsFileField,
    grueneIsMissing
} from '../../gruene-application-form';
import { GrueneApplicationService } from '../../services/gruene-application.service';

/**
 * Form to apply in an election or to change an application. Shows the fields
 * that the admins configured. Texts are sent completely on each save, files
 * only if they were replaced or removed. The logic is in
 * gruene-application-form.ts.
 */
@Component({
    selector: `os-gruene-application-form-dialog`,
    templateUrl: `./gruene-application-form-dialog.component.html`,
    styleUrls: [`./gruene-application-form-dialog.component.scss`],
    changeDetection: ChangeDetectionStrategy.Eager,
    imports: [
        ReactiveFormsModule,
        TextFieldModule,
        MatDialogModule,
        MatButtonModule,
        MatFormFieldModule,
        MatInputModule,
        MatIconModule,
        MatTooltipModule,
        EditorModule,
        OpenSlidesTranslationModule
    ]
})
export class GrueneApplicationFormDialogComponent {
    public readonly data = inject<GrueneApplicationFormDialogData>(MAT_DIALOG_DATA);

    public readonly form = new FormGroup<Record<string, FormControl<string>>>({});

    public readonly files: Record<string, GrueneFileState> = {};

    public readonly fileErrors: Record<string, string> = {};

    /**
     * True after the first try to save. Then missing required fields are
     * marked.
     */
    public submitted = false;

    public saving = false;

    public readonly isNew: boolean;

    private readonly dialogRef = inject(MatDialogRef<GrueneApplicationFormDialogComponent, boolean>);
    private readonly service = inject(GrueneApplicationService);
    private readonly translate = inject(TranslateService);
    private readonly cd = inject(ChangeDetectorRef);

    public constructor() {
        this.isNew = !this.service.hasApplication(this.data.candidate);
        const texts = this.service.getTexts(this.data.candidate);
        const existingFiles = this.service.getFiles(this.data.candidate);
        for (const field of this.data.fields) {
            if (this.isFile(field)) {
                this.files[field.key] = { existing: existingFiles[field.key] ?? null, upload: null, removed: false };
            } else {
                this.form.addControl(field.key, new FormControl(texts[field.key] ?? ``, { nonNullable: true }));
            }
        }
    }

    public isFile(field: GrueneApplicationField): boolean {
        return grueneIsFileField(field);
    }

    public accept(field: GrueneApplicationField): string {
        return GRUENE_APPLICATION_FILE_ACCEPT[field.type] ?? ``;
    }

    public fileHint(field: GrueneApplicationField): string {
        return this.translateMessage(grueneFileHint(field));
    }

    public preview(field: GrueneApplicationField): GrueneFilePreview | null {
        return grueneFilePreview(this.files[field.key]);
    }

    public isMissing(field: GrueneApplicationField): boolean {
        return grueneIsMissing(field, this.form.controls[field.key]?.value, this.files[field.key]);
    }

    public get missingFields(): GrueneApplicationField[] {
        return this.data.fields.filter(field => this.isMissing(field));
    }

    public async onFileSelected(field: GrueneApplicationField, event: Event): Promise<void> {
        const input = event.target as HTMLInputElement;
        const file = input.files?.[0];
        // Allows choosing the same file again after removing it.
        input.value = ``;
        if (!file) {
            return;
        }
        const error = grueneCheckFile(field, file);
        if (error) {
            this.fileErrors[field.key] = this.translateMessage(error);
            this.cd.markForCheck();
            return;
        }
        delete this.fileErrors[field.key];
        const dataUrl = await this.readFile(file);
        this.files[field.key] = {
            ...this.files[field.key],
            upload: { filename: file.name, file: dataUrl.slice(dataUrl.indexOf(`,`) + 1), dataUrl },
            removed: false
        };
        this.cd.markForCheck();
    }

    public removeFile(field: GrueneApplicationField): void {
        const state = this.files[field.key];
        if (state.upload) {
            state.upload = null;
        } else {
            state.removed = true;
        }
        delete this.fileErrors[field.key];
    }

    public async save(): Promise<void> {
        this.submitted = true;
        if (this.missingFields.length || Object.keys(this.fileErrors).length) {
            return;
        }
        const payload = grueneApplicationPayload(
            this.data.assignment.id,
            this.data.meetingUserId,
            this.data.fields,
            this.form.getRawValue(),
            this.files
        );
        this.saving = true;
        try {
            if (await this.service.save(payload)) {
                this.dialogRef.close(true);
            }
        } finally {
            this.saving = false;
            this.cd.markForCheck();
        }
    }

    private translateMessage(message: GrueneFormMessage): string {
        return this.translate.instant(message.text, message.params);
    }

    private readFile(file: File): Promise<string> {
        return new Promise((resolve, reject) => {
            const reader = new FileReader();
            reader.onload = (): void => resolve(reader.result as string);
            reader.onerror = (): void => reject(reader.error);
            reader.readAsDataURL(file);
        });
    }
}
