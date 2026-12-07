// GRUENE: Tests für das Nachladen von assets/i18n/gruene/<lang>.po.
import { HttpClient } from '@angular/common/http';
import { firstValueFrom, Observable, of, throwError } from 'rxjs';

import { PruningTranslationLoader } from './translation-pruning-loader';

const OFFICIAL_PO = `msgid ""
msgstr ""
"Content-Type: text/plain; charset=UTF-8\\n"

msgid "Save"
msgstr "Speichern"

msgid "Cancel"
msgstr "Abbrechen"
`;

const GRUENE_PO = `msgid ""
msgstr ""
"Content-Type: text/plain; charset=UTF-8\\n"

msgid "Individual speaking time"
msgstr "Individuelle Redezeit"

msgid "Cancel"
msgstr "Lieber nicht"
`;

/** HttpClient stub that serves the given files and answers everything else with an error. */
function httpServing(files: Record<string, string>): { http: HttpClient; requested: string[] } {
    const requested: string[] = [];
    const http = {
        get: (url: string): Observable<string> => {
            requested.push(url);
            return url in files ? of(files[url]) : throwError(() => new Error(`404 ${url}`));
        }
    } as unknown as HttpClient;
    return { http, requested };
}

describe(`PruningTranslationLoader with gruene translations`, () => {
    it(`merges the gruene translations over the official ones`, async () => {
        const { http, requested } = httpServing({
            [`/assets/i18n/de.po`]: OFFICIAL_PO,
            [`/assets/i18n/gruene/de.po`]: GRUENE_PO
        });
        const translations = await firstValueFrom(new PruningTranslationLoader(http).getTranslation(`de`));
        expect(requested).toEqual([`/assets/i18n/de.po`, `/assets/i18n/gruene/de.po`]);
        expect(translations[`Save`]).toBe(`Speichern`);
        expect(translations[`Individual speaking time`]).toBe(`Individuelle Redezeit`);
        expect(translations[`Cancel`]).toBe(`Lieber nicht`);
    });

    it(`works without a gruene file for the language`, async () => {
        const { http } = httpServing({ [`/assets/i18n/fr.po`]: OFFICIAL_PO });
        const translations = await firstValueFrom(new PruningTranslationLoader(http).getTranslation(`fr`));
        expect(translations[`Save`]).toBe(`Speichern`);
        expect(translations[`Individual speaking time`]).toBeUndefined();
    });

    it(`still fails if the official file is missing`, async () => {
        const { http } = httpServing({ [`/assets/i18n/gruene/xx.po`]: GRUENE_PO });
        await expectAsync(firstValueFrom(new PruningTranslationLoader(http).getTranslation(`xx`))).toBeRejected();
    });

    it(`loads nothing for English`, async () => {
        const { http, requested } = httpServing({});
        const translations = await firstValueFrom(new PruningTranslationLoader(http).getTranslation(`en`));
        expect(translations).toEqual({});
        expect(requested).toEqual([]);
    });
});
