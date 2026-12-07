// GRUENE: Bewerbungen direkt in OpenSlides (Wunsch 1)
import { ChangeDetectorRef } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { GrueneApplicationField } from '@app/domain/models/assignments/gruene-application';
import { TranslateService } from '@ngx-translate/core';

import { GrueneApplicationFieldsComponent } from './gruene-application-fields.component';

describe(`GrueneApplicationFieldsComponent`, () => {
    let component: GrueneApplicationFieldsComponent;
    let changes: (GrueneApplicationField[] | null)[];

    beforeEach(() => {
        TestBed.configureTestingModule({
            providers: [
                { provide: TranslateService, useValue: { instant: (text: string): string => `de:${text}` } },
                { provide: ChangeDetectorRef, useValue: { markForCheck: (): void => {} } }
            ]
        });
        component = TestBed.runInInjectionContext(() => new GrueneApplicationFieldsComponent());
        changes = [];
        component.registerOnChange(value => changes.push(value));
    });

    it(`shows the default fields without a setting`, () => {
        component.writeValue(null);
        expect(component.isDefault).toBeTrue();
        expect(component.fields.length).toBe(6);
        expect(component.fields[0].label).toBe(`de:Application text`);
        expect(changes).toEqual([]);
    });

    it(`adds fields with unique keys`, () => {
        component.writeValue([{ key: `field_1`, label: `Eins`, type: `text` }]);
        component.addField();
        expect(component.isDefault).toBeFalse();
        expect(component.fields.map(field => field.key)).toEqual([`field_1`, `field_2`]);
        expect(changes.length).toBe(1);
        expect(changes[0]![1]).toEqual({ key: `field_2`, label: ``, type: `markup`, required: false, private: false });
    });

    it(`turns the default fields into an own list on the first change`, () => {
        component.writeValue(null);
        component.move(0, 1);
        expect(changes[0]!.map(field => field.key)).toEqual([`image`, `text`, `vita`, `votum`, `transparency`, `pdf`]);
        expect(changes[0]![1].label).toBe(`de:Application text`);
    });

    it(`keeps at least one field`, () => {
        component.writeValue([{ key: `text`, label: `Text`, type: `markup` }]);
        component.removeField(0);
        expect(component.fields.length).toBe(1);
        expect(changes).toEqual([]);
    });

    it(`does not move beyond the ends`, () => {
        component.writeValue([
            { key: `a`, label: `A`, type: `text` },
            { key: `b`, label: `B`, type: `text` }
        ]);
        component.move(0, -1);
        component.move(1, 1);
        expect(changes).toEqual([]);
        component.removeField(0);
        expect(changes[0]!.map(field => field.key)).toEqual([`b`]);
    });

    it(`resets to the default fields`, () => {
        component.writeValue([{ key: `a`, label: `A`, type: `text` }]);
        component.resetToDefault();
        expect(changes).toEqual([null]);
        expect(component.isDefault).toBeTrue();
        expect(component.fields.length).toBe(6);
    });

    it(`marks empty labels`, () => {
        expect(component.isLabelInvalid({ key: `a`, label: `  `, type: `text` })).toBeTrue();
        expect(component.isLabelInvalid({ key: `a`, label: `A`, type: `text` })).toBeFalse();
    });
});
