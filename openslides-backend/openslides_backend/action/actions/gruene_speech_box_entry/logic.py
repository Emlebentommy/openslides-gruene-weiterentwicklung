"""GRUENE (Weiterentwicklungen II): Redeboxen, die Ziehung.

Die Redeleitung zieht zufällig aus der Redebox einer Redeliste
(list_of_speakers.gruene_draw_speech_box). Die Gezogenen kommen in der
gezogenen Reihenfolge ans Ende der Redeliste, der Rest bleibt in der Box.

Quotiert (meeting/gruene_speech_box_quoted) gibt es eine offene Box und eine
Frauen-Box. Gezogen wird abwechselnd, auch von einer Ziehung zur nächsten:
list_of_speakers/gruene_speech_box_women_next sagt, ob die Frauen-Box als
Nächstes dran ist, am Anfang ist sie es. Ist eine Box leer, geht es mit der
anderen weiter. Ohne Quotierung bilden alle Einträge eine Box.

Der Zufall kommt aus dem Betriebssystem (secrets.SystemRandom).
"""

import secrets
from collections.abc import Iterable
from dataclasses import dataclass
from random import Random

from ..speaker.gruene_speech_box import GRUENE_BOX_WOMEN

_SYSTEM_RANDOM = secrets.SystemRandom()


@dataclass
class GrueneBoxEntry:
    id: int
    box: str
    meeting_user_id: int


@dataclass
class GrueneDraw:
    """The drawn entries in the order of the draw and the box that is next."""

    entries: list[GrueneBoxEntry]
    women_next: bool


def gruene_draw(
    entries: Iterable[GrueneBoxEntry],
    count: int,
    quoted: bool,
    women_next: bool = True,
    rng: Random = _SYSTEM_RANDOM,
) -> GrueneDraw:
    """
    Draws up to count entries at random. Without quoting, all entries form one
    box. With quoting, the draw alternates between the box for women and the
    open box and begins with the box for women if women_next. If the box whose
    turn it is is empty, the draw takes the other one. After an entry of one
    box, the other box is next.
    """
    pool = list(entries)
    count = max(0, min(count, len(pool)))
    if not quoted:
        return GrueneDraw(rng.sample(pool, count), women_next)
    women = [entry for entry in pool if entry.box == GRUENE_BOX_WOMEN]
    others = [entry for entry in pool if entry.box != GRUENE_BOX_WOMEN]
    rng.shuffle(women)
    rng.shuffle(others)
    drawn: list[GrueneBoxEntry] = []
    while len(drawn) < count:
        from_women = (women_next and bool(women)) or not others
        drawn.append((women if from_women else others).pop())
        women_next = not from_women
    return GrueneDraw(drawn, women_next)
