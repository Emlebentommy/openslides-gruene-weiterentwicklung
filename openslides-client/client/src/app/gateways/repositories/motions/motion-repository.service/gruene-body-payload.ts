import { Motion } from '@app/domain/models/motions/motion';

export type GrueneBodyFields = Pick<Motion, `gruene_body_name` | `gruene_body_resolution_date` | `gruene_body_contact`>;

/**
 * GRUENE (Wunsch 2): The body fields for the create payload of a motion or an
 * amendment. They are only sent if a body submits the motion.
 */
export function grueneBodyPayload(
    partialMotion: Partial<GrueneBodyFields> | null | undefined
): Partial<GrueneBodyFields> {
    if (!partialMotion?.gruene_body_name?.trim()) {
        return {};
    }
    return {
        gruene_body_name: partialMotion.gruene_body_name,
        gruene_body_resolution_date: partialMotion.gruene_body_resolution_date,
        gruene_body_contact: partialMotion.gruene_body_contact
    };
}
