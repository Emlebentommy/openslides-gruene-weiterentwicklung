// GRUENE: Sherpa-Import (Wunsch 3, Änderungswunsch Ä7)
import { NgModule } from '@angular/core';
import { RouterModule, Routes } from '@angular/router';
import { Permission } from '@app/domain/definitions/permission';

import { GrueneSherpaMainComponent } from './components/gruene-sherpa-main/gruene-sherpa-main.component';

const routes: Routes = [
    {
        path: ``,
        component: GrueneSherpaMainComponent,
        children: [
            {
                path: ``,
                pathMatch: `full`,
                loadComponent: () =>
                    import(`./components/gruene-sherpa-rules/gruene-sherpa-rules.component`).then(
                        m => m.GrueneSherpaRulesComponent
                    ),
                data: { meetingPermissions: [Permission.userCanManage] }
            }
        ]
    }
];

@NgModule({
    imports: [RouterModule.forChild(routes)],
    exports: [RouterModule]
})
export class GrueneSherpaRoutingModule {}
