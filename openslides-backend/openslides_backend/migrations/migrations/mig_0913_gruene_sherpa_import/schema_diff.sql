-- REMOVE SECTION --
ALTER TABLE gruene_sherpa_rule_t DROP COLUMN name CASCADE;
ALTER TABLE gruene_sherpa_rule_t DROP COLUMN conditions CASCADE;

-- RENAME SECTION --

-- ADD SECTION --
ALTER TABLE gruene_sherpa_rule_t
    ADD COLUMN unit varchar(256),
    ADD COLUMN sherpa_group varchar(256);

comment on column gruene_sherpa_rule_t.unit is 'Key of the unit (Gliederung) in the Sherpa catalog.';
comment on column gruene_sherpa_rule_t.sherpa_group is 'Key of a group of the unit in the Sherpa catalog, e.g. "mitglieder" for all members of the unit.';

-- EDIT SECTION --

-- VIEWS UPDATE SECTION --
DROP VIEW IF EXISTS "gruene_sherpa_rule";

CREATE VIEW "gruene_sherpa_rule" AS SELECT *,
(select array_agg(n.group_id ORDER BY n.group_id) from nm_group_gruene_sherpa_rule_ids_gruene_sherpa_rule_t n where n.gruene_sherpa_rule_id = g.id) as group_ids
FROM gruene_sherpa_rule_t g;

comment on column "gruene_sherpa_rule".group_ids is 'The groups that the members get.';
