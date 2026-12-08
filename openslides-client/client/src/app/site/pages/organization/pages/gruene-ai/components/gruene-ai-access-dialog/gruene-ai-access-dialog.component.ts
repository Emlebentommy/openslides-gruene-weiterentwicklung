// GRUENE: KI-Schnittstelle (Wunsch 13)
import { ChangeDetectionStrategy, Component, inject } from '@angular/core';
import { AbstractControl, FormBuilder, ReactiveFormsModule, ValidationErrors, Validators } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatCheckboxModule } from '@angular/material/checkbox';
import { MAT_DIALOG_DATA, MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { GrueneAiAccessSettings } from '@app/gateways/repositories/gruene-ai/gruene-ai-access-repository.service';
import { TranslatePipe } from '@ngx-translate/core';

import {
    grueneAiDateString,
    grueneAiDateToTimestamp,
    grueneAiDefaultExpiryDate,
    grueneAiIsPastDate,
    grueneAiTimestampToDate
} from '../../gruene-ai-logic';
import { ViewGrueneAiAccess } from '../../view-models/view-gruene-ai-access';

export interface GrueneAiAccessDialogData {
    /** Missing for a new AI access. */
    access?: ViewGrueneAiAccess;
}

/** A changed date must not lie in the past. An unchanged one may (expired key). */
function futureDateValidator(control: AbstractControl): ValidationErrors | null {
    return control.dirty && grueneAiIsPastDate(control.value) ? { pastDate: true } : null;
}

/**
 * Name, rights and expiry date of an AI access. Closes with the settings, or
 * with nothing if the user cancels.
 */
@Component({
    selector: `os-gruene-ai-access-dialog`,
    templateUrl: `./gruene-ai-access-dialog.component.html`,
    styleUrls: [`./gruene-ai-access-dialog.component.scss`],
    changeDetection: ChangeDetectionStrategy.Eager,
    imports: [
        ReactiveFormsModule,
        MatButtonModule,
        MatCheckboxModule,
        MatDialogModule,
        MatFormFieldModule,
        MatInputModule,
        TranslatePipe
    ]
})
export class GrueneAiAccessDialogComponent {
    public readonly data = inject<GrueneAiAccessDialogData>(MAT_DIALOG_DATA);

    public readonly isNew = !this.data.access;
    public readonly today = grueneAiDateString(new Date());

    private dialogRef = inject<MatDialogRef<GrueneAiAccessDialogComponent, GrueneAiAccessSettings>>(MatDialogRef);

    public readonly form = inject(FormBuilder).nonNullable.group({
        name: [
            this.data.access?.name ?? ``,
            [Validators.required, Validators.maxLength(256), Validators.pattern(/\S/)]
        ],
        read_only: [this.data.access?.read_only ?? false],
        expires: [
            this.data.access ? grueneAiTimestampToDate(this.data.access.expires_at) : grueneAiDefaultExpiryDate(),
            [futureDateValidator]
        ]
    });

    public save(): void {
        if (this.form.invalid) {
            return;
        }
        const value = this.form.getRawValue();
        const access = this.data.access;
        // An unchanged date keeps the stored time exactly.
        const unchangedDate = !!access && value.expires === grueneAiTimestampToDate(access.expires_at);
        this.dialogRef.close({
            name: value.name.trim(),
            read_only: value.read_only,
            expires_at: unchangedDate ? (access.expires_at ?? null) : grueneAiDateToTimestamp(value.expires)
        });
    }
}
