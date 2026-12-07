// GRUENE (Wunsch 10): Dialog für die individuelle Redezeit.
import { Component, inject } from '@angular/core';
import { FormControl, FormGroup, Validators } from '@angular/forms';
import { MAT_DIALOG_DATA, MatDialogRef } from '@angular/material/dialog';

import {
    GrueneSpeakingTimeDialogData,
    GrueneSpeakingTimeDialogResult
} from '../../services/gruene-speaking-time-dialog.service';

/** Smallest individual speaking time that can be entered, in minutes. */
const MIN_MINUTES = 0.1;

/** Largest individual speaking time that can be entered, in minutes. */
const MAX_MINUTES = 600;

@Component({
    selector: `os-gruene-speaking-time-dialog`,
    templateUrl: `./gruene-speaking-time-dialog.component.html`,
    styleUrls: [`./gruene-speaking-time-dialog.component.scss`],
    standalone: false
})
export class GrueneSpeakingTimeDialogComponent {
    public readonly MIN_MINUTES = MIN_MINUTES;
    public readonly MAX_MINUTES = MAX_MINUTES;

    public readonly data = inject<GrueneSpeakingTimeDialogData>(MAT_DIALOG_DATA);
    private readonly dialogRef =
        inject<MatDialogRef<GrueneSpeakingTimeDialogComponent, GrueneSpeakingTimeDialogResult>>(MatDialogRef);

    public readonly form = new FormGroup({
        minutes: new FormControl<number | null>(this.toMinutes(this.data.seconds), [
            Validators.required,
            Validators.min(MIN_MINUTES),
            Validators.max(MAX_MINUTES)
        ])
    });

    public get hasIndividualTime(): boolean {
        return !!this.data.seconds;
    }

    /** Default time as "m:ss", or an empty string if unknown. */
    public get defaultTimeText(): string {
        return this.data.defaultSeconds ? this.formatSeconds(this.data.defaultSeconds) : ``;
    }

    public onSave(): void {
        const minutes = this.form.controls.minutes.value;
        if (this.form.invalid || minutes === null) {
            return;
        }
        this.dialogRef.close({ seconds: Math.max(1, Math.round(minutes * 60)) });
    }

    public onUseDefault(): void {
        this.dialogRef.close({ seconds: null });
    }

    public onCancel(): void {
        this.dialogRef.close();
    }

    private toMinutes(seconds: number | null): number | null {
        return seconds ? Math.round((seconds / 60) * 100) / 100 : null;
    }

    private formatSeconds(seconds: number): string {
        return `${Math.floor(seconds / 60)}:${`0${seconds % 60}`.slice(-2)}`;
    }
}
