// GRUENE: Gremienadmins aus Sherpa-Rollen (Wunsch 6)
//
// Logic of the committee form and the detail view without Angular, so that it
// can be tested alone.
import { Id } from '@app/domain/definitions/key-types';
import { Committee } from '@app/domain/models/comittees/committee';
import type {
    GrueneSherpaCommitteePerson,
    GrueneSherpaCommitteeSyncResult
} from '@app/gateways/presenter/gruene-sherpa-presenter.service';

/** Limit of the backend (gruene_sherpa_committee/plan.py). */
export const GRUENE_SHERPA_MAX_MANAGER_ROLES = 50;

/** Persons that the form lists at most. */
export const GRUENE_SHERPA_MAX_SHOWN_PERSONS = 30;

export const GRUENE_SHERPA_COMMITTEE_STATUS_LABELS: Record<GrueneSherpaCommitteePerson[`status`], string> = {
    admin: `already admin`,
    added: `becomes admin`,
    created: `new account, becomes admin`
};

/** The numbers of a synchronization with their labels, in this order. */
export const GRUENE_SHERPA_COMMITTEE_RESULT_LABELS: [keyof GrueneSherpaCommitteeSyncResult, string][] = [
    [`members`, `Members found`],
    [`created`, `New accounts`],
    [`added`, `New committee admins`],
    [`removed`, `No longer committee admins`],
    [`unchanged`, `Unchanged`]
];

/** The roles without duplicates, in the order of the input. */
export function grueneUniqueRoles(roles: string[] | null | undefined): string[] {
    return [...new Set(roles ?? [])];
}

/** True if both lists contain the same roles, ignoring order and duplicates. */
export function grueneSameRoles(a: string[] | null | undefined, b: string[] | null | undefined): boolean {
    const x = grueneUniqueRoles(a).sort();
    const y = grueneUniqueRoles(b).sort();
    return x.length === y.length && x.every((role, index) => role === y[index]);
}

export interface GrueneSherpaCommitteeSaveState {
    /** Sherpa is connected and the user may use the presenter. */
    available: boolean;
    /** The user may change the admins of the committee. */
    canEditManagers: boolean;
    /** The roles in the form. */
    roles: string[] | null | undefined;
    /** The stored roles and admins set through Sherpa. */
    storedRoles: string[] | null | undefined;
    storedManagedIds: Id[] | null | undefined;
}

/**
 * The roles to send with the synchronization after saving the committee form,
 * or null for no synchronization. Saving synchronizes whenever the committee
 * has or had roles, so that the admins match the form right away. For example,
 * an admin with one of the roles who was removed by hand comes back at once
 * and not only with the next scheduled synchronization.
 */
export function grueneSyncRolesOnSave(state: GrueneSherpaCommitteeSaveState): string[] | null {
    if (!state.available || !state.canEditManagers) {
        return null;
    }
    const roles = grueneUniqueRoles(state.roles);
    if (roles.length || state.storedRoles?.length || state.storedManagedIds?.length) {
        return roles;
    }
    return null;
}

/** The admins of the committee that the synchronization has set. */
export function grueneSherpaManagedIds(committee: Pick<Committee, `manager_ids` | `gruene_sherpa_manager_ids`>): Id[] {
    const managers = new Set(committee.manager_ids ?? []);
    return (committee.gruene_sherpa_manager_ids ?? []).filter(id => managers.has(id));
}

/** The fields of a committee that the edit form shows. */
const GRUENE_COMMITTEE_FORM_FIELDS: (keyof Committee)[] = [
    `name`,
    `description`,
    `organization_tag_ids`,
    `manager_ids`,
    `forward_to_committee_ids`,
    `receive_forwardings_from_committee_ids`,
    `external_id`,
    `parent_id`,
    `gruene_sherpa_manager_roles`
];

/**
 * The values of a committee that the edit form shows. The form is filled again
 * only when they change, not when only the time of the last synchronization
 * changes (every 15 minutes), so that unsaved entries are kept.
 */
export function grueneCommitteeFormSignature(committee: Partial<Committee>, managerIds: Id[]): string {
    return JSON.stringify([GRUENE_COMMITTEE_FORM_FIELDS.map(field => committee[field] ?? null), managerIds]);
}
