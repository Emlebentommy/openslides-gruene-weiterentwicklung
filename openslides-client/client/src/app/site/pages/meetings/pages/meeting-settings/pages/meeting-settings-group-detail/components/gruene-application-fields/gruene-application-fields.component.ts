// GRUENE (Wunsch 1): Felder einer Bewerbung in den Einstellungen bearbeiten.
import { ChangeDetectionStrategy, ChangeDetectorRef, Component, forwardRef, inject } from '@angular/core';
import { ControlValueAccessor, FormsModule, NG_VALUE_ACCESSOR } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatCheckboxModule } from '@angular/material/checkbox';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatIconModule } from '@angular/material/icon';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { MatTooltipModule } from '@angular/material/tooltip';
import {
    GRUENE_APPLICATION_FIELD_TYPES,
    GrueneApplicationField,
    GrueneApplicationFieldType,
    grueneNormalizeFields
} from '@app/domain/models/assignments/gruene-application';
import { OpenSlidesTranslationModule } from '@app/site/modules/translations';
import { TranslateService } from '@ngx-translate/core';

/** Same limits as in the backend. */
export const GRUENE_MAX_APPLICATION_FIELDS = 30;
export const GRUENE_MAX_LABEL_LENGTH = 200;

/**
 * Editor for meeting/gruene_application_fields. The value is null for the
 * default fields of the backend or the list of fields. Keys of existing fields
 * stay, so stored texts and files keep their field; new fields get the keys
 * field_1, field_2, ...
 */
@Component({
    selector: `os-gruene-application-fields`,
    templateUrl: `./gruene-application-fields.component.html`,
    styleUrls: [`./gruene-application-fields.component.scss`],
    changeDetection: ChangeDetectionStrategy.OnPush,
    providers: [
        {
            provide: NG_VALUE_ACCESSOR,
            useExisting: forwardRef(() => GrueneApplicationFieldsComponent),
            multi: true
        }
    ],
    imports: [
        FormsModule,
        MatButtonModule,
        MatCheckboxModule,
        MatFormFieldModule,
        MatIconModule,
        MatInputModule,
        MatSelectModule,
        MatTooltipModule,
        OpenSlidesTranslationModule
    ]
})
export class GrueneApplicationFieldsComponent implements ControlValueAccessor {
    public readonly MAX_FIELDS = GRUENE_MAX_APPLICATION_FIELDS;
    public readonly MAX_LABEL_LENGTH = GRUENE_MAX_LABEL_LENGTH;
    public readonly types = Object.entries(GRUENE_APPLICATION_FIELD_TYPES) as [GrueneApplicationFieldType, string][];

    public fields: GrueneApplicationField[] = [];

    /** True while the meeting uses the default fields (value null). */
    public isDefault = true;

    public disabled = false;

    private readonly translate = inject(TranslateService);
    private readonly cd = inject(ChangeDetectorRef);

    private onChange: (value: GrueneApplicationField[] | null) => void = () => {};
    private onTouched: () => void = () => {};

    public writeValue(value: GrueneApplicationField[] | null | undefined): void {
        this.isDefault = !value;
        this.fields = grueneNormalizeFields(value, label => this.translate.instant(label));
        this.cd.markForCheck();
    }

    public registerOnChange(fn: (value: GrueneApplicationField[] | null) => void): void {
        this.onChange = fn;
    }

    public registerOnTouched(fn: () => void): void {
        this.onTouched = fn;
    }

    public setDisabledState(isDisabled: boolean): void {
        this.disabled = isDisabled;
        this.cd.markForCheck();
    }

    public isLabelInvalid(field: GrueneApplicationField): boolean {
        return !field.label?.trim();
    }

    public addField(): void {
        if (this.fields.length >= this.MAX_FIELDS) {
            return;
        }
        this.fields = [
            ...this.fields,
            { key: this.newKey(), label: ``, type: `markup`, required: false, private: false }
        ];
        this.emit();
    }

    public removeField(index: number): void {
        if (this.fields.length <= 1) {
            return;
        }
        this.fields = this.fields.filter((_, i) => i !== index);
        this.emit();
    }

    public move(index: number, direction: -1 | 1): void {
        const target = index + direction;
        if (target < 0 || target >= this.fields.length) {
            return;
        }
        const fields = [...this.fields];
        [fields[index], fields[target]] = [fields[target], fields[index]];
        this.fields = fields;
        this.emit();
    }

    public resetToDefault(): void {
        this.writeValue(null);
        this.onChange(null);
        this.onTouched();
    }

    /** Called by the inputs of a field after a change. */
    public emit(): void {
        this.isDefault = false;
        this.onChange(this.fields.map(field => ({ ...field, label: field.label ?? `` })));
        this.onTouched();
        this.cd.markForCheck();
    }

    public trackByKey(_index: number, field: GrueneApplicationField): string {
        return field.key;
    }

    private newKey(): string {
        const keys = new Set(this.fields.map(field => field.key));
        let number = 1;
        while (keys.has(`field_${number}`)) {
            number++;
        }
        return `field_${number}`;
    }
}
