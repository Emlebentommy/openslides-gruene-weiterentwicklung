// GRUENE: Teilnehmende über den GrünesNetz-Namen hinzufügen (Wunsch 4)
import {
    ChangeDetectionStrategy,
    ChangeDetectorRef,
    Component,
    EventEmitter,
    inject,
    Input,
    Output
} from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { Id } from '@app/domain/definitions/key-types';
import {
    GrueneSherpaMember,
    GrueneSherpaMemberAccount,
    GrueneSherpaMemberLookup
} from '@app/gateways/presenter/gruene-sherpa-presenter.service';
import {
    GrueneSherpaAccountResult,
    GrueneSherpaMemberService
} from '@app/gateways/repositories/gruene-sherpa/gruene-sherpa-member.service';
import { TranslatePipe } from '@ngx-translate/core';

import { grueneMemberName } from '../gruene-netz-name-lookup';

/**
 * The member found by GrünesNetz name, in the step "Choice" of the wizard
 * "New participant". "Select" creates the account if it is missing and hands
 * it to the wizard. The account comes into the meeting with the last step.
 */
@Component({
    selector: `os-gruene-sherpa-member-card`,
    templateUrl: `./gruene-sherpa-member-card.component.html`,
    styleUrls: [`./gruene-sherpa-member-card.component.scss`],
    changeDetection: ChangeDetectionStrategy.OnPush,
    imports: [MatButtonModule, TranslatePipe]
})
export class GrueneSherpaMemberCardComponent {
    @Input({ required: true })
    public lookup!: GrueneSherpaMemberLookup;

    @Input({ required: true })
    public meetingId!: Id;

    @Output()
    public readonly accountSelected = new EventEmitter<GrueneSherpaAccountResult>();

    public busy = false;

    private readonly memberService = inject(GrueneSherpaMemberService);
    private readonly cd = inject(ChangeDetectorRef);

    public get member(): GrueneSherpaMember {
        return this.lookup.member!;
    }

    /** The account of the member, if it exists already. */
    public get account(): GrueneSherpaMemberAccount | undefined {
        return this.lookup.user;
    }

    public get name(): string {
        return grueneMemberName(this.member);
    }

    public async select(): Promise<void> {
        if (this.busy) {
            return;
        }
        this.busy = true;
        this.cd.markForCheck();
        try {
            const account = await this.memberService.account(this.meetingId, this.member.gruenes_netz_name);
            if (account) {
                this.accountSelected.emit(account);
            }
        } catch {
            // The error message is shown already.
        } finally {
            this.busy = false;
            this.cd.markForCheck();
        }
    }
}
