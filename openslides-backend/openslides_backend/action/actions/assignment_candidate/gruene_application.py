"""GRUENE (Wunsch 1): Bewerbungen direkt in OpenSlides.

Mitglieder bewerben sich in einer Wahl mit einer Bewerbung. Welche Felder eine
Bewerbung hat, legen die Admins in meeting/gruene_application_fields fest.
Ohne Einstellung gelten GRUENE_DEFAULT_APPLICATION_FIELDS. Ein Feld:

    {"key": "text", "label": "Bewerbungstext", "type": "markup",
     "required": true, "private": false}

Typen: text (einfacher Text), markup (formatierter Text), image (Bild), pdf.

- Texte öffentlicher Felder stehen in assignment_candidate/gruene_application,
  Texte privater Felder in assignment_candidate/gruene_application_private.
  Private Felder sehen nur die Wahlverwaltung (assignment.can_manage) und die
  Person selbst (Autoupdate-Dienst, Modus B).
- Dateien sind Mediendateien im Ordner „Bewerbungen/<Wahl>“, über die
  Zugriffsgruppen nur für Admins freigegeben. Wer sie sonst sehen darf,
  entscheidet der Autoupdate-Dienst über
  meeting_mediafile/gruene_application_candidate_id und
  meeting_mediafile/gruene_application_field: dieselben Regeln wie für die
  Texte des Felds.
- Ändern die Admins, welche Felder privat sind, verschiebt meeting.update die
  gespeicherten Texte (gruene_meeting_update_application_fields). Texte von
  Feldern, die es nicht mehr gibt, gelten als privat.
"""

import base64
import binascii
import mimetypes
import re
from datetime import datetime
from html import escape, unescape
from typing import Any, cast
from zoneinfo import ZoneInfo

from psycopg.types.json import Jsonb

from meta.dev.src.generate_sql_schema import Helper
from meta.dev.src.helper_get_names import HelperGetNames

from ....models.models import AssignmentCandidate, Mediafile, MeetingMediafile
from ....permissions.permission_helper import has_perm
from ....permissions.permissions import Permissions
from ....services.database.commands import GetManyRequest
from ....shared.exceptions import ActionException, MissingPermission
from ....shared.filters import And, FilterOperator
from ....shared.patterns import fqid_from_collection_and_id
from ....shared.util import ALLOWED_HTML_TAGS_STRICT, validate_html
from ...action import Action
from ...generics.update import UpdateAction
from ...mixins.meeting_user_helper import get_meeting_user
from ...util.action_type import ActionType
from ...util.default_schema import DefaultSchema
from ...util.register import register_action
from ...util.typing import ActionData, ActionResultElement
from ..mediafile.create_directory import MediafileCreateDirectory
from ..mediafile.delete import MediafileDelete
from ..mediafile.upload import MediafileUploadAction
from ..motion.gruene_notify import (
    GrueneMail,
    GrueneNotifyAdminsMixin,
    gruene_one_line,
    gruene_user_name,
)
from .create import AssignmentCandidateCreate

GRUENE_TEXT_TYPES = ("text", "markup")
GRUENE_FILE_TYPES = ("image", "pdf")
GRUENE_FIELD_KEYS = {"key", "label", "type", "required", "private"}
GRUENE_KEY_PATTERN = re.compile(r"^[a-z0-9_]{1,40}$")
GRUENE_MAX_FIELDS = 30
GRUENE_MAX_LABEL_LENGTH = 200
GRUENE_MAX_TEXT_LENGTH = 100_000
GRUENE_MAX_FILENAME_LENGTH = 200
GRUENE_MIMETYPES = {
    "image": {"image/jpeg", "image/png", "image/gif", "image/webp"},
    "pdf": {"application/pdf"},
}
GRUENE_MAX_FILE_SIZE = {"image": 10 * 1024 * 1024, "pdf": 20 * 1024 * 1024}

GRUENE_DEFAULT_APPLICATION_FIELDS: list[dict[str, Any]] = [
    {"key": "text", "type": "markup", "required": True, "private": False},
    {"key": "image", "type": "image", "required": False, "private": False},
    {"key": "vita", "type": "markup", "required": False, "private": False},
    {"key": "votum", "type": "markup", "required": False, "private": False},
    {"key": "transparency", "type": "markup", "required": False, "private": False},
    {"key": "pdf", "type": "pdf", "required": False, "private": False},
]

TEXTS = {
    "de": {
        "labels": {
            "text": "Bewerbungstext",
            "image": "Bild",
            "vita": "Politische Vita",
            "votum": "Votum",
            "transparency": "Transparenzerklärung",
            "pdf": "Bewerbung als PDF",
        },
        "folder": "Bewerbungen",
        "subject": "Neue Bewerbung in {meeting}: {name} ({assignment})",
        "intro": "In der Veranstaltung „{meeting}“ ist eine neue Bewerbung eingegangen.",
        "assignment": "Wahl",
        "candidate": "Bewerber*in",
        "link": "Wahl in OpenSlides öffnen",
        "footer": (
            "Diese Nachricht wurde automatisch verschickt, weil in der "
            "Veranstaltung die E-Mail-Benachrichtigung über neue Bewerbungen "
            "eingeschaltet ist und Sie zu einer Gruppe gehören, die sie erhält."
        ),
    },
    "en": {
        "labels": {
            "text": "Application text",
            "image": "Picture",
            "vita": "Political CV",
            "votum": "Endorsement",
            "transparency": "Transparency declaration",
            "pdf": "Application as PDF",
        },
        "folder": "Applications",
        "subject": "New application in {meeting}: {name} ({assignment})",
        "intro": "A new application was submitted in the meeting “{meeting}”.",
        "assignment": "Election",
        "candidate": "Candidate",
        "link": "Open the election in OpenSlides",
        "footer": (
            "This message was sent automatically because the email notification "
            "about new applications is switched on in the meeting and you belong "
            "to a group that receives it."
        ),
    },
}

GRUENE_NOTIFY_APPLICATION_SETTING = "gruene_notify_admins_new_application"


def gruene_texts(meeting: dict[str, Any]) -> dict[str, Any]:
    return TEXTS["de" if meeting.get("language") == "de" else "en"]


def gruene_application_fields(meeting: dict[str, Any]) -> list[dict[str, Any]]:
    """
    The fields of an application in the meeting. Without a setting, the
    default fields with labels in the language of the meeting.
    """
    fields = meeting.get("gruene_application_fields")
    if fields is None:
        labels = gruene_texts(meeting)["labels"]
        fields = [
            {**field, "label": labels[field["key"]]}
            for field in GRUENE_DEFAULT_APPLICATION_FIELDS
        ]
    # Settings from an import may lack the flags.
    return [
        {"required": False, "private": False, **field}
        for field in cast(list[dict[str, Any]], fields)
        if isinstance(field, dict) and field.get("key")
    ]


def gruene_validate_application_fields(value: Any) -> list[dict[str, Any]] | None:
    """Checks meeting/gruene_application_fields and returns it normalized."""
    if value is None:
        return None
    if not isinstance(value, list) or not value:
        raise ActionException("An application needs at least one field.")
    if len(value) > GRUENE_MAX_FIELDS:
        raise ActionException(
            "An application can have at most {{max}} fields.",
            message_args={"max": GRUENE_MAX_FIELDS},
        )
    keys: set[str] = set()
    result: list[dict[str, Any]] = []
    for field in value:
        if not isinstance(field, dict):
            raise ActionException("Each application field must be an object.")
        if unknown := set(field) - GRUENE_FIELD_KEYS:
            raise ActionException(
                "Unknown properties of an application field: {{properties}}",
                message_args={"properties": ", ".join(sorted(unknown))},
            )
        key = field.get("key")
        if not isinstance(key, str) or not GRUENE_KEY_PATTERN.match(key):
            raise ActionException(
                "The key of an application field may only contain a-z, 0-9 and "
                "_ (at most 40 characters)."
            )
        if key in keys:
            raise ActionException(
                "The key {{key}} of an application field is used twice.",
                message_args={"key": key},
            )
        keys.add(key)
        label = field.get("label")
        if (
            not isinstance(label, str)
            or not label.strip()
            or len(label.strip()) > GRUENE_MAX_LABEL_LENGTH
        ):
            raise ActionException(
                "Each application field needs a label with at most {{max}} characters.",
                message_args={"max": GRUENE_MAX_LABEL_LENGTH},
            )
        if field.get("type") not in GRUENE_TEXT_TYPES + GRUENE_FILE_TYPES:
            raise ActionException(
                "The type of an application field must be text, markup, image or pdf."
            )
        for flag in ("required", "private"):
            if not isinstance(field.get(flag, False), bool):
                raise ActionException(
                    "{{flag}} of an application field must be true or false.",
                    message_args={"flag": flag},
                )
        result.append(
            {
                "key": key,
                "label": label.strip(),
                "type": field["type"],
                "required": field.get("required", False),
                "private": field.get("private", False),
            }
        )
    return result


def gruene_public_text_keys(fields: list[dict[str, Any]]) -> set[str]:
    return {
        field["key"]
        for field in fields
        if field["type"] in GRUENE_TEXT_TYPES and not field.get("private")
    }


def gruene_split_values(
    values: dict[str, str], fields: list[dict[str, Any]]
) -> tuple[dict[str, str], dict[str, str]]:
    """
    Splits the texts into public and private ones. Texts of fields that are
    not configured (any more) count as private.
    """
    public_keys = gruene_public_text_keys(fields)
    public = {key: value for key, value in values.items() if key in public_keys}
    private = {key: value for key, value in values.items() if key not in public_keys}
    return public, private


def gruene_is_empty(value: str, type_: str) -> bool:
    if type_ == "markup":
        if "<img" in value:
            return False
        value = unescape(re.sub(r"<[^>]*>", " ", value))
    return not value.strip()


def gruene_meeting_update_application_fields(
    action: Action, instance: dict[str, Any]
) -> None:
    """
    GRUENE: Called by meeting.update. Checks gruene_application_fields and moves
    the saved texts of fields that became public or private.
    """
    if "gruene_application_fields" not in instance:
        return
    fields = gruene_validate_application_fields(instance["gruene_application_fields"])
    instance["gruene_application_fields"] = (
        Jsonb(fields) if fields is not None else None
    )
    meeting = action.datastore.get(
        fqid_from_collection_and_id("meeting", instance["id"]),
        ["language", "assignment_candidate_ids"],
        lock_result=False,
    )
    candidate_ids = meeting.get("assignment_candidate_ids") or []
    if not candidate_ids:
        return
    new_fields = gruene_application_fields(
        {**meeting, "gruene_application_fields": fields}
    )
    candidates = action.datastore.get_many(
        [
            GetManyRequest(
                "assignment_candidate",
                candidate_ids,
                ["gruene_application", "gruene_application_private"],
            )
        ],
        lock_result=False,
    ).get("assignment_candidate", {})
    updates: list[dict[str, Any]] = []
    for candidate_id, candidate in sorted(candidates.items()):
        old_public = candidate.get("gruene_application") or {}
        old_private = candidate.get("gruene_application_private") or {}
        if not old_public and not old_private:
            continue
        public, private = gruene_split_values({**old_private, **old_public}, new_fields)
        if public != old_public or private != old_private:
            updates.append(
                {
                    "id": candidate_id,
                    "gruene_application": Jsonb(public),
                    "gruene_application_private": Jsonb(private),
                }
            )
    if updates:
        action.execute_other_action(AssignmentCandidateGrueneUpdateApplication, updates)


def gruene_delete_application_files(action: Action, candidate_id: int) -> None:
    """
    GRUENE: Called by assignment_candidate.delete. Deletes the files of the
    application. Not needed if the whole meeting is deleted.
    """
    candidate = action.datastore.get(
        fqid_from_collection_and_id("assignment_candidate", candidate_id),
        ["meeting_id", "gruene_application_meeting_mediafile_ids"],
        lock_result=False,
        raise_exception=False,
    )
    if not candidate.get("meeting_id") or action.datastore.is_to_be_deleted(
        fqid_from_collection_and_id("meeting", candidate["meeting_id"])
    ):
        return
    mediafile_ids = gruene_mediafile_ids(
        action, candidate.get("gruene_application_meeting_mediafile_ids") or []
    )
    if mediafile_ids:
        action.execute_other_action(
            MediafileDelete, [{"id": id_} for id_ in mediafile_ids]
        )


def gruene_mediafile_ids(action: Action, meeting_mediafile_ids: list[int]) -> list[int]:
    """The mediafiles of the meeting mediafiles that are not deleted yet."""
    if not meeting_mediafile_ids:
        return []
    meeting_mediafiles = action.datastore.get_many(
        [GetManyRequest("meeting_mediafile", meeting_mediafile_ids, ["mediafile_id"])],
        lock_result=False,
    ).get("meeting_mediafile", {})
    return sorted(
        {
            mediafile_id
            for meeting_mediafile in meeting_mediafiles.values()
            if (mediafile_id := meeting_mediafile.get("mediafile_id"))
            and not action.datastore.is_to_be_deleted(
                fqid_from_collection_and_id("mediafile", mediafile_id)
            )
        }
    )


@register_action(
    "assignment_candidate.gruene_update_application",
    action_type=ActionType.BACKEND_INTERNAL,
)
class AssignmentCandidateGrueneUpdateApplication(UpdateAction):
    """Internal: sets the texts of an application (meeting.update)."""

    model = AssignmentCandidate()
    schema = DefaultSchema(AssignmentCandidate()).get_update_schema(
        optional_properties=["gruene_application", "gruene_application_private"],
    )


@register_action(
    "meeting_mediafile.gruene_link_application",
    action_type=ActionType.BACKEND_INTERNAL,
)
class MeetingMediafileGrueneLinkApplication(UpdateAction):
    """Internal: links a meeting mediafile to a field of an application."""

    model = MeetingMediafile()
    schema = DefaultSchema(MeetingMediafile()).get_update_schema(
        required_properties=[
            "gruene_application_candidate_id",
            "gruene_application_field",
        ],
    )


GRUENE_FILE_SCHEMA = {
    "anyOf": [
        {"type": "null"},
        {
            "type": "object",
            "properties": {
                "filename": {"type": "string", "minLength": 1},
                "file": {"type": "string", "minLength": 1},
            },
            "required": ["filename", "file"],
            "additionalProperties": False,
        },
    ]
}


@register_action("assignment_candidate.gruene_save_application")
class AssignmentCandidateGrueneSaveApplication(GrueneNotifyAdminsMixin, UpdateAction):
    """
    Saves the application of a person in an election. Without meeting_user_id
    it is the own application. If the person is no candidate yet, the action
    adds them to the candidates.

    application: the texts of all text fields (missing ones are empty).
    files: new files of file fields, null removes the file. Files of fields
    that are not given stay as they are.
    """

    model = AssignmentCandidate()
    schema = DefaultSchema(AssignmentCandidate()).get_default_schema(
        required_properties=["assignment_id"],
        optional_properties=["meeting_user_id"],
        additional_required_fields={
            "application": {
                "type": "object",
                "additionalProperties": {"type": "string"},
            }
        },
        additional_optional_fields={
            "files": {"type": "object", "additionalProperties": GRUENE_FILE_SCHEMA}
        },
        title="Save the application of a candidate",
        description="Saves the application of a person in an election (Wunsch 1).",
    )
    history_information = "Application saved"
    history_relation_field = "assignment_id"
    gruene_new_applications: list[tuple[int, int]]
    gruene_defer_titles: bool

    def get_meeting_id(self, instance: dict[str, Any]) -> int:
        return self.gruene_assignment(instance["assignment_id"])["meeting_id"]

    def gruene_assignment(self, assignment_id: int) -> dict[str, Any]:
        return self.datastore.get(
            fqid_from_collection_and_id("assignment", assignment_id),
            ["meeting_id", "phase", "title", "sequential_number"],
            lock_result=False,
        )

    def gruene_target(self, instance: dict[str, Any], meeting_id: int) -> int:
        """The meeting user whose application this is."""
        if meeting_user_id := instance.get("meeting_user_id"):
            return meeting_user_id
        own = get_meeting_user(self.datastore, meeting_id, self.user_id, ["id"])
        if not own:
            raise ActionException(
                "You are not a participant of this meeting and cannot apply."
            )
        return own["id"]

    def gruene_is_own(self, meeting_user_id: int) -> bool:
        meeting_user = self.datastore.get(
            fqid_from_collection_and_id("meeting_user", meeting_user_id),
            ["user_id"],
            lock_result=False,
        )
        return meeting_user.get("user_id") == self.user_id

    def check_permissions(self, instance: dict[str, Any]) -> None:
        self.assert_not_anonymous()
        assignment = self.gruene_assignment(instance["assignment_id"])
        meeting_id = assignment["meeting_id"]
        meeting_user_id = self.gruene_target(instance, meeting_id)
        can_manage = has_perm(
            self.datastore, self.user_id, Permissions.Assignment.CAN_MANAGE, meeting_id
        )
        if self.gruene_is_own(meeting_user_id):
            if not has_perm(
                self.datastore,
                self.user_id,
                Permissions.Assignment.CAN_NOMINATE_SELF,
                meeting_id,
            ):
                raise MissingPermission(Permissions.Assignment.CAN_NOMINATE_SELF)
            if assignment.get("phase") != "search" and not can_manage:
                raise ActionException(
                    "You can only apply while the election is searching for candidates."
                )
        elif not can_manage:
            raise MissingPermission(Permissions.Assignment.CAN_MANAGE)

    def update_instance(self, instance: dict[str, Any]) -> dict[str, Any]:
        assignment = self.gruene_assignment(instance["assignment_id"])
        meeting_id = assignment["meeting_id"]
        meeting = self.datastore.get(
            fqid_from_collection_and_id("meeting", meeting_id),
            [
                "language",
                "admin_group_id",
                "gruene_applications_enabled",
                "gruene_application_fields",
            ],
            lock_result=False,
        )
        if not meeting.get("gruene_applications_enabled"):
            raise ActionException("Applications are not enabled in this meeting.")
        if assignment.get("phase") == "finished":
            raise ActionException(
                "The election is finished. Applications are not possible any more."
            )
        meeting_user_id = self.gruene_target(instance, meeting_id)
        meeting_user = self.datastore.get(
            fqid_from_collection_and_id("meeting_user", meeting_user_id),
            ["meeting_id", "user_id"],
            lock_result=False,
        )
        if meeting_user.get("meeting_id") != meeting_id:
            raise ActionException(
                "The person is not a participant of the meeting of the election."
            )
        fields = gruene_application_fields(meeting)
        by_key = {field["key"]: field for field in fields}
        texts = self.gruene_check_texts(instance["application"], by_key)
        files = self.gruene_check_files(instance.get("files") or {}, by_key)

        candidate = self.gruene_find_candidate(
            instance["assignment_id"], meeting_user_id
        )
        if candidate is None:
            results = self.execute_other_action(
                AssignmentCandidateCreate,
                [
                    {
                        "assignment_id": instance["assignment_id"],
                        "meeting_user_id": meeting_user_id,
                    }
                ],
            )
            candidate = {"id": cast(list[dict[str, Any]], results)[0]["id"]}
        candidate_id = candidate["id"]

        # Files: existing files by field, then delete replaced or removed ones.
        existing = self.gruene_existing_files(
            candidate.get("gruene_application_meeting_mediafile_ids") or []
        )
        to_delete = [
            meeting_mediafile_id
            for key in files
            for meeting_mediafile_id in existing.get(key, [])
        ]
        file_keys = {key for key, ids in existing.items() if ids}
        for key, file in files.items():
            if file is None:
                file_keys.discard(key)
            else:
                file_keys.add(key)
        for field in fields:
            if field["required"] and (
                (field["type"] in GRUENE_FILE_TYPES and field["key"] not in file_keys)
                or (
                    field["type"] in GRUENE_TEXT_TYPES
                    and gruene_is_empty(texts.get(field["key"], ""), field["type"])
                )
            ):
                raise ActionException(
                    "The field {{label}} is required.",
                    message_args={"label": field["label"]},
                )
        uploads = any(file is not None for file in files.values())
        if mediafile_ids := gruene_mediafile_ids(self, to_delete):
            self.execute_other_action(
                MediafileDelete, [{"id": id_} for id_ in mediafile_ids]
            )
            # The new file gets the title of the replaced one (see
            # get_defer_constraints).
            self.gruene_defer_titles = self.gruene_defer_titles or uploads
        if uploads:
            folder_id = self.gruene_folder(meeting_id, meeting, assignment)
            name = self.gruene_name(meeting_user.get("user_id"))
            for key, file in files.items():
                if file is not None:
                    self.gruene_upload(
                        meeting_id,
                        meeting,
                        folder_id,
                        candidate_id,
                        name,
                        by_key[key],
                        file,
                    )

        # Texts: texts of fields that are not configured any more stay private.
        old_values = {
            **(candidate.get("gruene_application_private") or {}),
            **(candidate.get("gruene_application") or {}),
        }
        orphans = {key: value for key, value in old_values.items() if key not in by_key}
        public, private = gruene_split_values({**orphans, **texts}, fields)
        now = datetime.now(ZoneInfo("UTC"))
        result: dict[str, Any] = {
            "id": candidate_id,
            "gruene_application": Jsonb(public),
            "gruene_application_private": Jsonb(private),
            "gruene_application_updated_at": now,
        }
        if not candidate.get("gruene_application_submitted_at"):
            result["gruene_application_submitted_at"] = now
            self.gruene_new_applications.append(
                (instance["assignment_id"], meeting_user_id)
            )
        # The history (get_history_information) reads id and assignment_id from
        # the original instance.
        instance["id"] = candidate_id
        return result

    def prefetch(self, action_data: ActionData) -> None:
        self.gruene_new_applications = []
        self.gruene_defer_titles = False

    def get_defer_constraints(self) -> list[str] | None:
        """
        Events are written in the order create, update, delete. A replacing
        file with the title of the old file would exist next to the old one
        for a moment, so the database checks the titles at the end of the
        transaction.
        """
        if not getattr(self, "gruene_defer_titles", False):
            return None
        fields = "title, parent_id, owner_id"
        assert fields in Mediafile.unique_together_fields
        return [
            HelperGetNames.get_unique_constraint_name(
                Mediafile.collection, Helper.split_unique_together_fields(fields)
            )
        ]

    def create_action_result_element(
        self, instance: dict[str, Any]
    ) -> ActionResultElement | None:
        return {"id": instance["id"]}

    def gruene_check_texts(
        self, application: dict[str, str], by_key: dict[str, dict[str, Any]]
    ) -> dict[str, str]:
        texts: dict[str, str] = {}
        for key, value in application.items():
            field = by_key.get(key)
            if not field:
                raise ActionException(
                    "Unknown application field: {{key}}", message_args={"key": key}
                )
            if field["type"] not in GRUENE_TEXT_TYPES:
                raise ActionException(
                    "The field {{label}} needs a file, not a text.",
                    message_args={"label": field["label"]},
                )
            if len(value) > GRUENE_MAX_TEXT_LENGTH:
                raise ActionException(
                    "The field {{label}} is too long (at most {{max}} characters).",
                    message_args={
                        "label": field["label"],
                        "max": GRUENE_MAX_TEXT_LENGTH,
                    },
                )
            if field["type"] == "markup":
                value = validate_html(value, ALLOWED_HTML_TAGS_STRICT)
            value = value.strip()
            if value:
                texts[key] = value
        return texts

    def gruene_check_files(
        self, files: dict[str, Any], by_key: dict[str, dict[str, Any]]
    ) -> dict[str, dict[str, str] | None]:
        checked: dict[str, dict[str, str] | None] = {}
        for key, file in files.items():
            field = by_key.get(key)
            if not field:
                raise ActionException(
                    "Unknown application field: {{key}}", message_args={"key": key}
                )
            if field["type"] not in GRUENE_FILE_TYPES:
                raise ActionException(
                    "The field {{label}} needs a text, not a file.",
                    message_args={"label": field["label"]},
                )
            if file is None:
                checked[key] = None
                continue
            filename = re.split(r"[\\/]", file["filename"])[-1].strip()
            if not filename or len(filename) > GRUENE_MAX_FILENAME_LENGTH:
                raise ActionException(
                    "Invalid file name for the field {{label}}.",
                    message_args={"label": field["label"]},
                )
            mimetype, _ = mimetypes.guess_type(filename)
            if mimetype not in GRUENE_MIMETYPES[field["type"]]:
                raise ActionException(
                    (
                        "The field {{label}} only accepts JPG, PNG, GIF or WebP files."
                        if field["type"] == "image"
                        else "The field {{label}} only accepts PDF files."
                    ),
                    message_args={"label": field["label"]},
                )
            try:
                size = len(base64.b64decode(file["file"], validate=True))
            except (binascii.Error, ValueError):
                raise ActionException(
                    "The file for the field {{label}} is not valid base64.",
                    message_args={"label": field["label"]},
                )
            if not size:
                raise ActionException(
                    "The file for the field {{label}} is empty.",
                    message_args={"label": field["label"]},
                )
            if size > GRUENE_MAX_FILE_SIZE[field["type"]]:
                raise ActionException(
                    "The file for the field {{label}} is too large (at most {{size}} MB).",
                    message_args={
                        "label": field["label"],
                        "size": GRUENE_MAX_FILE_SIZE[field["type"]] // (1024 * 1024),
                    },
                )
            checked[key] = {"filename": filename, "file": file["file"]}
        return checked

    def gruene_find_candidate(
        self, assignment_id: int, meeting_user_id: int
    ) -> dict[str, Any] | None:
        candidates = self.datastore.filter(
            "assignment_candidate",
            And(
                FilterOperator("assignment_id", "=", assignment_id),
                FilterOperator("meeting_user_id", "=", meeting_user_id),
            ),
            [
                "id",
                "gruene_application",
                "gruene_application_private",
                "gruene_application_submitted_at",
                "gruene_application_meeting_mediafile_ids",
            ],
        )
        if not candidates:
            return None
        return candidates[min(candidates)]

    def gruene_existing_files(
        self, meeting_mediafile_ids: list[int]
    ) -> dict[str, list[int]]:
        if not meeting_mediafile_ids:
            return {}
        meeting_mediafiles = self.datastore.get_many(
            [
                GetManyRequest(
                    "meeting_mediafile",
                    meeting_mediafile_ids,
                    ["gruene_application_field"],
                )
            ],
            lock_result=False,
        ).get("meeting_mediafile", {})
        existing: dict[str, list[int]] = {}
        for id_, meeting_mediafile in sorted(meeting_mediafiles.items()):
            if key := meeting_mediafile.get("gruene_application_field"):
                existing.setdefault(key, []).append(id_)
        return existing

    def gruene_name(self, user_id: int | None) -> str:
        if not user_id:
            return "?"
        user = self.datastore.get(
            fqid_from_collection_and_id("user", user_id),
            ["username", "first_name", "last_name", "title"],
            lock_result=False,
        )
        return gruene_user_name(user)

    def gruene_folder(
        self, meeting_id: int, meeting: dict[str, Any], assignment: dict[str, Any]
    ) -> int:
        """The folder Bewerbungen/<election>, only for admins."""
        root_id = self.gruene_directory(
            meeting_id,
            None,
            gruene_texts(meeting)["folder"],
            [meeting["admin_group_id"]],
        )
        title = gruene_one_line(assignment.get("title") or "", 150) or str(
            assignment.get("sequential_number")
        )
        return self.gruene_directory(meeting_id, root_id, title, None)

    def gruene_directory(
        self,
        meeting_id: int,
        parent_id: int | None,
        title: str,
        access_group_ids: list[int] | None,
    ) -> int:
        owner_id = f"meeting/{meeting_id}"
        found = self.datastore.filter(
            "mediafile",
            And(
                FilterOperator("owner_id", "=", owner_id),
                FilterOperator("parent_id", "=", parent_id),
                FilterOperator("title", "=", title),
            ),
            ["is_directory"],
        )
        for id_, mediafile in sorted(found.items()):
            if mediafile.get("is_directory"):
                return id_
        data: dict[str, Any] = {
            "owner_id": owner_id,
            "title": self.gruene_unique_title(meeting_id, parent_id, title),
        }
        if parent_id:
            data["parent_id"] = parent_id
        if access_group_ids:
            data["access_group_ids"] = access_group_ids
        results = self.execute_other_action(MediafileCreateDirectory, [data])
        return cast(list[dict[str, Any]], results)[0]["id"]

    def gruene_unique_title(
        self, meeting_id: int, parent_id: int | None, title: str
    ) -> str:
        siblings = self.datastore.filter(
            "mediafile",
            And(
                FilterOperator("owner_id", "=", f"meeting/{meeting_id}"),
                FilterOperator("parent_id", "=", parent_id),
            ),
            ["title"],
        )
        titles = {
            mediafile.get("title")
            for id_, mediafile in siblings.items()
            if not self.datastore.is_to_be_deleted(
                fqid_from_collection_and_id("mediafile", id_)
            )
        }
        unique, number = title, 1
        while unique in titles:
            number += 1
            unique = f"{title} ({number})"
        return unique

    def gruene_upload(
        self,
        meeting_id: int,
        meeting: dict[str, Any],
        folder_id: int,
        candidate_id: int,
        name: str,
        field: dict[str, Any],
        file: dict[str, str],
    ) -> None:
        title = self.gruene_unique_title(
            meeting_id,
            folder_id,
            f"{gruene_one_line(name, 100)} – {gruene_one_line(field['label'], 100)}",
        )
        results = self.execute_other_action(
            MediafileUploadAction,
            [
                {
                    "owner_id": f"meeting/{meeting_id}",
                    "parent_id": folder_id,
                    "title": title,
                    "filename": file["filename"],
                    "file": file["file"],
                    "access_group_ids": [meeting["admin_group_id"]],
                }
            ],
        )
        mediafile_id = cast(list[dict[str, Any]], results)[0]["id"]
        meeting_mediafiles = self.datastore.filter(
            "meeting_mediafile",
            FilterOperator("mediafile_id", "=", mediafile_id),
            ["id"],
        )
        self.execute_other_action(
            MeetingMediafileGrueneLinkApplication,
            [
                {
                    "id": id_,
                    "gruene_application_candidate_id": candidate_id,
                    "gruene_application_field": field["key"],
                }
                for id_ in sorted(meeting_mediafiles)
            ],
        )

    def gruene_prepare_mails(self) -> list[GrueneMail]:
        mails: list[GrueneMail] = []
        for assignment_id, meeting_user_id in getattr(
            self, "gruene_new_applications", []
        ):
            mails.extend(
                self.gruene_mails_for_application(assignment_id, meeting_user_id)
            )
        return mails

    def gruene_mails_for_application(
        self, assignment_id: int, meeting_user_id: int
    ) -> list[GrueneMail]:
        assignment = self.gruene_get(
            "assignment", assignment_id, ["meeting_id", "title", "sequential_number"]
        )
        meeting = self.gruene_get(
            "meeting",
            assignment["meeting_id"],
            [
                "name",
                "language",
                "admin_group_id",
                "group_ids",
                "users_email_sender",
                "users_email_replyto",
                GRUENE_NOTIFY_APPLICATION_SETTING,
            ],
        )
        if not meeting.get(GRUENE_NOTIFY_APPLICATION_SETTING):
            return []
        recipients = self.gruene_recipients(
            meeting, Permissions.Assignment.GRUENE_CAN_RECEIVE_NOTIFICATIONS
        )
        if not recipients:
            return []
        sender = self.gruene_sender(meeting)
        if not sender:
            return []
        texts = gruene_texts(meeting)
        meeting_user = self.gruene_get("meeting_user", meeting_user_id, ["user_id"])
        name = self.gruene_name(meeting_user.get("user_id"))
        meeting_name = meeting.get("name", "")
        title = assignment.get("title", "")
        rows = [(texts["assignment"], title), (texts["candidate"], name)]
        url = self.gruene_get("organization", 1, ["url"]).get("url", "")
        sequential_number = assignment.get("sequential_number")
        link = (
            f"{url.rstrip('/')}/{assignment['meeting_id']}/assignments/{sequential_number}"
            if url and sequential_number
            else ""
        )
        subject = texts["subject"].format(
            meeting=gruene_one_line(meeting_name),
            name=gruene_one_line(name, 100),
            assignment=gruene_one_line(title, 100),
        )
        intro = texts["intro"].format(meeting=meeting_name)
        html = f"<p>{escape(intro)}</p>\n<table>\n" + "".join(
            f'<tr><td style="padding-right: 1em">{escape(label)}:</td>'
            f"<td>{escape(value)}</td></tr>\n"
            for label, value in rows
            if value
        )
        html += "</table>\n"
        plain = (
            intro
            + "\n\n"
            + "".join(f"{label}: {value}\n" for label, value in rows if value)
        )
        if link:
            html += f'<p><a href="{escape(link)}">{escape(texts["link"])}</a></p>\n'
            plain += f"\n{texts['link']}: {link}\n"
        html += f'<p style="color: #666666">{escape(texts["footer"])}</p>'
        plain += f"\n-- \n{texts['footer']}\n"
        from_, reply_to = sender
        return [
            GrueneMail(from_, to, reply_to, subject, html, plain) for to in recipients
        ]
