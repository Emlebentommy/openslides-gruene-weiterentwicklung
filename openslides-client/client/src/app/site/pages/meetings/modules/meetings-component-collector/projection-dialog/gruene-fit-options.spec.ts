// GRUENE: Projektor für Projektion optimieren (Wunsch 12)
import {
    GRUENE_FIT_BASE_OPTION,
    GRUENE_FIT_OPTION,
    grueneCanFit,
    grueneFitOptions,
    grueneLoadFitChoice,
    grueneSaveFitChoice
} from './gruene-fit-options';

describe(`gruene-fit-options`, () => {
    const getDialogTitle = (): string => `Title`;

    describe(`grueneCanFit`, () => {
        it(`offers fitting for motions, topics, elections, agenda and lists of speakers`, () => {
            for (const content_object_id of [`motion/1`, `topic/2`, `assignment/3`, `list_of_speakers/4`]) {
                expect(grueneCanFit({ content_object_id, projectionDefault: null, getDialogTitle }))
                    .withContext(content_object_id)
                    .toBeTrue();
            }
            for (const type of [`agenda_item_list`, `current_los`]) {
                expect(grueneCanFit({ content_object_id: `meeting/1`, type, projectionDefault: null, getDialogTitle }))
                    .withContext(type)
                    .toBeTrue();
            }
        });

        it(`does not offer fitting for overlays and other slides`, () => {
            expect(
                grueneCanFit({
                    content_object_id: `meeting/1`,
                    type: `current_los`,
                    stable: true,
                    projectionDefault: null,
                    getDialogTitle
                })
            ).toBeFalse();
            expect(
                grueneCanFit({ content_object_id: `meeting_mediafile/5`, projectionDefault: null, getDialogTitle })
            ).toBeFalse();
            expect(
                grueneCanFit({
                    content_object_id: `meeting/1`,
                    type: `wifi_access_data`,
                    projectionDefault: null,
                    getDialogTitle
                })
            ).toBeFalse();
            expect(grueneCanFit(null)).toBeFalse();
        });

        it(`offers fitting for several elements only if all can be fitted`, () => {
            expect(
                grueneCanFit({ content_object_ids: [`motion/1`, `motion/2`], projectionDefault: null, getDialogTitle })
            ).toBeTrue();
            expect(
                grueneCanFit({
                    content_object_ids: [`motion/1`, `meeting_mediafile/2`],
                    projectionDefault: null,
                    getDialogTitle
                })
            ).toBeFalse();
            expect(grueneCanFit({ content_object_ids: [], projectionDefault: null, getDialogTitle })).toBeFalse();
        });
    });

    describe(`grueneFitOptions`, () => {
        it(`adds the zoom of each projector`, () => {
            const options = { mode: `diff` };
            const result = grueneFitOptions(options, true, [{ id: 1, scale: 2 }, { id: 3, scale: -1 }, { id: 4 }]);
            expect(result).toEqual({
                mode: `diff`,
                [GRUENE_FIT_OPTION]: true,
                [GRUENE_FIT_BASE_OPTION]: { 1: 2, 3: -1, 4: 0 }
            });
            expect(options).toEqual({ mode: `diff` });
        });

        it(`switches fitting off`, () => {
            const options = { mode: `diff`, [GRUENE_FIT_OPTION]: true, [GRUENE_FIT_BASE_OPTION]: { 1: 2 } };
            expect(grueneFitOptions(options, false, [{ id: 1, scale: 2 }])).toEqual({
                mode: `diff`,
                [GRUENE_FIT_OPTION]: false
            });
        });
    });

    describe(`last choice`, () => {
        afterEach(() => localStorage.removeItem(`gruene_projection_fit`));

        it(`is remembered`, () => {
            expect(grueneLoadFitChoice()).toBeFalse();
            grueneSaveFitChoice(true);
            expect(grueneLoadFitChoice()).toBeTrue();
            grueneSaveFitChoice(false);
            expect(grueneLoadFitChoice()).toBeFalse();
        });
    });
});
