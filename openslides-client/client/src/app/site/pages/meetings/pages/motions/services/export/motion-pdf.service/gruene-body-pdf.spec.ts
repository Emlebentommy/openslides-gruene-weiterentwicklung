// GRUENE (Wunsch 2): Tests für die Zeile "Beschlossen am" im Antrags-PDF.
import { ViewMotion } from '../../../view-models/view-motion';
import { grueneBodyPdfRows } from './gruene-body-pdf';

describe(`grueneBodyPdfRows`, () => {
    const translate = { instant: (text: string): string => text, getCurrentLang: (): string => `de` };

    it(`adds no row for a natural person`, () => {
        expect(grueneBodyPdfRows({ gruene_body_name: ``, gruene_body_resolution_date: 0 }, translate)).toEqual([]);
    });

    it(`adds the date of the resolution for a body`, () => {
        const noon = new Date(2025, 11, 6, 12).getTime() / 1000;
        // Compared as plain data, the pdfmake types are too deep for toEqual.
        const rows: unknown = grueneBodyPdfRows(
            { gruene_body_name: `Kreisvorstand`, gruene_body_resolution_date: noon },
            translate
        );
        expect(rows).toEqual([[{ text: `Resolved on:`, style: `boldText` }, { text: `06.12.2025` }]]);
    });
});

describe(`ViewMotion.mapSubmittersWithAdditional (GRUENE)`, () => {
    const map = ViewMotion.prototype.mapSubmittersWithAdditional;
    const persons = [{ full_name: `Rita Rednerin` }] as any[];

    it(`shows the persons for a natural person`, () => {
        const motion = { submittersAsUsers: persons, additional_submitter: `Ortsverband Mitte` } as any;
        expect(map.call(motion, (user: any) => user.full_name)).toEqual([`Rita Rednerin`, `Ortsverband Mitte`]);
    });

    it(`shows the body instead of the persons`, () => {
        const motion = {
            submittersAsUsers: persons,
            additional_submitter: `Ortsverband Mitte`,
            gruene_body_name: `Kreisvorstand`
        } as any;
        expect(map.call(motion, (user: any) => user.full_name)).toEqual([`Kreisvorstand`, `Ortsverband Mitte`]);
    });
});
