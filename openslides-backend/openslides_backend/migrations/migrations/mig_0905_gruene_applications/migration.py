from openslides_backend.migrations.base import BaseMigration


class Migration(BaseMigration):
    """
    GRUENE (Wunsch 1, Bewerbungen direkt in OpenSlides): Introduces the
    settings meeting/gruene_applications_enabled,
    meeting/gruene_application_fields and
    meeting/gruene_notify_admins_new_application, the application of a
    candidate (assignment_candidate/gruene_application*) and the link of the
    uploaded files to the application
    (meeting_mediafile/gruene_application_candidate_id and
    meeting_mediafile/gruene_application_field). Applications are off in
    existing meetings and existing candidates have none.

    Migrations of the Gruene fork use the reserved range 0900-0999, so that
    upstream migrations (0104 and following) never collide with them.
    """

    ORIGIN_COLLECTIONS = ["meeting", "assignment_candidate", "meeting_mediafile"]
