// GRUENE: Gegenüberstellung im Autopilot (Änderungswunsch Ä1)

/**
 * The name of the subscription of the autopilot for the second motion of a projected comparison.
 */
export const GRUENE_AUTOPILOT_COMPARE_SUBSCRIPTION = `gruene_autopilot_compare_motion`;

/**
 * The side of a projected comparison that a click hit, or null if the click hit no column of a
 * comparison. `path` is the composed path of the click event, so it also contains the elements
 * inside the shadow root of the projector. The columns come from
 * openslides-projector-service/templates/slides/gruene_motion_comparison.html.
 */
export function grueneComparisonSideOf(path: readonly EventTarget[]): `left` | `right` | null {
    for (const target of path) {
        const element = target as Partial<HTMLElement>;
        if (element?.classList?.contains(`gruene-comparison-column`)) {
            const side = element.dataset?.[`side`];
            return side === `left` || side === `right` ? side : null;
        }
    }
    return null;
}
