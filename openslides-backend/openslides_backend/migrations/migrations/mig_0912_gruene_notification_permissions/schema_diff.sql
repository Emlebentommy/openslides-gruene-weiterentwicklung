-- REMOVE SECTION --

-- RENAME SECTION --

-- ADD SECTION --

-- EDIT SECTION --
ALTER TYPE enum_group_permissions ADD VALUE 'assignment.gruene_can_receive_notifications';
ALTER TYPE enum_group_permissions ADD VALUE 'motion.gruene_can_receive_notifications';

-- VIEWS UPDATE SECTION --
-- GRUENE: Der Generator legte hier die View "group" neu an, ohne sie vorher zu
-- löschen. Neue Enum-Werte ändern die View nicht, deshalb von Hand entfernt.
