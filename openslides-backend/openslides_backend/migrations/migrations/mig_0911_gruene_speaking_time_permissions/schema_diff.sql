-- REMOVE SECTION --

-- RENAME SECTION --

-- ADD SECTION --

-- EDIT SECTION --
ALTER TYPE enum_group_permissions ADD VALUE 'list_of_speakers.gruene_can_manage_speaking_time';
ALTER TYPE enum_group_permissions ADD VALUE 'list_of_speakers.gruene_can_see_speaking_time';

-- VIEWS UPDATE SECTION --
-- GRUENE: Der Generator legte hier die View "group" neu an, ohne sie vorher zu
-- löschen. Neue Enum-Werte ändern die View nicht, deshalb von Hand entfernt.
