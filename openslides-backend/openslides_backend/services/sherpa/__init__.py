"""
GRUENE (Wunsch 3): Connection to the member database Sherpa.

The environment variable GRUENE_SHERPA chooses the adapter:
- not set or empty: Sherpa is not connected, the Sherpa functions are off.
- "testdaten": fictional test data (testdaten.json), for test systems.

The real Sherpa needs its own adapter with the interface from interface.py.
"""

import os

from .interface import (  # noqa
    CONDITION_TYPES,
    SHERPA_ALL_MEMBERS,
    SherpaAdapter,
    SherpaCatalog,
    SherpaCatalogEntry,
    SherpaCondition,
    SherpaGroup,
    SherpaMember,
)

SHERPA_ENV = "GRUENE_SHERPA"


def get_sherpa_adapter() -> SherpaAdapter | None:
    """Returns the configured adapter or None if Sherpa is not connected."""
    mode = os.environ.get(SHERPA_ENV, "").strip().lower()
    if mode == "testdaten":
        from .testdaten import SherpaTestdatenAdapter

        return SherpaTestdatenAdapter()
    return None
