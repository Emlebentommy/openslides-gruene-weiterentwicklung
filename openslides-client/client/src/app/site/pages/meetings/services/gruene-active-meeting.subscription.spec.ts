// GRUENE: Gegenüberstellung (Änderungswunsch Ä2)
import { getActiveMeetingSubscriptionConfig } from './active-meeting.subscription';

describe(`active meeting subscription (GRUENE)`, () => {
    it(`loads the options of the current projections of all projectors`, () => {
        // The motion list, the motion and the agenda mark the second motion of a comparison by the
        // projection option gruene_compare_motion_id. They have no projector subscription of their own.
        const config = getActiveMeetingSubscriptionConfig(1);
        const projectors = config.modelRequest.follow.find((follow: any) => follow.idField === `projector_ids`);
        const projections = projectors.follow.find((follow: any) => follow.idField === `current_projection_ids`);
        expect(projections.fieldset).toEqual(jasmine.arrayContaining([`content_object_id`, `options`]));
    });
});
