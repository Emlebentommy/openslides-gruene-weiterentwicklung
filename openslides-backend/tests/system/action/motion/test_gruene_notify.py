"""GRUENE (Wunsch 9): E-Mail an die Admins bei neuen Anträgen."""

from email import message_from_string, policy
from email.message import EmailMessage
from typing import Any, cast

from openslides_backend.permissions.permissions import Permission, Permissions
from openslides_backend.shared.util import ONE_ORGANIZATION_FQID
from tests.system.action.base import BaseActionTestCase
from tests.system.action.mail_base import (
    AIOHandler,
    AiosmtpdServerManager,
    set_test_email_settings,
)


class MotionGrueneNotifyTest(BaseActionTestCase):
    """
    Meeting 1 with the admin group 2. Anna (group 3) may create motions,
    Ada and Bodo are admins with an email address.
    """

    def setUp(self) -> None:
        super().setUp()
        self.create_meeting(
            meeting_data={
                "name": "Landesparteitag",
                "language": "de",
                "gruene_notify_admins_new_motion": True,
                "users_email_sender": "Grüne LV",
                "users_email_replyto": "antraege@example.org",
            }
        )
        self.set_models({ONE_ORGANIZATION_FQID: {"url": "https://os.example.org/"}})
        self.set_group_permissions(
            3,
            [Permissions.Motion.CAN_CREATE, Permissions.Motion.CAN_CREATE_AMENDMENTS],
        )
        self.anna = self.create_person("anna", [3], "Anna", "Antrag", "a@example.org")
        self.ada = self.create_person("ada", [2], "Ada", "Admin", "ada@example.org")
        self.bodo = self.create_person("bodo", [2], "Bodo", "Admin", "bodo@example.org")
        set_test_email_settings()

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

    def create_motion_as(
        self,
        user_id: int,
        handler: AIOHandler | None = None,
        meeting_id: int = 1,
        **data: Any,
    ) -> Any:
        self.login(user_id)
        meeting_user_id = next(
            id_
            for id_ in self.get_model(f"user/{user_id}")["meeting_user_ids"]
            if self.get_model(f"meeting_user/{id_}")["meeting_id"] == meeting_id
        )
        payload = {
            "title": "Mobilität für alle",
            "meeting_id": meeting_id,
            "text": "<p>Text</p>",
            "submitter_meeting_user_ids": [meeting_user_id],
            **data,
        }
        if handler is None:
            return self.request("motion.create", payload)
        with AiosmtpdServerManager(handler):
            return self.request("motion.create", payload)

    def mails(self, handler: AIOHandler) -> dict[str, EmailMessage]:
        """The sent mails by recipient."""
        result = {}
        for mail in handler.emails:
            message = cast(
                EmailMessage, message_from_string(mail["data"], policy=policy.default)
            )
            for recipient in mail["to"]:
                result[recipient] = message
        return result

    def plain(self, message: EmailMessage) -> str:
        part = message.get_body(("plain",))
        assert part is not None
        return cast(EmailMessage, part).get_content()

    def html(self, message: EmailMessage) -> str:
        part = message.get_body(("html",))
        assert part is not None
        return cast(EmailMessage, part).get_content()

    def test_notify_admins(self) -> None:
        handler = AIOHandler()
        response = self.create_motion_as(self.anna, handler)
        self.assert_status_code(response, 200)
        mails = self.mails(handler)
        self.assertEqual(sorted(mails), ["ada@example.org", "bodo@example.org"])
        message = mails["ada@example.org"]
        self.assertEqual(message["To"], "ada@example.org")
        self.assertEqual(
            message["Subject"],
            "Neuer Antrag in Landesparteitag: 01 Mobilität für alle",
        )
        self.assertEqual(message["From"], "Grüne LV <noreply@example.com>")
        self.assertEqual(message["Reply-To"], "antraege@example.org")
        text = self.plain(message)
        self.assertIn(
            "In der Veranstaltung „Landesparteitag“ wurde ein neuer Antrag eingereicht.",
            text,
        )
        self.assertIn("Titel: Mobilität für alle", text)
        self.assertIn("Nummer: 01", text)
        self.assertIn("Antragsteller*in: Anna Antrag", text)
        self.assertIn("https://os.example.org/1/motions/1", text)
        self.assertIn('href="https://os.example.org/1/motions/1"', self.html(message))

    def test_setting_off(self) -> None:
        self.set_models({"meeting/1": {"gruene_notify_admins_new_motion": False}})
        handler = AIOHandler()
        response = self.create_motion_as(self.anna, handler)
        self.assert_status_code(response, 200)
        self.assertEqual(handler.emails, [])

    def test_admin_as_submitter_not_notified(self) -> None:
        handler = AIOHandler()
        response = self.create_motion_as(self.ada, handler)
        self.assert_status_code(response, 200)
        self.assertEqual(sorted(self.mails(handler)), ["bodo@example.org"])

    def test_only_admins_with_valid_email(self) -> None:
        self.create_person("cleo", [2], "Cleo", "Ohnemail", "")
        self.create_person("dana", [2], "Dana", "Falsch", "keine-adresse")
        self.create_person("emil", [1, 3], "Emil", "Delegiert", "emil@example.org")
        self.create_person("ida", [2], "Ida", "Doppelt", "ADA@example.org")
        inactive = self.create_person("ina", [2], "Ina", "Inaktiv", "ina@example.org")
        self.set_models({f"user/{inactive}": {"is_active": False}})
        handler = AIOHandler()
        response = self.create_motion_as(self.anna, handler)
        self.assert_status_code(response, 200)
        self.assertEqual(
            sorted(self.mails(handler)), ["ada@example.org", "bodo@example.org"]
        )

    def test_amendment(self) -> None:
        self.create_motion(1, 5, motion_data={"title": "Leitantrag", "number": "A1"})
        handler = AIOHandler()
        response = self.create_motion_as(
            self.anna, handler, title="Ergänzung", lead_motion_id=5
        )
        self.assert_status_code(response, 200)
        message = self.mails(handler)["bodo@example.org"]
        self.assertEqual(
            message["Subject"],
            "Neuer Änderungsantrag in Landesparteitag: A1-Ä01 Ergänzung",
        )
        self.assertIn("Änderungsantrag zu: A1 Leitantrag", self.plain(message))

    def test_body_and_additional_submitter(self) -> None:
        handler = AIOHandler()
        response = self.create_motion_as(
            self.anna,
            handler,
            gruene_body_name="Kreisvorstand KV Erfurt",
            gruene_body_resolution_date=1764979200,
            gruene_body_contact="vorstand@example.org",
        )
        self.assert_status_code(response, 200)
        text = self.plain(self.mails(handler)["ada@example.org"])
        self.assertIn("Antragsteller*in: Kreisvorstand KV Erfurt", text)
        self.assertNotIn("Anna", text)
        self.assertNotIn("vorstand@example.org", text)

    def test_english_meeting_and_escaping(self) -> None:
        self.create_meeting(
            4,
            meeting_data={
                "name": "Annual meeting",
                "language": "en",
                "gruene_notify_admins_new_motion": True,
            },
        )
        self.set_group_permissions(6, [Permissions.Motion.CAN_CREATE])
        self.set_user_groups(self.anna, [3, 6])
        self.create_person("eve", [5], "Eve", "Admin", "eve@example.org")
        handler = AIOHandler()
        response = self.create_motion_as(
            self.anna, handler, meeting_id=4, title="Bus <b>&</b> Bahn"
        )
        self.assert_status_code(response, 200)
        mails = self.mails(handler)
        self.assertEqual(sorted(mails), ["eve@example.org"])
        message = mails["eve@example.org"]
        self.assertTrue(message["Subject"].startswith("New motion in Annual meeting: "))
        self.assertTrue(message["Subject"].endswith(" Bus <b>&</b> Bahn"))
        self.assertIn("Submitters: Anna Antrag", self.plain(message))
        self.assertIn("Bus &lt;b&gt;&amp;&lt;/b&gt; Bahn", self.html(message))

    def test_long_title_shortened_in_subject(self) -> None:
        title = "Ein sehr langer Titel für einen Antrag " * 6
        handler = AIOHandler()
        response = self.create_motion_as(self.anna, handler, title=title)
        self.assert_status_code(response, 200)
        message = self.mails(handler)["ada@example.org"]
        motion_part = message["Subject"].split(": ", 1)[1]
        self.assertEqual(len(motion_part), 150)
        self.assertTrue(motion_part.startswith("01 Ein sehr langer Titel"))
        self.assertTrue(motion_part.endswith("…"))
        self.assertIn(f"Titel: {title.strip()}", self.plain(message))

    def test_line_breaks_in_subject(self) -> None:
        self.set_models({"meeting/1": {"name": "Landes-\nparteitag"}})
        handler = AIOHandler()
        response = self.create_motion_as(
            self.anna, handler, title="Erste Zeile\nzweite Zeile"
        )
        self.assert_status_code(response, 200)
        self.assertEqual(
            self.mails(handler)["ada@example.org"]["Subject"],
            "Neuer Antrag in Landes- parteitag: 01 Erste Zeile zweite Zeile",
        )

    def test_no_url(self) -> None:
        self.set_models({ONE_ORGANIZATION_FQID: {"url": None}})
        handler = AIOHandler()
        response = self.create_motion_as(self.anna, handler)
        self.assert_status_code(response, 200)
        message = self.mails(handler)["ada@example.org"]
        self.assertNotIn("/motions/", self.plain(message))
        self.assertNotIn("href", self.html(message))

    def test_mail_server_unreachable(self) -> None:
        response = self.create_motion_as(self.anna)
        self.assert_status_code(response, 200)
        self.assert_model_exists("motion/1", {"title": "Mobilität für alle"})

    def test_invalid_sender_name(self) -> None:
        self.set_models({"meeting/1": {"users_email_sender": "Grüne [LV]"}})
        handler = AIOHandler()
        response = self.create_motion_as(self.anna, handler)
        self.assert_status_code(response, 200)
        self.assertEqual(
            self.mails(handler)["ada@example.org"]["From"], "noreply@example.com"
        )

    def test_failed_create_sends_nothing(self) -> None:
        handler = AIOHandler()
        response = self.create_motion_as(self.anna, handler, lead_motion_id=42)
        self.assert_status_code(response, 400)
        self.assertEqual(handler.emails, [])

    def test_forwarded_motion_sends_nothing(self) -> None:
        self.create_meeting(4)
        self.set_user_groups(1, [1, 4])
        self.set_models(
            {
                "meeting/4": {"gruene_notify_admins_new_motion": True},
                "committee/60": {"forward_to_committee_ids": [63]},
                "motion_state/1": {"allow_motion_forwarding": True},
            }
        )
        self.create_person("ole", [5], "Ole", "Ziel", "ole@example.org")
        self.create_motion(1, 5, motion_data={"text": "<p>Text</p>"})
        handler = AIOHandler()
        self.login(1)
        with AiosmtpdServerManager(handler):
            response = self.request(
                "motion.create_forwarded",
                {
                    "meeting_id": 4,
                    "title": "Weitergeleitet",
                    "text": "<p>Text</p>",
                    "origin_id": 5,
                },
            )
        self.assert_status_code(response, 200)
        self.assertEqual(handler.emails, [])

    def test_setting_needs_manage_settings(self) -> None:
        self.login(self.anna)
        response = self.request(
            "meeting.update", {"id": 1, "gruene_notify_admins_new_motion": False}
        )
        self.assert_status_code(response, 403)
        self.login(1)
        response = self.request(
            "meeting.update", {"id": 1, "gruene_notify_admins_new_motion": False}
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists(
            "meeting/1", {"gruene_notify_admins_new_motion": False}
        )

    # Änderungswunsch Ä6: groups with motion.gruene_can_receive_notifications

    def add_group(self, group_id: int, permissions: list[Permission]) -> None:
        self.set_models(
            {
                f"group/{group_id}": {
                    "meeting_id": 1,
                    "name": f"Gruppe {group_id}",
                    "permissions": permissions,
                }
            }
        )

    def meeting_user_id(self, user_id: int) -> int:
        return self.get_model(f"user/{user_id}")["meeting_user_ids"][0]

    def test_group_with_permission(self) -> None:
        self.add_group(4, [Permissions.Motion.GRUENE_CAN_RECEIVE_NOTIFICATIONS])
        self.create_person("carla", [4], "Carla", "Kommission", "carla@example.org")
        self.create_person("dora", [3], "Dora", "Delegierte", "dora@example.org")
        handler = AIOHandler()
        response = self.create_motion_as(self.anna, handler)
        self.assert_status_code(response, 200)
        mails = self.mails(handler)
        self.assertEqual(
            sorted(mails), ["ada@example.org", "bodo@example.org", "carla@example.org"]
        )
        self.assertIn(
            "Diese Nachricht wurde automatisch verschickt, weil in der Veranstaltung "
            "die E-Mail-Benachrichtigung über neue Anträge eingeschaltet ist und Sie "
            "zu einer Gruppe gehören, die sie erhält.",
            " ".join(self.plain(mails["carla@example.org"]).split()),
        )

    def test_group_with_permission_setting_off(self) -> None:
        self.set_models({"meeting/1": {"gruene_notify_admins_new_motion": False}})
        self.add_group(4, [Permissions.Motion.GRUENE_CAN_RECEIVE_NOTIFICATIONS])
        self.create_person("carla", [4], "Carla", "Kommission", "carla@example.org")
        handler = AIOHandler()
        response = self.create_motion_as(self.anna, handler)
        self.assert_status_code(response, 200)
        self.assertEqual(handler.emails, [])

    def test_restricted_state(self) -> None:
        """Only people who may see the motion in its state get the email."""
        self.set_models(
            {"motion_state/1": {"restrictions": ["motion.can_see_internal"]}}
        )
        self.add_group(4, [Permissions.Motion.GRUENE_CAN_RECEIVE_NOTIFICATIONS])
        self.add_group(
            5,
            [
                Permissions.Motion.GRUENE_CAN_RECEIVE_NOTIFICATIONS,
                Permissions.Motion.CAN_SEE_INTERNAL,
            ],
        )
        # Motion managers may see internal motions, the permission for the
        # notification comes from another group.
        self.add_group(6, [Permissions.Motion.CAN_MANAGE])
        self.create_person("carla", [4], "Carla", "Kommission", "carla@example.org")
        self.create_person("emil", [5], "Emil", "Präsidium", "emil@example.org")
        self.create_person("frieda", [4, 6], "Frieda", "Büro", "frieda@example.org")
        handler = AIOHandler()
        response = self.create_motion_as(self.anna, handler)
        self.assert_status_code(response, 200)
        self.assertEqual(
            sorted(self.mails(handler)),
            [
                "ada@example.org",
                "bodo@example.org",
                "emil@example.org",
                "frieda@example.org",
            ],
        )

    def test_is_submitter_restriction(self) -> None:
        """Only admins and submitters may see the motion."""
        self.set_models({"motion_state/1": {"restrictions": ["is_submitter"]}})
        self.add_group(4, [Permissions.Motion.GRUENE_CAN_RECEIVE_NOTIFICATIONS])
        carla = self.create_person(
            "carla", [4], "Carla", "Kommission", "carla@example.org"
        )
        self.create_person("dora", [4], "Dora", "Kommission", "dora@example.org")
        handler = AIOHandler()
        response = self.create_motion_as(
            self.ada,
            handler,
            submitter_meeting_user_ids=[self.meeting_user_id(carla)],
        )
        self.assert_status_code(response, 200)
        self.assertEqual(
            sorted(self.mails(handler)), ["bodo@example.org", "carla@example.org"]
        )

    def test_amendment_to_restricted_lead_motion(self) -> None:
        """For an amendment, the lead motion must be visible as well."""
        self.set_models(
            {
                "motion_state/2": {
                    "name": "intern",
                    "weight": 2,
                    "workflow_id": 1,
                    "meeting_id": 1,
                    "restrictions": ["motion.can_see_internal"],
                }
            }
        )
        self.create_motion(
            1, 5, state_id=2, motion_data={"title": "Leitantrag", "number": "A1"}
        )
        self.add_group(4, [Permissions.Motion.GRUENE_CAN_RECEIVE_NOTIFICATIONS])
        self.add_group(
            5,
            [
                Permissions.Motion.GRUENE_CAN_RECEIVE_NOTIFICATIONS,
                Permissions.Motion.CAN_SEE_INTERNAL,
            ],
        )
        self.create_person("carla", [4], "Carla", "Kommission", "carla@example.org")
        self.create_person("emil", [5], "Emil", "Präsidium", "emil@example.org")
        handler = AIOHandler()
        response = self.create_motion_as(
            self.anna, handler, title="Ergänzung", lead_motion_id=5
        )
        self.assert_status_code(response, 200)
        self.assertEqual(
            sorted(self.mails(handler)),
            ["ada@example.org", "bodo@example.org", "emil@example.org"],
        )

    def test_locked_out_not_notified(self) -> None:
        self.add_group(4, [Permissions.Motion.GRUENE_CAN_RECEIVE_NOTIFICATIONS])
        carla = self.create_person(
            "carla", [4], "Carla", "Kommission", "carla@example.org"
        )
        self.set_models(
            {f"meeting_user/{self.meeting_user_id(carla)}": {"locked_out": True}}
        )
        handler = AIOHandler()
        response = self.create_motion_as(self.anna, handler)
        self.assert_status_code(response, 200)
        self.assertEqual(
            sorted(self.mails(handler)), ["ada@example.org", "bodo@example.org"]
        )

    def test_same_address_once(self) -> None:
        self.add_group(4, [Permissions.Motion.GRUENE_CAN_RECEIVE_NOTIFICATIONS])
        self.create_person("carla", [4], "Carla", "Kommission", "Ada@example.org")
        handler = AIOHandler()
        response = self.create_motion_as(self.anna, handler)
        self.assert_status_code(response, 200)
        self.assertEqual(len(handler.emails), 2)
        self.assertEqual(
            sorted(self.mails(handler)), ["ada@example.org", "bodo@example.org"]
        )

    def test_submitter_with_permission_not_notified(self) -> None:
        self.set_group_permissions(
            3,
            [
                Permissions.Motion.CAN_CREATE,
                Permissions.Motion.GRUENE_CAN_RECEIVE_NOTIFICATIONS,
            ],
        )
        handler = AIOHandler()
        response = self.create_motion_as(self.anna, handler)
        self.assert_status_code(response, 200)
        self.assertEqual(
            sorted(self.mails(handler)), ["ada@example.org", "bodo@example.org"]
        )
