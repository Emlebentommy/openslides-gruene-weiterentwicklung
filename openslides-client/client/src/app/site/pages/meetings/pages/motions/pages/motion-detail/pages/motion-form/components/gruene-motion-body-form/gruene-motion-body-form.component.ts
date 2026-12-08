// GRUENE (Wunsch 2): "Einreichen als" natürliche Person oder Gremium im Antragsformular.
import { TextFieldModule } from '@angular/cdk/text-field';
import {
    ChangeDetectionStrategy,
    Component,
    DestroyRef,
    EventEmitter,
    inject,
    Input,
    OnInit,
    Output
} from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import {
    AbstractControl,
    FormControl,
    ReactiveFormsModule,
    UntypedFormControl,
    UntypedFormGroup,
    ValidationErrors,
    Validators
} from '@angular/forms';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatRadioModule } from '@angular/material/radio';
import { OpenSlidesTranslationModule } from '@app/site/modules/translations';
import { OpenSlidesDateAdapterModule } from '@app/ui/modules/openslides-date-adapter/openslides-date-adapter.module';
import { fromUnixTime, getUnixTime } from 'date-fns';

export type GrueneSubmitAs = `person` | `body`;

/** The longest name of a body the backend stores. */
export const GRUENE_BODY_NAME_MAX_LENGTH = 256;

/** The controls of a motion form that belong to a body. */
export const GRUENE_BODY_CONTROLS = {
    name: `gruene_body_name`,
    date: `gruene_body_resolution_date`,
    contact: `gruene_body_contact`
} as const;

/**
 * The controls config for a motion form. The date is stored as a unix
 * timestamp, like in the motion.
 */
export function grueneBodyFormControls(): Record<string, [string | null]> {
    return {
        [GRUENE_BODY_CONTROLS.name]: [``],
        [GRUENE_BODY_CONTROLS.date]: [null],
        [GRUENE_BODY_CONTROLS.contact]: [``]
    };
}

/** True if the body controls of the form are valid (or missing). */
export function grueneBodyControlsValid(form: UntypedFormGroup | null | undefined): boolean {
    return Object.values(GRUENE_BODY_CONTROLS).every(name => form?.get(name)?.valid ?? true);
}

/** Like Validators.required, but a text of spaces counts as empty. */
export function grueneRequiredText(control: AbstractControl): ValidationErrors | null {
    return `${control.value ?? ``}`.trim() ? null : { required: true };
}

/** A resolution can not be in the future. The value is a unix timestamp. */
export function grueneNotInFuture(control: AbstractControl): ValidationErrors | null {
    if (!control.value) {
        return null;
    }
    const endOfToday = new Date();
    endOfToday.setHours(23, 59, 59, 999);
    return control.value * 1000 > endOfToday.getTime() ? { future: true } : null;
}

/**
 * Converts a day of the date picker into the stored timestamp. Noon of that
 * day keeps the same calendar day in neighbouring time zones.
 */
export function grueneDateToTimestamp(date: Date | null | undefined): number | null {
    if (!date) {
        return null;
    }
    const noon = new Date(date);
    noon.setHours(12, 0, 0, 0);
    return getUnixTime(noon);
}

export function grueneTimestampToDate(timestamp: number | null | undefined): Date | null {
    return timestamp ? fromUnixTime(timestamp) : null;
}

/**
 * Asks whether a natural person or a body submits the motion. For a body the
 * name, the date of the resolution and contact details for questions are
 * required. The person who fills in the form stays the submitter of the
 * motion.
 *
 * The values live in the controls of `form`, see grueneBodyFormControls(), so
 * the motion form sends them like its other fields.
 */
@Component({
    selector: `os-gruene-motion-body-form`,
    templateUrl: `./gruene-motion-body-form.component.html`,
    styleUrls: [`./gruene-motion-body-form.component.scss`],
    changeDetection: ChangeDetectionStrategy.Eager,
    imports: [
        ReactiveFormsModule,
        TextFieldModule,
        MatFormFieldModule,
        MatInputModule,
        MatRadioModule,
        OpenSlidesDateAdapterModule,
        OpenSlidesTranslationModule
    ]
})
export class GrueneMotionBodyFormComponent implements OnInit {
    public readonly NAME_MAX_LENGTH = GRUENE_BODY_NAME_MAX_LENGTH;

    /** The motion form. It must contain the controls of grueneBodyFormControls(). */
    @Input({ required: true })
    public form!: UntypedFormGroup;

    public readonly submitAs = new FormControl<GrueneSubmitAs>(`person`, { nonNullable: true });

    /**
     * Emits when the choice between natural person and body changes, but not
     * for the initial value. The motion form hides the submitter fields for a
     * body (Änderungswunsch Ä3).
     */
    @Output()
    public readonly submitAsChange = new EventEmitter<GrueneSubmitAs>();

    /** The day for the date picker. The form control holds the timestamp. */
    public readonly dateControl = new FormControl<Date | null>(null);

    public readonly maxDate = new Date();

    private readonly destroyRef = inject(DestroyRef);

    public get isBody(): boolean {
        return this.submitAs.value === `body`;
    }

    public get nameControl(): UntypedFormControl {
        return this.form.get(GRUENE_BODY_CONTROLS.name) as UntypedFormControl;
    }

    public get timestampControl(): UntypedFormControl {
        return this.form.get(GRUENE_BODY_CONTROLS.date) as UntypedFormControl;
    }

    public get contactControl(): UntypedFormControl {
        return this.form.get(GRUENE_BODY_CONTROLS.contact) as UntypedFormControl;
    }

    public ngOnInit(): void {
        this.submitAs.setValue(this.hasName(this.nameControl.value) ? `body` : `person`, { emitEvent: false });
        this.dateControl.setValue(grueneTimestampToDate(this.timestampControl.value), { emitEvent: false });
        this.updateValidators();

        this.submitAs.valueChanges.pipe(takeUntilDestroyed(this.destroyRef)).subscribe(submitAs => {
            if (submitAs === `person`) {
                this.dateControl.setValue(null, { emitEvent: false });
                this.nameControl.setValue(``);
                this.timestampControl.setValue(null);
                this.contactControl.setValue(``);
            }
            this.updateValidators();
            this.submitAsChange.emit(submitAs);
        });
        this.dateControl.valueChanges.pipe(takeUntilDestroyed(this.destroyRef)).subscribe(date => {
            this.timestampControl.setValue(grueneDateToTimestamp(date));
            this.timestampControl.markAsTouched();
        });
        // Values from outside, e.g. when the edit form takes over a changed motion.
        this.timestampControl.valueChanges.pipe(takeUntilDestroyed(this.destroyRef)).subscribe(timestamp => {
            if (grueneDateToTimestamp(this.dateControl.value) !== (timestamp || null)) {
                this.dateControl.setValue(grueneTimestampToDate(timestamp), { emitEvent: false });
            }
        });
        this.nameControl.valueChanges.pipe(takeUntilDestroyed(this.destroyRef)).subscribe(name => {
            if (this.hasName(name) && !this.isBody) {
                this.submitAs.setValue(`body`);
            }
        });
    }

    private hasName(name: unknown): boolean {
        return !!`${name ?? ``}`.trim();
    }

    private updateValidators(): void {
        const body = this.isBody;
        this.nameControl.setValidators(body ? [grueneRequiredText, Validators.maxLength(this.NAME_MAX_LENGTH)] : null);
        this.timestampControl.setValidators(body ? [Validators.required, grueneNotInFuture] : null);
        this.contactControl.setValidators(body ? [grueneRequiredText] : null);
        this.dateControl.setValidators(body ? [Validators.required] : null);
        for (const control of [this.nameControl, this.timestampControl, this.contactControl, this.dateControl]) {
            control.updateValueAndValidity();
        }
    }
}
