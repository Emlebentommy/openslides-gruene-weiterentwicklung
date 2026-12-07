// GRUENE: Teilnehmende über den GrünesNetz-Namen hinzufügen (Wunsch 4)
import { inject } from '@angular/core';
import { GrueneSherpaPresenterService } from '@app/gateways/presenter/gruene-sherpa-presenter.service';

import { GrueneNetzNameLookup } from './gruene-netz-name-lookup';

/**
 * The GrünesNetz part of the wizard "New participant". Must be called in an
 * injection context, e.g. in a field initializer of the wizard.
 */
export function grueneNetzNameLookup(): GrueneNetzNameLookup {
    const presenter = inject(GrueneSherpaPresenterService);
    return new GrueneNetzNameLookup((meetingId, name) => presenter.member(meetingId, name));
}
