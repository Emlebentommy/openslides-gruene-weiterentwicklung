// GRUENE: Frauenvotum (Weiterentwicklungen II)
import { Component, Input } from '@angular/core';
import { MatIconModule } from '@angular/material/icon';
import { TranslatePipe } from '@ngx-translate/core';

import { GRUENE_WOMEN_VOTE_LABEL } from '../gruene-women-vote';

/**
 * Shows "Women's vote" for polls that are women's votes, next to the type and
 * the state of the poll. Shows nothing for other polls.
 */
@Component({
    selector: `os-gruene-women-vote-label`,
    templateUrl: `./gruene-women-vote-label.component.html`,
    styleUrls: [`./gruene-women-vote-label.component.scss`],
    imports: [MatIconModule, TranslatePipe]
})
export class GrueneWomenVoteLabelComponent {
    @Input()
    public poll: { gruene_women_vote?: boolean } | null = null;

    /** Puts a middle dot before the label, as between the type and the state. */
    @Input()
    public separator = false;

    public readonly label = GRUENE_WOMEN_VOTE_LABEL;
}
