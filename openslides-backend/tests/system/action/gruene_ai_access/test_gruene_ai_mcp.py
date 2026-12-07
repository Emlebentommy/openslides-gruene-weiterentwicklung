# GRUENE: KI-Schnittstelle (Wunsch 13), der MCP-Endpunkt /system/mcp.
import hashlib
import json
from datetime import datetime, timezone
from time import time
from typing import Any
from unittest.mock import patch

from openslides_backend.action.action_handler import ActionHandler
from openslides_backend.gruene_ai.tools import DOCS_PATH
from openslides_backend.permissions.management_levels import OrganizationManagementLevel
from openslides_backend.shared.filters import FilterOperator
from tests.system.action.base import BaseActionTestCase
from tests.util import Response

MCP_URL = "/system/mcp"
TOKEN = "osmcp_" + "a" * 43
OTHER_TOKEN = "osmcp_" + "b" * 43
MODERN = "2026-07-28"
LEGACY = "2025-06-18"
META_VERSION = "io.modelcontextprotocol/protocolVersion"
TOOL_NAMES = [
    "overview",
    "meeting_overview",
    "get_models",
    "describe_collection",
    "list_actions",
    "describe_action",
    "execute_actions",
]
NOT_EXECUTED = "OpenSlides did not execute the actions. "


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def as_datetime(timestamp: float) -> datetime:
    return datetime.fromtimestamp(round(timestamp), timezone.utc)


class GrueneAiMcpTestCase(BaseActionTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.set_models(
            {
                "organization/1": {"gruene_ai_enabled": True},
                "gruene_ai_access/1": {
                    "name": "Test",
                    "user_id": 1,
                    "token_hash": token_hash(TOKEN),
                    "token_hint": "aaaa",
                    "organization_id": 1,
                },
            }
        )
        self.rpc_id = 0

    def mcp(
        self,
        body: Any,
        token: str | None = TOKEN,
        headers: dict[str, str] | None = None,
    ) -> Response:
        all_headers = dict(headers or {})
        if token is not None:
            all_headers["Authorization"] = f"Bearer {token}"
        response = self.anon_client.post(MCP_URL, json=body, headers=all_headers)
        self.connection.commit()
        return response

    def rpc(
        self,
        method: str,
        params: dict[str, Any] | None = None,
        modern: bool = False,
        token: str | None = TOKEN,
        headers: dict[str, str] | None = None,
    ) -> Response:
        self.rpc_id += 1
        params = dict(params or {})
        all_headers = dict(headers or {})
        if modern:
            params["_meta"] = {META_VERSION: MODERN}
            all_headers["MCP-Protocol-Version"] = MODERN
        body = {
            "jsonrpc": "2.0",
            "id": self.rpc_id,
            "method": method,
            "params": params,
        }
        return self.mcp(body, token, all_headers)

    def call(
        self,
        tool: str,
        arguments: dict[str, Any] | None = None,
        modern: bool = False,
    ) -> dict[str, Any]:
        response = self.rpc(
            "tools/call", {"name": tool, "arguments": arguments or {}}, modern
        )
        self.assert_status_code(response, 200)
        self.assertNotIn("error", response.json)
        return response.json["result"]

    def tool(self, tool: str, arguments: dict[str, Any] | None = None) -> Any:
        """Calls a tool which must succeed. Returns its parsed result."""
        result = self.call(tool, arguments)
        text = result["content"][0]["text"]
        self.assertFalse(result["isError"], text)
        return json.loads(text)

    def tool_error(self, tool: str, arguments: dict[str, Any] | None = None) -> str:
        """Calls a tool which must fail. Returns the error text."""
        result = self.call(tool, arguments)
        self.assertTrue(result["isError"], result)
        return result["content"][0]["text"]

    def execute(self, *actions: tuple[str, list[dict[str, Any]]]) -> Any:
        return self.tool(
            "execute_actions",
            {"actions": [{"action": name, "data": data} for name, data in actions]},
        )

    def execute_error(self, *actions: tuple[str, list[dict[str, Any]]]) -> str:
        return self.tool_error(
            "execute_actions",
            {"actions": [{"action": name, "data": data} for name, data in actions]},
        )

    def assert_access_error(
        self, response: Response, status: int, message: str
    ) -> None:
        self.assertEqual(response.status_code, status)
        self.assertEqual(response.json["error"]["code"], -32001)
        self.assertIn(message, response.json["error"]["message"])
        self.assertNotIn("result", response.json)


class GrueneAiMcpProtocolTest(GrueneAiMcpTestCase):
    def test_initialize(self) -> None:
        response = self.rpc(
            "initialize",
            {
                "protocolVersion": LEGACY,
                "capabilities": {},
                "clientInfo": {"name": "test", "version": "1"},
            },
        )
        self.assert_status_code(response, 200)
        result = response.json["result"]
        self.assertEqual(result["protocolVersion"], LEGACY)
        self.assertEqual(result["capabilities"], {"tools": {"listChanged": False}})
        self.assertEqual(result["serverInfo"]["name"], "openslides-gruene")
        self.assertIn("overview", result["instructions"])
        self.assertNotIn("resultType", result)

    def test_initialize_unknown_version(self) -> None:
        response = self.rpc("initialize", {"protocolVersion": "2024-11-05"})
        self.assertEqual(response.json["result"]["protocolVersion"], "2025-11-25")

    def test_notification(self) -> None:
        response = self.mcp({"jsonrpc": "2.0", "method": "notifications/initialized"})
        self.assertEqual(response.status_code, 202)
        self.assertEqual(response.data, b"")

    def test_tools_list(self) -> None:
        response = self.rpc("tools/list")
        self.assert_status_code(response, 200)
        result = response.json["result"]
        tools = {tool["name"]: tool for tool in result["tools"]}
        self.assertEqual(list(tools), TOOL_NAMES)
        self.assertTrue(tools["overview"]["annotations"]["readOnlyHint"])
        execute = tools["execute_actions"]["annotations"]
        self.assertFalse(execute["readOnlyHint"])
        self.assertTrue(execute["destructiveHint"])
        self.assertEqual(tools["get_models"]["inputSchema"]["required"], ["collection"])
        self.assertNotIn("ttlMs", result)
        self.assertNotIn("resultType", result)

    def test_discover(self) -> None:
        response = self.rpc("server/discover", modern=True)
        self.assert_status_code(response, 200)
        result = response.json["result"]
        self.assertEqual(result["resultType"], "complete")
        self.assertEqual(
            result["supportedVersions"],
            [MODERN, "2025-11-25", "2025-06-18", "2025-03-26"],
        )
        self.assertEqual(result["capabilities"], {"tools": {}})
        self.assertEqual(result["cacheScope"], "private")
        self.assertIn("overview", result["instructions"])
        self.assertEqual(
            result["_meta"]["io.modelcontextprotocol/serverInfo"]["name"],
            "openslides-gruene",
        )

    def test_tools_list_modern(self) -> None:
        response = self.rpc("tools/list", modern=True)
        self.assert_status_code(response, 200)
        result = response.json["result"]
        self.assertEqual(result["resultType"], "complete")
        self.assertEqual(result["ttlMs"], 300_000)
        self.assertEqual(result["cacheScope"], "private")
        self.assertEqual([tool["name"] for tool in result["tools"]], TOOL_NAMES)

    def test_call_modern(self) -> None:
        result = self.call("overview", modern=True)
        self.assertEqual(result["resultType"], "complete")
        self.assertFalse(result["isError"])
        self.assertEqual(
            json.loads(result["content"][0]["text"])["ai_access"]["name"], "Test"
        )

    def test_modern_without_header(self) -> None:
        response = self.mcp(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/list",
                "params": {"_meta": {META_VERSION: MODERN}},
            }
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json["error"]["code"], -32020)

    def test_modern_header_mismatch(self) -> None:
        response = self.mcp(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/list",
                "params": {"_meta": {META_VERSION: MODERN}},
            },
            headers={"MCP-Protocol-Version": "2025-11-25"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json["error"]["code"], -32020)

    def test_modern_header_without_meta(self) -> None:
        response = self.mcp(
            {"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
            headers={"MCP-Protocol-Version": MODERN},
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json["error"]["code"], -32020)

    def test_legacy_header(self) -> None:
        response = self.mcp(
            {"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
            headers={"MCP-Protocol-Version": LEGACY},
        )
        self.assert_status_code(response, 200)
        self.assertNotIn("resultType", response.json["result"])

    def test_unsupported_version(self) -> None:
        response = self.mcp(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/list",
                "params": {"_meta": {META_VERSION: "2099-01-01"}},
            },
            headers={"MCP-Protocol-Version": "2099-01-01"},
        )
        self.assertEqual(response.status_code, 400)
        error = response.json["error"]
        self.assertEqual(error["code"], -32022)
        self.assertEqual(error["data"]["requested"], "2099-01-01")
        self.assertIn(MODERN, error["data"]["supported"])

    def test_unknown_method_modern(self) -> None:
        response = self.rpc("resources/list", modern=True)
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json["error"]["code"], -32601)

    def test_unknown_method_legacy(self) -> None:
        response = self.rpc("resources/list")
        self.assert_status_code(response, 200)
        self.assertEqual(response.json["error"]["code"], -32601)

    def test_ping(self) -> None:
        response = self.rpc("ping")
        self.assert_status_code(response, 200)
        self.assertEqual(response.json, {"jsonrpc": "2.0", "id": 1, "result": {}})

    def test_parse_error(self) -> None:
        response = self.anon_client.post(
            MCP_URL,
            data="{no json",
            content_type="application/json",
            headers={"Authorization": f"Bearer {TOKEN}"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json["error"]["code"], -32700)

    def test_invalid_request(self) -> None:
        response = self.mcp({"jsonrpc": "1.0", "id": 7, "method": "ping"})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json["id"], 7)
        self.assertEqual(response.json["error"]["code"], -32600)

    def test_invalid_params(self) -> None:
        response = self.mcp({"jsonrpc": "2.0", "id": 1, "method": "ping", "params": 3})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json["error"]["code"], -32602)

    def test_batch(self) -> None:
        response = self.mcp(
            [
                {"jsonrpc": "2.0", "id": 1, "method": "ping"},
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
            ]
        )
        self.assert_status_code(response, 200)
        self.assertEqual(response.json, [{"jsonrpc": "2.0", "id": 1, "result": {}}])

    def test_batch_only_notifications(self) -> None:
        response = self.mcp([{"jsonrpc": "2.0", "method": "notifications/initialized"}])
        self.assertEqual(response.status_code, 202)

    def test_get(self) -> None:
        response = self.anon_client.get(
            MCP_URL, headers={"Authorization": f"Bearer {TOKEN}"}
        )
        self.assertEqual(response.status_code, 405)
        self.assertEqual(response.headers["Allow"], "POST")

    def test_trailing_slash(self) -> None:
        response = self.anon_client.post(
            MCP_URL + "/",
            json={"jsonrpc": "2.0", "id": 1, "method": "ping"},
            headers={"Authorization": f"Bearer {TOKEN}"},
        )
        self.assert_status_code(response, 200)

    def test_foreign_origin(self) -> None:
        response = self.rpc("ping", headers={"Origin": "https://evil.example"})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json["error"]["message"], "Origin not allowed.")

    def test_own_origin(self) -> None:
        response = self.rpc("ping", headers={"Origin": "http://localhost"})
        self.assert_status_code(response, 200)

    def test_own_origin_behind_proxy(self) -> None:
        response = self.rpc(
            "ping",
            headers={
                "Origin": "https://os.example",
                "X-Forwarded-Host": "os.example",
            },
        )
        self.assert_status_code(response, 200)

    def test_unknown_tool(self) -> None:
        response = self.rpc("tools/call", {"name": "delete_everything"})
        self.assert_status_code(response, 200)
        self.assertEqual(response.json["error"]["code"], -32602)
        self.assertEqual(
            response.json["error"]["message"], "Unknown tool: delete_everything"
        )

    def test_invalid_arguments(self) -> None:
        response = self.rpc("tools/call", {"name": "overview", "arguments": "x"})
        self.assertEqual(response.json["error"]["code"], -32602)

    def test_log_without_content(self) -> None:
        self.create_meeting()
        self.execute(("topic.create", [{"meeting_id": 1, "title": "Geheimer Titel"}]))
        messages = [str(call.args[0]) for call in self.logger.info.call_args_list]
        self.assertIn(
            "GRUENE KI-Zugang 1 (Test), Person 1: execute_actions topic.create",
            messages,
        )
        self.assertFalse(
            [message for message in messages if "Geheimer Titel" in message]
        )
        self.assertNotIn(TOKEN, str(self.logger.mock_calls))


class GrueneAiMcpAccessTest(GrueneAiMcpTestCase):
    def test_missing_key(self) -> None:
        response = self.rpc("ping", token=None)
        self.assert_access_error(response, 401, "Missing key")
        self.assertEqual(
            response.headers["WWW-Authenticate"],
            'Bearer realm="OpenSlides", error="invalid_token"',
        )

    def test_openslides_login_is_no_key(self) -> None:
        response = self.client.post(
            MCP_URL, json={"jsonrpc": "2.0", "id": 1, "method": "ping"}
        )
        self.assert_access_error(response, 401, "Missing key")

    def test_other_scheme(self) -> None:
        response = self.rpc("ping", token=None, headers={"Authorization": TOKEN})
        self.assert_access_error(response, 401, "Missing key")

    def test_wrong_prefix(self) -> None:
        response = self.rpc("ping", token="abc" + "a" * 43)
        self.assert_access_error(response, 401, "Invalid key.")

    def test_too_long(self) -> None:
        response = self.rpc("ping", token=TOKEN + "a" * 200)
        self.assert_access_error(response, 401, "Invalid key.")

    def test_unknown_key(self) -> None:
        response = self.rpc("ping", token=OTHER_TOKEN)
        self.assert_access_error(response, 401, "Unknown or revoked key.")

    def test_expired(self) -> None:
        self.set_models(
            {"gruene_ai_access/1": {"expires_at": as_datetime(time() - 60)}}
        )
        response = self.rpc("ping")
        self.assert_access_error(response, 401, "The key has expired.")

    def test_not_expired(self) -> None:
        self.set_models(
            {"gruene_ai_access/1": {"expires_at": as_datetime(time() + 3600)}}
        )
        self.assert_status_code(self.rpc("ping"), 200)

    def test_switched_off(self) -> None:
        self.set_models({"organization/1": {"gruene_ai_enabled": False}})
        response = self.rpc("ping")
        self.assert_access_error(response, 403, "switched off")
        self.assertNotIn("WWW-Authenticate", response.headers)

    def test_no_superadmin_anymore(self) -> None:
        self.set_models(
            {
                "user/1": {
                    "organization_management_level": OrganizationManagementLevel.CAN_MANAGE_ORGANIZATION
                }
            }
        )
        response = self.rpc("ping")
        self.assert_access_error(response, 403, "Only active superadmins")

    def test_inactive(self) -> None:
        self.set_models({"user/1": {"is_active": False}})
        response = self.rpc("ping")
        self.assert_access_error(response, 403, "Only active superadmins")

    def test_user_deleted(self) -> None:
        self.set_models(
            {
                "gruene_ai_access/2": {
                    "name": "Alt",
                    "user_id": 99,
                    "token_hash": token_hash(OTHER_TOKEN),
                    "organization_id": 1,
                }
            }
        )
        response = self.rpc("ping", token=OTHER_TOKEN)
        self.assert_access_error(response, 403, "Only active superadmins")

    def test_revoked(self) -> None:
        self.assert_status_code(self.rpc("ping"), 200)
        response = self.request("gruene_ai_access.delete", {"id": 1})
        self.assert_status_code(response, 200)
        response = self.rpc("ping")
        self.assert_access_error(response, 401, "Unknown or revoked key.")

    def test_acts_as_its_own_user(self) -> None:
        user_id = self.create_user(
            "zweite",
            organization_management_level=OrganizationManagementLevel.SUPERADMIN,
        )
        self.set_models(
            {
                "gruene_ai_access/2": {
                    "name": "Zweite",
                    "user_id": user_id,
                    "token_hash": token_hash(OTHER_TOKEN),
                    "organization_id": 1,
                }
            }
        )
        response = self.rpc(
            "tools/call", {"name": "overview", "arguments": {}}, token=OTHER_TOKEN
        )
        overview = json.loads(response.json["result"]["content"][0]["text"])
        self.assertEqual(
            overview["ai_access"]["acting_user"],
            {
                "id": user_id,
                "name": "zweite",
                "organization_management_level": "superadmin",
            },
        )

    def test_last_used_at(self) -> None:
        self.assert_status_code(self.rpc("ping"), 200)
        access = self.get_model("gruene_ai_access/1")
        self.assertLess(abs(access["last_used_at"].timestamp() - time()), 60)

    def test_last_used_at_at_most_every_5_minutes(self) -> None:
        recently = as_datetime(time() - 100)
        self.set_models({"gruene_ai_access/1": {"last_used_at": recently}})
        self.assert_status_code(self.rpc("ping"), 200)
        self.assert_model_exists("gruene_ai_access/1", {"last_used_at": recently})

        self.set_models({"gruene_ai_access/1": {"last_used_at": as_datetime(0)}})
        self.assert_status_code(self.rpc("ping"), 200)
        access = self.get_model("gruene_ai_access/1")
        self.assertLess(abs(access["last_used_at"].timestamp() - time()), 60)

    def test_last_used_at_failure_does_not_stop_request(self) -> None:
        with patch.object(
            ActionHandler,
            "execute_internal_action",
            side_effect=Exception("database gone"),
        ):
            response = self.rpc("ping")
        self.assert_status_code(response, 200)
        self.assert_model_exists("gruene_ai_access/1", {"last_used_at": None})

    def test_read_only(self) -> None:
        self.set_models({"gruene_ai_access/1": {"read_only": True}})
        response = self.rpc("tools/list")
        names = [tool["name"] for tool in response.json["result"]["tools"]]
        self.assertEqual(names, TOOL_NAMES[:-1])
        response = self.rpc(
            "tools/call",
            {
                "name": "execute_actions",
                "arguments": {
                    "actions": [{"action": "topic.create", "data": [{"title": "x"}]}]
                },
            },
        )
        self.assertEqual(response.json["error"]["code"], -32602)
        self.assertIn("may only read data", response.json["error"]["message"])
        self.assertTrue(self.tool("overview")["ai_access"]["read_only"])


class GrueneAiMcpReadTest(GrueneAiMcpTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.create_meeting(
            meeting_data={
                "name": "LDK",
                "jitsi_room_password": "jitsi-geheim",
                "users_pdf_wlan_password": "wlan-geheim",
            }
        )
        self.create_motion(1, motion_data={"number": "A1", "title": "Klimaschutz"})
        self.create_topic(2, 1, {"title": "Begrüßung"})
        self.create_user("delegierte", [1])
        self.set_models({"organization/1": {"saml_private_key": "saml-geheim"}})

    def test_overview(self) -> None:
        data = self.tool("overview")
        self.assertEqual(
            data["ai_access"],
            {
                "name": "Test",
                "read_only": False,
                "acting_user": {
                    "id": 1,
                    "name": "admin",
                    "organization_management_level": "superadmin",
                },
            },
        )
        self.assertEqual(
            [(c["id"], c["meeting_ids"]) for c in data["committees"]], [(60, [1])]
        )
        meeting = data["meetings"][0]
        self.assertEqual(meeting["id"], 1)
        self.assertEqual(meeting["name"], "LDK")
        self.assertEqual(meeting["committee_id"], 60)
        self.assertFalse(meeting["archived"])
        self.assertFalse(meeting["is_template"])
        self.assertEqual(meeting["participant_count"], 1)
        self.assertNotIn("saml", json.dumps(data))

    def test_meeting_overview(self) -> None:
        data = self.tool("meeting_overview", {"meeting_id": 1})
        self.assertEqual(data["meeting"]["name"], "LDK")
        self.assertEqual(data["participant_count"], 1)
        groups = {group["id"]: group for group in data["groups"]}
        self.assertTrue(groups[1]["is_default_group"])
        self.assertTrue(groups[2]["is_admin_group"])
        self.assertEqual(groups[1]["member_count"], 1)
        self.assertEqual(
            [(item["id"], item["title"]) for item in data["agenda"]],
            [(2, "Begrüßung")],
        )
        self.assertEqual(
            data["motions"],
            [
                {
                    "id": 1,
                    "number": "A1",
                    "title": "Klimaschutz",
                    "state": "stasis",
                    "lead_motion_id": None,
                    "category_id": None,
                }
            ],
        )
        self.assertEqual(
            data["projectors"],
            [{"id": 1, "name": "Projector 1", "current_projections": []}],
        )
        self.assertNotIn("geheim", json.dumps(data))

    def test_meeting_overview_unknown(self) -> None:
        self.assertEqual(
            self.tool_error("meeting_overview", {"meeting_id": 99}),
            "meeting/99 does not exist.",
        )
        self.assertEqual(
            self.tool_error("meeting_overview", {"meeting_id": "1"}),
            "meeting_id must be an integer.",
        )

    def test_get_models_hides_passwords(self) -> None:
        users = self.tool("get_models", {"collection": "user"})
        self.assertEqual(users["total"], 2)
        for user in users["models"]:
            self.assertIn("username", user)
            self.assertNotIn("password", user)
            self.assertNotIn("default_password", user)
        meetings = self.tool("get_models", {"collection": "meeting", "ids": [1]})
        self.assertEqual(meetings["models"][0]["name"], "LDK")
        organization = self.tool("get_models", {"collection": "organization"})
        self.assertIn("name", organization["models"][0])
        stored = self.get_model("user/2")
        for data in (users, meetings, organization):
            dump = json.dumps(data)
            self.assertNotIn("geheim", dump)
            self.assertNotIn(stored["password"], dump)
            self.assertNotIn(f'"{stored["default_password"]}"', dump)

    def test_get_models_hidden_fields_not_selectable(self) -> None:
        for collection, field in (
            ("user", "password"),
            ("user", "default_password"),
            ("organization", "saml_private_key"),
            ("meeting", "jitsi_room_password"),
            ("meeting", "users_pdf_wlan_password"),
            ("vote", "user_token"),
        ):
            self.assertEqual(
                self.tool_error(
                    "get_models", {"collection": collection, "fields": [field]}
                ),
                f"Unknown field '{field}' in {collection}. See describe_collection.",
            )

    def test_get_models_hidden_fields_not_filterable(self) -> None:
        # Otherwise the AI could guess a password character by character.
        message = self.tool_error(
            "get_models",
            {
                "collection": "user",
                "filter": [
                    {"field": "default_password", "operator": "%=", "value": "a%"}
                ],
            },
        )
        self.assertEqual(
            message,
            "Unknown field 'default_password' in user. See describe_collection.",
        )

    def test_get_models_ai_accesses_hidden(self) -> None:
        message = self.tool_error("get_models", {"collection": "gruene_ai_access"})
        self.assertTrue(message.startswith("Unknown collection 'gruene_ai_access'"))
        self.assertNotIn("gruene_ai_access", message.split("The collections are:")[1])

    def test_get_models_filter(self) -> None:
        data = self.tool(
            "get_models",
            {
                "collection": "motion",
                "meeting_id": 1,
                "filter": [{"field": "title", "operator": "%=", "value": "%klima%"}],
                "fields": ["number", "title"],
            },
        )
        self.assertEqual(data["total"], 1)
        self.assertEqual(
            data["models"], [{"id": 1, "number": "A1", "title": "Klimaschutz"}]
        )

    def test_get_models_users_of_meeting(self) -> None:
        data = self.tool(
            "get_models",
            {"collection": "user", "meeting_id": 1, "fields": ["username"]},
        )
        self.assertEqual(data["models"], [{"id": 2, "username": "delegierte"}])

    def test_get_models_paging(self) -> None:
        data = self.tool(
            "get_models",
            {"collection": "group", "fields": ["name"], "limit": 2, "offset": 1},
        )
        self.assertEqual(data["total"], 3)
        self.assertEqual(data["count"], 2)
        self.assertEqual([group["id"] for group in data["models"]], [2, 3])

    def test_get_models_errors(self) -> None:
        self.assertIn(
            "Unknown operator",
            self.tool_error(
                "get_models",
                {
                    "collection": "motion",
                    "filter": [{"field": "title", "operator": "LIKE", "value": "x"}],
                },
            ),
        )
        self.assertEqual(
            self.tool_error("get_models", {"collection": "motion", "limit": 0}),
            "limit must be between 1 and 500.",
        )
        self.assertEqual(
            self.tool_error("get_models", {"collection": "motion", "ids": ["1"]}),
            "ids must be a list of integers.",
        )
        self.assertEqual(
            self.tool_error(
                "get_models", {"collection": "organization", "meeting_id": 1}
            ),
            "organization does not belong to a meeting.",
        )

    def test_describe_collection(self) -> None:
        user = self.tool("describe_collection", {"collection": "user"})
        names = [field["name"] for field in user["fields"]]
        self.assertIn("username", names)
        self.assertNotIn("password", names)
        self.assertNotIn("default_password", names)
        self.assertIn("user.create", user["actions"])
        self.assertNotIn("user.set_password", user["actions"])
        self.assertNotIn("user.merge_together", user["actions"])
        motion = self.tool("describe_collection", {"collection": "motion"})
        state_id = next(f for f in motion["fields"] if f["name"] == "state_id")
        self.assertEqual(state_id["type"], "relation")
        self.assertEqual(state_id["to"], ["motion_state/motion_ids"])

    def test_describe_collection_hidden(self) -> None:
        self.assertTrue(
            self.tool_error(
                "describe_collection", {"collection": "gruene_ai_access"}
            ).startswith("Unknown collection")
        )

    def test_list_actions(self) -> None:
        grouped = self.tool("list_actions")["actions_by_collection"]
        self.assertIn("create", grouped["topic"])
        self.assertIn("project", grouped["projector"])
        self.assertNotIn("gruene_ai_access", grouped)
        for action in ("set_password", "forget_password", "merge_together"):
            self.assertNotIn(action, grouped["user"])
        self.assertNotIn("create", grouped.get("option", []))

    def test_list_actions_prefix(self) -> None:
        actions = self.tool("list_actions", {"prefix": "user."})["actions"]
        names = [action["action"] for action in actions]
        self.assertIn("user.create", names)
        self.assertNotIn("user.set_password", names)
        descriptions = {action["action"]: action["description"] for action in actions}
        self.assertTrue(descriptions["user.create"])

    def test_describe_action(self) -> None:
        data = self.tool("describe_action", {"action": "topic.create"})
        self.assertEqual(data["action"], "topic.create")
        self.assertIn("meeting_id", data["payload_schema"]["properties"])
        self.assertTrue(DOCS_PATH.is_dir())
        self.assertIn("## Payload", data["documentation"])
        self.assertIn("agenda_item.can_manage", data["documentation"])

    def test_describe_action_blocked(self) -> None:
        self.assertEqual(
            self.tool_error("describe_action", {"action": "user.set_password"}),
            "user.set_password is blocked for AI: AI must not set passwords.",
        )
        self.assertEqual(
            self.tool_error("describe_action", {"action": "gruene_ai_access.create"}),
            "gruene_ai_access.create is blocked for AI: AI must not manage AI accesses.",
        )

    def test_describe_action_internal(self) -> None:
        self.assertEqual(
            self.tool_error("describe_action", {"action": "option.create"}),
            "Unknown action 'option.create'. See list_actions.",
        )


class GrueneAiMcpExecuteTest(GrueneAiMcpTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.create_meeting()

    def test_create_topic(self) -> None:
        data = self.execute(("topic.create", [{"meeting_id": 1, "title": "Begrüßung"}]))
        self.assertTrue(data["success"])
        self.assertEqual(data["results"][0][0]["id"], 1)
        self.assert_model_exists("topic/1", {"title": "Begrüßung", "meeting_id": 1})
        self.assert_model_exists("agenda_item/1", {"content_object_id": "topic/1"})

    def test_history_under_the_person(self) -> None:
        self.execute(
            (
                "motion.create",
                [{"meeting_id": 1, "title": "Klimaschutz", "text": "<p>Text</p>"}],
            )
        )
        self.assert_history_information("motion/1", ["Motion created"])
        entry_id = self.datastore.max(
            "history_entry",
            FilterOperator("original_model_id", "=", "motion/1"),
            "id",
            lock_result=False,
        )
        entry = self.get_model(f"history_entry/{entry_id}")
        self.assert_model_exists(
            f"history_position/{entry['position_id']}", {"user_id": 1}
        )

    def test_atomic(self) -> None:
        message = self.execute_error(
            ("topic.create", [{"meeting_id": 1, "title": "Gut"}]),
            ("topic.create", [{"meeting_id": 1}]),
        )
        self.assertTrue(message.startswith(NOT_EXECUTED))
        error = json.loads(message.removeprefix(NOT_EXECUTED))
        self.assertEqual(error["action_index"], 1)
        self.assertIn("title", error["error"])
        self.assert_model_not_exists("topic/1")

    def test_not_atomic(self) -> None:
        data = self.tool(
            "execute_actions",
            {
                "actions": [
                    {"action": "topic.create", "data": [{"meeting_id": 1}]},
                    {
                        "action": "topic.create",
                        "data": [{"meeting_id": 1, "title": "Gut"}],
                    },
                ],
                "atomic": False,
            },
        )
        self.assertFalse(data["results"][0]["success"])
        self.assertEqual(data["results"][1][0]["id"], 1)
        self.assert_model_exists("topic/1", {"title": "Gut"})

    def test_permissions_of_the_backend_apply(self) -> None:
        message = self.execute_error(
            ("topic.create", [{"meeting_id": 99, "title": "Nirgends"}])
        )
        self.assertTrue(message.startswith(NOT_EXECUTED))
        self.assert_model_not_exists("topic/1")

    def test_internal_action(self) -> None:
        message = self.execute_error(("option.create", [{"meeting_id": 1}]))
        self.assertIn("Action option.create does not exist.", message)

    def test_blocked_actions(self) -> None:
        self.create_user("delegierte")
        for action, data, reason in (
            (
                "user.set_password",
                {"id": 2, "password": "neu"},
                "AI must not set passwords.",
            ),
            (
                "user.forget_password",
                {"email": "a@example.com"},
                "AI must not reset passwords.",
            ),
            (
                "user.merge_together",
                {"id": 1, "user_ids": [2]},
                "AI must not merge accounts",
            ),
            (
                "gruene_ai_access.delete",
                {"id": 1},
                "AI must not manage AI accesses.",
            ),
            (
                "gruene_ai_access.create",
                {"name": "KI", "token_hash": "0" * 64},
                "AI must not manage AI accesses.",
            ),
        ):
            message = self.execute_error((action, [data]))
            self.assertIn(f"{action}: {reason}", message)
        self.assert_model_exists("gruene_ai_access/1")
        self.assert_model_not_exists("gruene_ai_access/2")

    def test_blocked_fields(self) -> None:
        self.create_user("delegierte")
        for action, data, reason in (
            (
                "user.update",
                {"id": 2, "organization_management_level": "superadmin"},
                "AI must not grant organization rights.",
            ),
            (
                "user.create",
                {"username": "neu", "organization_management_level": "superadmin"},
                "AI must not grant organization rights.",
            ),
            (
                "organization.update",
                {"id": 1, "gruene_ai_enabled": False},
                "AI must not switch the AI interface.",
            ),
            (
                "organization.update",
                {"id": 1, "saml_enabled": True},
                "AI must not change the login (SAML).",
            ),
        ):
            message = self.execute_error((action, [data]))
            field = next(iter(set(data) - {"id", "username"}))
            self.assertIn(f"{action}, field {field}: {reason}", message)
        self.assert_model_exists("user/2", {"organization_management_level": None})
        self.assert_model_exists("organization/1", {"gruene_ai_enabled": True})

    def test_blocked_action_stops_all(self) -> None:
        self.create_user("delegierte")
        self.execute_error(
            ("topic.create", [{"meeting_id": 1, "title": "Vorher"}]),
            ("user.set_password", [{"id": 2, "password": "neu"}]),
        )
        self.assert_model_not_exists("topic/1")

    def test_allowed_user_changes(self) -> None:
        self.create_user("delegierte")
        data = self.execute(
            ("user.update", [{"id": 2, "first_name": "Dana", "is_active": False}])
        )
        self.assertTrue(data["success"])
        self.assert_model_exists("user/2", {"first_name": "Dana", "is_active": False})

    def test_invalid_arguments(self) -> None:
        self.assertEqual(
            self.tool_error("execute_actions", {"actions": []}),
            "actions must be a non-empty list of {action, data}.",
        )
        self.assertEqual(
            self.tool_error(
                "execute_actions", {"actions": [{"action": "topic.create"}]}
            ),
            "Every entry of actions needs action (string) and data (list).",
        )
        self.assertEqual(
            self.tool_error(
                "execute_actions",
                {
                    "actions": [{"action": "topic.create", "data": []}],
                    "atomic": "ja",
                },
            ),
            "atomic must be true or false.",
        )
