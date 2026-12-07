"""GRUENE: Kopfzeilen mit Umlauten (Korrektur in send_email_mixin.py)."""

from email.header import decode_header, make_header
from email.headerregistry import Address

from openslides_backend.action.mixins.send_email_mixin import EmailUtils
from tests.system.action.base import BaseActionTestCase
from tests.system.action.mail_base import (
    AIOHandler,
    AiosmtpdServerManager,
    set_test_email_settings,
)


def decoded_header(data: str, name: str) -> str:
    """
    Unfolds a header of the raw mail and decodes it strictly by RFC 2047, as
    mail clients do: whitespace between two encoded words is dropped.
    """
    value = ""
    for line in data.split("\r\n\r\n", 1)[0].split("\r\n"):
        if value and line[:1] in (" ", "\t"):
            value += line
        elif value:
            break
        elif line.lower().startswith(name.lower() + ":"):
            value = line[len(name) + 1 :]
    return str(make_header(decode_header(value.strip())))


class GrueneSendEmailTest(BaseActionTestCase):
    def setUp(self) -> None:
        super().setUp()
        set_test_email_settings()

    def send(self, subject: str, sender: str = "noreply@example.com") -> str:
        handler = AIOHandler()
        with AiosmtpdServerManager(handler):
            with EmailUtils.get_mail_connection() as client:
                EmailUtils.send_email(
                    client, sender, "ada@example.org", subject, "<p>Text</p>"
                )
        self.assertEqual(len(handler.emails), 1)
        return handler.emails[0]["data"]

    def test_umlauts_after_long_ascii_part(self) -> None:
        subject = (
            "Neuer Antrag in Test Wunsch 9 (E-Mail an die Admins): "
            "01 Mobilität für alle (11:14:05)"
        )
        self.assertEqual(decoded_header(self.send(subject), "Subject"), subject)

    def test_long_subject_with_many_umlauts(self) -> None:
        for subject in (
            "Neuer Antrag in Landesdelegiertenkonferenz Bündnis 90/Die Grünen "
            "Thüringen: A12 Mobilität für Ältere und Jüngere in Städten und "
            "Dörfern – Ä Ö Ü ß",
            "Neuer Antrag in Test Wunsch 9 (E-Mail an die Admins): 05 Mobilität "
            "für alle Ä Ö Ü ß lange Zeile damit gefaltet wird",
        ):
            with self.subTest(subject=subject):
                data = self.send(subject)
                self.assertEqual(decoded_header(data, "Subject"), subject)

    def test_sender_name_with_umlauts(self) -> None:
        name = "Bündnis 90 Die Grünen Landesverband Thüringen Antragskommission"
        sender = str(Address(name, addr_spec="noreply@example.com"))
        data = self.send("Test", sender)
        self.assertEqual(decoded_header(data, "From"), f"{name} <noreply@example.com>")

    def test_plain_text_body_unchanged(self) -> None:
        handler = AIOHandler()
        with AiosmtpdServerManager(handler):
            with EmailUtils.get_mail_connection() as client:
                EmailUtils.send_email(
                    client,
                    "noreply@example.com",
                    "ada@example.org",
                    "Test",
                    "Hi\r\nThis is some plain text content!",
                    html=False,
                )
        self.assertIn("Content-Transfer-Encoding: 7bit", handler.emails[0]["data"])
        self.assertIn(
            "Hi\r\nThis is some plain text content!", handler.emails[0]["data"]
        )
