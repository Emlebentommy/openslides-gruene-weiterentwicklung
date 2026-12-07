# 5. Eigene Funktionen und Korrekturen

Diese Seite beschreibt, was diese Version zusätzlich zu OpenSlides kann und
welche Fehler von OpenSlides hier behoben sind. Jede Weiterentwicklung trägt
sich hier ein.

| Bereich | Was | Art |
|---|---|---|
| Redeliste | [Individuelle Redezeit](#individuelle-redezeit) | Wunsch 10 |
| Redeliste | [Countdown nach Kurzinterventionen und Zwischenfragen](#countdown-nach-kurzinterventionen-und-zwischenfragen) | Korrektur |

## Individuelle Redezeit

Einzelne Personen auf der Redeliste können eine eigene Redezeit bekommen,
z. B. 10 Minuten für einen Bericht.

- **Festlegen:** In der Redeliste beim Namen das Menü öffnen →
  „Individuelle Redezeit …“ → Zeit in Minuten eingeben (0,1 bis 600). Das
  dürfen alle, die die Redeliste verwalten. Die Zeit steht danach neben dem
  Namen.
- **Aufrufen:** Der Redezeit-Countdown startet mit dieser Zeit. Danach
  bekommen alle anderen wieder die normale Redezeit.
- **Ändern während der Rede:** Der Countdown passt sich sofort an. Die schon
  gesprochene Zeit zählt mit.
- **Entfernen:** „Standard-Redezeit verwenden“.

Voraussetzung ist, dass der Countdown mit der Redeliste verkoppelt ist
(Einstellungen → Redeliste → „Countdown mit der Redeliste verkoppeln“).

## Countdown nach Kurzinterventionen und Zwischenfragen

**Der Fehler in OpenSlides 4.3.9:** Für eine Kurzintervention oder
Zwischenfrage stellt OpenSlides die Standardzeit des Redezeit-Countdowns um und
setzt sie danach nicht zurück. Dadurch

- redet die unterbrochene Person nach einer Zwischenfrage mit einer Stoppuhr
  weiter, und ihre Restzeit ist verloren,
- bekommen alle folgenden Redner*innen die Stoppuhr oder die Zeit der
  Kurzintervention, bis jemand den Countdown von Hand zurücksetzt.

Der Fehler steckt auch in der aktuellen Entwicklungsversion von OpenSlides.
Er tritt nur auf, wenn Zwischenfragen aktiviert sind oder eine
Kurzintervention-Redezeit eingestellt ist (Einstellungen → Redeliste). Beides
ist anfangs aus.

**So verhält sich der Countdown jetzt:**

| Situation | Countdown |
|---|---|
| Eine Person wird aufgerufen | Ihre volle Redezeit: die individuelle Redezeit, sonst die Kurzintervention-Redezeit, bei einer Zwischenfrage eine Stoppuhr, sonst die normale Redezeit |
| Die Zwischenfrage endet | Steht auf der Restzeit der unterbrochenen Person |
| Die unterbrochene Person redet weiter | Läuft mit ihrer Restzeit weiter |
| Die unterbrochene Person redet weiter, obwohl die Zwischenfrage noch läuft | Die Zwischenfrage wird pausiert, der Countdown läuft mit der Restzeit weiter |
| Eine Kurzintervention endet | Steht auf der normalen Redezeit |
| Die nächste Person wird aufgerufen | Normale Redezeit |

Die normale Redezeit ist die Standardzeit des Redezeit-Countdowns. Sie wird
wie bisher am Countdown eingestellt. Wer den Countdown während einer
Kurzintervention oder Zwischenfrage von Hand ändert, ändert ihn nur für diese
Rede.

**Technik** (für die Weiterentwicklung):

- Solange die Standardzeit für eine Kurzintervention oder Zwischenfrage
  abweicht, merkt sich der Countdown die normale Redezeit im Feld
  `projector_countdown.gruene_normal_default_time` (Migration
  `mig_0901_gruene_countdown_normal_time`).
- Code: `openslides-backend/openslides_backend/action/actions/speaker/gruene_los_countdown.py`,
  aufgerufen von `speak.py`, `unpause.py`, `end_speech.py` und `delete.py`
  (Stellen mit `GRUENE:`).
- Tests: `openslides-backend/tests/system/action/speaker/test_gruene_los_countdown.py`.
- Behebt OpenSlides den Fehler in einer neuen Version selbst, können diese
  Stellen beim Übernehmen des Updates entfallen
  ([Neue OpenSlides-Version übernehmen](04-upstream-aktualisieren.md)).
