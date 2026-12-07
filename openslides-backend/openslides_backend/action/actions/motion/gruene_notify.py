"""GRUENE (Wunsch 9): E-Mail an die Admins einer Veranstaltung bei neuen Anträgen.

Ist meeting/gruene_notify_admins_new_motion gesetzt, bekommen nach
motion.create alle Mitglieder der Admin-Gruppe mit gültiger E-Mail-Adresse eine
Nachricht, außer der Person, die den Antrag eingereicht hat. Das gilt auch für
Änderungsanträge, aber nicht für Anträge, die eine andere Aktion anlegt
(Import, Weiterleitung).

Die Daten werden nach dem Schreiben noch in der Transaktion gelesen, verschickt
wird erst nach dem Commit. Fehler beim Versand werden protokolliert und
verhindern das Einreichen nie. Den neuen Antrag liefert der Datastore in dieser
Phase nur aus seinem Zwischenspeicher, die laufende Nummer (sequential_number)
steht deshalb nur im Ergebnis der Aktion.
"""

from collections.abc import Callable
from dataclasses import dataclass
from email.headerregistry import Address
from html import escape
from typing import Any

from ....services.database.commands import GetManyRequest
from ....shared.filters import FilterOperator
from ....shared.interfaces.logging import Logger
from ....shared.patterns import fqid_from_collection_and_id
from ...action import Action
from ...mixins.send_email_mixin import EmailSettings, EmailUtils
from ...util.typing import ActionData

GRUENE_NOTIFY_SETTING = "gruene_notify_admins_new_motion"

# Lange Antragstitel werden im Betreff gekürzt, der ganze Titel steht im Text.
GRUENE_SUBJECT_MOTION_MAX_LENGTH = 150

TEXTS = {
    "de": {
        "subject": "Neuer Antrag in {meeting}: {motion}",
        "subject_amendment": "Neuer Änderungsantrag in {meeting}: {motion}",
        "intro": "In der Veranstaltung „{meeting}“ wurde ein neuer Antrag eingereicht.",
        "intro_amendment": (
            "In der Veranstaltung „{meeting}“ wurde ein neuer Änderungsantrag "
            "eingereicht."
        ),
        "title": "Titel",
        "number": "Nummer",
        "submitters": "Antragsteller*in",
        "lead_motion": "Änderungsantrag zu",
        "link": "Antrag in OpenSlides öffnen",
        "footer": (
            "Diese Nachricht wurde automatisch verschickt, weil in der "
            "Veranstaltung die E-Mail-Benachrichtigung der Admins über neue "
            "Anträge eingeschaltet ist."
        ),
    },
    "en": {
        "subject": "New motion in {meeting}: {motion}",
        "subject_amendment": "New amendment in {meeting}: {motion}",
        "intro": "A new motion was submitted in the meeting “{meeting}”.",
        "intro_amendment": "A new amendment was submitted in the meeting “{meeting}”.",
        "title": "Title",
        "number": "Number",
        "submitters": "Submitters",
        "lead_motion": "Amendment to",
        "link": "Open the motion in OpenSlides",
        "footer": (
            "This message was sent automatically because the email notification "
            "of the admins about new motions is switched on in the meeting."
        ),
    },
}


@dataclass
class GrueneMail:
    from_: str
    to: str
    reply_to: str
    subject: str
    html: str
    plain: str


def gruene_user_name(user: dict[str, Any]) -> str:
    first_name = (user.get("first_name") or "").strip()
    last_name = (user.get("last_name") or "").strip()
    name = " ".join(part for part in (first_name, last_name) if part)
    name = name or user.get("username", "")
    if title := (user.get("title") or "").strip():
        name = f"{title} {name}"
    return name


def gruene_motion_label(motion: dict[str, Any]) -> str:
    title = motion.get("title", "")
    return f"{motion['number']} {title}" if motion.get("number") else title


def gruene_one_line(text: str, max_length: int = 0) -> str:
    """Joins the lines of the text and shortens it with an ellipsis."""
    text = " ".join(text.split())
    if max_length and len(text) > max_length:
        text = text[: max_length - 1].rstrip() + "…"
    return text


class GrueneNotifyAdminsMixin(Action):
    """
    Notifies the admins of the meeting about the motions created by this
    action. The ActionHandler collects the callbacks only for actions of the
    request, not for actions that another action executes.

    Other actions override gruene_prepare_mails, e.g. the applications of
    Wunsch 1 (assignment_candidate/gruene_application.py).
    """

    def get_on_success_transaction_based(
        self, action_data: ActionData
    ) -> Callable[[], None] | None:
        parent = super().get_on_success_transaction_based(action_data)
        self.gruene_mails: list[GrueneMail] = []

        def collect() -> None:
            if parent:
                parent()
            try:
                self.gruene_mails = self.gruene_prepare_mails()
            except Exception as e:
                self.logger.error(
                    f"GRUENE: Notification of the admins not prepared: {e!r}"
                )

        return collect

    def get_on_success(self, action_data: ActionData) -> Callable[[], None] | None:
        parent = super().get_on_success(action_data)

        def send() -> None:
            if parent:
                parent()
            gruene_send_mails(getattr(self, "gruene_mails", []), self.logger)

        return send

    def gruene_prepare_mails(self) -> list[GrueneMail]:
        mails: list[GrueneMail] = []
        for result in self.results:
            if isinstance(result, dict) and result.get("id"):
                mails.extend(
                    self.gruene_mails_for_motion(
                        result["id"], result.get("sequential_number")
                    )
                )
        return mails

    def gruene_get(self, collection: str, id_: int, fields: list[str]) -> Any:
        return self.datastore.get(
            fqid_from_collection_and_id(collection, id_),
            fields,
            lock_result=False,
            raise_exception=False,
        )

    def gruene_get_many(
        self, collection: str, ids: list[int], fields: list[str]
    ) -> dict[int, dict[str, Any]]:
        if not ids:
            return {}
        return self.datastore.get_many(
            [GetManyRequest(collection, ids, fields)], lock_result=False
        ).get(collection, {})

    def gruene_mails_for_motion(
        self, motion_id: int, sequential_number: int | None
    ) -> list[GrueneMail]:
        motion = self.gruene_get(
            "motion",
            motion_id,
            [
                "meeting_id",
                "title",
                "number",
                "lead_motion_id",
                "additional_submitter",
                "gruene_body_name",
            ],
        )
        meeting = self.gruene_get(
            "meeting",
            motion["meeting_id"],
            [
                "name",
                "language",
                "admin_group_id",
                "users_email_sender",
                "users_email_replyto",
                GRUENE_NOTIFY_SETTING,
            ],
        )
        if not meeting.get(GRUENE_NOTIFY_SETTING):
            return []
        recipients = self.gruene_recipients(meeting.get("admin_group_id"))
        if not recipients:
            return []
        sender = self.gruene_sender(meeting)
        if not sender:
            return []

        texts = TEXTS["de" if meeting.get("language") == "de" else "en"]
        meeting_name = meeting.get("name", "")
        rows = [(texts["title"], motion.get("title", ""))]
        if motion.get("number"):
            rows.append((texts["number"], motion["number"]))
        rows.append((texts["submitters"], self.gruene_submitters(motion_id, motion)))
        if lead_id := motion.get("lead_motion_id"):
            lead = self.gruene_get("motion", lead_id, ["title", "number"])
            rows.append((texts["lead_motion"], gruene_motion_label(lead)))
        url = self.gruene_get("organization", 1, ["url"]).get("url", "")
        link = (
            f"{url.rstrip('/')}/{motion['meeting_id']}/motions/{sequential_number}"
            if url and sequential_number
            else ""
        )

        amendment = "_amendment" if lead_id else ""
        subject = texts["subject" + amendment].format(
            meeting=gruene_one_line(meeting_name),
            motion=gruene_one_line(
                gruene_motion_label(motion), GRUENE_SUBJECT_MOTION_MAX_LENGTH
            ),
        )
        intro = texts["intro" + amendment].format(meeting=meeting_name)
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

    def gruene_sender(self, meeting: dict[str, Any]) -> tuple[str, str] | None:
        """
        Sender and reply address from the email settings of the meeting, or
        None if the sender address of the instance is not valid.
        """
        if not EmailUtils.check_email(EmailSettings.default_from_email):
            self.logger.error(
                "GRUENE: Notification of the admins not sent, the sender "
                f"address {EmailSettings.default_from_email} is not valid."
            )
            return None
        from_ = EmailSettings.default_from_email
        sender_name = (meeting.get("users_email_sender") or "").strip()
        if sender_name and not any(
            char in sender_name for char in EmailUtils.SENDER_NAME_FORBIDDEN_CHARS
        ):
            from_ = str(Address(sender_name, addr_spec=from_))
        reply_to = meeting.get("users_email_replyto") or ""
        if not EmailUtils.check_email(reply_to):
            reply_to = ""
        return from_, reply_to

    def gruene_recipients(self, admin_group_id: int | None) -> list[str]:
        """The email addresses of the admins, without the request user."""
        if not admin_group_id:
            return []
        group = self.gruene_get("group", admin_group_id, ["meeting_user_ids"])
        meeting_users = self.gruene_get_many(
            "meeting_user", group.get("meeting_user_ids") or [], ["user_id"]
        )
        user_ids = [
            user_id
            for meeting_user in meeting_users.values()
            if (user_id := meeting_user.get("user_id")) and user_id != self.user_id
        ]
        users = self.gruene_get_many("user", user_ids, ["email", "is_active"])
        recipients: dict[str, str] = {}
        for user_id in sorted(users):
            email = (users[user_id].get("email") or "").strip()
            if users[user_id].get("is_active") is False:
                continue
            if EmailUtils.check_email(email):
                recipients.setdefault(email.lower(), email)
        return list(recipients.values())

    def gruene_submitters(self, motion_id: int, motion: dict[str, Any]) -> str:
        names: list[str] = []
        if motion.get("gruene_body_name"):
            names.append(motion["gruene_body_name"])
        else:
            submitters = self.datastore.filter(
                "motion_submitter",
                FilterOperator("motion_id", "=", motion_id),
                ["meeting_user_id", "weight"],
                lock_result=False,
            )
            meeting_user_ids = [
                meeting_user_id
                for submitter in sorted(
                    submitters.values(), key=lambda s: s.get("weight") or 10000
                )
                if (meeting_user_id := submitter.get("meeting_user_id"))
            ]
            meeting_users = self.gruene_get_many(
                "meeting_user", meeting_user_ids, ["user_id"]
            )
            user_ids = [
                meeting_users[id_]["user_id"]
                for id_ in meeting_user_ids
                if meeting_users.get(id_, {}).get("user_id")
            ]
            users = self.gruene_get_many(
                "user", user_ids, ["username", "first_name", "last_name", "title"]
            )
            names.extend(
                gruene_user_name(users[id_]) for id_ in user_ids if id_ in users
            )
        if motion.get("additional_submitter"):
            names.append(motion["additional_submitter"])
        return ", ".join(names)


def gruene_send_mails(mails: list[GrueneMail], logger: Logger) -> None:
    """Sends the notifications. Errors are logged and never raised."""
    if not mails:
        return
    try:
        with EmailUtils.get_mail_connection() as client:
            for mail in mails:
                try:
                    ok, errors = EmailUtils.send_email_safe(
                        client,
                        logger,
                        mail.from_,
                        mail.to,
                        mail.subject,
                        mail.html,
                        mail.plain,
                        mail.reply_to,
                    )
                except Exception as e:
                    logger.error(
                        f"GRUENE: Notification of the admins to {mail.to} "
                        f"not sent: {e!r}"
                    )
                    continue
                if not ok or errors:
                    logger.error(
                        f"GRUENE: Notification of the admins to {mail.to} "
                        f"not sent: {errors}"
                    )
    except Exception as e:
        logger.error(
            "GRUENE: Notification of the admins not sent, mail server "
            f"{EmailSettings.host}:{EmailSettings.port}: {e!r}"
        )
