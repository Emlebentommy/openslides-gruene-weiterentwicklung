# GRUENE: KI-Schnittstelle (Wunsch 13), Aktionen der KI-Zugänge.
import hashlib
from datetime import datetime, timezone
from time import time
from typing import Any

from openslides_backend.permissions.management_levels import OrganizationManagementLevel
from tests.system.action.base import BaseActionTestCase

TOKEN_HASH = hashlib.sha256(b"osmcp_test").hexdigest()


def timestamp_in(seconds: int) -> int:
    return round(time()) + seconds


def as_datetime(timestamp: int) -> datetime:
    return datetime.fromtimestamp(timestamp, timezone.utc)


class GrueneAiAccessTestCase(BaseActionTestCase):
    def create_access(self, id_: int = 1, user_id: int = 1, **data: Any) -> None:
        self.set_models(
            {
                f"gruene_ai_access/{id_}": {
                    "name": f"Zugang {id_}",
                    "user_id": user_id,
                    "token_hash": hashlib.sha256(f"osmcp_{id_}".encode()).hexdigest(),
                    "organization_id": 1,
                    **data,
                }
            }
        )

    def login_organization_admin(self) -> None:
        user_id = self.create_user(
            "orga",
            organization_management_level=OrganizationManagementLevel.CAN_MANAGE_ORGANIZATION,
        )
        self.login(user_id)

    def assert_superadmin_needed(self, action: str, data: dict[str, Any]) -> None:
        self.login_organization_admin()
        response = self.request(action, data)
        self.assert_status_code(response, 403)
        self.assertIn(
            "Missing OrganizationManagementLevel: superadmin",
            response.json["message"],
        )


class GrueneAiAccessCreateTest(GrueneAiAccessTestCase):
    def test_create(self) -> None:
        response = self.request(
            "gruene_ai_access.create",
            {"name": "Claude Code", "token_hash": TOKEN_HASH, "token_hint": "x7Qa"},
        )
        self.assert_status_code(response, 200)
        self.assertEqual(response.json["results"], [[{"id": 1}]])
        access = self.assert_model_exists(
            "gruene_ai_access/1",
            {
                "name": "Claude Code",
                "user_id": 1,
                "token_hash": TOKEN_HASH,
                "token_hint": "x7Qa",
                "read_only": False,
                "expires_at": None,
                "last_used_at": None,
                "organization_id": 1,
            },
        )
        self.assertLess(abs(access["created_at"].timestamp() - time()), 60)
        self.assert_model_exists("organization/1", {"gruene_ai_access_ids": [1]})

    def test_create_read_only_with_expiry(self) -> None:
        expires_at = timestamp_in(90 * 86400)
        response = self.request(
            "gruene_ai_access.create",
            {
                "name": "Nur lesen",
                "token_hash": TOKEN_HASH,
                "read_only": True,
                "expires_at": expires_at,
            },
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists(
            "gruene_ai_access/1",
            {"read_only": True, "expires_at": as_datetime(expires_at)},
        )

    def test_create_for_other_user_not_possible(self) -> None:
        response = self.request(
            "gruene_ai_access.create",
            {"name": "Fremd", "token_hash": TOKEN_HASH, "user_id": 2},
        )
        self.assert_status_code(response, 400)
        self.assertIn("must not contain {'user_id'}", response.json["message"])
        self.assert_model_not_exists("gruene_ai_access/1")

    def test_create_without_hash(self) -> None:
        response = self.request("gruene_ai_access.create", {"name": "Ohne"})
        self.assert_status_code(response, 400)
        self.assertIn("token_hash", response.json["message"])

    def test_create_key_instead_of_hash(self) -> None:
        # The plain key must never reach the server.
        response = self.request(
            "gruene_ai_access.create",
            {"name": "Klartext", "token_hash": "osmcp_" + "a" * 43},
        )
        self.assert_status_code(response, 400)
        self.assertIn("token_hash must match pattern", response.json["message"])

    def test_create_invalid_hint(self) -> None:
        response = self.request(
            "gruene_ai_access.create",
            {"name": "Hinweis", "token_hash": TOKEN_HASH, "token_hint": "a" * 9},
        )
        self.assert_status_code(response, 400)
        self.assertIn("token_hint must match pattern", response.json["message"])

    def test_create_duplicate_hash(self) -> None:
        self.create_access(token_hash=TOKEN_HASH)
        response = self.request(
            "gruene_ai_access.create", {"name": "Doppelt", "token_hash": TOKEN_HASH}
        )
        self.assert_status_code(response, 400)
        self.assertEqual(
            response.json["message"],
            "This key already exists. Please create a new one.",
        )

    def test_create_expiry_in_past(self) -> None:
        response = self.request(
            "gruene_ai_access.create",
            {
                "name": "Alt",
                "token_hash": TOKEN_HASH,
                "expires_at": timestamp_in(-60),
            },
        )
        self.assert_status_code(response, 400)
        self.assertEqual(
            response.json["message"], "The expiry date must be in the future."
        )

    def test_create_no_permission(self) -> None:
        self.assert_superadmin_needed(
            "gruene_ai_access.create", {"name": "Orga", "token_hash": TOKEN_HASH}
        )
        self.assert_model_not_exists("gruene_ai_access/1")

    def test_create_anonymous(self) -> None:
        response = self.request(
            "gruene_ai_access.create",
            {"name": "Anonym", "token_hash": TOKEN_HASH},
            anonymous=True,
        )
        self.assert_status_code(response, 403)
        self.assert_model_not_exists("gruene_ai_access/1")


class GrueneAiAccessUpdateTest(GrueneAiAccessTestCase):
    def test_update(self) -> None:
        self.create_access()
        expires_at = timestamp_in(3600)
        response = self.request(
            "gruene_ai_access.update",
            {
                "id": 1,
                "name": "Umbenannt",
                "read_only": True,
                "expires_at": expires_at,
            },
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists(
            "gruene_ai_access/1",
            {
                "name": "Umbenannt",
                "read_only": True,
                "expires_at": as_datetime(expires_at),
            },
        )

    def test_update_remove_expiry(self) -> None:
        self.create_access(expires_at=as_datetime(timestamp_in(3600)))
        response = self.request(
            "gruene_ai_access.update", {"id": 1, "expires_at": None}
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists("gruene_ai_access/1", {"expires_at": None})

    def test_update_access_of_other_superadmin(self) -> None:
        user_id = self.create_user(
            "zweite",
            organization_management_level=OrganizationManagementLevel.SUPERADMIN,
        )
        self.create_access(user_id=user_id)
        response = self.request("gruene_ai_access.update", {"id": 1, "read_only": True})
        self.assert_status_code(response, 200)
        self.assert_model_exists(
            "gruene_ai_access/1", {"read_only": True, "user_id": user_id}
        )

    def test_update_constant_fields(self) -> None:
        self.create_access()
        for field, value in (
            ("token_hash", TOKEN_HASH),
            ("user_id", 2),
            ("token_hint", "abcd"),
            ("last_used_at", timestamp_in(0)),
        ):
            response = self.request("gruene_ai_access.update", {"id": 1, field: value})
            self.assert_status_code(response, 400)
            self.assertIn(f"must not contain {{'{field}'}}", response.json["message"])

    def test_update_expiry_in_past(self) -> None:
        self.create_access()
        response = self.request(
            "gruene_ai_access.update", {"id": 1, "expires_at": timestamp_in(-1)}
        )
        self.assert_status_code(response, 400)
        self.assertEqual(
            response.json["message"], "The expiry date must be in the future."
        )

    def test_update_no_permission(self) -> None:
        self.create_access()
        self.assert_superadmin_needed(
            "gruene_ai_access.update", {"id": 1, "read_only": True}
        )
        self.assert_model_exists("gruene_ai_access/1", {"read_only": False})


class GrueneAiAccessDeleteTest(GrueneAiAccessTestCase):
    def test_delete(self) -> None:
        self.create_access()
        response = self.request("gruene_ai_access.delete", {"id": 1})
        self.assert_status_code(response, 200)
        self.assert_model_not_exists("gruene_ai_access/1")
        self.assert_model_exists("organization/1", {"gruene_ai_access_ids": None})

    def test_delete_no_permission(self) -> None:
        self.create_access()
        self.assert_superadmin_needed("gruene_ai_access.delete", {"id": 1})
        self.assert_model_exists("gruene_ai_access/1")


class GrueneAiAccessTouchTest(GrueneAiAccessTestCase):
    def test_touch_internal(self) -> None:
        self.create_access()
        response = self.request("gruene_ai_access.touch", {"id": 1}, internal=True)
        self.assert_status_code(response, 200)
        access = self.get_model("gruene_ai_access/1")
        self.assertLess(abs(access["last_used_at"].timestamp() - time()), 60)

    def test_touch_not_public(self) -> None:
        self.create_access()
        response = self.request("gruene_ai_access.touch", {"id": 1}, internal=False)
        self.assert_status_code(response, 400)
        self.assertEqual(
            response.json["message"], "Action gruene_ai_access.touch does not exist."
        )
        self.assert_model_exists("gruene_ai_access/1", {"last_used_at": None})


class GrueneAiSwitchTest(GrueneAiAccessTestCase):
    def test_switch_on(self) -> None:
        response = self.request(
            "organization.update", {"id": 1, "gruene_ai_enabled": True}
        )
        self.assert_status_code(response, 200)
        self.assert_model_exists("organization/1", {"gruene_ai_enabled": True})

    def test_switch_default_off(self) -> None:
        self.assertFalse(self.get_model("organization/1").get("gruene_ai_enabled"))

    def test_switch_needs_superadmin(self) -> None:
        self.login_organization_admin()
        response = self.request(
            "organization.update", {"id": 1, "gruene_ai_enabled": True}
        )
        self.assert_status_code(response, 403)
        self.assertFalse(self.get_model("organization/1").get("gruene_ai_enabled"))
