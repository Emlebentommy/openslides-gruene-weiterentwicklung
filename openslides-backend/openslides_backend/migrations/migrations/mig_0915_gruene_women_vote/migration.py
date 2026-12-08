from openslides_backend.migrations.base import BaseMigration


class Migration(BaseMigration):
    """
    GRUENE (Weiterentwicklungen II, Frauenvotum): Introduces
    poll/gruene_women_vote. Existing polls are no women's votes.
    """

    ORIGIN_COLLECTIONS = ["poll"]
