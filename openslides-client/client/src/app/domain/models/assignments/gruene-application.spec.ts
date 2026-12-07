// GRUENE: Bewerbungen direkt in OpenSlides (Wunsch 1)
import {
    GRUENE_DEFAULT_APPLICATION_FIELDS,
    GrueneApplicationField,
    grueneIsEmptyText,
    grueneNormalizeFields
} from './gruene-application';

describe(`gruene-application`, () => {
    describe(`grueneNormalizeFields`, () => {
        it(`returns the default fields with translated labels`, () => {
            const fields = grueneNormalizeFields(null, label => `de:${label}`);
            expect(fields.map(field => field.key)).toEqual([`text`, `image`, `vita`, `votum`, `transparency`, `pdf`]);
            expect(fields[0]).toEqual({
                key: `text`,
                label: `de:Application text`,
                type: `markup`,
                required: true,
                private: false
            });
            expect(fields.every(field => !field.private)).toBeTrue();
        });

        it(`does not change the default fields`, () => {
            grueneNormalizeFields(undefined, () => `x`)[0].label = `changed`;
            expect(GRUENE_DEFAULT_APPLICATION_FIELDS[0].label).toBe(`Application text`);
        });

        it(`completes the flags of configured fields and drops fields without key`, () => {
            const fields = grueneNormalizeFields(
                [
                    { key: `kontakt`, label: `Kontakt`, type: `text`, private: true },
                    { key: ``, label: `Ohne`, type: `text` },
                    null as unknown as GrueneApplicationField
                ],
                label => label
            );
            expect(fields).toEqual([
                { key: `kontakt`, label: `Kontakt`, type: `text`, required: false, private: true }
            ]);
        });
    });

    describe(`grueneIsEmptyText`, () => {
        it(`checks plain text`, () => {
            expect(grueneIsEmptyText(``, `text`)).toBeTrue();
            expect(grueneIsEmptyText(null, `text`)).toBeTrue();
            expect(grueneIsEmptyText(`  \n `, `text`)).toBeTrue();
            expect(grueneIsEmptyText(` a `, `text`)).toBeFalse();
            expect(grueneIsEmptyText(`<p></p>`, `text`)).toBeFalse();
        });

        it(`checks formatted text without tags`, () => {
            expect(grueneIsEmptyText(`<p></p>`, `markup`)).toBeTrue();
            expect(grueneIsEmptyText(`<p>&nbsp;</p><p> </p>`, `markup`)).toBeTrue();
            expect(grueneIsEmptyText(`<p>Hallo</p>`, `markup`)).toBeFalse();
            expect(grueneIsEmptyText(`<p><img src="a.png"></p>`, `markup`)).toBeFalse();
        });
    });
});
