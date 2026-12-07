// GRUENE: Bewerbungen direkt in OpenSlides (Wunsch 1)
import { GrueneApplicationField } from '@app/domain/models/assignments/gruene-application';

import {
    grueneApplicationPayload,
    grueneCheckFile,
    grueneFileHint,
    grueneFilePreview,
    GrueneFileState,
    grueneIsMissing
} from './gruene-application-form';

const TEXT: GrueneApplicationField = { key: `text`, label: `Bewerbungstext`, type: `markup`, required: true };
const CONTACT: GrueneApplicationField = { key: `kontakt`, label: `Kontakt`, type: `text`, private: true };
const IMAGE: GrueneApplicationField = { key: `image`, label: `Bild`, type: `image`, required: true };
const PDF: GrueneApplicationField = { key: `pdf`, label: `PDF`, type: `pdf` };
const FIELDS = [TEXT, CONTACT, IMAGE, PDF];

function existing(id: number, filename: string): any {
    return { url: `/system/media/get/${id}`, mediafile: { filename }, getTitle: (): string => filename };
}

function state(partial: Partial<GrueneFileState> = {}): GrueneFileState {
    return { existing: null, upload: null, removed: false, ...partial };
}

const UPLOAD = { filename: `anna.png`, file: `QUJD`, dataUrl: `data:image/png;base64,QUJD` };

describe(`gruene application form`, () => {
    it(`shows a new upload before the existing file`, () => {
        expect(grueneFilePreview(state({ existing: existing(4, `a.png`) }))).toEqual({
            src: `/system/media/get/4`,
            name: `a.png`
        });
        expect(grueneFilePreview(state({ existing: existing(4, `a.png`), upload: UPLOAD }))).toEqual({
            src: UPLOAD.dataUrl,
            name: `anna.png`
        });
        expect(grueneFilePreview(state({ existing: existing(4, `a.png`), removed: true }))).toBeNull();
        expect(grueneFilePreview(undefined)).toBeNull();
    });

    it(`finds missing required fields`, () => {
        expect(grueneIsMissing(TEXT, `<p></p>`, undefined)).toBeTrue();
        expect(grueneIsMissing(TEXT, `<p>Ich bewerbe mich.</p>`, undefined)).toBeFalse();
        expect(grueneIsMissing(CONTACT, ``, undefined)).toBeFalse();
        expect(grueneIsMissing(IMAGE, undefined, state())).toBeTrue();
        expect(grueneIsMissing(IMAGE, undefined, state({ upload: UPLOAD }))).toBeFalse();
        expect(grueneIsMissing(IMAGE, undefined, state({ existing: existing(4, `a.png`) }))).toBeFalse();
        expect(grueneIsMissing(IMAGE, undefined, state({ existing: existing(4, `a.png`), removed: true }))).toBeTrue();
    });

    it(`sends all texts and only changed files`, () => {
        const files = {
            image: state({ upload: UPLOAD }),
            pdf: state({ existing: existing(5, `alt.pdf`) })
        };
        expect(grueneApplicationPayload(7, undefined, FIELDS, { text: `<p>Ich bewerbe mich.</p>` }, files)).toEqual({
            assignment_id: 7,
            application: { text: `<p>Ich bewerbe mich.</p>`, kontakt: `` },
            files: { image: { filename: `anna.png`, file: `QUJD` } }
        });
    });

    it(`removes only existing files`, () => {
        const files = {
            image: state({ existing: existing(4, `a.png`), removed: true }),
            pdf: state({ removed: true })
        };
        expect(grueneApplicationPayload(7, undefined, FIELDS, { text: `<p>Text</p>` }, files).files).toEqual({
            image: null
        });
    });

    it(`sends the meeting user only for someone else`, () => {
        expect(grueneApplicationPayload(7, 30, FIELDS, {}, {}).meeting_user_id).toBe(30);
        expect(`meeting_user_id` in grueneApplicationPayload(7, undefined, FIELDS, {}, {})).toBeFalse();
    });

    it(`checks type and size of a chosen file`, () => {
        expect(grueneCheckFile(IMAGE, { name: `lebenslauf.pdf`, size: 3 })).toEqual({
            text: `Please choose a JPG, PNG, GIF or WebP file.`
        });
        expect(grueneCheckFile(PDF, { name: `foto.png`, size: 3 })).toEqual({ text: `Please choose a PDF file.` });
        expect(grueneCheckFile(PDF, { name: `leer.pdf`, size: 0 })).toEqual({ text: `The file is empty.` });
        expect(grueneCheckFile(PDF, { name: `gross.pdf`, size: 21 * 1024 * 1024 })).toEqual({
            text: `The file is too large (at most {{size}} MB).`,
            params: { size: 20 }
        });
        expect(grueneCheckFile(PDF, { name: `bewerbung.PDF`, size: 20 * 1024 * 1024 })).toBeNull();
        expect(grueneCheckFile(IMAGE, { name: `anna.JPEG`, size: 1024 })).toBeNull();
        expect(grueneCheckFile(IMAGE, { name: `anna.webp`, size: 11 * 1024 * 1024 })?.params).toEqual({ size: 10 });
    });

    it(`gives the limits in the hint`, () => {
        expect(grueneFileHint(IMAGE)).toEqual({
            text: `JPG, PNG, GIF or WebP, at most {{size}} MB`,
            params: { size: 10 }
        });
        expect(grueneFileHint(PDF)).toEqual({ text: `PDF, at most {{size}} MB`, params: { size: 20 } });
    });
});
