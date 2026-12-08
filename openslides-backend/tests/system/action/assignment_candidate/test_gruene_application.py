"""GRUENE (Wunsch 1): Bewerbungen direkt in OpenSlides."""

import base64
from email import message_from_string, policy
from email.message import EmailMessage
from typing import Any, cast
from unittest.mock import patch

from psycopg.types.json import Jsonb

import tests.system.action.mediafile.test_upload as upload_test
from openslides_backend.permissions.permissions import Permissions
from openslides_backend.shared.util import ONE_ORGANIZATION_FQID
from tests.system.action.base import BaseActionTestCase
from tests.system.action.mail_base import (
    AIOHandler,
    AiosmtpdServerManager,
    set_test_email_settings,
)

# Bild aus den Upload-Tests (das Modul, nicht die Klasse, damit pytest deren
# Tests hier nicht noch einmal sammelt). Ein PDF mit einer Seite.
PNG = upload_test.MediafileUploadActionTest.png_content
PDF = base64.b64encode(
    b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
    b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n"
    b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] >>\nendobj\n"
    b"trailer\n<< /Size 4 /Root 1 0 R >>\n%%EOF\n"
).decode()

ACTION = "assignment_candidate.gruene_save_application"


class GrueneApplicationBase(BaseActionTestCase):
    """
    Meeting 1 "LDK" with the admin group 2. Group 3 may see elections and
    nominate themselves. Anna and Bert are members, Ada is an admin.
    Assignment 1 "Landesvorstand" searches for candidates.
    """

    # Die Sprache einer Veranstaltung lässt sich nachträglich nicht ändern.
    language = "de"

    def setUp(self) -> None:
        super().setUp()
        self.create_meeting(
            meeting_data={
                "name": "LDK",
                "language": self.language,
                "gruene_applications_enabled": True,
            }
        )
        self.set_group_permissions(
            3,
            [
                Permissions.Assignment.CAN_SEE,
                Permissions.Assignment.CAN_NOMINATE_SELF,
                Permissions.Mediafile.CAN_SEE,
            ],
        )
        self.anna = self.create_person(
            "anna", [3], "Anna", "Antrag", "anna@example.org"
        )
        self.bert = self.create_person(
            "bert", [3], "Bert", "Bewerber", "bert@example.org"
        )
        self.ada = self.create_person("ada", [2], "Ada", "Admin", "ada@example.org")
        self.set_models(
            {
                "assignment/1": {
                    "title": "Landesvorstand",
                    "meeting_id": 1,
                    "phase": "search",
                    "sequential_number": 1,
                },
                "list_of_speakers/1": {
                    "content_object_id": "assignment/1",
                    "meeting_id": 1,
                },
            }
        )

    def create_person(
        self, username: str, group_ids: list[int], first: str, last: str, email: str
    ) -> int:
        user_id = self.create_user(username, group_ids)
        self.set_models(
            {
                f"user/{user_id}": {
                    "first_name": first,
                    "last_name": last,
                    "email": email,
                }
            }
        )
        return user_id

    def meeting_user(self, user_id: int) -> int:
        return next(
            id_
            for id_ in self.get_model(f"user/{user_id}")["meeting_user_ids"]
            if self.get_model(f"meeting_user/{id_}")["meeting_id"] == 1
        )

    def apply(self, user_id: int, **data: Any) -> Any:
        self.login(user_id)
        payload = {
            "assignment_id": 1,
            "application": {"text": "<p>Ich möchte in den Landesvorstand.</p>"},
            **data,
        }
        return self.request(ACTION, payload)

    def message(self, response: Any) -> str:
        """The error message with its arguments filled in, as the client shows it."""
        message = response.json["message"]
        for key, value in (response.json.get("message_args") or {}).items():
            message = message.replace("{{" + key + "}}", str(value))
        return cast(str, message)

    def files_of(self, candidate_id: int) -> dict[str, dict[str, Any]]:
        """The mediafiles of the application by field."""
        candidate = self.get_model(f"assignment_candidate/{candidate_id}")
        result = {}
        for id_ in candidate.get("gruene_application_meeting_mediafile_ids") or []:
            meeting_mediafile = self.get_model(f"meeting_mediafile/{id_}")
            mediafile = self.get_model(f"mediafile/{meeting_mediafile['mediafile_id']}")
            result[meeting_mediafile["gruene_application_field"]] = {
                **mediafile,
                "meeting_mediafile": meeting_mediafile,
            }
        return result


class AssignmentCandidateGrueneApplicationTest(GrueneApplicationBase):
    def test_apply_with_texts_and_files(self) -> None:
        response = self.apply(
            self.anna,
            application={
                "text": "<p>Ich möchte <script>alert(1)</script>in den Landesvorstand.</p>",
                "vita": "  <p>Kreisvorstand seit 2020</p>  ",
                "votum": "",
            },
            files={
                "image": {"filename": "C:\\Bilder\\anna.png", "file": PNG},
                "pdf": {"filename": "bewerbung.pdf", "file": PDF},
            },
        )
        self.assert_status_code(response, 200)
        self.assertEqual(response.json["results"][0][0], {"id": 1})
        candidate = self.assert_model_exists(
            "assignment_candidate/1",
            {
                "assignment_id": 1,
                "meeting_user_id": self.meeting_user(self.anna),
                "gruene_application": {
                    # Wie bei Anträgen: nicht erlaubte Tags werden maskiert.
                    "text": "<p>Ich möchte &lt;script&gt;alert(1)&lt;/script&gt;"
                    "in den Landesvorstand.</p>",
                    "vita": "<p>Kreisvorstand seit 2020</p>",
                },
                "gruene_application_private": {},
            },
        )
        self.assertIsNotNone(candidate["gruene_application_submitted_at"])
        self.assertEqual(
            candidate["gruene_application_submitted_at"],
            candidate["gruene_application_updated_at"],
        )
        files = self.files_of(1)
        self.assertEqual(sorted(files), ["image", "pdf"])
        image = files["image"]
        self.assertEqual(image["title"], "Anna Antrag – Bild")
        self.assertEqual(image["filename"], "anna.png")
        self.assertEqual(image["mimetype"], "image/png")
        self.assertEqual(image["meeting_mediafile"]["access_group_ids"], [2])
        self.assertEqual(
            image["meeting_mediafile"]["gruene_application_candidate_id"], 1
        )
        self.assertEqual(files["pdf"]["title"], "Anna Antrag – Bewerbung als PDF")
        folder = self.get_model(f"mediafile/{image['parent_id']}")
        self.assertEqual(folder["title"], "Landesvorstand")
        self.assertTrue(folder["is_directory"])
        root = self.get_model(f"mediafile/{folder['parent_id']}")
        self.assertEqual(root["title"], "Bewerbungen")
        self.assertIsNone(root.get("parent_id"))
        root_meeting_mediafile = self.get_model(
            f"meeting_mediafile/{root['meeting_mediafile_ids'][0]}"
        )
        self.assertEqual(root_meeting_mediafile["access_group_ids"], [2])
        self.assertEqual(self.media.upload_mediafile.call_count, 2)
        self.assert_history_information(
            "assignment/1", ["Candidate added", "Application saved"]
        )

    def test_folders_are_reused(self) -> None:
        for user_id in (self.anna, self.bert):
            response = self.apply(
                user_id, files={"image": {"filename": "bild.png", "file": PNG}}
            )
            self.assert_status_code(response, 200)
        anna, bert = self.files_of(1)["image"], self.files_of(2)["image"]
        self.assertEqual(anna["parent_id"], bert["parent_id"])
        directories = [
            mediafile
            for mediafile in self.datastore.get_all(
                "mediafile", ["is_directory", "title"]
            ).values()
            if mediafile.get("is_directory")
        ]
        self.assertEqual(
            sorted(d["title"] for d in directories), ["Bewerbungen", "Landesvorstand"]
        )

    def test_unique_file_title(self) -> None:
        self.apply(self.anna, files={"image": {"filename": "a.png", "file": PNG}})
        folder_id = self.files_of(1)["image"]["parent_id"]
        self.set_models(
            {
                "mediafile/50": {
                    "title": "Bert Bewerber – Bild",
                    "owner_id": "meeting/1",
                    "parent_id": folder_id,
                    "is_directory": False,
                    "filename": "x.png",
                    "mimetype": "image/png",
                },
                "meeting_mediafile/50": {
                    "mediafile_id": 50,
                    "meeting_id": 1,
                    "is_public": False,
                },
            }
        )
        response = self.apply(
            self.bert, files={"image": {"filename": "b.png", "file": PNG}}
        )
        self.assert_status_code(response, 200)
        self.assertEqual(self.files_of(2)["image"]["title"], "Bert Bewerber – Bild (2)")

    def test_required_text(self) -> None:
        response = self.apply(self.anna, application={"text": "<p> &nbsp; </p>"})
        self.assert_status_code(response, 400)
        self.assertIn("The field Bewerbungstext is required.", self.message(response))
        # The client translates the message with its arguments.
        self.assertIn("The field {{label}} is required.", response.json["message"])
        self.assertEqual(response.json["message_args"], {"label": "Bewerbungstext"})
        self.assert_model_not_exists("assignment_candidate/1")

    def test_required_file(self) -> None:
        self.set_models(
            {
                "meeting/1": {
                    "gruene_application_fields": Jsonb(
                        [
                            {
                                "key": "pdf",
                                "label": "PDF",
                                "type": "pdf",
                                "required": True,
                            }
                        ]
                    )
                }
            }
        )
        response = self.apply(self.anna, application={})
        self.assert_status_code(response, 400)
        self.assertIn("The field PDF is required.", self.message(response))
        response = self.apply(
            self.anna,
            application={},
            files={"pdf": {"filename": "b.pdf", "file": PDF}},
        )
        self.assert_status_code(response, 200)
        response = self.apply(self.anna, application={}, files={"pdf": None})
        self.assert_status_code(response, 400)
        self.assertIn("The field PDF is required.", self.message(response))
        response = self.apply(self.anna, application={})
        self.assert_status_code(response, 200)

    def test_not_enabled(self) -> None:
        self.set_models({"meeting/1": {"gruene_applications_enabled": False}})
        response = self.apply(self.anna)
        self.assert_status_code(response, 400)
        self.assertIn(
            "Applications are not enabled in this meeting.", self.message(response)
        )

    def test_phase_voting(self) -> None:
        self.set_models({"assignment/1": {"phase": "voting"}})
        response = self.apply(self.anna)
        self.assert_status_code(response, 400)
        self.assertIn(
            "You can only apply while the election is searching for candidates.",
            self.message(response),
        )
        self.add_group_permissions(3, [Permissions.Assignment.CAN_MANAGE])
        response = self.apply(self.anna)
        self.assert_status_code(response, 200)

    def test_phase_finished(self) -> None:
        self.set_models({"assignment/1": {"phase": "finished"}})
        response = self.apply(self.ada, meeting_user_id=self.meeting_user(self.anna))
        self.assert_status_code(response, 400)
        self.assertIn(
            "The election is finished. Applications are not possible any more.",
            self.message(response),
        )

    def test_no_permission(self) -> None:
        self.set_group_permissions(3, [Permissions.Assignment.CAN_SEE])
        response = self.apply(self.anna)
        self.assert_status_code(response, 403)
        self.assertIn("assignment.can_nominate_self", self.message(response))

    def test_application_of_another_person(self) -> None:
        response = self.apply(self.bert, meeting_user_id=self.meeting_user(self.anna))
        self.assert_status_code(response, 403)
        self.assertIn("assignment.can_manage", self.message(response))
        response = self.apply(self.ada, meeting_user_id=self.meeting_user(self.anna))
        self.assert_status_code(response, 200)
        self.assert_model_exists(
            "assignment_candidate/1", {"meeting_user_id": self.meeting_user(self.anna)}
        )

    def test_not_a_participant(self) -> None:
        response = self.apply(1)
        self.assert_status_code(response, 400)
        self.assertIn(
            "You are not a participant of this meeting and cannot apply.",
            self.message(response),
        )

    def test_participant_of_another_meeting(self) -> None:
        self.create_meeting(4)
        other = self.create_person("otto", [4], "Otto", "Anders", "")
        response = self.apply(
            self.ada,
            meeting_user_id=self.get_model(f"user/{other}")["meeting_user_ids"][0],
        )
        self.assert_status_code(response, 400)
        self.assertIn(
            "The person is not a participant of the meeting of the election.",
            self.message(response),
        )

    def test_existing_candidate_gets_application(self) -> None:
        self.set_models(
            {
                "assignment_candidate/7": {
                    "assignment_id": 1,
                    "meeting_user_id": self.meeting_user(self.anna),
                    "meeting_id": 1,
                    "weight": 1,
                }
            }
        )
        response = self.apply(self.anna)
        self.assert_status_code(response, 200)
        self.assertEqual(response.json["results"][0][0], {"id": 7})
        self.assert_model_exists(
            "assignment_candidate/7",
            {
                "gruene_application": {
                    "text": "<p>Ich möchte in den Landesvorstand.</p>"
                }
            },
        )
        self.assert_model_not_exists("assignment_candidate/8")

    def test_update_replaces_and_removes_files(self) -> None:
        response = self.apply(
            self.anna,
            files={
                "image": {"filename": "alt.png", "file": PNG},
                "pdf": {"filename": "alt.pdf", "file": PDF},
            },
        )
        self.assert_status_code(response, 200)
        first = self.get_model("assignment_candidate/1")
        old = self.files_of(1)
        response = self.apply(
            self.anna,
            application={"text": "<p>Neu</p>"},
            files={"image": {"filename": "neu.png", "file": PNG}},
        )
        self.assert_status_code(response, 200)
        files = self.files_of(1)
        self.assertEqual(files["image"]["filename"], "neu.png")
        self.assertEqual(files["image"]["title"], "Anna Antrag – Bild")
        self.assert_model_not_exists(f"mediafile/{old['image']['id']}")
        self.assertEqual(files["pdf"]["id"], old["pdf"]["id"])
        candidate = self.get_model("assignment_candidate/1")
        self.assertEqual(candidate["gruene_application"], {"text": "<p>Neu</p>"})
        self.assertEqual(
            candidate["gruene_application_submitted_at"],
            first["gruene_application_submitted_at"],
        )
        self.assertGreaterEqual(
            candidate["gruene_application_updated_at"],
            first["gruene_application_updated_at"],
        )
        response = self.apply(self.anna, files={"pdf": None})
        self.assert_status_code(response, 200)
        self.assertEqual(sorted(self.files_of(1)), ["image"])
        self.assert_model_not_exists(f"mediafile/{old['pdf']['id']}")

    def test_unknown_field(self) -> None:
        response = self.apply(self.anna, application={"text": "a", "hobby": "b"})
        self.assert_status_code(response, 400)
        self.assertIn("Unknown application field: hobby", self.message(response))
        response = self.apply(
            self.anna, files={"hobby": {"filename": "a.png", "file": PNG}}
        )
        self.assert_status_code(response, 400)
        self.assertIn("Unknown application field: hobby", self.message(response))

    def test_text_for_file_field_and_file_for_text_field(self) -> None:
        response = self.apply(self.anna, application={"text": "a", "image": "b"})
        self.assert_status_code(response, 400)
        self.assertIn(
            "The field Bild needs a file, not a text.", self.message(response)
        )
        response = self.apply(
            self.anna, files={"vita": {"filename": "a.png", "file": PNG}}
        )
        self.assert_status_code(response, 400)
        self.assertIn(
            "The field Politische Vita needs a text, not a file.",
            self.message(response),
        )

    def test_file_type(self) -> None:
        response = self.apply(
            self.anna, files={"image": {"filename": "bild.pdf", "file": PDF}}
        )
        self.assert_status_code(response, 400)
        self.assertIn(
            "The field Bild only accepts JPG, PNG, GIF or WebP files.",
            self.message(response),
        )
        response = self.apply(
            self.anna, files={"pdf": {"filename": "bewerbung.png", "file": PNG}}
        )
        self.assert_status_code(response, 400)
        self.assertIn(
            "The field Bewerbung als PDF only accepts PDF files.",
            self.message(response),
        )

    def test_file_content_must_match_name(self) -> None:
        response = self.apply(
            self.anna, files={"image": {"filename": "bild.png", "file": PDF}}
        )
        self.assert_status_code(response, 400)
        self.assertIn(
            "does not have a file extension that matches", self.message(response)
        )
        self.assert_model_not_exists("assignment_candidate/1")

    def test_invalid_and_empty_file(self) -> None:
        response = self.apply(
            self.anna, files={"image": {"filename": "bild.png", "file": "kein base64!"}}
        )
        self.assert_status_code(response, 400)
        self.assertIn("is not valid base64", self.message(response))
        response = self.apply(
            self.anna, files={"image": {"filename": "bild.png", "file": ""}}
        )
        self.assert_status_code(response, 400)

    def test_file_too_large(self) -> None:
        with patch.dict(
            "openslides_backend.action.actions.assignment_candidate.gruene_application.GRUENE_MAX_FILE_SIZE",
            {"image": 10},
        ):
            response = self.apply(
                self.anna, files={"image": {"filename": "bild.png", "file": PNG}}
            )
        self.assert_status_code(response, 400)
        self.assertIn("is too large (at most 0 MB)", self.message(response))

    def test_text_too_long(self) -> None:
        response = self.apply(self.anna, application={"text": "x" * 100_001})
        self.assert_status_code(response, 400)
        self.assertIn("The field Bewerbungstext is too long", self.message(response))

    def test_private_fields(self) -> None:
        self.set_models(
            {
                "meeting/1": {
                    "gruene_application_fields": Jsonb(
                        [
                            {
                                "key": "text",
                                "label": "Text",
                                "type": "markup",
                                "required": True,
                            },
                            {
                                "key": "kontakt",
                                "label": "Kontakt",
                                "type": "text",
                                "private": True,
                            },
                            {
                                "key": "bild",
                                "label": "Bild",
                                "type": "image",
                                "private": True,
                            },
                        ]
                    )
                }
            }
        )
        response = self.apply(
            self.anna,
            application={"text": "<p>Hallo</p>", "kontakt": " 0171 123456 \n"},
            files={"bild": {"filename": "a.png", "file": PNG}},
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists(
            "assignment_candidate/1",
            {
                "gruene_application": {"text": "<p>Hallo</p>"},
                "gruene_application_private": {"kontakt": "0171 123456"},
            },
        )
        self.assertEqual(
            self.files_of(1)["bild"]["meeting_mediafile"]["gruene_application_field"],
            "bild",
        )

    def test_texts_of_removed_fields_stay_private(self) -> None:
        self.apply(self.anna, application={"text": "<p>A</p>", "vita": "<p>B</p>"})
        self.set_models(
            {
                "meeting/1": {
                    "gruene_application_fields": Jsonb(
                        [{"key": "text", "label": "Text", "type": "markup"}]
                    )
                }
            }
        )
        response = self.apply(self.anna, application={"text": "<p>C</p>"})
        self.assert_status_code(response, 200)
        self.assert_model_exists(
            "assignment_candidate/1",
            {
                "gruene_application": {"text": "<p>C</p>"},
                "gruene_application_private": {"vita": "<p>B</p>"},
            },
        )

    def test_meeting_update_moves_texts(self) -> None:
        self.apply(self.anna, application={"text": "<p>A</p>", "vita": "<p>B</p>"})
        self.apply(self.bert, application={"text": "<p>C</p>"})
        self.login(self.ada)
        fields = [
            {
                "key": "text",
                "label": "Bewerbungstext",
                "type": "markup",
                "required": True,
            },
            {"key": "vita", "label": "Vita", "type": "markup", "private": True},
        ]
        response = self.request(
            "meeting.update", {"id": 1, "gruene_application_fields": fields}
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists(
            "meeting/1",
            {
                "gruene_application_fields": [
                    {
                        **field,
                        "required": field.get("required", False),
                        "private": field.get("private", False),
                    }
                    for field in fields
                ]
            },
        )
        self.assert_model_exists(
            "assignment_candidate/1",
            {
                "gruene_application": {"text": "<p>A</p>"},
                "gruene_application_private": {"vita": "<p>B</p>"},
            },
        )
        self.assert_model_exists(
            "assignment_candidate/2",
            {
                "gruene_application": {"text": "<p>C</p>"},
                "gruene_application_private": {},
            },
        )
        response = self.request(
            "meeting.update", {"id": 1, "gruene_application_fields": None}
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists(
            "assignment_candidate/1",
            {
                "gruene_application": {"text": "<p>A</p>", "vita": "<p>B</p>"},
                "gruene_application_private": {},
            },
        )

    def test_meeting_update_invalid_fields(self) -> None:
        self.login(self.ada)
        for fields, message in (
            ([], "An application needs at least one field."),
            ({"key": "text"}, "An application needs at least one field."),
            ([1], "Each application field must be an object."),
            (
                [{"key": "Text", "label": "Text", "type": "text"}],
                "The key of an application field may only contain",
            ),
            (
                [
                    {"key": "text", "label": "Text", "type": "text"},
                    {"key": "text", "label": "Noch einmal", "type": "markup"},
                ],
                "The key text of an application field is used twice.",
            ),
            (
                [{"key": "text", "label": " ", "type": "text"}],
                "Each application field needs a label",
            ),
            (
                [{"key": "video", "label": "Video", "type": "video"}],
                "The type of an application field must be text, markup, image or pdf.",
            ),
            (
                [{"key": "text", "label": "Text", "type": "text", "required": "ja"}],
                "required of an application field must be true or false.",
            ),
            (
                [{"key": "text", "label": "Text", "type": "text", "farbe": "grün"}],
                "Unknown properties of an application field: farbe",
            ),
            (
                [{"key": f"f{i}", "label": "F", "type": "text"} for i in range(31)],
                "An application can have at most 30 fields.",
            ),
        ):
            response = self.request(
                "meeting.update", {"id": 1, "gruene_application_fields": fields}
            )
            self.assert_status_code(response, 400)
            self.assertIn(message, self.message(response))

    def test_meeting_update_settings(self) -> None:
        self.login(self.ada)
        response = self.request(
            "meeting.update",
            {
                "id": 1,
                "gruene_applications_enabled": False,
                "gruene_notify_admins_new_application": True,
            },
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists(
            "meeting/1",
            {
                "gruene_applications_enabled": False,
                "gruene_notify_admins_new_application": True,
            },
        )

    def test_delete_candidate_deletes_files(self) -> None:
        self.apply(
            self.anna,
            files={
                "image": {"filename": "a.png", "file": PNG},
                "pdf": {"filename": "a.pdf", "file": PDF},
            },
        )
        files = self.files_of(1)
        response = self.request("assignment_candidate.delete", {"id": 1})
        self.assert_status_code(response, 200)
        self.assert_model_not_exists("assignment_candidate/1")
        for file in files.values():
            self.assert_model_not_exists(f"mediafile/{file['id']}")
            self.assert_model_not_exists(
                f"meeting_mediafile/{file['meeting_mediafile']['id']}"
            )
        folder = self.get_model(f"mediafile/{files['image']['parent_id']}")
        self.assertTrue(folder["is_directory"])

    def test_delete_assignment_deletes_files(self) -> None:
        self.apply(self.anna, files={"image": {"filename": "a.png", "file": PNG}})
        image = self.files_of(1)["image"]
        self.login(self.ada)
        response = self.request("assignment.delete", {"id": 1})
        self.assert_status_code(response, 200)
        self.assert_model_not_exists("assignment_candidate/1")
        self.assert_model_not_exists(f"mediafile/{image['id']}")

    def test_deleted_file_is_unlinked(self) -> None:
        self.apply(self.anna, files={"image": {"filename": "a.png", "file": PNG}})
        image = self.files_of(1)["image"]
        self.login(self.ada)
        response = self.request("mediafile.delete", {"id": image["id"]})
        self.assert_status_code(response, 200)
        self.assertEqual(self.files_of(1), {})


class AssignmentCandidateGrueneApplicationEnglishTest(GrueneApplicationBase):
    language = "en"

    def test_apply_english_meeting(self) -> None:
        response = self.apply(
            self.anna,
            application={"text": "Text"},
            files={"image": {"filename": "anna.png", "file": PNG}},
        )
        self.assert_status_code(response, 200)
        image = self.files_of(1)["image"]
        self.assertEqual(image["title"], "Anna Antrag – Picture")
        folder = self.get_model(f"mediafile/{image['parent_id']}")
        root = self.get_model(f"mediafile/{folder['parent_id']}")
        self.assertEqual(root["title"], "Applications")


class AssignmentCandidateGrueneApplicationNotifyTest(GrueneApplicationBase):
    """The email to the admins about new applications."""

    def setUp(self) -> None:
        super().setUp()
        self.set_models(
            {
                "meeting/1": {
                    "gruene_notify_admins_new_application": True,
                    "users_email_sender": "Grüne LV",
                    "users_email_replyto": "wahlen@example.org",
                },
                ONE_ORGANIZATION_FQID: {"url": "https://os.example.org/"},
            }
        )
        set_test_email_settings()

    def apply_with_mail(self, user_id: int, handler: AIOHandler, **data: Any) -> Any:
        with AiosmtpdServerManager(handler):
            return self.apply(user_id, **data)

    def mails(self, handler: AIOHandler) -> dict[str, EmailMessage]:
        result = {}
        for mail in handler.emails:
            message = cast(
                EmailMessage, message_from_string(mail["data"], policy=policy.default)
            )
            for recipient in mail["to"]:
                result[recipient] = message
        return result

    def test_notify_admins_once(self) -> None:
        handler = AIOHandler()
        response = self.apply_with_mail(self.anna, handler)
        self.assert_status_code(response, 200)
        mails = self.mails(handler)
        self.assertEqual(sorted(mails), ["ada@example.org"])
        message = mails["ada@example.org"]
        self.assertEqual(
            message["Subject"], "Neue Bewerbung in LDK: Anna Antrag (Landesvorstand)"
        )
        self.assertEqual(message["From"], "Grüne LV <noreply@example.com>")
        self.assertEqual(message["Reply-To"], "wahlen@example.org")
        part = message.get_body(("plain",))
        assert part is not None
        text = cast(EmailMessage, part).get_content()
        self.assertIn(
            "In der Veranstaltung „LDK“ ist eine neue Bewerbung eingegangen.", text
        )
        self.assertIn("Wahl: Landesvorstand", text)
        self.assertIn("Bewerber*in: Anna Antrag", text)
        self.assertIn("https://os.example.org/1/assignments/1", text)
        self.assertNotIn("Ich möchte", text)

        handler = AIOHandler()
        response = self.apply_with_mail(self.anna, handler)
        self.assert_status_code(response, 200)
        self.assertEqual(handler.emails, [])

    def test_setting_off(self) -> None:
        self.set_models({"meeting/1": {"gruene_notify_admins_new_application": False}})
        handler = AIOHandler()
        response = self.apply_with_mail(self.anna, handler)
        self.assert_status_code(response, 200)
        self.assertEqual(handler.emails, [])

    def test_admin_applying_for_someone_else_is_not_notified(self) -> None:
        self.create_person("bodo", [2], "Bodo", "Admin", "bodo@example.org")
        handler = AIOHandler()
        response = self.apply_with_mail(
            self.ada, handler, meeting_user_id=self.meeting_user(self.anna)
        )
        self.assert_status_code(response, 200)
        self.assertEqual(sorted(self.mails(handler)), ["bodo@example.org"])

    def test_group_with_permission(self) -> None:
        """Änderungswunsch Ä6: groups with the permission get the email, too."""
        self.set_models(
            {
                "group/4": {
                    "meeting_id": 1,
                    "name": "Wahlkommission",
                    "permissions": [
                        Permissions.Assignment.GRUENE_CAN_RECEIVE_NOTIFICATIONS
                    ],
                }
            }
        )
        self.create_person("carla", [4], "Carla", "Kommission", "carla@example.org")
        handler = AIOHandler()
        response = self.apply_with_mail(self.anna, handler)
        self.assert_status_code(response, 200)
        mails = self.mails(handler)
        self.assertEqual(sorted(mails), ["ada@example.org", "carla@example.org"])
        part = mails["carla@example.org"].get_body(("plain",))
        assert part is not None
        self.assertIn(
            "Diese Nachricht wurde automatisch verschickt, weil in der Veranstaltung "
            "die E-Mail-Benachrichtigung über neue Bewerbungen eingeschaltet ist und "
            "Sie zu einer Gruppe gehören, die sie erhält.",
            " ".join(cast(EmailMessage, part).get_content().split()),
        )
