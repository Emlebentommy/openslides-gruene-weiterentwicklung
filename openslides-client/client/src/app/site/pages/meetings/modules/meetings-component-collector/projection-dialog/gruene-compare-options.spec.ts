// GRUENE: Antrag Gegenüberstellung (Wunsch 11)
import {
    GRUENE_COMPARE_OPTION,
    grueneCanCompare,
    GrueneComparableMotion,
    grueneCompareCandidates,
    grueneCompareMotionId,
    grueneCompareOptions,
    grueneCompareSort,
    grueneMotionId
} from './gruene-compare-options';

describe(`gruene-compare-options`, () => {
    const getDialogTitle = (): string => `Title`;

    describe(`grueneMotionId`, () => {
        it(`returns the id of a motion`, () => {
            expect(grueneMotionId(`motion/12`)).toBe(12);
        });

        it(`returns null for other content`, () => {
            for (const id of [`motion_block/1`, `topic/2`, `motion/`, `motion/1/2`, ``]) {
                expect(grueneMotionId(id)).withContext(id).toBeNull();
            }
        });
    });

    describe(`grueneCanCompare`, () => {
        it(`offers the comparison for a motion`, () => {
            expect(
                grueneCanCompare({ content_object_id: `motion/1`, projectionDefault: null, getDialogTitle })
            ).toBeTrue();
        });

        it(`does not offer the comparison for other projections`, () => {
            expect(grueneCanCompare(null)).toBeFalse();
            expect(
                grueneCanCompare({ content_object_id: `topic/1`, projectionDefault: null, getDialogTitle })
            ).toBeFalse();
            expect(
                grueneCanCompare({
                    content_object_id: `motion/1`,
                    stable: true,
                    projectionDefault: null,
                    getDialogTitle
                })
            ).toBeFalse();
            expect(
                grueneCanCompare({
                    content_object_id: `motion/1`,
                    type: `motion_poll`,
                    projectionDefault: null,
                    getDialogTitle
                })
            ).toBeFalse();
            expect(
                grueneCanCompare({
                    content_object_ids: [`motion/1`, `motion/2`],
                    projectionDefault: null,
                    getDialogTitle
                })
            ).toBeFalse();
        });
    });

    describe(`grueneCompareMotionId`, () => {
        it(`reads the compared motion`, () => {
            expect(grueneCompareMotionId({ mode: `diff`, [GRUENE_COMPARE_OPTION]: 7 })).toBe(7);
        });

        it(`ignores missing and invalid values`, () => {
            for (const value of [undefined, null, 0, -3, 1.5, `7`]) {
                expect(grueneCompareMotionId({ [GRUENE_COMPARE_OPTION]: value }))
                    .withContext(`${value}`)
                    .toBeNull();
            }
            expect(grueneCompareMotionId(null)).toBeNull();
        });
    });

    describe(`grueneCompareOptions`, () => {
        it(`adds the compared motion and keeps the other options`, () => {
            const options = { mode: `diff` };
            expect(grueneCompareOptions(options, 7)).toEqual({ mode: `diff`, [GRUENE_COMPARE_OPTION]: 7 });
            expect(options).toEqual({ mode: `diff` });
        });

        it(`removes the compared motion without a choice`, () => {
            expect(grueneCompareOptions({ mode: `diff`, [GRUENE_COMPARE_OPTION]: 7 }, null)).toEqual({ mode: `diff` });
        });
    });

    describe(`grueneCompareCandidates`, () => {
        it(`offers the other motions of the meeting`, () => {
            const motion = (id: number, meeting_id: number, sequential_number: number): GrueneComparableMotion => ({
                id,
                meeting_id,
                sequential_number,
                getTitle: (): string => `${id}`,
                getListTitle: (): string => `${id}`
            });
            const motions = [motion(1, 1, 1), motion(2, 1, 2), motion(3, 2, 1), motion(4, 1, 0)];
            expect(grueneCompareCandidates(motions, 1, 1).map(m => m.id)).toEqual([2]);
            expect(grueneCompareCandidates(motions, 1, null).map(m => m.id)).toEqual([1, 2]);
        });
    });

    describe(`grueneCompareSort`, () => {
        it(`sorts numbers of motions naturally`, () => {
            const motions = [`A10: Zehn`, `A2: Zwei`, `A1: Eins`].map(title => ({ getTitle: (): string => title }));
            expect(motions.sort(grueneCompareSort).map(motion => motion.getTitle())).toEqual([
                `A1: Eins`,
                `A2: Zwei`,
                `A10: Zehn`
            ]);
        });
    });
});
