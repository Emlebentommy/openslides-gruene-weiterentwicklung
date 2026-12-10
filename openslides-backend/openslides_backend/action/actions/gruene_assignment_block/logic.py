"""GRUENE (Weiterentwicklungen III, 1): Wahlblöcke.

Ein Wahlblock (gruene_assignment_block) fasst Wahlen einer Veranstaltung
zusammen, z. B. „Wahl Landesvorstand“. Eine Wahl ist in höchstens einem Block
(assignment/gruene_assignment_block_id). Ihre Position im Block steht in
assignment/gruene_assignment_block_weight: gruene_assignment_block.update
setzt sie aus der Reihenfolge von assignment_ids, assignment.create und
assignment.update hängen eine Wahl, die in einen Block kommt, hinten an
(assignment/gruene_assignment_block.py).
"""

from typing import Any

from ....shared.exceptions import ActionException


def gruene_clean_title(title: Any) -> str:
    title = (title or "").strip()
    if not title:
        raise ActionException("An election block needs a title.")
    return title
