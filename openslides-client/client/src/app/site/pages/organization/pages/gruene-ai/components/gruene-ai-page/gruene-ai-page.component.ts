// GRUENE: KI-Schnittstelle (Wunsch 13)
import { ChangeDetectionStrategy, Component, inject } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatCardModule } from '@angular/material/card';
import { MatDialog } from '@angular/material/dialog';
import { MatIconModule } from '@angular/material/icon';
import { MatSlideToggleChange, MatSlideToggleModule } from '@angular/material/slide-toggle';
import { MatTooltipModule } from '@angular/material/tooltip';
import { OML } from '@app/domain/definitions/organization-permission';
import {
    GrueneAiAccessRepositoryService,
    GrueneAiAccessSettings
} from '@app/gateways/repositories/gruene-ai/gruene-ai-access-repository.service';
import { UserRepositoryService } from '@app/gateways/repositories/users';
import { mediumDialogSettings } from '@app/infrastructure/utils/dialog-settings';
import { BaseComponent } from '@app/site/base/base.component';
import { ORGANIZATION_ID } from '@app/site/pages/organization/services/organization.service';
import { OrganizationControllerService } from '@app/site/pages/organization/services/organization-controller.service';
import { OperatorService } from '@app/site/services/operator.service';
import { HeadBarModule } from '@app/ui/modules/head-bar';
import { PromptService } from '@app/ui/modules/prompt-dialog';
import { PipesModule } from '@app/ui/pipes';
import { _, TranslatePipe } from '@ngx-translate/core';
import { combineLatest, firstValueFrom } from 'rxjs';

import {
    grueneAiChangedSettings,
    grueneAiCopyToClipboard,
    grueneAiCreateKey,
    grueneAiEndpoint,
    grueneAiIsExpired,
    grueneAiKeyHash,
    grueneAiKeyHint
} from '../../gruene-ai-logic';
import { ViewGrueneAiAccess } from '../../view-models/view-gruene-ai-access';
import {
    GrueneAiAccessDialogComponent,
    GrueneAiAccessDialogData
} from '../gruene-ai-access-dialog/gruene-ai-access-dialog.component';
import {
    GrueneAiKeyDialogComponent,
    GrueneAiKeyDialogData
} from '../gruene-ai-key-dialog/gruene-ai-key-dialog.component';

interface GrueneAiAccessRow {
    access: ViewGrueneAiAccess;
    person: string;
    expired: boolean;
    /** Why the access does not work, if it does not. */
    problem: string | null;
}

/**
 * The AI interface of the organization: the switch, the address of the MCP
 * endpoint and the AI accesses. Only for superadmins.
 */
@Component({
    selector: `os-gruene-ai-page`,
    templateUrl: `./gruene-ai-page.component.html`,
    styleUrls: [`./gruene-ai-page.component.scss`],
    changeDetection: ChangeDetectionStrategy.Eager,
    imports: [
        HeadBarModule,
        MatButtonModule,
        MatCardModule,
        MatIconModule,
        MatSlideToggleModule,
        MatTooltipModule,
        PipesModule,
        TranslatePipe
    ]
})
export class GrueneAiPageComponent extends BaseComponent {
    public readonly endpoint = grueneAiEndpoint(window.location.origin);

    public enabled = false;
    public rows: GrueneAiAccessRow[] = [];

    private repo = inject(GrueneAiAccessRepositoryService);
    private userRepo = inject(UserRepositoryService);
    private organizationController = inject(OrganizationControllerService);
    private operator = inject(OperatorService);
    private dialog = inject(MatDialog);
    private prompt = inject(PromptService);

    public constructor() {
        super();
        super.setTitle(_(`AI interface`));
        this.subscriptions.push(
            this.organizationController.getViewModelObservable(ORGANIZATION_ID).subscribe(organization => {
                this.enabled = !!organization?.gruene_ai_enabled;
            }),
            combineLatest([
                this.repo.getViewModelListObservable(),
                this.userRepo.getViewModelListObservable()
            ]).subscribe(([accesses]) => {
                this.rows = accesses.map(access => this.toRow(access));
            })
        );
    }

    public async setEnabled(event: MatSlideToggleChange): Promise<void> {
        try {
            await this.organizationController.update({ gruene_ai_enabled: event.checked });
        } catch {
            // OpenSlides already showed the error.
            event.source.checked = !event.checked;
        }
    }

    public async createAccess(): Promise<void> {
        const settings = await this.openAccessDialog({});
        if (!settings) {
            return;
        }
        let key: string;
        let tokenHash: string;
        try {
            key = grueneAiCreateKey();
            tokenHash = await grueneAiKeyHash(key);
        } catch {
            this.raiseError(_(`Keys can only be created on a secure connection (HTTPS).`));
            return;
        }
        try {
            await this.repo.create({ ...settings, token_hash: tokenHash, token_hint: grueneAiKeyHint(key) });
        } catch {
            // OpenSlides already showed the error.
            return;
        }
        this.dialog.open<GrueneAiKeyDialogComponent, GrueneAiKeyDialogData>(GrueneAiKeyDialogComponent, {
            ...mediumDialogSettings,
            disableClose: true,
            data: { name: settings.name, key, endpoint: this.endpoint }
        });
    }

    public async editAccess(access: ViewGrueneAiAccess): Promise<void> {
        const settings = await this.openAccessDialog({ access });
        if (!settings) {
            return;
        }
        const changes = grueneAiChangedSettings(access, settings);
        if (Object.keys(changes).length) {
            try {
                await this.repo.update(access.id, changes);
            } catch {
                // OpenSlides already showed the error.
            }
        }
    }

    public async revokeAccess(access: ViewGrueneAiAccess): Promise<void> {
        const confirmed = await this.prompt.open(
            this.translate.instant(`Are you sure you want to revoke this AI access?`),
            `${access.name}: ${this.translate.instant(`The key stops working immediately. This cannot be undone.`)}`
        );
        if (confirmed) {
            try {
                await this.repo.delete(access.id);
            } catch {
                // OpenSlides already showed the error.
            }
        }
    }

    public async copy(text: string): Promise<void> {
        try {
            await grueneAiCopyToClipboard(text);
            this.matSnackBar.open(this.translate.instant(`Copied to clipboard.`), undefined, { duration: 2000 });
        } catch {
            this.raiseError(_(`Could not copy. Please select the text and copy it.`));
        }
    }

    private async openAccessDialog(data: GrueneAiAccessDialogData): Promise<GrueneAiAccessSettings | undefined> {
        const dialogRef = this.dialog.open<
            GrueneAiAccessDialogComponent,
            GrueneAiAccessDialogData,
            GrueneAiAccessSettings
        >(GrueneAiAccessDialogComponent, { ...mediumDialogSettings, data });
        return firstValueFrom(dialogRef.afterClosed());
    }

    private toRow(access: ViewGrueneAiAccess): GrueneAiAccessRow {
        const user = this.userRepo.getViewModel(access.user_id);
        let person = user ? user.full_name || user.username : `${this.translate.instant(`Account`)} ${access.user_id}`;
        if (access.user_id === this.operator.operatorId) {
            person += ` (${this.translate.instant(`you`)})`;
        }
        const expired = grueneAiIsExpired(access.expires_at);
        let problem: string | null = null;
        if (expired) {
            problem = _(`The key has expired.`);
        } else if (user && user.is_active === false) {
            problem = _(`The account is inactive.`);
        } else if (user && user.organization_management_level !== OML.superadmin) {
            problem = _(`The account is no longer superadmin.`);
        }
        return { access, person, expired, problem };
    }
}
