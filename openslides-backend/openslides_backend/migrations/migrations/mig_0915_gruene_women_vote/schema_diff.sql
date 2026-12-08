-- REMOVE SECTION --

-- RENAME SECTION --

-- ADD SECTION --
ALTER TABLE poll_t
    ADD COLUMN gruene_women_vote boolean
        CONSTRAINT default_poll_gruene_women_vote DEFAULT False;

comment on column poll_t.gruene_women_vote is 'If true, only women vote, the vote service rejects the votes of everybody else. What counts is the person who votes, with a delegated vote the person who holds it.';

-- EDIT SECTION --

-- VIEWS UPDATE SECTION --
DROP VIEW IF EXISTS "poll";

CREATE VIEW "poll" AS SELECT *,
(select array_agg(o.id ORDER BY o.id) from option_t o where o.poll_id = p.id) as option_ids,
(select array_agg(n.user_id ORDER BY n.user_id) from nm_poll_voted_ids_user_t n where n.poll_id = p.id) as voted_ids,
(select array_agg(n.group_id ORDER BY n.group_id) from nm_group_poll_ids_poll_t n where n.poll_id = p.id) as entitled_group_ids,
(select array_agg(pt.id ORDER BY pt.id) from projection_t pt where pt.content_object_id_poll_id = p.id) as projection_ids
FROM poll_t p;

