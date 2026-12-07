from openslides_backend.migrations.base import BaseMigration


class Migration(BaseMigration):
    """
    GRUENE (Wunsch 3, Teilnehmende über Sherpa-Regeln): Introduces the
    collection gruene_sherpa_rule with its relations
    meeting/gruene_sherpa_rule_ids and group/gruene_sherpa_rule_ids, the
    fields meeting/gruene_sherpa_synced_at and meeting/gruene_sherpa_sync_result
    and the relation meeting_user/gruene_sherpa_group_ids with its reverse
    group/gruene_sherpa_meeting_user_ids. Existing meetings have no rules.

    Migrations of the Gruene fork use the reserved range 0900-0999, so that
    upstream migrations (0104 and following) never collide with them.
    """

    ORIGIN_COLLECTIONS = ["meeting", "group", "meeting_user"]
