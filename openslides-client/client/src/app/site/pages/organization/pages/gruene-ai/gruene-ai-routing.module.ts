// GRUENE: KI-Schnittstelle (Wunsch 13)
import { NgModule } from '@angular/core';
import { RouterModule, Routes } from '@angular/router';

import { GrueneAiMainComponent } from './components/gruene-ai-main/gruene-ai-main.component';

const routes: Routes = [
    {
        path: ``,
        component: GrueneAiMainComponent,
        children: [
            {
                path: ``,
                pathMatch: `full`,
                loadComponent: () =>
                    import(`./components/gruene-ai-page/gruene-ai-page.component`).then(m => m.GrueneAiPageComponent)
            }
        ]
    }
];

@NgModule({
    imports: [RouterModule.forChild(routes)],
    exports: [RouterModule]
})
export class GrueneAiRoutingModule {}
