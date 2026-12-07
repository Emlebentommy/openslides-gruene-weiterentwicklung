// GRUENE: Antrag Gegenüberstellung (Wunsch 11)
import { Id } from '@app/domain/definitions/key-types';
import {
    isMultiProjectionBuildDescriptor,
    MultiProjectionBuildDescriptor,
    ProjectionBuildDescriptor
} from '@app/site/pages/meetings/view-models/projection-build-descriptor';

/**
 * Option of a projection of a motion: the id of a second motion of the meeting. The projector
 * shows both side by side, see
 * openslides-projector-service/pkg/projector/slide/gruene_motion_comparison.go.
 */
export const GRUENE_COMPARE_OPTION = `gruene_compare_motion_id`;

/**
 * The id of the motion of a content object id like `motion/5`, or null for other content.
 */
export function grueneMotionId(contentObjectId: string): Id | null {
    const match = /^motion\/(\d+)$/.exec(contentObjectId || ``);
    return match ? +match[1] : null;
}

/**
 * Whether the projection dialog offers the comparison: only for the projection of a single motion,
 * not as an overlay.
 */
export function grueneCanCompare(
    descriptor: ProjectionBuildDescriptor | MultiProjectionBuildDescriptor | null
): boolean {
    if (!descriptor || isMultiProjectionBuildDescriptor(descriptor)) {
        return false;
    }
    return !descriptor.stable && !descriptor.type && grueneMotionId(descriptor.content_object_id) !== null;
}

/**
 * The id of the compared motion in the options of a projection, or null.
 */
export function grueneCompareMotionId(options: Record<string, any> | null | undefined): Id | null {
    const id = options?.[GRUENE_COMPARE_OPTION];
    return Number.isInteger(id) && id > 0 ? id : null;
}

/**
 * Returns a copy of the options of a projection with the compared motion, or without one.
 */
export function grueneCompareOptions(options: Record<string, any>, compareMotionId: Id | null): Record<string, any> {
    const result = { ...options };
    delete result[GRUENE_COMPARE_OPTION];
    if (compareMotionId) {
        result[GRUENE_COMPARE_OPTION] = compareMotionId;
    }
    return result;
}

/**
 * Fields of the motions to choose from, as in getMotionListMinimalSubscriptionConfig.
 */
export const GRUENE_COMPARE_MOTION_FIELDS = [`title`, `meeting_id`, `sequential_number`, `number`];

/**
 * What the dialog needs of a motion to choose from.
 */
export interface GrueneComparableMotion {
    id: Id;
    meeting_id: Id;
    sequential_number: number;
    getTitle: () => string;
    getListTitle: () => string;
}

/**
 * The motions to compare the projected motion with: the other motions of the meeting.
 */
export function grueneCompareCandidates(
    motions: GrueneComparableMotion[],
    meetingId: Id,
    motionId: Id | null
): GrueneComparableMotion[] {
    return motions.filter(
        motion => motion.meeting_id === meetingId && motion.id !== motionId && !!motion.sequential_number
    );
}

/**
 * Sorts motions like A2 before A10.
 */
export function grueneCompareSort(a: { getTitle: () => string }, b: { getTitle: () => string }): number {
    return (a.getTitle() || ``).localeCompare(b.getTitle() || ``, undefined, { numeric: true });
}
