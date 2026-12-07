// GRUENE (Wunsch 10): Dialog für die individuelle Redezeit.
import { Service } from '@angular/core';
import { MatDialogRef } from '@angular/material/dialog';
import { infoDialogSettings } from '@app/infrastructure/utils/dialog-settings';
import { BaseDialogService } from '@app/ui/base/base-dialog-service';

import { GrueneSpeakingTimeDialogComponent } from '../components/gruene-speaking-time-dialog/gruene-speaking-time-dialog.component';

export interface GrueneSpeakingTimeDialogData {
    /** Name of the speaker, shown in the dialog title. */
    speakerName: string;
    /** Current individual speaking time in seconds, `null` if none is set. */
    seconds: number | null;
    /** Default speaking time of the meeting in seconds, shown as a hint. */
    defaultSeconds: number | null;
    /** Whether the speaker is speaking right now (the countdown is adjusted at once). */
    isSpeaking: boolean;
}

export interface GrueneSpeakingTimeDialogResult {
    /** New individual speaking time in seconds, `null` restores the default time. */
    seconds: number | null;
}

@Service()
export class GrueneSpeakingTimeDialogService extends BaseDialogService<
    GrueneSpeakingTimeDialogComponent,
    GrueneSpeakingTimeDialogData,
    GrueneSpeakingTimeDialogResult
> {
    public async open(
        data: GrueneSpeakingTimeDialogData
    ): Promise<MatDialogRef<GrueneSpeakingTimeDialogComponent, GrueneSpeakingTimeDialogResult>> {
        const module = await import(`../gruene-speaking-time-dialog.module`).then(
            m => m.GrueneSpeakingTimeDialogModule
        );
        return this.dialog.open(module.getComponent(), {
            data,
            ...infoDialogSettings,
            disableClose: false
        });
    }
}
