"""GRUENE (Wunsch 2): Anträge durch Gremien.

Ein Antrag kann statt von einer natürlichen Person von einem Gremium kommen.
Dann sind der Name des Gremiums, das Datum des Beschlusses und Kontaktdaten für
Rückfragen Pflicht. Die einreichende Person bleibt in submitter_ids und behält
damit ihre Rechte am Antrag.
"""

from datetime import datetime, timezone
from typing import Any

from ....shared.exceptions import ActionException
from ....shared.patterns import fqid_from_collection_and_id
from ...action import Action

GRUENE_BODY_NAME = "gruene_body_name"
GRUENE_BODY_RESOLUTION_DATE = "gruene_body_resolution_date"
GRUENE_BODY_CONTACT = "gruene_body_contact"
GRUENE_BODY_FIELDS = [
    GRUENE_BODY_NAME,
    GRUENE_BODY_RESOLUTION_DATE,
    GRUENE_BODY_CONTACT,
]
GRUENE_BODY_DETAIL_FIELDS = [GRUENE_BODY_RESOLUTION_DATE, GRUENE_BODY_CONTACT]


def gruene_check_body_fields(
    action: Action, instance: dict[str, Any], motion_id: int | None = None
) -> None:
    """
    Checks and normalizes the body fields of a motion.create payload or, with
    motion_id, of a motion.update payload.

    Empty texts count as not set. Without a body name the motion is one of a
    natural person, so the date and the contact are dropped. With a body name
    both are required.
    """
    if not any(field in instance for field in GRUENE_BODY_FIELDS):
        return
    for field in (GRUENE_BODY_NAME, GRUENE_BODY_CONTACT):
        if isinstance(instance.get(field), str):
            instance[field] = instance[field].strip() or None

    current: dict[str, Any] = {}
    if motion_id is not None:
        current = action.datastore.get(
            fqid_from_collection_and_id("motion", motion_id),
            GRUENE_BODY_FIELDS,
            lock_result=False,
        )
    merged = {
        field: instance[field] if field in instance else current.get(field)
        for field in GRUENE_BODY_FIELDS
    }

    if not merged[GRUENE_BODY_NAME]:
        for field in GRUENE_BODY_DETAIL_FIELDS:
            if current.get(field) is not None:
                instance[field] = None
            elif field in instance:
                del instance[field]
        if motion_id is None:
            instance.pop(GRUENE_BODY_NAME, None)
        return

    missing = [
        label
        for field, label in (
            (GRUENE_BODY_RESOLUTION_DATE, "the date of the resolution"),
            (GRUENE_BODY_CONTACT, "contact details for questions"),
        )
        if not merged[field]
    ]
    if missing:
        raise ActionException(f"A motion by a body needs {' and '.join(missing)}.")
    if isinstance(date := instance.get(GRUENE_BODY_RESOLUTION_DATE), int):
        instance[GRUENE_BODY_RESOLUTION_DATE] = datetime.fromtimestamp(
            date, tz=timezone.utc
        )


def gruene_copy_body_to_forwarded(action: Action, instance: dict[str, Any]) -> bool:
    """
    Copies the body fields from the origin motion to a forwarded motion that
    keeps its original submitters. Returns True if the origin motion is one of
    a body. Then the body stays the submitter and the submitting persons are
    not added as additional_submitter.
    """
    origin = action.datastore.get(
        fqid_from_collection_and_id("motion", instance["origin_id"]),
        GRUENE_BODY_FIELDS,
        lock_result=False,
    )
    if not origin.get(GRUENE_BODY_NAME):
        return False
    for field in GRUENE_BODY_FIELDS:
        if origin.get(field) is not None:
            instance[field] = origin[field]
    return True
