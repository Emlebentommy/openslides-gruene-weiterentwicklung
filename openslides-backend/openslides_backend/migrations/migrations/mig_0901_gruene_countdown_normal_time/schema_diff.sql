-- REMOVE SECTION --

-- RENAME SECTION --

-- ADD SECTION --
ALTER TABLE projector_countdown_t
ADD COLUMN gruene_normal_default_time integer;


-- EDIT SECTION --

-- VIEWS UPDATE SECTION --
DROP VIEW IF EXISTS "projector_countdown";

CREATE VIEW "projector_countdown" AS SELECT
    *,
    (
        SELECT array_agg(pt.id ORDER BY pt.id) FROM projection_t AS pt
        WHERE pt.content_object_id_projector_countdown_id = p.id
    ) AS projection_ids,
    (
        SELECT m.id FROM meeting_t AS m
        WHERE m.list_of_speakers_countdown_id = p.id
    ) AS used_as_list_of_speakers_countdown_meeting_id,
    (
        SELECT m.id FROM meeting_t AS m
        WHERE m.poll_countdown_id = p.id)
        AS used_as_poll_countdown_meeting_id
FROM projector_countdown_t AS p;
