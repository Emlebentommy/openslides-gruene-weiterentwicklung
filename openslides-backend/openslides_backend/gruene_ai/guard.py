"""
GRUENE (Wunsch 13): KI-Schnittstelle. Was die KI nie sieht und nie tun darf,
auch nicht mit den Rechten eines Superadmins.

Gesperrt sind Schritte, mit denen eine KI Zugänge, Rechte oder die Anmeldung
übernehmen könnte, etwa wenn ein präparierter Antragstext sie dazu verleitet.
"""

from typing import Any

from ..action.action_handler import ActionHandler
from ..action.relations.relation_manager import RelationManager
from ..action.util.typing import ActionResults, PayloadElement
from ..shared.exceptions import PermissionDenied
from ..shared.interfaces.write_request import WriteRequest

# Fields with passwords and keys. They never appear in tool results.
GRUENE_AI_HIDDEN_FIELDS: dict[str, set[str]] = {
    "user": {"password", "default_password"},
    "organization": {"saml_private_key"},
    "meeting": {"jitsi_room_password", "users_pdf_wlan_password"},
    "vote": {"user_token"},
}

# Collections the AI can neither read nor change.
GRUENE_AI_HIDDEN_COLLECTIONS = {"gruene_ai_access"}

# Actions the AI must not execute.
GRUENE_AI_BLOCKED_ACTIONS = {
    # Passwords and login
    "user.set_password": "AI must not set passwords.",
    "user.set_password_self": "AI must not set passwords.",
    "user.forget_password": "AI must not reset passwords.",
    "user.forget_password_confirm": "AI must not reset passwords.",
    "user.save_saml_account": "AI must not change SAML accounts.",
    # Merging takes the highest organization management level of all users.
    "user.merge_together": "AI must not merge accounts, because merging can pass on organization rights.",
}

# Fields the AI must not send in an action.
GRUENE_AI_BLOCKED_FIELDS: dict[str, dict[str, str]] = {
    "user.create": {
        "organization_management_level": "AI must not grant organization rights.",
    },
    "user.update": {
        "organization_management_level": "AI must not grant organization rights.",
    },
    "organization.update": {
        "gruene_ai_enabled": "AI must not switch the AI interface.",
        "saml_enabled": "AI must not change the login (SAML).",
        "saml_attr_mapping": "AI must not change the login (SAML).",
        "saml_metadata_idp": "AI must not change the login (SAML).",
        "saml_metadata_sp": "AI must not change the login (SAML).",
        "saml_private_key": "AI must not change the login (SAML).",
    },
}


def gruene_ai_action_blocked(name: str) -> str | None:
    """Returns why the AI must not execute the action, or None."""
    if collection_of_action(name) in GRUENE_AI_HIDDEN_COLLECTIONS:
        return "AI must not manage AI accesses."
    return GRUENE_AI_BLOCKED_ACTIONS.get(name)


def gruene_ai_check_action(element: PayloadElement) -> None:
    """Raises PermissionDenied if the AI must not execute this action."""
    name = element.get("action", "")
    if reason := gruene_ai_action_blocked(name):
        raise PermissionDenied(f"{name}: {reason}")
    blocked_fields = GRUENE_AI_BLOCKED_FIELDS.get(name, {})
    for instance in element.get("data") or []:
        if not isinstance(instance, dict):
            continue
        for field, reason in blocked_fields.items():
            if field in instance:
                raise PermissionDenied(f"{name}, field {field}: {reason}")


def collection_of_action(name: str) -> str:
    return name.split(".", 1)[0]


def gruene_ai_hide_fields(collection: str, model: dict[str, Any]) -> dict[str, Any]:
    """Removes passwords and keys from a model."""
    hidden = GRUENE_AI_HIDDEN_FIELDS.get(collection)
    if not hidden:
        return model
    return {field: value for field, value in model.items() if field not in hidden}


class GrueneAiActionHandler(ActionHandler):
    """
    Action handler for the AI interface. Before each requested action it checks
    the blocked actions and fields. Everything else runs like a request of the
    user: with the user's permissions, validation and history. Actions which
    other actions call internally are not checked here.
    """

    def perform_action(
        self,
        action_payload_element: PayloadElement,
        relation_manager: RelationManager | None = None,
    ) -> tuple[WriteRequest | None, ActionResults | None]:
        gruene_ai_check_action(action_payload_element)
        return super().perform_action(action_payload_element, relation_manager)
