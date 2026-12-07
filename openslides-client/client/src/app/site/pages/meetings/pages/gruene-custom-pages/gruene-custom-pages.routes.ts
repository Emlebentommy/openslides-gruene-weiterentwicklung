// GRUENE: Eigene Seiten (Wunsch 5)
import { Routes } from '@angular/router';

import { GrueneCustomPageMainComponent } from './components/gruene-custom-page-main/gruene-custom-page-main.component';

export const GRUENE_CUSTOM_PAGES_ROUTES: Routes = [
    {
        path: ``,
        component: GrueneCustomPageMainComponent,
        children: [
            {
                path: ``,
                pathMatch: `full`,
                loadComponent: () =>
                    import(`./components/gruene-custom-page-list/gruene-custom-page-list.component`).then(
                        m => m.GrueneCustomPageListComponent
                    )
            },
            {
                path: `new`,
                loadComponent: () =>
                    import(`./components/gruene-custom-page-editor/gruene-custom-page-editor.component`).then(
                        m => m.GrueneCustomPageEditorComponent
                    )
            },
            {
                path: `:id`,
                loadComponent: () =>
                    import(`./components/gruene-custom-page-detail/gruene-custom-page-detail.component`).then(
                        m => m.GrueneCustomPageDetailComponent
                    )
            },
            {
                path: `:id/edit`,
                loadComponent: () =>
                    import(`./components/gruene-custom-page-editor/gruene-custom-page-editor.component`).then(
                        m => m.GrueneCustomPageEditorComponent
                    )
            }
        ]
    }
];
