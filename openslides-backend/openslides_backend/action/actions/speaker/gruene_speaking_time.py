"""
GRUENE (Wunsch 10): Individuelle Redezeit pro Redner*in.

Wer das Recht list_of_speakers.gruene_can_manage_speaking_time hat (Ä4, in
list_of_speakers.can_manage enthalten), legt in der Redeliste für einzelne
Personen eine eigene Redezeit fest (Feld speaker/gruene_speaking_time, in
Sekunden). Wird die Person aufgerufen
(speaker.speak), startet der mit der Redeliste gekoppelte Countdown mit dieser
Zeit statt mit der Standardzeit.

Die Standardzeit des Countdowns (default_time) bleibt dabei unverändert. Sonst
bekämen nach einer Person mit 10 Minuten auch alle folgenden 10 Minuten, denn
speaker.end_speech setzt den Countdown auf default_time zurück.

Redet die Person nach einer Zwischenfrage weiter (speaker.unpause), läuft der
Countdown mit ihrer Restzeit weiter. Die Berechnung steht in
gruene_los_countdown.py, zusammen mit der Fehlerbehebung für Interventionen
und Zwischenfragen.
"""

from typing import Any

from ....models.models import Speaker
from ....permissions.permissions import Permissions
from ....shared.patterns import fqid_from_collection_and_id
from ...generics.update import UpdateAction
from ...mixins.singular_action_mixin import SingularActionMixin
from ...util.default_schema import DefaultSchema
from ...util.register import register_action
from .gruene_los_countdown import gruene_speaking_time_changed


@register_action("speaker.gruene_set_speaking_time")
class SpeakerGrueneSetSpeakingTime(SingularActionMixin, UpdateAction):
    """
    Sets or removes (null) the individual speaking time of a speaker.

    If the coupled countdown currently belongs to the speaker, it is adjusted
    at once: the remaining time becomes the new speaking time minus the time
    already spoken.
    """

    model = Speaker()
    schema = DefaultSchema(Speaker()).get_update_schema(
        required_properties=["gruene_speaking_time"],
    )
    permission = Permissions.ListOfSpeakers.GRUENE_CAN_MANAGE_SPEAKING_TIME  # Ä4

    def update_instance(self, instance: dict[str, Any]) -> dict[str, Any]:
        instance = super().update_instance(instance)
        speaker = self.datastore.get(
            fqid_from_collection_and_id(self.model.collection, instance["id"]),
            [
                "meeting_id",
                "list_of_speakers_id",
                "speech_state",
                "begin_time",
                "end_time",
                "pause_time",
                "total_pause",
            ],
        )
        if speaker.get("begin_time") and not speaker.get("end_time"):
            gruene_speaking_time_changed(self, {**speaker, **instance})
        return instance
