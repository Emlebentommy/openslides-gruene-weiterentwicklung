// GRUENE: Wahlblöcke (Weiterentwicklungen III, 1)
import { Routes } from '@angular/router';

import { GrueneAssignmentBlockMainComponent } from './components/gruene-assignment-block-main/gruene-assignment-block-main.component';

/**
 * Below /:meetingId/assignments/blocks. The parameter of a block is blockId,
 * because AssignmentMainComponent reads id as the number of an election.
 */
export const GRUENE_ASSIGNMENT_BLOCK_ROUTES: Routes = [
    {
        path: ``,
        component: GrueneAssignmentBlockMainComponent,
        children: [
            {
                path: ``,
                pathMatch: `full`,
                loadComponent: () =>
                    import(`./components/gruene-assignment-block-list/gruene-assignment-block-list.component`).then(
                        m => m.GrueneAssignmentBlockListComponent
                    )
            },
            {
                path: `:blockId`,
                loadComponent: () =>
                    import(`./components/gruene-assignment-block-detail/gruene-assignment-block-detail.component`).then(
                        m => m.GrueneAssignmentBlockDetailComponent
                    )
            }
        ]
    }
];
