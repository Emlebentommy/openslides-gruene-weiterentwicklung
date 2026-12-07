// GRUENE: Projektor für Projektion optimieren (Wunsch 12)
import { Id } from '@app/domain/definitions/key-types';
import {
    isMultiProjectionBuildDescriptor,
    MultiProjectionBuildDescriptor,
    ProjectionBuildDescriptor
} from '@app/site/pages/meetings/view-models/projection-build-descriptor';

/**
 * Option of a projection: The projector sets the largest zoom at which the whole
 * content fits on it (openslides-projector-service/web/src/projector/gruene_fit.js).
 */
export const GRUENE_FIT_OPTION = `gruene_fit`;

/**
 * Option of a projection: The zoom of each projector at the time of projecting.
 * The zoom buttons of a projector change the fitted zoom by the difference to it.
 */
export const GRUENE_FIT_BASE_OPTION = `gruene_fit_base`;

/**
 * Projection types the projector can fit. Keep in sync with grueneFitSlideTypes in
 * openslides-projector-service/pkg/projector/slide/gruene_fit.go.
 */
export const GRUENE_FIT_SLIDE_TYPES = [
    `agenda_item_list`,
    `assignment`,
    `current_los`,
    `list_of_speakers`,
    `motion`,
    `topic`
];

const GRUENE_FIT_STORAGE_KEY = `gruene_projection_fit`;

interface GrueneFitProjector {
    id: Id;
    scale?: number;
}

function grueneSlideType(contentObjectId: string, type?: string): string {
    return type || contentObjectId.split(`/`)[0];
}

/**
 * Whether the projection dialog offers "Optimize projector for projection".
 * Not for overlays and not for slides the projector cannot fit, e.g. PDF files.
 */
export function grueneCanFit(descriptor: ProjectionBuildDescriptor | MultiProjectionBuildDescriptor | null): boolean {
    if (!descriptor) {
        return false;
    }
    if (isMultiProjectionBuildDescriptor(descriptor)) {
        return (
            !!descriptor.content_object_ids.length &&
            descriptor.content_object_ids.every(id => GRUENE_FIT_SLIDE_TYPES.includes(grueneSlideType(id)))
        );
    }
    return (
        !descriptor.stable &&
        GRUENE_FIT_SLIDE_TYPES.includes(grueneSlideType(descriptor.content_object_id, descriptor.type))
    );
}

/**
 * Returns a copy of the options of a projection, with the zoom of each projector
 * if the projector should fit the zoom.
 */
export function grueneFitOptions(
    options: Record<string, any>,
    fit: boolean,
    projectors: GrueneFitProjector[]
): Record<string, any> {
    const result = { ...options };
    delete result[GRUENE_FIT_BASE_OPTION];
    result[GRUENE_FIT_OPTION] = fit;
    if (fit) {
        result[GRUENE_FIT_BASE_OPTION] = Object.fromEntries(projectors.map(p => [p.id, p.scale || 0]));
    }
    return result;
}

/**
 * The last choice in this browser, so the operator does not have to check the box
 * for every projection.
 */
export function grueneLoadFitChoice(): boolean {
    try {
        return localStorage.getItem(GRUENE_FIT_STORAGE_KEY) === `true`;
    } catch {
        return false;
    }
}

export function grueneSaveFitChoice(fit: boolean): void {
    try {
        localStorage.setItem(GRUENE_FIT_STORAGE_KEY, `${fit}`);
    } catch {
        // Without storage the box is unchecked next time.
    }
}
