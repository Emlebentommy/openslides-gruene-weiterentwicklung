-- REMOVE SECTION --

-- RENAME SECTION --

-- ADD SECTION --
ALTER TABLE motion_t
ADD COLUMN gruene_body_name varchar(256),
ADD COLUMN gruene_body_resolution_date timestamptz,
ADD COLUMN gruene_body_contact text;


-- EDIT SECTION --

-- VIEWS UPDATE SECTION --
DROP VIEW IF EXISTS "motion";

CREATE VIEW "motion" AS SELECT
    *,
    (
        SELECT array_agg(mt.id ORDER BY mt.id) FROM motion_t AS mt
        WHERE mt.lead_motion_id = m.id
    ) AS amendment_ids,
    (
        SELECT array_agg(mt.id ORDER BY mt.id) FROM motion_t AS mt
        WHERE mt.sort_parent_id = m.id
    ) AS sort_child_ids,
    (
        SELECT array_agg(mt.id ORDER BY mt.id) FROM motion_t AS mt
        WHERE mt.origin_id = m.id
    ) AS derived_motion_ids,
    (
        SELECT array_agg(n.all_origin_id ORDER BY n.all_origin_id)
        FROM nm_motion_all_derived_motion_ids_motion_t AS n
        WHERE n.all_derived_motion_id = m.id
    ) AS all_origin_ids,
    (
        SELECT
            array_agg(n.all_derived_motion_id ORDER BY n.all_derived_motion_id)
        FROM nm_motion_all_derived_motion_ids_motion_t AS n
        WHERE n.all_origin_id = m.id
    ) AS all_derived_motion_ids,
    (
        SELECT array_cat((
            SELECT
                array_agg(
                    n.identical_motion_id_1 ORDER BY n.identical_motion_id_1
                )
            FROM nm_motion_identical_motion_ids_motion_t AS n
            WHERE n.identical_motion_id_2 = m.id
        ),
        (
            SELECT
                array_agg(
                    n.identical_motion_id_2 ORDER BY n.identical_motion_id_2
                )
            FROM nm_motion_identical_motion_ids_motion_t AS n
            WHERE n.identical_motion_id_1 = m.id
        ))
    ) AS identical_motion_ids,
    (
        SELECT
            array_agg(
                g.state_extension_reference_id
                ORDER BY g.state_extension_reference_id
            )
        FROM gm_motion_state_extension_reference_ids_t AS g
        WHERE g.motion_id = m.id
    ) AS state_extension_reference_ids,
    (
        SELECT array_agg(g.motion_id ORDER BY g.motion_id)
        FROM gm_motion_state_extension_reference_ids_t AS g
        WHERE g.state_extension_reference_id_motion_id = m.id
    ) AS referenced_in_motion_state_extension_ids,
    (
        SELECT
            array_agg(
                g.recommendation_extension_reference_id
                ORDER BY g.recommendation_extension_reference_id
            )
        FROM gm_motion_recommendation_extension_reference_ids_t AS g
        WHERE g.motion_id = m.id
    ) AS recommendation_extension_reference_ids,
    (
        SELECT array_agg(g.motion_id ORDER BY g.motion_id)
        FROM gm_motion_recommendation_extension_reference_ids_t AS g
        WHERE g.recommendation_extension_reference_id_motion_id = m.id
    ) AS referenced_in_motion_recommendation_extension_ids,
    (
        SELECT array_agg(ms.id ORDER BY ms.id) FROM motion_submitter_t AS ms
        WHERE ms.motion_id = m.id
    ) AS submitter_ids,
    (
        SELECT array_agg(ms.id ORDER BY ms.id) FROM motion_supporter_t AS ms
        WHERE ms.motion_id = m.id
    ) AS supporter_ids,
    (
        SELECT array_agg(me.id ORDER BY me.id) FROM motion_editor_t AS me
        WHERE me.motion_id = m.id
    ) AS editor_ids,
    (
        SELECT array_agg(mw.id ORDER BY mw.id)
        FROM motion_working_group_speaker_t AS mw
        WHERE mw.motion_id = m.id
    ) AS working_group_speaker_ids,
    (
        SELECT array_agg(p.id ORDER BY p.id) FROM poll_t AS p
        WHERE p.content_object_id_motion_id = m.id
    ) AS poll_ids,
    (
        SELECT array_agg(o.id ORDER BY o.id) FROM option_t AS o
        WHERE o.content_object_id_motion_id = m.id
    ) AS option_ids,
    (
        SELECT array_agg(mc.id ORDER BY mc.id)
        FROM motion_change_recommendation_t AS mc
        WHERE mc.motion_id = m.id
    ) AS change_recommendation_ids,
    (
        SELECT array_agg(mc.id ORDER BY mc.id) FROM motion_comment_t AS mc
        WHERE mc.motion_id = m.id
    ) AS comment_ids,
    (
        SELECT a.id FROM agenda_item_t AS a
        WHERE a.content_object_id_motion_id = m.id
    ) AS agenda_item_id,
    (
        SELECT l.id FROM list_of_speakers_t AS l
        WHERE l.content_object_id_motion_id = m.id
    ) AS list_of_speakers_id,
    (
        SELECT array_agg(g.tag_id ORDER BY g.tag_id)
        FROM gm_tag_tagged_ids_t AS g
        WHERE g.tagged_id_motion_id = m.id
    ) AS tag_ids,
    (
        SELECT array_agg(g.meeting_mediafile_id ORDER BY g.meeting_mediafile_id)
        FROM gm_meeting_mediafile_attachment_ids_t AS g
        WHERE g.attachment_id_motion_id = m.id
    ) AS attachment_meeting_mediafile_ids,
    (
        SELECT array_agg(p.id ORDER BY p.id) FROM projection_t AS p
        WHERE p.content_object_id_motion_id = m.id
    ) AS projection_ids,
    (
        SELECT array_agg(p.id ORDER BY p.id) FROM personal_note_t AS p
        WHERE p.content_object_id_motion_id = m.id
    ) AS personal_note_ids,
    (
        SELECT array_agg(h.id ORDER BY h.id) FROM history_entry_t AS h
        WHERE h.model_id_motion_id = m.id
    ) AS history_entry_ids
FROM motion_t AS m;
