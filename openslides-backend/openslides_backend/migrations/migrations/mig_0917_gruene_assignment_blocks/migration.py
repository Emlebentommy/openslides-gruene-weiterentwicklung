from openslides_backend.migrations.base import BaseMigration


class Migration(BaseMigration):
    """
    GRUENE (Weiterentwicklungen III, 1, Wahlblöcke): Introduces the collection
    gruene_assignment_block with its relations meeting/gruene_assignment_block_ids
    and assignment/gruene_assignment_block_id, and
    assignment/gruene_assignment_block_weight (the position of an election in
    its block). Existing meetings have no blocks.
    """

    ORIGIN_COLLECTIONS = ["meeting", "assignment"]
