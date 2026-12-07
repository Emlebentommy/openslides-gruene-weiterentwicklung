// GRUENE (Wunsch 10): Tests für den Dialog der individuellen Redezeit.
import { TestBed } from '@angular/core/testing';
import { MAT_DIALOG_DATA, MatDialogRef } from '@angular/material/dialog';

import { GrueneSpeakingTimeDialogData } from '../../services/gruene-speaking-time-dialog.service';
import { GrueneSpeakingTimeDialogComponent } from './gruene-speaking-time-dialog.component';

describe(`GrueneSpeakingTimeDialogComponent`, () => {
    let dialogRef: jasmine.SpyObj<MatDialogRef<GrueneSpeakingTimeDialogComponent>>;

    /**
     * Creates the component without its template, only the dialog logic is tested.
     * May be called only once per test.
     */
    function create(data: Partial<GrueneSpeakingTimeDialogData> = {}): GrueneSpeakingTimeDialogComponent {
        dialogRef = jasmine.createSpyObj(`MatDialogRef`, [`close`]);
        TestBed.configureTestingModule({
            providers: [
                {
                    provide: MAT_DIALOG_DATA,
                    useValue: {
                        speakerName: `Rita Rednerin`,
                        seconds: null,
                        defaultSeconds: 180,
                        isSpeaking: false,
                        ...data
                    }
                },
                { provide: MatDialogRef, useValue: dialogRef }
            ]
        });
        return TestBed.runInInjectionContext(() => new GrueneSpeakingTimeDialogComponent());
    }

    it(`starts empty if no individual time is set`, () => {
        const component = create();
        expect(component.form.controls.minutes.value).toBeNull();
        expect(component.form.invalid).toBeTrue();
        expect(component.hasIndividualTime).toBeFalse();
    });

    it(`shows an individual time in minutes`, () => {
        const component = create({ seconds: 150 });
        expect(component.form.controls.minutes.value).toBe(2.5);
        expect(component.hasIndividualTime).toBeTrue();
    });

    it(`saves the time in seconds`, () => {
        const component = create();
        component.form.controls.minutes.setValue(2.5);
        component.onSave();
        expect(dialogRef.close).toHaveBeenCalledOnceWith({ seconds: 150 });
    });

    it(`rounds to whole seconds`, () => {
        const component = create();
        component.form.controls.minutes.setValue(1.333);
        component.onSave();
        expect(dialogRef.close).toHaveBeenCalledOnceWith({ seconds: 80 });
    });

    for (const value of [null, 0, 0.05, 600.5]) {
        it(`does not save the invalid value ${value}`, () => {
            const component = create();
            component.form.controls.minutes.setValue(value);
            component.onSave();
            expect(dialogRef.close).not.toHaveBeenCalled();
        });
    }

    it(`restores the default time`, () => {
        const component = create({ seconds: 600 });
        component.onUseDefault();
        expect(dialogRef.close).toHaveBeenCalledOnceWith({ seconds: null });
    });

    it(`closes without a result on cancel`, () => {
        const component = create({ seconds: 600 });
        component.onCancel();
        expect(dialogRef.close).toHaveBeenCalledOnceWith();
    });

    it(`shows the default time as m:ss`, () => {
        expect(create({ defaultSeconds: 90 }).defaultTimeText).toBe(`1:30`);
    });

    it(`shows no default time if it is unknown`, () => {
        expect(create({ defaultSeconds: null }).defaultTimeText).toBe(``);
    });
});
