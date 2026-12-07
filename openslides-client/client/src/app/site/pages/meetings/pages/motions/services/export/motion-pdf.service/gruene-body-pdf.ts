// GRUENE (Wunsch 2): Zeile "Beschlossen am" im PDF eines Antrags eines Gremiums.
import { TranslateService } from '@ngx-translate/core';
import { TableCell } from 'pdfmake/interfaces';

import { ViewMotion } from '../../../view-models/view-motion';

/**
 * Rows for the meta table of the motion PDF. The body itself is already in
 * the row of the submitters. The contact details are never printed, because
 * PDFs are passed on.
 */
export function grueneBodyPdfRows(
    motion: Pick<ViewMotion, `gruene_body_name` | `gruene_body_resolution_date`>,
    translate: Pick<TranslateService, `instant` | `getCurrentLang`>
): TableCell[][] {
    if (!motion.gruene_body_name || !motion.gruene_body_resolution_date) {
        return [];
    }
    const date = new Date(motion.gruene_body_resolution_date * 1000).toLocaleDateString(
        translate.getCurrentLang() || `de`,
        { day: `2-digit`, month: `2-digit`, year: `numeric` }
    );
    return [[{ text: `${translate.instant(`Resolved on`)}:`, style: `boldText` }, { text: date }]];
}
