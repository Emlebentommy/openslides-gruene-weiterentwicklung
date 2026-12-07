-- REMOVE SECTION --

-- RENAME SECTION --

-- ADD SECTION --
ALTER TABLE projector_t
    ADD COLUMN gruene_interactive boolean
        CONSTRAINT default_projector_gruene_interactive DEFAULT False,
    ADD COLUMN gruene_interactive_reset boolean
        CONSTRAINT default_projector_gruene_interactive_reset DEFAULT False;

comment on column projector_t.gruene_interactive is 'Viewers can zoom and scroll the content in their own view of this projector.';
comment on column projector_t.gruene_interactive_reset is 'Resets the own view of the viewers (zoom and scroll) on every new projection.';

-- EDIT SECTION --

-- VIEWS UPDATE SECTION --
DROP VIEW IF EXISTS "projector";

CREATE VIEW "projector" AS SELECT *,
(select array_agg(pt.id ORDER BY pt.id) from projection_t pt where pt.current_projector_id = p.id) as current_projection_ids,
(select array_agg(pt.id ORDER BY pt.id) from projection_t pt where pt.preview_projector_id = p.id) as preview_projection_ids,
(select array_agg(pt.id ORDER BY pt.id) from projection_t pt where pt.history_projector_id = p.id) as history_projection_ids,
(select m.id from meeting_t m where m.reference_projector_id = p.id) as used_as_reference_projector_meeting_id
FROM projector_t p;

