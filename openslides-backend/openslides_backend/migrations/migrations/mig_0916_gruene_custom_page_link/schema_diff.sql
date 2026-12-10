-- REMOVE SECTION --

-- RENAME SECTION --

-- ADD SECTION --
ALTER TABLE gruene_custom_page_t
    ADD COLUMN external_url varchar(2000);

comment on column gruene_custom_page_t.external_url is 'If set, the page is a link to this address (http or https). The menu entry opens it in a new tab, the content is not shown.';

-- EDIT SECTION --

-- VIEWS UPDATE SECTION --
DROP VIEW IF EXISTS "gruene_custom_page";

CREATE VIEW "gruene_custom_page" AS SELECT *,
(select array_agg(n.group_id ORDER BY n.group_id) from nm_group_gruene_custom_page_ids_gruene_custom_page_t n where n.gruene_custom_page_id = g.id) as group_ids,
(select array_agg(n.meeting_mediafile_id ORDER BY n.meeting_mediafile_id) from nm_gruene_custom_page_meeting_mediafile_ids_meeting_mediafile_t n where n.gruene_custom_page_id = g.id) as meeting_mediafile_ids
FROM gruene_custom_page_t g;

comment on column "gruene_custom_page".group_ids is 'The groups that can see the page. Empty means everybody who can see the meeting.';
comment on column "gruene_custom_page".meeting_mediafile_ids is 'The files shown on the page. The backend sets them from content.';
