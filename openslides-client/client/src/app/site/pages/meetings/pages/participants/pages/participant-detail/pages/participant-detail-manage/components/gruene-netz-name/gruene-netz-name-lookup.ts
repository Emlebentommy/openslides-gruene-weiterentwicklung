// GRUENE: Teilnehmende über den GrünesNetz-Namen hinzufügen (Wunsch 4)
// Only types from services here: this file is tested without Angular, and
// importing the services would load all of the client. The wizard gets the
// lookup from grueneNetzNameLookup() in gruene-netz-name.ts.
import { FormControl } from '@angular/forms';
import { Id } from '@app/domain/definitions/key-types';
import { GrueneSherpaMember, GrueneSherpaMemberLookup } from '@app/gateways/presenter/gruene-sherpa-presenter.service';

/** Errors of the GrünesNetz name field. */
export const GRUENE_NETZ_NAME_NOT_FOUND = `grueneNotFound`;
export const GRUENE_NETZ_NAME_UNAVAILABLE = `grueneUnavailable`;

/** Looks up a member by GrünesNetz name, see GrueneSherpaPresenterService.member. */
export type GrueneMemberLookupFn = (meetingId: Id, gruenesNetzName: string) => Promise<GrueneSherpaMemberLookup>;

/** The name of a member, or the GrünesNetz name if Sherpa has none. */
export function grueneMemberName(member: GrueneSherpaMember): string {
    const name = [member.first_name, member.last_name]
        .map(part => (part ?? ``).trim())
        .filter(part => !!part)
        .join(` `);
    return name || member.gruenes_netz_name;
}

/**
 * The GrünesNetz part of the wizard "New participant". If a GrünesNetz name
 * is entered, the step "Choice" shows the Sherpa member with this name
 * instead of the accounts found with the personal information.
 */
export class GrueneNetzNameLookup {
    public readonly control = new FormControl<string>(``, { nonNullable: true });

    /** The member found and its account, shown in the step "Choice". */
    public found: GrueneSherpaMemberLookup | null = null;

    public constructor(private readonly memberLookup: GrueneMemberLookupFn) {}

    /**
     * Looks up the member with the entered GrünesNetz name.
     *
     * @returns null if no name is entered: the wizard searches with the
     * personal information as usual. Otherwise whether the member was found;
     * if not, the field shows why.
     */
    public async lookup(meetingId: Id): Promise<boolean | null> {
        this.found = null;
        const name = this.control.value.trim();
        if (!name) {
            return null;
        }
        let result: GrueneSherpaMemberLookup;
        try {
            result = await this.memberLookup(meetingId, name);
        } catch {
            // The error message is shown already.
            return false;
        }
        if (!result.available) {
            this.setError(GRUENE_NETZ_NAME_UNAVAILABLE);
            return false;
        }
        if (!result.found || !result.member) {
            this.setError(GRUENE_NETZ_NAME_NOT_FOUND);
            return false;
        }
        this.found = result;
        return true;
    }

    /**
     * Empties the field once the member is selected. From then on, the wizard
     * goes on as with an account found with the personal information.
     */
    public clear(): void {
        this.control.reset(``, { emitEvent: false });
    }

    private setError(error: string): void {
        this.control.setErrors({ [error]: true });
        this.control.markAsTouched();
    }
}
