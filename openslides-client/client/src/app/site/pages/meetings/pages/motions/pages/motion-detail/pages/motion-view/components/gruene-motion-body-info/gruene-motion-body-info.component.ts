// GRUENE (Wunsch 2): Angaben zum Gremium in der Seitenleiste eines Antrags.
import { ChangeDetectionStrategy, Component, Input } from '@angular/core';
import { OpenSlidesTranslationModule } from '@app/site/modules/translations';
import { PipesModule } from '@app/ui/pipes';

import { ViewMotion } from '../../../../../../view-models/view-motion';

/**
 * Shows the body of a motion by a party body: its name, the date of the
 * resolution and, for motion managers and the submitters, the contact details.
 * The autoupdate service only sends the contact details to them.
 */
@Component({
    selector: `os-gruene-motion-body-info`,
    templateUrl: `./gruene-motion-body-info.component.html`,
    styleUrls: [`./gruene-motion-body-info.component.scss`],
    changeDetection: ChangeDetectionStrategy.Eager,
    imports: [OpenSlidesTranslationModule, PipesModule]
})
export class GrueneMotionBodyInfoComponent {
    @Input()
    public motion: ViewMotion | null = null;
}
