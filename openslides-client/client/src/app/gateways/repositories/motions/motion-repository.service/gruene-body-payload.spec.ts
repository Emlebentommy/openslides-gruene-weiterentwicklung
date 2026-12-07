// GRUENE (Wunsch 2): Tests für die Gremiumsfelder beim Anlegen eines Antrags.
import { grueneBodyPayload } from './gruene-body-payload';

describe(`grueneBodyPayload`, () => {
    it(`sends nothing for a natural person`, () => {
        expect(grueneBodyPayload({})).toEqual({});
        expect(grueneBodyPayload(null)).toEqual({});
        expect(
            grueneBodyPayload({
                gruene_body_name: `  `,
                gruene_body_resolution_date: 1764979200,
                gruene_body_contact: `vorstand@example.org`
            })
        ).toEqual({});
    });

    it(`sends the three fields for a body`, () => {
        expect(
            grueneBodyPayload({
                gruene_body_name: `Kreisvorstand`,
                gruene_body_resolution_date: 1764979200,
                gruene_body_contact: `vorstand@example.org`
            })
        ).toEqual({
            gruene_body_name: `Kreisvorstand`,
            gruene_body_resolution_date: 1764979200,
            gruene_body_contact: `vorstand@example.org`
        });
    });
});
