"""
GRUENE (Wunsch 13): KI-Schnittstelle. Der MCP-Endpunkt /system/mcp im
Aktionsdienst des Backends (Streamable HTTP, nur JSON-Antworten, ohne
Sitzungen).

Er spricht beide Generationen des Model Context Protocol:
- 2026-07-28: zustandslos, jede Anfrage nennt ihre Version in
  params._meta und im Header MCP-Protocol-Version, Einstieg server/discover.
- 2025-11-25 und älter: Einstieg initialize.
"""

import json
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from werkzeug.wrappers import Response

from ..http.request import Request
from ..i18n.translator import Translator
from ..migrations.migration_helper import MigrationHelper
from ..services.database.extended_database import ExtendedDatabase
from ..services.postgresql.db_connection_handling import get_new_os_conn
from ..shared.exceptions import ViewException
from ..shared.interfaces.env import Env
from ..shared.interfaces.logging import LoggingModule
from ..shared.interfaces.services import Services
from .access import (
    GrueneAiAccess,
    GrueneAiAccessError,
    gruene_ai_authenticate,
    gruene_ai_touch,
)
from .tools import (
    INSTRUCTIONS,
    TOOLS_BY_NAME,
    ToolContext,
    ToolError,
    tool_names_of_actions,
    tool_result_text,
    tools_for,
)

GRUENE_AI_MCP_PATH = "/system/mcp"
MODERN_VERSIONS = ["2026-07-28"]
LEGACY_VERSIONS = ["2025-11-25", "2025-06-18", "2025-03-26"]
SUPPORTED_VERSIONS = MODERN_VERSIONS + LEGACY_VERSIONS
META_VERSION = "io.modelcontextprotocol/protocolVersion"
META_SERVER_INFO = "io.modelcontextprotocol/serverInfo"
VERSION_HEADER = "MCP-Protocol-Version"
# The tool list depends on the AI access (read only or not), so clients may
# cache it only privately.
CACHE_TTL_MS = 300_000

PARSE_ERROR = -32700
INVALID_REQUEST = -32600
METHOD_NOT_FOUND = -32601
INVALID_PARAMS = -32602
INTERNAL_ERROR = -32603
HEADER_MISMATCH = -32020
UNSUPPORTED_VERSION = -32022
ACCESS_ERROR = -32001


def server_version() -> str:
    try:
        return (Path(__file__).parent.parent / "version.txt").read_text().strip()
    except OSError:
        return "unknown"


SERVER_INFO = {
    "name": "openslides-gruene",
    "title": "OpenSlides",
    "version": server_version(),
}


def gruene_ai_is_mcp_path(path: str) -> bool:
    return path.rstrip("/") == GRUENE_AI_MCP_PATH


def gruene_ai_handle_request(
    env: Env, logging: LoggingModule, services: Services, request: Request
) -> Response:
    """Answers one HTTP request to /system/mcp."""
    try:
        return McpRequest(env, logging, services, request).handle()
    except Exception as exception:
        logging.getLogger(__name__).exception(exception)
        return json_response(500, error(None, INTERNAL_ERROR, "Internal error."))


def error(id_: Any, code: int, message: str, data: Any = None) -> dict[str, Any]:
    body: dict[str, Any] = {"code": code, "message": message}
    if data is not None:
        body["data"] = data
    return {"jsonrpc": "2.0", "id": id_, "error": body}


def json_response(
    status: int, body: Any, headers: dict[str, str] | None = None
) -> Response:
    return Response(
        json.dumps(body, ensure_ascii=False),
        status=status,
        headers=headers or {},
        content_type="application/json",
    )


class McpRequest:
    def __init__(
        self, env: Env, logging: LoggingModule, services: Services, request: Request
    ) -> None:
        self.env = env
        self.logging = logging
        self.logger = logging.getLogger(__name__)
        self.services = services
        self.request = request

    def handle(self) -> Response:
        if self.request.method != "POST":
            # Neither a stream (GET) nor sessions (DELETE).
            return Response(status=405, headers={"Allow": "POST"})
        if not self.origin_allowed():
            return json_response(403, error(None, ACCESS_ERROR, "Origin not allowed."))
        try:
            access = self.authenticate()
        except GrueneAiAccessError as exception:
            headers = (
                {"WWW-Authenticate": 'Bearer realm="OpenSlides", error="invalid_token"'}
                if exception.status == 401
                else {}
            )
            return json_response(
                exception.status,
                error(None, ACCESS_ERROR, exception.message),
                headers,
            )
        except ViewException as exception:
            self.logger.warning(f"GRUENE KI-Schnittstelle: {exception.message}")
            return json_response(
                503,
                error(
                    None,
                    ACCESS_ERROR,
                    "OpenSlides is being updated. Please try again later.",
                ),
            )
        gruene_ai_touch(self.env, self.services, self.logging, access)

        try:
            body = json.loads(self.request.get_data(as_text=True))
        except ValueError:
            return json_response(400, error(None, PARSE_ERROR, "Parse error."))

        if isinstance(body, list):
            # JSON-RPC batch, only allowed up to 2025-03-26.
            if not body:
                return json_response(400, error(None, INVALID_REQUEST, "Empty batch."))
            responses = []
            for message in body:
                _, response = self.dispatch(message, access)
                if response is not None:
                    responses.append(response)
            if not responses:
                return Response(status=202)
            return json_response(200, responses)

        status, response = self.dispatch(body, access)
        if response is None:
            return Response(status=status)
        return json_response(status, response)

    def origin_allowed(self) -> bool:
        """
        Browsers send an Origin header. Only pages of this OpenSlides may call
        the endpoint from a browser (protection against DNS rebinding).
        """
        origin = self.request.headers.get("Origin")
        if not origin:
            return True
        host = self.request.headers.get("X-Forwarded-Host") or self.request.host
        return urlsplit(origin).netloc == host

    def authenticate(self) -> GrueneAiAccess:
        with get_new_os_conn() as conn:
            with conn.cursor() as curs:
                MigrationHelper.assert_migration_index(curs)
                MigrationHelper.assert_finalized(curs)
                curs.execute("SELECT default_language FROM organization_t WHERE id = 1")
                language = (curs.fetchone() or {}).get("default_language")
            Translator.set_translation_language(
                self.request.headers.get("Accept-Language"), language
            )
            datastore = ExtendedDatabase(conn, self.logging, self.env)
            return gruene_ai_authenticate(
                datastore, self.request.headers.get("Authorization")
            )

    def dispatch(
        self, message: Any, access: GrueneAiAccess
    ) -> tuple[int, dict[str, Any] | None]:
        """Returns the HTTP status and the JSON-RPC response (None: no body)."""
        if (
            not isinstance(message, dict)
            or message.get("jsonrpc") != "2.0"
            or not isinstance(message.get("method"), str)
        ):
            return 400, error(
                message.get("id") if isinstance(message, dict) else None,
                INVALID_REQUEST,
                "Invalid JSON-RPC request.",
            )
        if "id" not in message:
            # Notifications (e.g. notifications/initialized) need no answer.
            return 202, None

        id_ = message["id"]
        method = message["method"]
        params = message.get("params") or {}
        if not isinstance(params, dict):
            return 400, error(id_, INVALID_PARAMS, "params must be an object.")
        meta = params.get("_meta") or {}
        meta_version = meta.get(META_VERSION) if isinstance(meta, dict) else None
        header_version = self.request.headers.get(VERSION_HEADER)

        if method == "initialize":
            return 200, self.initialize(id_, params)

        modern = meta_version is not None or header_version in MODERN_VERSIONS
        if modern:
            if meta_version != header_version:
                return 400, error(
                    id_,
                    HEADER_MISMATCH,
                    f"The header {VERSION_HEADER} must match params._meta[{META_VERSION!r}].",
                )
            if meta_version not in MODERN_VERSIONS:
                return 400, error(
                    id_,
                    UNSUPPORTED_VERSION,
                    "Unsupported protocol version",
                    {"supported": SUPPORTED_VERSIONS, "requested": meta_version},
                )

        if method == "server/discover":
            return 200, self.result(id_, self.discover(), modern)
        if method == "ping":
            return 200, self.result(id_, {}, modern)
        if method == "tools/list":
            result: dict[str, Any] = {
                "tools": [tool.definition() for tool in tools_for(access)]
            }
            if modern:
                result.update(ttlMs=CACHE_TTL_MS, cacheScope="private")
            return 200, self.result(id_, result, modern)
        if method == "tools/call":
            return self.call_tool(id_, params, access, modern)
        return (404 if modern else 200), error(
            id_, METHOD_NOT_FOUND, f"Method not found: {method}"
        )

    def result(self, id_: Any, result: dict[str, Any], modern: bool) -> dict[str, Any]:
        if modern:
            result = {"resultType": "complete", **result}
        return {"jsonrpc": "2.0", "id": id_, "result": result}

    def initialize(self, id_: Any, params: dict[str, Any]) -> dict[str, Any]:
        requested = params.get("protocolVersion")
        version = requested if requested in LEGACY_VERSIONS else LEGACY_VERSIONS[0]
        return {
            "jsonrpc": "2.0",
            "id": id_,
            "result": {
                "protocolVersion": version,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": SERVER_INFO,
                "instructions": INSTRUCTIONS,
            },
        }

    def discover(self) -> dict[str, Any]:
        return {
            "supportedVersions": SUPPORTED_VERSIONS,
            "capabilities": {"tools": {}},
            "instructions": INSTRUCTIONS,
            "ttlMs": CACHE_TTL_MS,
            "cacheScope": "private",
            "_meta": {META_SERVER_INFO: SERVER_INFO},
        }

    def call_tool(
        self, id_: Any, params: dict[str, Any], access: GrueneAiAccess, modern: bool
    ) -> tuple[int, dict[str, Any]]:
        name = params.get("name")
        tools = {tool.name: tool for tool in tools_for(access)}
        if not isinstance(name, str) or name not in tools:
            if name in TOOLS_BY_NAME:
                message = f"The tool {name} is not available: this AI access may only read data."
            else:
                message = f"Unknown tool: {name}"
            return 200, error(id_, INVALID_PARAMS, message)
        arguments = params.get("arguments") or {}
        if not isinstance(arguments, dict):
            return 200, error(id_, INVALID_PARAMS, "arguments must be an object.")
        tool = tools[name]
        self.logger.info(
            f"GRUENE KI-Zugang {access.id} ({access.name}), Person {access.user_id}: "
            f"{name} {tool_names_of_actions(arguments)}".rstrip()
        )
        context = ToolContext(self.env, self.services, self.logging, access)
        try:
            if tool.writes:
                text = tool_result_text(tool.function(context, arguments))
            else:
                with get_new_os_conn() as conn:
                    context.datastore = ExtendedDatabase(conn, self.logging, self.env)
                    text = tool_result_text(tool.function(context, arguments))
            is_error = False
        except ToolError as exception:
            text = exception.message
            is_error = True
        except ViewException as exception:
            text = exception.message
            is_error = True
        result: dict[str, Any] = {
            "content": [{"type": "text", "text": text}],
            "isError": is_error,
        }
        return 200, self.result(id_, result, modern)
