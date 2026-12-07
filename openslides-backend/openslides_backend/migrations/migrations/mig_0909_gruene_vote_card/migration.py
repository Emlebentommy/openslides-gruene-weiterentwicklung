from openslides_backend.migrations.base import BaseMigration


class Migration(BaseMigration):
    """
    GRUENE (Wunsch 8, Stimmkarte): Introduces the settings
    meeting/gruene_vote_card_enabled, meeting/gruene_vote_card_gender_quota,
    the groups of delegates and substitutes (meeting/
    gruene_vote_card_delegate_group_ids and
    meeting/gruene_vote_card_substitute_group_ids with their counterparts in
    group) and structure_level/gruene_delegate_seats. The vote card is off in
    existing meetings.

    Migrations of the Gruene fork use the reserved range 0900-0999, so that
    upstream migrations (0104 and following) never collide with them.
    """

    ORIGIN_COLLECTIONS = ["meeting", "group", "structure_level"]
