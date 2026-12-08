"""
GRUENE (Wunsch 13): KI-Schnittstelle. Die Werkzeuge, die eine KI über MCP
aufrufen kann. Gelesen wird direkt aus der Datenbank, geändert wird nur über
die normalen Aktionen des Backends (GrueneAiActionHandler).
"""

import json
import re
from collections import defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, cast

from ..action.util.action_type import ActionType
from ..action.util.actions_map import actions_map
from ..action.util.typing import PayloadElement
from ..models import fields
from ..models.base import model_registry
from ..services.database.commands import GetManyRequest
from ..services.database.interface import Database
from ..shared.exceptions import ActionException, ViewException
from ..shared.filters import And, Filter, FilterOperator
from ..shared.interfaces.env import Env
from ..shared.interfaces.logging import LoggingModule
from ..shared.interfaces.services import Services
from ..shared.patterns import fqid_from_collection_and_id
from ..shared.util import ONE_ORGANIZATION_FQID
from .access import GrueneAiAccess
from .guard import (
    GRUENE_AI_HIDDEN_COLLECTIONS,
    GRUENE_AI_HIDDEN_FIELDS,
    GrueneAiActionHandler,
    gruene_ai_action_blocked,
    gruene_ai_check_action,
    gruene_ai_hide_fields,
)

DOCS_PATH = Path(__file__).parent.parent.parent / "docs" / "actions"
MAX_RESULT_CHARS = 150_000
MAX_MODELS = 500
OVERVIEW_LIST_LIMIT = 300
FILTER_OPERATORS = ["=", "!=", "<", ">", ">=", "<=", "~=", "%=", "in", "has"]
# The vote service checks only that these headers are set for internal calls.
VOTE_SERVICE_PLACEHOLDER = "gruene-ai"

INSTRUCTIONS = """\
OpenSlides 4 (fork of Bündnis 90/Die Grünen) manages assemblies and party \
conferences: meetings with agenda, topics, motions and amendments, elections \
(collection assignment), polls, lists of speakers, projectors and participants.

How to work:
- Start with `overview`, then `meeting_overview` for the meeting in question.
- Read details with `get_models`. Field names and relations: \
`describe_collection`. Relations are ids (`*_id`, `*_ids`) or generic ids \
such as `content_object_id: "motion/12"`. Timestamps are Unix seconds, motion \
texts are HTML.
- Change data only with `execute_actions`. Look up the payload with \
`describe_action` first. OpenSlides validates every action and explains \
errors.
- Users are accounts (collection user); their data in one meeting is a \
meeting_user (groups, structure levels, vote weight, ...).

You act with the rights of a superadmin, and every change appears in the \
history under this person. Make few, well checked changes, and ask before \
deleting data or changing many models. Passwords and keys are never shown. \
AI must not grant organization rights, set passwords, change the login or \
manage AI accesses. The people using this OpenSlides speak German.\
"""


class ToolError(Exception):
    """An error that the AI should see as tool result."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


@dataclass
class ToolContext:
    env: Env
    services: Services
    logging: LoggingModule
    access: GrueneAiAccess
    # Set for reading tools only. execute_actions uses own connections.
    datastore: Database | None = None

    @property
    def db(self) -> Database:
        assert self.datastore is not None
        return self.datastore


ToolFunction = Callable[[ToolContext, dict[str, Any]], Any]


@dataclass
class Tool:
    name: str
    title: str
    description: str
    input_schema: dict[str, Any]
    function: ToolFunction
    writes: bool = False

    def definition(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "title": self.title,
            "description": self.description,
            "inputSchema": self.input_schema,
            "annotations": (
                {
                    "title": self.title,
                    "readOnlyHint": False,
                    "destructiveHint": True,
                    "idempotentHint": False,
                    "openWorldHint": False,
                }
                if self.writes
                else {"title": self.title, "readOnlyHint": True, "openWorldHint": False}
            ),
        }


# Helpers


def to_json_value(value: Any) -> Any:
    if isinstance(value, datetime):
        return int(value.timestamp())
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, set | frozenset):
        return sorted(value)
    raise TypeError(f"Unexpected type {type(value).__name__}")


def tool_result_text(result: Any) -> str:
    text = json.dumps(
        result, ensure_ascii=False, separators=(",", ":"), default=to_json_value
    )
    if len(text) > MAX_RESULT_CHARS:
        raise ToolError(
            f"The result has {len(text)} characters, which is too much. Request "
            "fewer fields (fields), fewer models (limit, offset) or use a filter."
        )
    return text


def get_model_class(collection: Any) -> Any:
    if (
        not isinstance(collection, str)
        or collection not in model_registry
        or collection in GRUENE_AI_HIDDEN_COLLECTIONS
    ):
        raise ToolError(
            f"Unknown collection {collection!r}. The collections are: "
            + ", ".join(sorted(readable_collections()))
        )
    return model_registry[collection]


def readable_collections() -> Iterable[str]:
    return (c for c in model_registry if c not in GRUENE_AI_HIDDEN_COLLECTIONS)


def check_field(collection: str, field: Any) -> str:
    model_class = model_registry[collection]
    if (
        not isinstance(field, str)
        or field in GRUENE_AI_HIDDEN_FIELDS.get(collection, set())
        or not isinstance(model_class.try_get_field(field), fields.Field)
    ):
        raise ToolError(
            f"Unknown field {field!r} in {collection}. See describe_collection."
        )
    return field


def ints(values: Any, name: str) -> list[int]:
    if not isinstance(values, list) or not all(
        isinstance(value, int) and not isinstance(value, bool) for value in values
    ):
        raise ToolError(f"{name} must be a list of integers.")
    return list(dict.fromkeys(values))


def get_one(
    datastore: Database, collection: str, id_: int, mapped_fields: list[str]
) -> dict[str, Any]:
    model = datastore.get(
        fqid_from_collection_and_id(collection, id_),
        mapped_fields,
        lock_result=False,
        raise_exception=False,
    )
    if not model:
        raise ToolError(f"{collection}/{id_} does not exist.")
    return model


def get_many(
    datastore: Database, collection: str, ids: Iterable[int], mapped_fields: list[str]
) -> dict[int, dict[str, Any]]:
    ids = list(ids)
    if not ids:
        return {}
    return datastore.get_many(
        [GetManyRequest(collection, ids, mapped_fields)], lock_result=False
    ).get(collection, {})


def first_line(text: str | None) -> str:
    for line in (text or "").splitlines():
        if line.strip():
            return line.strip()
    return ""


def clean_docstring(text: str | None) -> str:
    return "\n".join(line.strip() for line in (text or "").strip().splitlines())


def public_actions() -> list[str]:
    return sorted(
        name
        for name, action in actions_map.items()
        if action.action_type == ActionType.PUBLIC
        and not gruene_ai_action_blocked(name)
    )


# Tools


def overview(context: ToolContext, arguments: dict[str, Any]) -> Any:
    datastore = context.db
    organization = datastore.get(
        ONE_ORGANIZATION_FQID,
        [
            "name",
            "description",
            "url",
            "default_language",
            "enable_electronic_voting",
            "user_ids",
        ],
        lock_result=False,
    )
    committees = datastore.get_all(
        "committee",
        ["id", "name", "description", "parent_id", "meeting_ids"],
        lock_result=False,
    )
    meetings = datastore.get_all(
        "meeting",
        [
            "id",
            "name",
            "committee_id",
            "start_time",
            "end_time",
            "location",
            "is_active_in_organization_id",
            "template_for_organization_id",
            "user_ids",
        ],
        lock_result=False,
    )
    return {
        "organization": {
            key: organization.get(key)
            for key in (
                "name",
                "description",
                "url",
                "default_language",
                "enable_electronic_voting",
            )
        },
        "ai_access": {
            "name": context.access.name,
            "read_only": context.access.read_only,
            "acting_user": {
                "id": context.access.user_id,
                "name": context.access.user_name,
                "organization_management_level": "superadmin",
            },
        },
        "account_count": len(organization.get("user_ids") or []),
        "committees": [
            {
                "id": committee["id"],
                "name": committee.get("name"),
                "description": committee.get("description"),
                "parent_id": committee.get("parent_id"),
                "meeting_ids": committee.get("meeting_ids") or [],
            }
            for committee in sorted(
                committees.values(), key=lambda c: str(c.get("name", "")).casefold()
            )
        ],
        "meetings": [
            {
                "id": meeting["id"],
                "name": meeting.get("name"),
                "committee_id": meeting.get("committee_id"),
                "start_time": meeting.get("start_time"),
                "end_time": meeting.get("end_time"),
                "location": meeting.get("location"),
                "archived": not meeting.get("is_active_in_organization_id"),
                "is_template": bool(meeting.get("template_for_organization_id")),
                "participant_count": len(meeting.get("user_ids") or []),
            }
            for meeting in sorted(meetings.values(), key=lambda m: m["id"])
        ],
        "next_step": "meeting_overview with the id of a meeting.",
    }


def capped(items: list[dict[str, Any]], key: str, result: dict[str, Any]) -> None:
    result[key] = items[:OVERVIEW_LIST_LIMIT]
    if len(items) > OVERVIEW_LIST_LIMIT:
        result[f"{key}_truncated"] = (
            f"Only the first {OVERVIEW_LIST_LIMIT} of {len(items)}. "
            "Use get_models for the rest."
        )


def meeting_overview(context: ToolContext, arguments: dict[str, Any]) -> Any:
    datastore = context.db
    meeting_id = arguments.get("meeting_id")
    if not isinstance(meeting_id, int) or isinstance(meeting_id, bool):
        raise ToolError("meeting_id must be an integer.")
    meeting = get_one(
        datastore,
        "meeting",
        meeting_id,
        [
            "id",
            "name",
            "description",
            "location",
            "start_time",
            "end_time",
            "committee_id",
            "language",
            "is_active_in_organization_id",
            "template_for_organization_id",
            "admin_group_id",
            "default_group_id",
            "reference_projector_id",
            "motions_default_workflow_id",
            "motions_default_amendment_workflow_id",
            "agenda_item_ids",
            "motion_ids",
            "assignment_ids",
            "poll_ids",
            "projector_ids",
            "group_ids",
            "structure_level_ids",
            "meeting_user_ids",
            "user_ids",
        ],
    )
    result: dict[str, Any] = {
        "meeting": {
            "id": meeting_id,
            "name": meeting.get("name"),
            "description": meeting.get("description"),
            "location": meeting.get("location"),
            "start_time": meeting.get("start_time"),
            "end_time": meeting.get("end_time"),
            "committee_id": meeting.get("committee_id"),
            "language": meeting.get("language"),
            "archived": not meeting.get("is_active_in_organization_id"),
            "is_template": bool(meeting.get("template_for_organization_id")),
            "reference_projector_id": meeting.get("reference_projector_id"),
            "motions_default_workflow_id": meeting.get("motions_default_workflow_id"),
            "motions_default_amendment_workflow_id": meeting.get(
                "motions_default_amendment_workflow_id"
            ),
        },
        "participant_count": len(meeting.get("user_ids") or []),
    }

    groups = get_many(
        datastore,
        "group",
        meeting.get("group_ids") or [],
        ["id", "name", "weight", "permissions", "meeting_user_ids"],
    )
    result["groups"] = [
        {
            "id": group["id"],
            "name": group.get("name"),
            "is_admin_group": group["id"] == meeting.get("admin_group_id"),
            "is_default_group": group["id"] == meeting.get("default_group_id"),
            "member_count": len(group.get("meeting_user_ids") or []),
            "permissions": group.get("permissions") or [],
        }
        for group in sorted(
            groups.values(), key=lambda g: (g.get("weight") or 0, g["id"])
        )
    ]

    structure_levels = get_many(
        datastore,
        "structure_level",
        meeting.get("structure_level_ids") or [],
        ["id", "name"],
    )
    capped(
        [
            {"id": level["id"], "name": level.get("name")}
            for level in sorted(
                structure_levels.values(),
                key=lambda level: str(level.get("name", "")).casefold(),
            )
        ],
        "structure_levels",
        result,
    )

    agenda_items = get_many(
        datastore,
        "agenda_item",
        meeting.get("agenda_item_ids") or [],
        [
            "id",
            "item_number",
            "content_object_id",
            "type",
            "closed",
            "parent_id",
            "weight",
            "level",
        ],
    )
    titles = content_object_titles(
        datastore,
        (item.get("content_object_id") for item in agenda_items.values()),
    )
    capped(
        [
            {
                "id": item["id"],
                "item_number": item.get("item_number"),
                "title": titles.get(item.get("content_object_id", "")),
                "content_object_id": item.get("content_object_id"),
                "type": item.get("type"),
                "closed": bool(item.get("closed")),
                "parent_id": item.get("parent_id"),
                "level": item.get("level"),
            }
            for item in sorted(
                agenda_items.values(), key=lambda i: (i.get("weight") or 0, i["id"])
            )
        ],
        "agenda",
        result,
    )

    motions = get_many(
        datastore,
        "motion",
        meeting.get("motion_ids") or [],
        [
            "id",
            "number",
            "title",
            "state_id",
            "category_id",
            "lead_motion_id",
            "sort_weight",
        ],
    )
    states = get_many(
        datastore,
        "motion_state",
        {m["state_id"] for m in motions.values() if m.get("state_id")},
        ["id", "name"],
    )
    capped(
        [
            {
                "id": motion["id"],
                "number": motion.get("number"),
                "title": motion.get("title"),
                "state": states.get(motion.get("state_id") or 0, {}).get("name"),
                "lead_motion_id": motion.get("lead_motion_id"),
                "category_id": motion.get("category_id"),
            }
            for motion in sorted(
                motions.values(), key=lambda m: (m.get("sort_weight") or 0, m["id"])
            )
        ],
        "motions",
        result,
    )

    assignments = get_many(
        datastore,
        "assignment",
        meeting.get("assignment_ids") or [],
        ["id", "title", "phase", "open_posts", "candidate_ids", "poll_ids"],
    )
    capped(
        [
            {
                "id": assignment["id"],
                "title": assignment.get("title"),
                "phase": assignment.get("phase"),
                "open_posts": assignment.get("open_posts"),
                "candidate_count": len(assignment.get("candidate_ids") or []),
                "poll_ids": assignment.get("poll_ids") or [],
            }
            for assignment in sorted(assignments.values(), key=lambda a: a["id"])
        ],
        "assignments",
        result,
    )

    polls = get_many(
        datastore,
        "poll",
        meeting.get("poll_ids") or [],
        ["id", "title", "state", "type", "pollmethod", "content_object_id"],
    )
    capped(
        [
            {
                key: poll.get(key)
                for key in (
                    "id",
                    "title",
                    "state",
                    "type",
                    "pollmethod",
                    "content_object_id",
                )
            }
            for poll in sorted(polls.values(), key=lambda p: p["id"])
        ],
        "polls",
        result,
    )

    projectors = get_many(
        datastore,
        "projector",
        meeting.get("projector_ids") or [],
        ["id", "name", "current_projection_ids"],
    )
    projections = get_many(
        datastore,
        "projection",
        {
            projection_id
            for projector in projectors.values()
            for projection_id in projector.get("current_projection_ids") or []
        },
        ["id", "content_object_id", "type", "stable"],
    )
    result["projectors"] = [
        {
            "id": projector["id"],
            "name": projector.get("name"),
            "current_projections": [
                {
                    key: projections.get(projection_id, {}).get(key)
                    for key in ("id", "content_object_id", "type", "stable")
                }
                for projection_id in projector.get("current_projection_ids") or []
            ],
        }
        for projector in sorted(projectors.values(), key=lambda p: p["id"])
    ]
    return result


def content_object_titles(
    datastore: Database, content_object_ids: Iterable[str | None]
) -> dict[str, str]:
    ids_by_collection: dict[str, set[int]] = defaultdict(set)
    for content_object_id in content_object_ids:
        if not content_object_id or "/" not in content_object_id:
            continue
        collection, id_ = content_object_id.split("/", 1)
        if id_.isdigit():
            ids_by_collection[collection].add(int(id_))
    titles: dict[str, str] = {}
    for collection, ids in ids_by_collection.items():
        model_class = model_registry.get(collection)
        if not model_class or not model_class.try_get_field("title"):
            continue
        for model_id, model in get_many(datastore, collection, ids, ["title"]).items():
            titles[f"{collection}/{model_id}"] = model.get("title", "")
    return titles


def get_models(context: ToolContext, arguments: dict[str, Any]) -> Any:
    collection = arguments.get("collection")
    model_class = get_model_class(collection)
    collection = cast(str, collection)
    filters: list[Filter] = []

    if (ids := arguments.get("ids")) is not None:
        filters.append(FilterOperator("id", "in", ints(ids, "ids")))

    if (meeting_id := arguments.get("meeting_id")) is not None:
        if not isinstance(meeting_id, int) or isinstance(meeting_id, bool):
            raise ToolError("meeting_id must be an integer.")
        if collection == "meeting":
            filters.append(FilterOperator("id", "=", meeting_id))
        elif collection == "user":
            filters.append(FilterOperator("meeting_ids", "has", meeting_id))
        elif collection == "mediafile":
            filters.append(FilterOperator("owner_id", "=", f"meeting/{meeting_id}"))
        elif model_class.try_get_field("meeting_id"):
            filters.append(FilterOperator("meeting_id", "=", meeting_id))
        else:
            raise ToolError(f"{collection} does not belong to a meeting.")

    filter_argument = arguments.get("filter") or []
    if not isinstance(filter_argument, list):
        raise ToolError("filter must be a list of {field, operator, value}.")
    for condition in filter_argument:
        if not isinstance(condition, dict):
            raise ToolError("filter must be a list of {field, operator, value}.")
        operator = condition.get("operator", "=")
        if operator not in FILTER_OPERATORS:
            raise ToolError(
                f"Unknown operator {operator!r}. Allowed: {', '.join(FILTER_OPERATORS)}"
            )
        value = condition.get("value")
        if isinstance(value, dict) or (
            isinstance(value, list) and operator not in ("in", "=", "!=")
        ):
            raise ToolError(f"Invalid value for operator {operator}.")
        filters.append(
            FilterOperator(
                check_field(collection, condition.get("field")), operator, value
            )
        )

    requested_fields = arguments.get("fields")
    if requested_fields is None:
        mapped_fields: list[str] = []
    elif isinstance(requested_fields, list):
        mapped_fields = ["id"] + [
            check_field(collection, field) for field in requested_fields
        ]
    else:
        raise ToolError("fields must be a list of field names.")

    limit = arguments.get("limit", 50)
    offset = arguments.get("offset", 0)
    if not isinstance(limit, int) or not 1 <= limit <= MAX_MODELS:
        raise ToolError(f"limit must be between 1 and {MAX_MODELS}.")
    if not isinstance(offset, int) or offset < 0:
        raise ToolError("offset must be 0 or more.")

    filter_: Filter | None = None
    if len(filters) == 1:
        filter_ = filters[0]
    elif filters:
        filter_ = And(*filters)
    try:
        if filter_ is None:
            all_ids = context.db.get_all(collection, ["id"], lock_result=False)
        else:
            all_ids = context.db.filter(collection, filter_, ["id"], lock_result=False)
    except ViewException as exception:
        raise ToolError(f"Invalid filter: {exception.message}")
    page = sorted(all_ids)[offset : offset + limit]
    models = get_many(context.db, collection, page, mapped_fields)
    return {
        "collection": collection,
        "total": len(all_ids),
        "offset": offset,
        "count": len(page),
        "models": [
            gruene_ai_hide_fields(collection, models[id_])
            for id_ in page
            if id_ in models
        ],
    }


FIELD_TYPES = {
    fields.CharField: "string",
    fields.TimezoneField: "timezone",
    fields.HTMLStrictField: "HTMLStrict",
    fields.HTMLPermissiveField: "HTMLPermissive",
    fields.TextField: "text",
    fields.TimestampField: "timestamp (Unix seconds)",
    fields.IntegerField: "number",
    fields.BooleanField: "boolean",
    fields.JSONField: "JSON",
    fields.FloatField: "float",
    fields.DecimalField: "decimal (string)",
    fields.ColorField: "color",
    fields.CharArrayField: "string[]",
    fields.TextArrayField: "text[]",
    fields.NumberArrayField: "number[]",
    fields.GenericRelationListField: "generic-relation-list",
    fields.GenericRelationField: "generic-relation",
    fields.RelationListField: "relation-list",
    fields.RelationField: "relation",
}


def field_type(field: fields.Field) -> str:
    for cls in type(field).__mro__:
        if cls in FIELD_TYPES:
            return FIELD_TYPES[cls]
    return type(field).__name__


def describe_collection(context: ToolContext, arguments: dict[str, Any]) -> Any:
    collection = arguments.get("collection")
    model_class = get_model_class(collection)
    collection = cast(str, collection)
    hidden = GRUENE_AI_HIDDEN_FIELDS.get(collection, set())
    described = []
    for name, field in vars(model_class).items():
        if not isinstance(field, fields.Field) or name in hidden:
            continue
        entry: dict[str, Any] = {"name": name, "type": field_type(field)}
        if isinstance(field, fields.BaseRelationField):
            entry["to"] = [f"{target}/{back}" for target, back in field.to.items()]
        if field.required:
            entry["required"] = True
        if field.constant:
            entry["constant"] = True
        if field.read_only or field.is_view_field:
            entry["read_only"] = True
        if field.default is not None:
            entry["default"] = field.default
        for key in ("enum", "description", "maxLength", "minimum"):
            if key in field.constraints:
                entry[key] = field.constraints[key]
        if (
            isinstance(field, fields.ArrayField)
            and field.in_array_constraints
            and "enum" in field.in_array_constraints
        ):
            entry["items_enum"] = field.in_array_constraints["enum"]
        described.append(entry)
    return {
        "collection": collection,
        "fields": described,
        "actions": [
            name for name in public_actions() if name.startswith(f"{collection}.")
        ],
    }


def list_actions(context: ToolContext, arguments: dict[str, Any]) -> Any:
    prefix = arguments.get("prefix")
    names = public_actions()
    if prefix:
        if not isinstance(prefix, str):
            raise ToolError("prefix must be a string, e.g. 'motion.'.")
        return {
            "actions": [
                {
                    "action": name,
                    "description": first_line(actions_map[name].__doc__),
                }
                for name in names
                if name.startswith(prefix)
            ]
        }
    grouped: dict[str, list[str]] = defaultdict(list)
    for name in names:
        collection, action = name.split(".", 1)
        grouped[collection].append(action)
    return {
        "actions_by_collection": grouped,
        "next_step": "describe_action with the full name, e.g. motion.create.",
    }


def describe_action(context: ToolContext, arguments: dict[str, Any]) -> Any:
    name = arguments.get("action")
    action = actions_map.get(name) if isinstance(name, str) else None
    if not action or action.action_type != ActionType.PUBLIC:
        raise ToolError(f"Unknown action {name!r}. See list_actions.")
    name = cast(str, name)
    if reason := gruene_ai_action_blocked(name):
        raise ToolError(f"{name} is blocked for AI: {reason}")
    documentation = None
    doc_file = DOCS_PATH / f"{name}.md"
    if doc_file.is_file():
        documentation = doc_file.read_text()[:20_000]
    return {
        "action": name,
        "description": clean_docstring(action.__doc__),
        "payload_schema": action.schema,
        "only_one_payload_per_request": bool(action.is_singular),
        "documentation": documentation,
        "call": {"action": name, "data": ["<one object per payload_schema>"]},
    }


def message_with_args(exception: ViewException) -> str:
    message = exception.message
    if isinstance(exception, ActionException):
        for key, value in (exception.message_args or {}).items():
            message = message.replace("{{" + key + "}}", str(value))
    return message


def execute_actions(context: ToolContext, arguments: dict[str, Any]) -> Any:
    if context.access.read_only:
        raise ToolError("This AI access may only read data.")
    actions = arguments.get("actions")
    if not isinstance(actions, list) or not actions:
        raise ToolError("actions must be a non-empty list of {action, data}.")
    payload: list[PayloadElement] = []
    for element in actions:
        if (
            not isinstance(element, dict)
            or not isinstance(element.get("action"), str)
            or not isinstance(element.get("data"), list)
        ):
            raise ToolError(
                "Every entry of actions needs action (string) and data (list)."
            )
        payload.append(PayloadElement(action=element["action"], data=element["data"]))
    atomic = arguments.get("atomic", True)
    if not isinstance(atomic, bool):
        raise ToolError("atomic must be true or false.")
    try:
        for element in payload:
            gruene_ai_check_action(element)
        context.services.vote().set_authentication(
            VOTE_SERVICE_PLACEHOLDER, VOTE_SERVICE_PLACEHOLDER
        )
        handler = GrueneAiActionHandler(context.env, context.services, context.logging)
        response = handler.handle_request(payload, context.access.user_id, atomic)
    except ViewException as exception:
        error: dict[str, Any] = {"error": message_with_args(exception)}
        if isinstance(exception, ActionException):
            if getattr(exception, "action_error_index", None) is not None:
                error["action_index"] = exception.action_error_index
            if getattr(exception, "action_data_error_index", None) is not None:
                error["data_index"] = exception.action_data_error_index
        raise ToolError(
            "OpenSlides did not execute the actions. "
            + json.dumps(error, ensure_ascii=False)
        )
    return {
        "success": response.get("success"),
        "message": response.get("message"),
        "results": response.get("results"),
    }


# Schemas

INTEGER = {"type": "integer"}

TOOLS = [
    Tool(
        name="overview",
        title="OpenSlides: Überblick",
        description=(
            "Overview of this OpenSlides: organization, committees, meetings "
            "(id, name, dates, archived, participant count) and the AI access "
            "you use. Call this first."
        ),
        input_schema={"type": "object", "properties": {}},
        function=overview,
    ),
    Tool(
        name="meeting_overview",
        title="OpenSlides: Veranstaltung im Überblick",
        description=(
            "Everything important about one meeting: settings, groups with "
            "permissions, structure levels, agenda, motions with state, "
            "elections (assignments), polls and what the projectors show."
        ),
        input_schema={
            "type": "object",
            "properties": {"meeting_id": INTEGER},
            "required": ["meeting_id"],
        },
        function=meeting_overview,
    ),
    Tool(
        name="get_models",
        title="OpenSlides: Daten lesen",
        description=(
            "Reads models of one collection, sorted by id. Narrow the result "
            "with ids, meeting_id and filter, choose fields, page with "
            "limit/offset. Filter operators: = != < > >= <= ~= (equal, ignoring "
            "case) %= (SQL ILIKE, e.g. '%climate%') in (value is a list) has "
            "(list field contains value). Example: collection 'motion', "
            "meeting_id 3, filter [{field: 'title', operator: '%=', value: "
            "'%Klima%'}], fields ['number', 'title', 'state_id']."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "collection": {
                    "type": "string",
                    "description": "E.g. meeting, agenda_item, topic, motion, assignment, poll, user, meeting_user, group.",
                },
                "ids": {"type": "array", "items": INTEGER, "maxItems": MAX_MODELS},
                "meeting_id": INTEGER,
                "filter": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "field": {"type": "string"},
                            "operator": {"type": "string", "enum": FILTER_OPERATORS},
                            "value": {},
                        },
                        "required": ["field", "value"],
                    },
                },
                "fields": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Fields to return. Default: all fields.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": MAX_MODELS,
                    "default": 50,
                },
                "offset": {"type": "integer", "minimum": 0, "default": 0},
            },
            "required": ["collection"],
        },
        function=get_models,
    ),
    Tool(
        name="describe_collection",
        title="OpenSlides: Datenart beschreiben",
        description=(
            "Fields of a collection with type, relations (to), required, "
            "enum values and description, plus the actions of the collection."
        ),
        input_schema={
            "type": "object",
            "properties": {"collection": {"type": "string"}},
            "required": ["collection"],
        },
        function=describe_collection,
    ),
    Tool(
        name="list_actions",
        title="OpenSlides: Aktionen auflisten",
        description=(
            "Lists the actions you can execute, grouped by collection. With "
            "prefix (e.g. 'motion.') you get a short description of each."
        ),
        input_schema={
            "type": "object",
            "properties": {"prefix": {"type": "string"}},
        },
        function=list_actions,
    ),
    Tool(
        name="describe_action",
        title="OpenSlides: Aktion beschreiben",
        description=(
            "Payload JSON schema and documentation of one action, e.g. "
            "motion.create or projector.project. Read it before "
            "execute_actions."
        ),
        input_schema={
            "type": "object",
            "properties": {"action": {"type": "string"}},
            "required": ["action"],
        },
        function=describe_action,
    ),
    Tool(
        name="execute_actions",
        title="OpenSlides: Aktionen ausführen",
        description=(
            "Executes OpenSlides actions with the rights of the superadmin. "
            "actions is a list of {action, data}, data is a list of payload "
            "objects, e.g. [{action: 'topic.create', data: [{meeting_id: 3, "
            "title: 'Begrüßung'}]}]. With atomic true (default) either all "
            "actions succeed or none. Returns the results, e.g. new ids."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "actions": {
                    "type": "array",
                    "minItems": 1,
                    "items": {
                        "type": "object",
                        "properties": {
                            "action": {"type": "string"},
                            "data": {
                                "type": "array",
                                "minItems": 1,
                                "items": {"type": "object"},
                            },
                        },
                        "required": ["action", "data"],
                    },
                },
                "atomic": {"type": "boolean", "default": True},
            },
            "required": ["actions"],
        },
        function=execute_actions,
        writes=True,
    ),
]

TOOLS_BY_NAME = {tool.name: tool for tool in TOOLS}


def tools_for(access: GrueneAiAccess) -> list[Tool]:
    return [tool for tool in TOOLS if not (tool.writes and access.read_only)]


def tool_names_of_actions(arguments: dict[str, Any]) -> str:
    """Action names for the log, without content."""
    actions = arguments.get("actions")
    if not isinstance(actions, list):
        return ""
    names = [
        element.get("action")
        for element in actions
        if isinstance(element, dict) and isinstance(element.get("action"), str)
    ]
    return ", ".join(re.sub(r"[^a-z_.]", "", str(name))[:80] for name in names)
