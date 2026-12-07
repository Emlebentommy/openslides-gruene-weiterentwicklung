// GRUENE: Teilnehmende über den GrünesNetz-Namen hinzufügen (Wunsch 4)
import { ChangeDetectionStrategy, Component, inject, Input, OnInit } from '@angular/core';
import { ReactiveFormsModule } from '@angular/forms';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { Id } from '@app/domain/definitions/key-types';
import { Permission } from '@app/domain/definitions/permission';
import { GrueneSherpaPresenterService } from '@app/gateways/presenter/gruene-sherpa-presenter.service';
import { OperatorService } from '@app/site/services/operator.service';
import { TranslatePipe } from '@ngx-translate/core';

import {
    GRUENE_NETZ_NAME_NOT_FOUND,
    GRUENE_NETZ_NAME_UNAVAILABLE,
    GrueneNetzNameLookup
} from '../gruene-netz-name-lookup';

/**
 * The section "GrünesNetz" in the first step of the wizard "New participant",
 * below the personal information and separated by "OR". Shows nothing if
 * Sherpa is not connected or the operator may not manage participants.
 */
@Component({
    selector: `os-gruene-netz-name-field`,
    templateUrl: `./gruene-netz-name-field.component.html`,
    styleUrls: [`./gruene-netz-name-field.component.scss`],
    // The wizard sets the errors of the field, so it is checked with the wizard.
    changeDetection: ChangeDetectionStrategy.Eager,
    imports: [MatFormFieldModule, MatInputModule, ReactiveFormsModule, TranslatePipe]
})
export class GrueneNetzNameFieldComponent implements OnInit {
    @Input({ required: true })
    public lookup!: GrueneNetzNameLookup;

    @Input({ required: true })
    public meetingId!: Id;

    public available = false;

    public readonly notFound = GRUENE_NETZ_NAME_NOT_FOUND;
    public readonly unavailable = GRUENE_NETZ_NAME_UNAVAILABLE;

    private readonly presenter = inject(GrueneSherpaPresenterService);
    private readonly operator = inject(OperatorService);

    public async ngOnInit(): Promise<void> {
        // Without user.can_manage, nobody can be added to the meeting anyway.
        if (!this.operator.hasPerms(Permission.userCanManage)) {
            return;
        }
        try {
            this.available = (await this.presenter.member(this.meetingId)).available;
        } catch {
            this.available = false;
        }
    }
}
