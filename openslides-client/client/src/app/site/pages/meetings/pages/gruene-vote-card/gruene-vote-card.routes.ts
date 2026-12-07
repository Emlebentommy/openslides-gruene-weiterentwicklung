// GRUENE: Stimmkarte (Wunsch 8)
import { Routes } from '@angular/router';

export const GRUENE_VOTE_CARD_ROUTES: Routes = [
    {
        path: ``,
        pathMatch: `full`,
        loadComponent: () =>
            import(`./components/gruene-vote-card-page/gruene-vote-card-page.component`).then(
                m => m.GrueneVoteCardPageComponent
            )
    }
];
