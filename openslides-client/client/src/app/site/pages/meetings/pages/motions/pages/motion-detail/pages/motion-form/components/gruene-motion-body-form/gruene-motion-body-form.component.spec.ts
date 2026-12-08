// GRUENE (Wunsch 2): Tests für "Einreichen als" natürliche Person oder Gremium.
import { TestBed } from '@angular/core/testing';
import { FormControl, UntypedFormBuilder, UntypedFormGroup } from '@angular/forms';

import {
    grueneBodyControlsValid,
    grueneBodyFormControls,
    grueneDateToTimestamp,
    GrueneMotionBodyFormComponent,
    grueneNotInFuture,
    grueneRequiredText,
    grueneTimestampToDate
} from './gruene-motion-body-form.component';

describe(`GrueneMotionBodyFormComponent`, () => {
    /** A motion form with a title and the body controls, like the motion form. */
    function createForm(values: Record<string, unknown> = {}): UntypedFormGroup {
        const form = new UntypedFormBuilder().group({ title: [``], ...grueneBodyFormControls() });
        form.patchValue(values);
        return form;
    }

    /** Creates the component without its template, only the form logic is tested. */
    function create(form: UntypedFormGroup): GrueneMotionBodyFormComponent {
        const component = TestBed.runInInjectionContext(() => new GrueneMotionBodyFormComponent());
        component.form = form;
        component.ngOnInit();
        return component;
    }

    it(`starts as natural person without required body fields`, () => {
        const form = createForm();
        const component = create(form);
        expect(component.isBody).toBeFalse();
        expect(form.valid).toBeTrue();
    });

    it(`requires name, date and contact for a body`, () => {
        const form = createForm();
        const component = create(form);
        component.submitAs.setValue(`body`);
        expect(form.valid).toBeFalse();

        component.nameControl.setValue(`Kreisvorstand KV Erfurt`);
        component.dateControl.setValue(new Date(2025, 11, 6));
        expect(form.valid).toBeFalse();

        component.contactControl.setValue(`   `);
        expect(form.valid).toBeFalse();

        component.contactControl.setValue(`vorstand@example.org`);
        expect(form.valid).toBeTrue();
        expect(form.value.gruene_body_resolution_date).toBe(grueneDateToTimestamp(new Date(2025, 11, 6)));
    });

    it(`clears the body fields when switching back to a natural person`, () => {
        const form = createForm({
            gruene_body_name: `Kreisvorstand`,
            gruene_body_resolution_date: grueneDateToTimestamp(new Date(2025, 11, 6)),
            gruene_body_contact: `vorstand@example.org`
        });
        const component = create(form);
        expect(component.isBody).toBeTrue();
        expect(component.dateControl.value?.getDate()).toBe(6);

        component.submitAs.setValue(`person`);
        expect(form.value.gruene_body_name).toBe(``);
        expect(form.value.gruene_body_resolution_date).toBeNull();
        expect(form.value.gruene_body_contact).toBe(``);
        expect(component.dateControl.value).toBeNull();
        expect(form.valid).toBeTrue();
    });

    it(`follows values that are set from outside`, () => {
        const form = createForm();
        const component = create(form);
        form.patchValue({
            gruene_body_name: `Landesvorstand`,
            gruene_body_resolution_date: grueneDateToTimestamp(new Date(2025, 0, 31))
        });
        expect(component.isBody).toBeTrue();
        expect(component.dateControl.value?.getMonth()).toBe(0);
        expect(component.dateControl.value?.getDate()).toBe(31);
    });

    it(`checks only the body controls for the amendment wizard`, () => {
        const form = createForm();
        const component = create(form);
        expect(grueneBodyControlsValid(form)).toBeTrue();
        component.submitAs.setValue(`body`);
        expect(grueneBodyControlsValid(form)).toBeFalse();
        expect(grueneBodyControlsValid(new UntypedFormBuilder().group({ title: [``] }))).toBeTrue();
    });

    // Änderungswunsch Ä3: the motion form hides the submitter fields for a body.
    it(`tells the motion form when the choice changes, but not initially`, () => {
        const component = TestBed.runInInjectionContext(() => new GrueneMotionBodyFormComponent());
        component.form = createForm({ gruene_body_name: `Kreisvorstand KV Jena` });
        const emitted: string[] = [];
        component.submitAsChange.subscribe(value => emitted.push(value));
        component.ngOnInit();
        expect(component.isBody).toBeTrue();
        expect(emitted).toEqual([]);
        component.submitAs.setValue(`person`);
        component.submitAs.setValue(`body`);
        expect(emitted).toEqual([`person`, `body`]);
    });
});

describe(`GRUENE motion body helpers`, () => {
    it(`stores a day as noon of that day`, () => {
        const timestamp = grueneDateToTimestamp(new Date(2025, 11, 6, 0, 0));
        const date = grueneTimestampToDate(timestamp);
        expect(date?.getFullYear()).toBe(2025);
        expect(date?.getMonth()).toBe(11);
        expect(date?.getDate()).toBe(6);
        expect(date?.getHours()).toBe(12);
        expect(grueneDateToTimestamp(null)).toBeNull();
        expect(grueneTimestampToDate(null)).toBeNull();
    });

    it(`rejects texts of spaces`, () => {
        expect(grueneRequiredText(new FormControl(`  `))).toEqual({ required: true });
        expect(grueneRequiredText(new FormControl(null))).toEqual({ required: true });
        expect(grueneRequiredText(new FormControl(`Gremium`))).toBeNull();
    });

    it(`rejects resolutions in the future`, () => {
        const tomorrow = new Date();
        tomorrow.setDate(tomorrow.getDate() + 1);
        expect(grueneNotInFuture(new FormControl(grueneDateToTimestamp(tomorrow)))).toEqual({ future: true });
        expect(grueneNotInFuture(new FormControl(grueneDateToTimestamp(new Date())))).toBeNull();
        expect(grueneNotInFuture(new FormControl(null))).toBeNull();
    });
});
