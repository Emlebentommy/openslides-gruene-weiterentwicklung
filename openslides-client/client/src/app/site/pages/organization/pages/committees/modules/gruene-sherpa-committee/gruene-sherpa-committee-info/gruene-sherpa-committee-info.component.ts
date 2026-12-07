// GRUENE: Gremienadmins aus Sherpa-Rollen (Wunsch 6)
import { ChangeDetectionStrategy, ChangeDetectorRef, Component, inject, Input, OnChanges, OnInit } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatTooltipModule } from '@angular/material/tooltip';
import { CML } from '@app/domain/definitions/organization-permission';
import {
    GrueneSherpaCatalogEntry,
    GrueneSherpaPresenterService
} from '@app/gateways/presenter/gruene-sherpa-presenter.service';
import { GrueneSherpaCommitteeService } from '@app/gateways/repositories/gruene-sherpa/gruene-sherpa-committee.service';
import { BaseComponent } from '@app/site/base/base.component';
import { grueneEntryName } from '@app/site/pages/meetings/pages/participants/pages/gruene-sherpa/gruene-sherpa-logic';
import { ViewUser } from '@app/site/pages/meetings/view-models/view-user';
import { OrganizationSettingsService } from '@app/site/pages/organization/services/organization-settings.service';
import { OperatorService } from '@app/site/services/operator.service';
import { PipesModule } from '@app/ui/pipes';
import { TranslatePipe } from '@ngx-translate/core';

import { ViewCommittee } from '../../../view-models/view-committee';
import { GRUENE_SHERPA_COMMITTEE_RESULT_LABELS, grueneSherpaManagedIds } from '../gruene-sherpa-committee-logic';

/**
 * Block in the admin section of a committee: the Sherpa roles of the
 * committee admins, the admins that the synchronization has set, the time of
 * the last synchronization and "Synchronize now".
 */
@Component({
    selector: `os-gruene-sherpa-committee-info`,
    templateUrl: `./gruene-sherpa-committee-info.component.html`,
    styleUrls: [`./gruene-sherpa-committee-info.component.scss`],
    changeDetection: ChangeDetectionStrategy.OnPush,
    imports: [MatButtonModule, MatIconModule, MatTooltipModule, PipesModule, TranslatePipe]
})
export class GrueneSherpaCommitteeInfoComponent extends BaseComponent implements OnInit, OnChanges {
    @Input({ required: true })
    public committee!: ViewCommittee;

    /** False if Sherpa is not connected. null while unknown. */
    public available: boolean | null = null;
    public busy = false;

    private catalog: GrueneSherpaCatalogEntry[] = [];
    private restrictSameLevel = false;
    private catalogRequested = false;

    private readonly presenter = inject(GrueneSherpaPresenterService);
    private readonly sherpaCommittee = inject(GrueneSherpaCommitteeService);
    private readonly operator = inject(OperatorService);
    private readonly orgaSettings = inject(OrganizationSettingsService);
    private readonly cd = inject(ChangeDetectorRef);

    public get roles(): string[] {
        return this.committee?.gruene_sherpa_manager_roles ?? [];
    }

    /** Shown if the committee has roles or still admins set through Sherpa. */
    public get visible(): boolean {
        return !!this.roles.length || !!this.managedUsers.length;
    }

    public get managedUsers(): ViewUser[] {
        if (!this.committee) {
            return [];
        }
        const ids = new Set(grueneSherpaManagedIds(this.committee));
        return (this.committee.getManagers() ?? []).filter(user => user && ids.has(user.id));
    }

    public get managedNames(): string {
        return this.managedUsers.map(user => user.short_name).join(`, `);
    }

    public get roleNames(): string {
        return this.roles.map(role => grueneEntryName(this.catalog, role)).join(`, `);
    }

    /** Same right as for changing the admins (committee.update, manager_ids). */
    public get canSync(): boolean {
        if (!this.committee || this.available === false) {
            return false;
        }
        if (this.operator.isOrgaManager) {
            return true;
        }
        if (this.restrictSameLevel) {
            const parentId = this.committee.parent_id;
            return !!parentId && this.operator.hasCommitteePermissions(parentId, CML.can_manage);
        }
        return this.operator.hasCommitteePermissions(this.committee.id, CML.can_manage);
    }

    public ngOnInit(): void {
        this.subscriptions.push(
            this.orgaSettings.get(`restrict_editing_same_level_committee_admins`).subscribe(restricted => {
                this.restrictSameLevel = !!restricted;
                this.cd.markForCheck();
            })
        );
    }

    public ngOnChanges(): void {
        if (this.committee && this.visible && !this.catalogRequested) {
            this.catalogRequested = true;
            this.loadCatalog();
        }
    }

    public async syncNow(): Promise<void> {
        if (!this.canSync || this.busy) {
            return;
        }
        this.busy = true;
        this.cd.markForCheck();
        try {
            const results = await this.sherpaCommittee.syncAction(this.committee.id).resolve();
            const result = results?.[0];
            const numbers = result
                ? GRUENE_SHERPA_COMMITTEE_RESULT_LABELS.filter(([key]) => key !== `members` && result[key])
                      .map(([key, label]) => `${this.translate.instant(label)}: ${result[key]}`)
                      .join(`, `)
                : ``;
            const message = this.translate.instant(`The committee admins have been synchronized.`);
            this.matSnackBar.open(numbers ? `${message} ${numbers}` : message, `Ok`, { duration: 5000 });
        } catch (e) {
            this.raiseError(e);
        } finally {
            this.busy = false;
            this.cd.markForCheck();
        }
    }

    private async loadCatalog(): Promise<void> {
        try {
            const result = await this.presenter.committee(this.committee.id, [], true);
            this.available = result.available;
            this.catalog = result.roles ?? [];
        } catch {
            // Without the catalog the keys of the roles are shown.
        }
        this.cd.markForCheck();
    }
}
