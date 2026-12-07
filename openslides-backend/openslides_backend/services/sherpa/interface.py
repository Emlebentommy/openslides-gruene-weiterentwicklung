"""
GRUENE (Wunsch 3): Interface to the member database Sherpa.

An adapter answers three questions: which genders, units and roles exist (the
catalog), which members meet a list of conditions and which member has a
given GrünesNetz name. The adapter for the real Sherpa has to implement the
same interface; the rest of OpenSlides only uses this module.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, TypedDict

# Types of a condition and the member attribute they check.
CONDITION_TYPES = ("gender", "unit", "role")


class SherpaCondition(TypedDict):
    """
    A member meets a condition if the member has any of its values. The
    values are keys from the catalog.
    """

    type: str
    values: list[str]


class SherpaCatalogEntry(TypedDict, total=False):
    key: str
    name: str
    # Units: type of the unit (e.g. "Kreisverband") and key of the parent unit.
    type: str
    parent: str
    # Roles: category for grouping in the client (e.g. "Vorstände").
    category: str


class SherpaCatalog(TypedDict):
    genders: list[SherpaCatalogEntry]
    units: list[SherpaCatalogEntry]
    roles: list[SherpaCatalogEntry]


@dataclass(frozen=True)
class SherpaMember:
    member_number: str
    sso_id: str | None
    gruenes_netz_name: str | None
    first_name: str
    last_name: str
    gender: str | None
    email: str | None
    # A member belongs to every unit above its own unit as well, e.g. a member
    # of a Kreisverband also to its Landesverband and the Bundesverband.
    units: frozenset[str]
    roles: frozenset[str]

    def meets(self, condition: SherpaCondition) -> bool:
        values = condition["values"]
        match condition["type"]:
            case "gender":
                return self.gender in values
            case "unit":
                return not self.units.isdisjoint(values)
            case "role":
                return not self.roles.isdisjoint(values)
        return False

    def meets_all(self, conditions: list[SherpaCondition]) -> bool:
        return bool(conditions) and all(self.meets(c) for c in conditions)

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SherpaMember":
        return cls(
            member_number=str(data["member_number"]),
            sso_id=data.get("sso_id") or None,
            gruenes_netz_name=data.get("gruenes_netz_name") or None,
            first_name=data.get("first_name") or "",
            last_name=data.get("last_name") or "",
            gender=data.get("gender") or None,
            email=data.get("email") or None,
            units=frozenset(data.get("units") or []),
            roles=frozenset(data.get("roles") or []),
        )


class SherpaAdapter(ABC):
    @abstractmethod
    def get_catalog(self) -> SherpaCatalog:
        """Returns all genders, units and roles that conditions may use."""

    @abstractmethod
    def find_members(self, conditions: list[SherpaCondition]) -> list[SherpaMember]:
        """
        Returns all members that meet every condition. An empty list of
        conditions matches nobody.
        """

    @abstractmethod
    def get_member_by_gruenes_netz_name(self, name: str) -> SherpaMember | None:
        """Returns the member with this GrünesNetz name (ignoring case)."""
