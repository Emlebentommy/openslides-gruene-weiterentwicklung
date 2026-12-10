# 5. Eigene Funktionen und Korrekturen

Diese Seite beschreibt, was diese Version zusätzlich zu OpenSlides kann und
welche Fehler von OpenSlides hier behoben sind. Jede Weiterentwicklung trägt
sich hier ein.

| Bereich | Was | Art |
|---|---|---|
| Redeliste | [Individuelle Redezeit](#individuelle-redezeit) | Wunsch 10 |
| Redeliste | [Countdown nach Kurzinterventionen und Zwischenfragen](#countdown-nach-kurzinterventionen-und-zwischenfragen) | Korrektur |
| Redeliste | [Unterbrochene Rede endet beim nächsten Aufruf](#unterbrochene-rede-endet-beim-nächsten-aufruf) | Korrektur |
| Redeliste | [Redeboxen](#redeboxen) | Weiterentwicklungen II |
| Anträge | [Anträge von Gremien](#anträge-von-gremien) | Wunsch 2 |
| Anträge | [E-Mails über neue Anträge](#e-mails-über-neue-anträge) | Wunsch 9 |
| E-Mail | [Umlaute im Betreff von E-Mails](#umlaute-im-betreff-von-e-mails) | Korrektur |
| Projektor | [Projektor für Projektion optimieren](#projektor-für-projektion-optimieren) | Wunsch 12 |
| Projektor | [Interaktiver Projektor](#interaktiver-projektor) | Wunsch 7 |
| Projektor | [Anträge gegenüberstellen](#anträge-gegenüberstellen) | Wunsch 11 |
| Wahlen | [Bewerbungen](#bewerbungen) | Wunsch 1 |
| Wahlen | [Wahlblöcke](#wahlblöcke) | Weiterentwicklungen III |
| Abstimmungen | [Frauenvotum](#frauenvotum) | Weiterentwicklungen II |
| Veranstaltung | [Eigene Seiten](#eigene-seiten), auch als externe Links | Wunsch 5, Weiterentwicklungen II |
| Teilnehmende | [Teilnehmende über den Sherpa-Import](#teilnehmende-über-den-sherpa-import) | Wunsch 3 |
| Gremien | [Gremienadmins aus Sherpa-Rollen](#gremienadmins-aus-sherpa-rollen) | Wunsch 6 |
| Teilnehmende | [Teilnehmende über den GrünesNetz-Namen hinzufügen](#teilnehmende-über-den-grünesnetz-namen-hinzufügen) | Wunsch 4 |
| Teilnehmende | [Stimmkarte](#stimmkarte) | Wunsch 8 |
| Organisation | [KI-Schnittstelle (MCP)](#ki-schnittstelle-mcp) | Wunsch 13 |
| Updates | [Datenbank-Migrationen neuer OpenSlides-Versionen](#datenbank-migrationen-neuer-openslides-versionen) | Korrektur |

## Individuelle Redezeit

Einzelne Personen auf der Redeliste können eine eigene Redezeit bekommen,
z. B. 10 Minuten für einen Bericht.

- **Festlegen:** In der Redeliste beim Namen das Menü öffnen →
  „Individuelle Redezeit …“ → Zeit in Minuten eingeben (0,1 bis 600). Die
  Zeit steht danach neben dem Namen.
- **Aufrufen:** Der Redezeit-Countdown startet mit dieser Zeit. Danach
  bekommen alle anderen wieder die normale Redezeit.
- **Ändern während der Rede:** Der Countdown passt sich sofort an. Die schon
  gesprochene Zeit zählt mit.
- **Entfernen:** „Standard-Redezeit verwenden“.

Voraussetzung ist, dass der Countdown mit der Redeliste verkoppelt ist
(Einstellungen → Redeliste → „Countdown mit der Redeliste verkoppeln“).

**Rechte** (Teilnehmende → Gruppen):

- **„Darf individuelle Redezeiten verwalten“:** Redezeiten festlegen und
  entfernen. Wer nur dieses Recht hat, sieht im Menü beim Namen nur
  „Individuelle Redezeit …“. „Darf Redelisten verwalten“ schließt das Recht
  ein. Wer Redelisten verwaltet, kann also immer auch Redezeiten festlegen.
- **„Darf individuelle Redezeit sehen“:** Die individuellen Redezeiten aller
  Personen sehen. Ohne das Recht sieht jede Person nur ihre eigene.
  „Darf individuelle Redezeiten verwalten“ schließt das Recht ein.
- Beide Rechte wirken nur zusammen mit „Darf Redelisten sehen“.

Bis zu dieser Änderung sahen alle, die eine Redeliste sehen, alle
individuellen Redezeiten darin. Jetzt sehen sie nur noch die Admins und die
Gruppen mit einem der beiden Rechte. Für Gruppen mit „Darf Redelisten
verwalten“ ändert sich nichts.

**Technik** (für die Weiterentwicklung):

- Rechte `list_of_speakers.gruene_can_manage_speaking_time` und
  `list_of_speakers.gruene_can_see_speaking_time` in
  `openslides-backend/meta/permission.yml`, unter `list_of_speakers.can_manage`
  eingehängt. Migration `mig_0911_gruene_speaking_time_permissions` ergänzt
  nur die Liste der Rechte. Eine Datenmigration, die das neue Recht an
  Gruppen vergibt, ginge nicht: Alle offenen Migrationen laufen in einer
  Transaktion, und PostgreSQL lässt einen neuen Wert einer Aufzählung erst
  nach dem Ende der Transaktion zu, die ihn angelegt hat.
- Leserechte: Modus B für `speaker/gruene_speaking_time`
  (`openslides-autoupdate-service/internal/restrict/collection/gruene_speaker.go`,
  Test `gruene_speaker_test.go`).
- Backend: Die Aktion `speaker.gruene_set_speaking_time` verlangt das neue
  Recht (Test `tests/system/action/speaker/test_gruene_speaking_time.py`).
- Client: Menü in `list-of-speakers-entry.component.*` (Stellen mit
  `GRUENE`), Texte der Rechte in `permission.config.ts`.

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

## Unterbrochene Rede endet beim nächsten Aufruf

**Der Fehler in OpenSlides 4.3.9:** Wird während einer Zwischenfrage jemand
anderes aufgerufen, z. B. eine Kurzintervention oder die nächste Person auf
der Liste, soll OpenSlides die Zwischenfrage und die unterbrochene Rede
beenden. Manchmal beendete es nur die Zwischenfrage. Die unterbrochene Rede
blieb dann pausiert, und die Redeliste hatte zwei aktuelle Reden. In dieser
Version zeigte der Redezeit-Countdown nach der neuen Rede die Restzeit der
unterbrochenen Rede statt der normalen Redezeit. Ob der Fehler auftrat, hing
davon ab, in welcher Reihenfolge die Datenbank die Reden lieferte. Er steckt
auch in der aktuellen Entwicklungsversion von OpenSlides und tritt nur auf,
wenn Zwischenfragen aktiviert sind (Einstellungen → Redeliste, anfangs aus).

**Jetzt** enden beim Aufruf einer Person immer alle laufenden und pausierten
Reden der Redeliste, außer die Person stellt eine Zwischenfrage.

**Technik** (für die Weiterentwicklung):

- `speaker.speak` übergibt alle laufenden und pausierten Reden in einem Aufruf
  an `speaker.end_speech`. Diese Aktion beendete nur die erste davon und, wenn
  das keine Zwischenfrage war, die Zwischenfragen der Liste. Jetzt beendet sie
  alle übergebenen Reden, jede nur einmal (`end_speech.py`, Stellen mit
  `GRUENE:`).
- Tests: `openslides-backend/tests/system/action/speaker/test_gruene_end_speech.py`
  und `test_intervention_with_interposed_question_first_in_database` in
  `test_gruene_los_countdown.py`.

## Redeboxen

Statt sich selbst auf die Redeliste zu setzen, gehen Teilnehmende in eine
Redebox. Die Redeleitung zieht daraus zufällig, wer auf die Redeliste kommt.
Mit quotierten Redeboxen gibt es eine offene Box und eine Frauen-Box, gezogen
wird abwechselnd.

**Einschalten** (Einstellungen → Redeliste → Redebox, anfangs aus):

- „Redebox statt „Füge mich hinzu““ gilt für alle Redelisten der
  Veranstaltung.
- „Quotierte Redeboxen (offene Box und Frauen-Box)“ teilt die Redebox in zwei
  Boxen.

**Teilnehmende** (mit „Darf auf die Redeliste“):

- In der Redeliste steht statt „Füge mich hinzu“ der Knopf „In die Redebox“.
  Quotiert sind es zwei Knöpfe: „In die offene Redebox“ und „In die
  Frauen-Redebox“.
- In die Frauen-Box kann nur, wer im Konto das Geschlecht „weiblich“ hat. Für
  alle anderen ist der Knopf ausgegraut, darunter steht der Grund.
- Jede Person ist je Redeliste in höchstens einer Box. Mit „Aus der Redebox
  nehmen“ geht sie wieder heraus.
- Nicht möglich ist das bei geschlossener Redeliste, für Personen, die schon
  auf der Redeliste warten, und für Abwesende, wenn nur Anwesende auf die
  Redeliste dürfen.
- Geschäftsordnungsanträge, Zwischenfragen und Kurzinterventionen gehen wie
  bisher direkt auf die Redeliste.
- Alle, die die Redeliste sehen, sehen, wie viele Personen in jeder Box sind,
  aber nicht, wer.

**Aussehen:** Die Redebox steht als eigener Kasten unter der Redeliste. Oben
steht, wie viele Personen insgesamt in der Redebox sind. Darunter folgt jede
Box mit ihrer Zahl, quotiert die Frauen-Box und die offene Box nebeneinander
(auf schmalen Bildschirmen untereinander). Unten stehen die eigenen Knöpfe.

**Redeleitung** („Darf Redelisten verwalten“):

- Sie sieht in jeder Box die Namen, nummeriert in der Reihenfolge, in der die
  Personen hineingegangen sind, mit der Uhrzeit, und kann einzelne Personen
  mit ✕ herausnehmen. Lange Listen lassen sich in der Box scrollen.
- **Personen in die Redebox setzen** (Weiterentwicklungen II, Ä1): Unter den
  Boxen steht „In die Redebox setzen“ mit einer Personensuche, wie beim
  Hinzufügen zur Redeliste. Quotiert wählt die Redeleitung davor „Offene Box“
  oder „Frauen-Box“. Die Suche bietet nur Personen an, die in diese Box
  dürfen: nicht, wer schon in einer Box dieser Redeliste ist, wer schon mit
  einem normalen Redebeitrag auf der Redeliste wartet (außer mehrere
  Redebeiträge sind erlaubt), wer abwesend ist, wenn nur Anwesende auf die
  Redeliste dürfen, und für die Frauen-Box niemand ohne das Geschlecht
  „weiblich“. Auch bei geschlossener Redeliste kann die Redeleitung Personen
  hineinsetzen. Wer Teilnehmende verwalten darf, kann über die Suche wie bei
  der Redeliste eine neue Person anlegen.
- **Wer übersprungen wird:** Steht eine Person in der Box, die gerade nicht
  gezogen werden kann, steht bei ihr „Steht auf der Redeliste“ oder „Nicht
  anwesend“, und ihr Name ist blasser. Über den Knöpfen steht dann z. B. „2 von
  3 können gerade gezogen werden. Die übrigen werden übersprungen und bleiben
  in der Redebox.“ Kann niemand gezogen werden, ist „Aus der Redebox ziehen“
  ausgegraut.
- **„Aus der Redebox ziehen“:** erst die Anzahl wählen, von 1 bis zu allen in
  der Box. Die Gezogenen kommen in der gezogenen Reihenfolge ans Ende der
  Redeliste, als normaler Redebeitrag. Eine Meldung nennt ihre Namen. Alle
  anderen bleiben in der Box.
- **Quotiert** wird abwechselnd gezogen, die Frauen-Box zuerst. Ist eine Box
  leer, geht es mit der anderen weiter. Der Wechsel gilt auch von einer
  Ziehung zur nächsten: Endet eine Ziehung mit der Frauen-Box, beginnt die
  nächste mit der offenen Box. Die Box, mit der die nächste Ziehung beginnt,
  ist grün umrandet und trägt „Nächste Ziehung“. Kann aus der Box, die dran
  ist, niemand gezogen werden, ist es die andere.
- Ohne Quotierung bilden alle Personen eine Box.
- Wer gerade nicht auf die Redeliste kann, wird nicht gezogen und bleibt in
  der Box: Abwesende, wenn nur Anwesende auf die Redeliste dürfen, und
  Personen, die schon auf der Redeliste warten.
- **„Redebox leeren“** nimmt alle heraus. Die nächste Ziehung beginnt dann
  wieder mit der Frauen-Box.
- Die Redeleitung kann Personen weiterhin direkt auf die Redeliste setzen,
  auch sich selbst über die Personensuche. „Füge mich hinzu“ gibt es mit
  eingeschalteter Redebox für niemanden. Wer direkt oder durch eine Ziehung
  auf die Redeliste kommt, verlässt die Redebox dieser Redeliste.
- Der Zufall kommt aus dem Zufallsgenerator des Betriebssystems auf dem
  Server.

Die Redebox steht in der Redeliste und im Autopilot. Auf dem Projektor
erscheint sie nicht.

**Datenschutz:** Die Namen in einer Redebox sehen nur die Redeleitung und die
Person selbst. Beim Zusammenführen von Konten gehen die Einträge auf das Konto
über, in das zusammengeführt wird.

**Technik** (für die Weiterentwicklung):

- Sammlung `gruene_speech_box_entry` mit `list_of_speakers_id`,
  `meeting_user_id`, `box` (`open` oder `women`) und `created`. Einstellungen
  `meeting/gruene_speech_box_enabled` und `meeting/gruene_speech_box_quoted`.
  `list_of_speakers/gruene_speech_box_women_next` sagt, welche Box bei der
  nächsten Ziehung dran ist. Migration `mig_0914_gruene_speech_box`. Die
  Einträge werden mit der Redeliste, der teilnehmenden Person und der
  Veranstaltung gelöscht.
- Aktionen `gruene_speech_box_entry.create` und `.delete`,
  `list_of_speakers.gruene_draw_speech_box` und
  `list_of_speakers.gruene_clear_speech_box` in
  `openslides-backend/openslides_backend/action/actions/gruene_speech_box_entry/`,
  die Ziehung in `logic.py`, Beschreibung in `openslides-backend/docs/actions/`.
- `speaker.create` lässt bei eingeschalteter Redebox niemanden ohne
  „Darf Redelisten verwalten“ sich selbst mit einem normalen Redebeitrag
  eintragen und nimmt Personen, die auf die Redeliste kommen, aus der Redebox
  (`speaker/gruene_speech_box.py`, Stellen mit `GRUENE:` in `create.py`).
- Zusammenführen von Konten: `gruene_speech_box_entry_ids` in
  `user/merge_mixins.py` und `meeting_user/update.py` (Stellen mit `GRUENE:`).
- Leserechte:
  `openslides-autoupdate-service/internal/restrict/collection/gruene_speech_box_entry.go`.
  Modus A: wer die Redeliste sieht, dazu die eigenen Einträge. Modus B
  (`meeting_user_id`, `created`): die Redeleitung und die Person selbst. Test
  `gruene_speech_box_entry_test.go`.
- Client:
  `openslides-client/client/src/app/site/pages/meetings/modules/list-of-speakers-content/modules/gruene-speech-box/`,
  die Logik mit Tests in `gruene-speech-box-logic.ts`, eingebunden in
  `list-of-speakers-content.component.*`.
- Personen hinzufügen (Ä1): nur im Client. Die Komponente nutzt die
  Personensuche `os-participant-search-selector` und ruft
  `gruene_speech_box_entry.create` mit der gewählten Person auf; das Backend
  erlaubt das der Redeleitung schon immer. Wer nicht ausgewählt werden kann,
  berechnet `grueneNotAddableUserIds`, wer übersprungen wird
  `grueneSkipReason` (dieselben Regeln wie die Ziehung). Damit die Anwesenheit
  bekannt ist, lädt `GRUENE_SPEECH_BOX_FOLLOW` zusätzlich
  `user/is_present_in_meeting_ids`.
- Tests: `openslides-backend/tests/system/action/gruene_speech_box_entry/test_gruene_speech_box.py`.

## Anträge von Gremien

Ein Antrag kann von einer natürlichen Person kommen oder von einem Gremium,
z. B. einem Kreisvorstand oder einer LAG.

- **Einreichen:** Anträge → „+“. Ganz oben im Formular steht „Einreichen
  als“ mit „natürliche Person“ und „Gremium“. Bei „Gremium“ sind drei Angaben
  Pflicht:
  - Name des Gremiums (bis 256 Zeichen)
  - Beschlossen am (Datum des Beschlusses, nicht in der Zukunft)
  - Kontaktdaten für Rückfragen

  Das geht auch bei Änderungsanträgen. Einreichen für ein Gremium darf jede
  Person, die Anträge stellen darf.

  Bei „Gremium“ blendet das Formular die Felder „Antragsteller*innen“,
  „Erweiterung“ und „Gremien“ aus. Diese Felder sieht sonst nur die
  Antragsverwaltung. Was dort schon eingetragen war, wird geleert. Als
  „Eingereicht von“ steht dann die Person, die den Antrag anlegt.
- **Anzeige:** Das Gremium steht überall dort, wo sonst die
  Antragsteller*innen stehen: Antragsliste, Antrag, Projektor, PDF, Export,
  Suche und Tagesordnung. Im Antrag stehen bei den Angaben zum Antrag (dort,
  wo auch Status und Sachgebiet stehen) unter „Gremium“ der Name und das
  Datum des Beschlusses. Darunter steht unter „Eingereicht von“ die Person,
  die den Antrag eingereicht hat. Das PDF enthält zusätzlich die Zeile
  „Beschlossen am“.
- **Kontaktdaten:** Sehen nur die Antragsverwaltung und die Einreichenden.
  Antragsverwaltung heißt: Admins und Gruppen mit dem Recht „Darf Anträge
  verwalten“. Das Recht „Darf Antragsmetadaten verwalten“ reicht nicht. Die
  Kontaktdaten stehen nie im PDF.
- **Ändern:** Die Antragsverwaltung kann die Angaben jederzeit ändern. Die
  Einreichenden können sie ändern, solange der Status „Antragsteller*in darf
  bearbeiten“ erlaubt. Wer auf „natürliche Person“ umstellt, löscht Datum und
  Kontaktdaten.
- **Weiterleiten:** Mit der Option „Originalantragsteller*in“ bleibt das
  Gremium auch im weitergeleiteten Antrag Antragsteller*in, samt Datum und
  Kontaktdaten. Ohne die Option steht dort wie bisher das OpenSlides-Gremium,
  aus dem der Antrag kommt.

Die einreichende Person bleibt intern Antragsteller*in. Dadurch behält sie
ihre Rechte am Antrag, z. B. ihn zu bearbeiten, solange der Status es
erlaubt.

**Technik** (für die Weiterentwicklung):

- Felder `motion.gruene_body_name`, `motion.gruene_body_resolution_date` und
  `motion.gruene_body_contact` (Migration `mig_0902_gruene_motion_body`).
- `gruene_body_contact` hat den neuen Leserechte-Modus F:
  `openslides-autoupdate-service/internal/restrict/collection/gruene_motion.go`.
- Backend: `openslides-backend/openslides_backend/action/actions/motion/gruene_body.py`,
  aufgerufen von `create.py`, `update.py` und `base_create_forwarded.py`
  (Stellen mit `GRUENE:`). Beschreibung der Aktionen in
  `openslides-backend/docs/actions/motion.create.md`, `motion.update.md` und
  `motion.create_forwarded.md`.
- Client: Formular `gruene-motion-body-form`, Anzeige
  `gruene-motion-body-info`; Antragsteller*innen-Anzeige in `view-motion.ts`
  (`mapSubmittersWithAdditional`). Das Formular meldet den Wechsel zwischen
  Person und Gremium über `submitAsChange`. `motion-form.component.*` blendet
  daraufhin die Felder für Antragsteller*innen aus (`grueneSubmitAsChange`,
  Stellen mit `GRUENE:`).
- Projektor: `openslides-projector-service/pkg/projector/slide/gruene_motion.go`.
- Tests: `openslides-backend/tests/system/action/motion/test_gruene_body.py`,
  `gruene_motion_test.go` im Autoupdate- und im Projektor-Dienst und die
  Client-Tests `gruene-*.spec.ts`.

## E-Mails über neue Anträge

Die Admins einer Veranstaltung und Gruppen mit einem eigenen Recht können sich
per E-Mail benachrichtigen lassen, sobald ein neuer Antrag oder
Änderungsantrag eingereicht wird.

- **Einschalten:** Einstellungen → Anträge → Benachrichtigungen → „Per E-Mail
  über neue Anträge benachrichtigen“. Anfangs ist das aus. Umstellen dürfen
  alle mit dem Recht „Darf Einstellungen verwalten“.
- **Empfänger*innen:** die Mitglieder der Admin-Gruppe und aller Gruppen mit
  dem Recht „Erhält E-Mails über neue Anträge“ (Teilnehmende → Gruppen), jede*r
  mit einer eigenen E-Mail an die eigene gültige Adresse. Das Recht schließt
  „Darf Anträge sehen“ ein. Anfangs hat es keine Gruppe, dann bekommen wie
  bisher nur die Admins die E-Mails.
- **Nur wer den Antrag sehen darf:** Hat der Status des neuen Antrags eine
  Zugriffsbeschränkung (Arbeitsablauf → Status), bekommt die E-Mail nur, wer
  eine der Bedingungen erfüllt, z. B. „Darf interne Anträge sehen“ hat oder
  Antragsteller*in ist. Bei einem Änderungsantrag gilt das auch für den
  Antrag, zu dem er gehört. Admins dürfen alles sehen.
- **Keine E-Mail** bekommen die Person, die den Antrag eingereicht hat,
  deaktivierte Konten und Personen, die aus der Veranstaltung ausgeschlossen
  sind. Steht dieselbe Adresse bei mehreren Konten, geht nur eine E-Mail
  hinaus.
- **Inhalt:** Betreff „Neuer Antrag in ‹Veranstaltung›: ‹Nummer› ‹Titel›“
  (bzw. „Neuer Änderungsantrag …“). Im Text stehen Titel, Nummer,
  Antragsteller*innen, bei Änderungsanträgen der Antrag, zu dem er gehört, und
  ein Link zum Antrag. Bei [Anträgen von Gremien](#anträge-von-gremien) steht
  das Gremium als Antragsteller*in da, die Kontaktdaten nie. Im Betreff wird
  ein Titel nach 150 Zeichen mit „…“ gekürzt, im Text steht er ganz. Die
  E-Mail ist deutsch, wenn die Veranstaltung auf Deutsch eingestellt ist,
  sonst englisch.
- **Absender:** Absendername und Antwortadresse kommen aus Einstellungen →
  Teilnehmende → E-Mail, wie bei den Zugangsdaten. Die Absenderadresse legt
  der Server fest (`DEFAULT_FROM_EMAIL`, siehe
  [OpenSlides betreiben](02-openslides-betreiben.md#eigene-einstellungen-lokalyml)).
- **Link:** zeigt auf die OpenSlides-URL der Organisation (Organisation →
  Einstellungen → Superadmin-Einstellungen → „OpenSlides-URL“). Steht dort
  noch `https://example.com`, führt der Link ins Leere.
- **Keine E-Mail** gibt es für Anträge, die durch Weiterleiten aus einer
  anderen Veranstaltung oder durch einen Import entstehen.

Klappt der Versand nicht, z. B. weil kein E-Mail-Server eingerichtet ist, wird
der Antrag trotzdem eingereicht. Der Fehler steht im Protokoll
(`gruene/scripts/instanz.sh logs backendAction`). Auf der VM fängt das
[Test-Postfach](02-openslides-betreiben.md#test-postfach-für-e-mails) alle
E-Mails ab.

Benachrichtigungen über neue Bewerbungen auf Wahlen gibt es auch, siehe
[Bewerbungen](#bewerbungen).

**Technik** (für die Weiterentwicklung):

- Einstellung `meeting.gruene_notify_admins_new_motion` (Migration
  `mig_0903_gruene_meeting_notify_new_motion`), in `meeting.update` freigegeben
  (`update.py`, Stelle mit `GRUENE:`). Der Name stammt aus der Zeit, als nur
  die Admins E-Mails bekamen.
- Rechte `motion.gruene_can_receive_notifications` und
  `assignment.gruene_can_receive_notifications` in
  `openslides-backend/meta/permission.yml` (Migration
  `mig_0912_gruene_notification_permissions`, nur die Liste der Rechte).
  Empfänger*innen ermittelt `gruene_recipients`, die Sichtbarkeit eines
  Antrags `gruene_may_see_motion` nach den Regeln von
  `openslides-autoupdate-service/internal/restrict/collection/motion.go`.
- Backend: `openslides-backend/openslides_backend/action/actions/motion/gruene_notify.py`,
  als Mixin in `create.py` eingebunden (Stelle mit `GRUENE:`). Die Daten
  werden nach dem Schreiben noch in der Transaktion gesammelt, verschickt wird
  nach dem Commit, kurz vor der Antwort an den Client. Ist der E-Mail-Server
  nicht erreichbar, verzögert das die Antwort höchstens um `EMAIL_TIMEOUT`
  Sekunden (Standard 5). Beschreibung in
  `openslides-backend/docs/actions/motion.create.md` und `meeting.update.md`.
- Client: Einstellung in `meeting-settings-definitions.ts`, Feld in
  `meeting.ts` (Stellen mit `GRUENE:`), Texte der Rechte in
  `permission.config.ts`.
- Tests: `openslides-backend/tests/system/action/motion/test_gruene_notify.py`.

## Umlaute im Betreff von E-Mails

**Der Fehler in OpenSlides 4.3.9:** Ist der Betreff einer E-Mail länger als
etwa 70 Zeichen und enthält er Umlaute, kann er verstümmelt ankommen:
Leerzeichen zwischen Wörtern mit Umlauten fehlen („Mobilitätfür“), oder
Zeichenfolgen wie `=?utf-8?q?=C` stehen im Betreff. Das betrifft alle E-Mails
von OpenSlides, also auch die Zugangsdaten mit einem eigenen Betreff.

Ursache ist ein Fehler in Python 3.12 beim Umbrechen langer Kopfzeilen.
OpenSlides bricht Kopfzeilen jetzt erst nach 998 Zeichen um, der Grenze aus
dem E-Mail-Standard. Bis dahin tritt der Fehler nicht auf. Am Inhalt der
E-Mails ändert sich nichts.

**Technik:** eine Zeile in `EmailUtils.send_email`
(`openslides-backend/openslides_backend/action/mixins/send_email_mixin.py`,
Stelle mit `GRUENE:`). Tests:
`openslides-backend/tests/system/action/test_gruene_send_email.py`.

## Projektor für Projektion optimieren

Anträge sind unterschiedlich lang. Mit einem festen Zoom bleibt bei kurzen
Anträgen viel Fläche frei, bei langen wird Text abgeschnitten. Mit
„Projektor für Projektion optimieren“ wählt der Projektor den Zoom für jede
Projektion selbst.

- **Einschalten:** Im Dialog „Projektorauswahl“ (öffnet sich über
  „Projizieren“, z. B. im Menü ⋮ eines Antrags) „Projektor für Projektion
  optimieren“ ankreuzen, dann „Projizieren“ oder „Zur Warteschlange
  hinzufügen“. Der Dialog merkt sich die Auswahl in diesem Browser für das
  nächste Mal.
- **Was passiert:** Der Projektor nimmt den größten Zoom, bei dem der ganze
  Inhalt ohne Scrollen auf den Projektor passt. Es ändert sich nur der Zoom,
  nie das Seitenverhältnis. Stehen die Zeilennummern neben dem Text, bleibt
  jede Zeile eine Zeile; dann begrenzt auch die Breite den Zoom. Brechen
  Zeilen auch bei 70 % um, z. B. bei zwei
  [gegenübergestellten Anträgen](#anträge-gegenüberstellen), zählt nur die
  Höhe.
- **Grenzen:** 70 % bis 150 % der normalen Schriftgröße. Auch ein sehr
  kurzer Antrag, z. B. mit nur einer Zeile, wird höchstens 150 % groß, damit
  er auf der Leinwand nicht übergroß wirkt. Passt ein sehr langer Antrag auch
  mit 70 % nicht, steht er mit 70 % da und lässt sich wie gewohnt scrollen.
- **Zoom-Schaltflächen:** Vergrößern und Verkleinern am Projektor wirken
  weiter, ausgehend vom optimierten Zoom. Der Zoom, der am Projektor
  eingestellt ist, bleibt für alle anderen Projektionen erhalten. Maßstab ist
  der Zoom beim Projizieren bzw. beim Hinzufügen zur Warteschlange.
- **Ändert sich der Inhalt**, z. B. durch eine weitere Person auf der
  Redeliste, passt der Projektor den Zoom sofort an.
- **Wofür:** Anträge und Änderungsanträge, Themen, Wahlen, Tagesordnung und
  Redelisten. Bei allen anderen Folien fehlt die Checkbox, z. B. bei
  PDF-Dateien, Bildern, Abstimmungsergebnissen, Antragsblöcken, Countdowns,
  Mitteilungen und Einblendungen. Dort bleibt alles wie bisher.
- **Ausschalten:** noch einmal projizieren, ohne Haken.

**Technik** (für die Weiterentwicklung):

- Kein neues Feld im Datenmodell. Der Client legt die Wahl in den Optionen
  der Projektion ab (`projection.options`): `gruene_fit` und
  `gruene_fit_base`, der Zoom jedes Projektors beim Projizieren. Logik in
  `openslides-client/client/src/app/site/pages/meetings/modules/meetings-component-collector/projection-dialog/gruene-fit-options.ts`,
  eingebunden in `projection-dialog.component.*` (Stellen mit `GRUENE:`).
- Projektor-Dienst: `openslides-projector-service/pkg/projector/slide/gruene_fit.go`
  hängt an den Inhalt der Folie eine leere Markierung
  `<template class="gruene-fit" data-base="…">` (Stelle mit `GRUENE:` in
  `slide.go`). Im Browser sucht `web/src/projector/gruene_fit.js` per
  Intervallhalbierung den größten Zoom in Schritten von 0,25 und setzt ihn als
  `--projector-scale` an der Folie. Es rechnet nach jeder Änderung neu: neuer
  Inhalt, neue Einstellungen des Projektors, geladene Bilder, Stylesheets und
  Schriften. Eingebunden über `web/src/projector/gruene.js` in
  `web/src/projector.js` (Stellen mit `GRUENE:`).
- Für welche Folien es gilt, steht zweimal: `grueneFitSlideTypes` in
  `gruene_fit.go` und `GRUENE_FIT_SLIDE_TYPES` im Client. Beide gleich halten.
- Tests: `gruene_fit_test.go`, `gruene-fit-options.spec.ts`.

## Interaktiver Projektor

Lange Anträge und PDF-Dateien passen oft nicht ganz auf den Projektor. Wer den
Projektor im eigenen Browser verfolgt, z. B. im Autopiloten, konnte bisher
weder scrollen noch die Schrift vergrößern. Bei einem interaktiven Projektor
stellt jede Person ihre eigene Ansicht ein. Was projiziert wird, bestimmt
weiterhin die Versammlungsleitung. Auf dem Saal-Projektor und bei allen
anderen ändert sich nichts.

- **Einschalten:** Unter „Projektor“ beim gewünschten Projektor auf den Stift
  „Projektor bearbeiten“ klicken. Im Abschnitt „Interaktiver Projektor“
  „Zuschauende können in ihrer eigenen Ansicht zoomen und scrollen“ ankreuzen
  und speichern. Das geht bei jedem Projektor, auch beim Standardprojektor,
  den der Autopilot zeigt.
- **Bedienen:** Wer die Maus über den Projektor bewegt oder auf ihn tippt,
  sieht unten rechts eine Leiste:
  - Pfeile nach oben und unten: eine Bildschirmseite scrollen.
  - Lupen: verkleinern und vergrößern in Schritten von 5 %, von 50 % bis
    200 %. Dazwischen steht der eigene Zoom.
  - Kreispfeil: „Zurück zur projizierten Ansicht“.
  - Bei Anträgen außerdem der Stift zum Markieren von Zeilen, bei zwei
    gegenübergestellten Anträgen „1“, „beide“ und „2“, siehe
    [Anträge gegenüberstellen](#anträge-gegenüberstellen).

  Scrollen geht auch mit Mausrad, Touchpad oder Wischen, auch in PDF-Dateien.
  Vergrößerte PDF-Dateien lassen sich zusätzlich seitlich verschieben. Ohne
  Mausbewegung verschwindet die Leiste nach drei Sekunden. Weicht die eigene
  Ansicht von der projizierten ab, bleibt der Kreispfeil sichtbar. Ist
  Markieren eingeschaltet, bleibt der Stift sichtbar.
- **Eigene Scrollposition:** Bis man selbst scrollt, folgt die Ansicht dem
  Projektor, auch wenn die Versammlungsleitung dort scrollt. Ab dem ersten
  eigenen Scrollen bleibt die eigene Position. Das gilt, bis man „Zurück zur
  projizierten Ansicht“ wählt oder etwas Neues projiziert wird.
- **Eigener Zoom:** Er kommt zum Zoom des Projektors hinzu. Er bleibt in diesem
  Browser-Tab auch für die nächsten Projektionen und nach dem Neuladen der
  Seite erhalten. Mit „Projektor für Projektion optimieren“ (Wunsch 12) kommt
  er zum optimierten Zoom hinzu.
- **Bei jeder neuen Projektion zurücksetzen:** Ist im Dialog zusätzlich
  „Eigene Ansicht bei jeder neuen Projektion zurücksetzen“ angekreuzt, setzt
  jede neue Projektion auch den eigenen Zoom zurück. Neue Inhalte erscheinen
  dann bei allen zuerst so, wie sie projiziert werden.
- **Countdowns und Mitteilungen** bleiben beim eigenen Scrollen an ihrem Platz.
- **Autopilot:** Ein Klick auf den Projektor öffnet wie bisher das projizierte
  Element, ein Klick auf die Leiste nicht. Ist Markieren eingeschaltet,
  markiert ein Klick nur.
- **Saal-Projektor:** Am Rechner für den Saal-Projektor bewegt meist niemand
  die Maus. Dann bleibt die Leiste unsichtbar, und die Ansicht folgt dem
  Projektor wie bisher.
- **Ausschalten:** den Haken im Dialog „Projektor bearbeiten“ entfernen. Dann
  zeigen alle Browser wieder die projizierte Ansicht.

**Technik** (für die Weiterentwicklung):

- Datenmodell: `projector.gruene_interactive` und
  `projector.gruene_interactive_reset` (Ja/Nein, Standard: Nein), Migration
  `mig_0904_gruene_projector_interactive`. `projector.create` und
  `projector.update` nehmen beide an (Stellen mit `GRUENE:`). Tests:
  `openslides-backend/tests/system/action/projector/test_gruene_interactive.py`.
- Projektor-Dienst: Bei interaktiven Projektoren erzeugt
  `pkg/projector/gruene_interactive.go` eine leere Markierung
  `<template class="gruene-interactive" data-reset data-label-…>` am Anfang
  von `#projector-container`. Sie enthält die übersetzten Beschriftungen der
  Leiste (`templates/projector-content.html` und `projector.go`, Stellen mit
  `GRUENE:`). Eigene Übersetzungen des Projektor-Dienstes stehen in
  `locale/de/gruene.po`, nicht in `default.po`, und werden von
  `pkg/i18n/gruene.go` geladen.
- Im Browser: `web/src/projector/gruene_interactive.js` und
  `gruene_interactive.css`, zusammen mit Wunsch 12 über
  `web/src/projector/gruene.js` in `projector.js` eingebunden.
  - Eigener Zoom: `--projector-scale` an `#slides`, gespeichert im
    `sessionStorage` (`gruene_projector_zoom_<id>`).
  - Eigene Scrollposition: Jede Folie und jeder PDF-Container wird ein
    Scrollbereich, `--projector-scroll` an `#slides` ist 0.
  - Mausrad und Wischen: Die Listener hängen nur bei interaktiven Projektoren
    am Host-Element des Projektors, nicht am Shadow Root. Hängt ein
    blockierender Mausrad-Listener nur am Shadow Root, verwirft Chrome die
    Mausrad-Ereignisse, ohne sie an die Seite zu geben.
  - Vor dem Ersetzen des Inhalts merkt sich das Skript die Scrollposition und
    stellt sie danach wieder her, z. B. wenn die Versammlungsleitung scrollt.
    Ersetzter Inhalt bringt ein eigenes Stylesheet mit. Erst wenn es geladen
    ist, lassen sich die Folien scrollen; deshalb wartet das Skript darauf.
  - Die PDF-Anzeige (`components/pdf-viewer.js`) hat dafür `grueneSetZoom`
    und `grueneSetScrollTop`.
- Client: Häkchen im Dialog „Projektor bearbeiten“
  (`projector-edit-dialog.component.*`), Felder in `projector.ts` und
  `projector-repository.service.ts`.
- Tests: `gruene_interactive_test.go`, `pkg/i18n/gruene_test.go`.

## Anträge gegenüberstellen

Bisher ließ sich immer nur ein Antrag auf einmal projizieren. Jetzt zeigt der
Projektor auf Wunsch zwei Anträge nebeneinander, z. B. einen Antrag und einen
Änderungsantrag dazu oder zwei konkurrierende Anträge.

- **Projizieren:** Beim ersten Antrag „Projizieren“ wählen, z. B. über das
  Projektor-Symbol in der Antragsansicht. Im Dialog „Projektorauswahl“ unter
  „Gegenüberstellen mit“ den zweiten Antrag suchen und auswählen, dann
  „Projizieren“ oder „Zur Warteschlange hinzufügen“. Links steht der erste
  Antrag, rechts der zweite. Ohne Auswahl („–“) bleibt alles wie bisher.
- **Darstellung:** Jeder Antrag erscheint mit Nummer, Titel,
  Antragsteller*innen, Text und Begründung, aber ohne den Kasten am rechten
  Rand. Die gewählte Fassung (z. B. Originalfassung oder Änderungsdarstellung)
  gilt für beide. Scrollt die Versammlungsleitung den Projektor, scrollen
  beide Anträge gleich weit.
- **Zeilen:** In der halben Breite brechen lange Zeilen um. Die Zeilennummer
  steht weiter am Anfang jeder Zeile. Mit
  [„Projektor für Projektion optimieren“](#projektor-für-projektion-optimieren)
  wählt der Projektor den Zoom so, dass beide Anträge in die Höhe passen.
- **Nur Anträge derselben Veranstaltung.** Wird der zweite Antrag gelöscht,
  steht rechts „Der zweite Antrag der Gegenüberstellung existiert nicht.“
- **Beenden:** den ersten Antrag noch einmal projizieren und bei
  „Gegenüberstellen mit“ „–“ wählen.
- **Im Autopilot:** Ein Klick auf den rechten Antrag im Projektor öffnet den
  zweiten Antrag. Ein Klick auf den linken Antrag oder daneben öffnet wie
  bisher den ersten. Die Titelkarte oben zeigt beide Anträge, jeden mit
  eigenem Link. So erreicht man beide auch mit der Tastatur.
- **„Wird projiziert“:** Auch der zweite Antrag zeigt, dass er projiziert
  wird, in einer zweiten Darstellung:
  - In der Antragsliste und in der Tagesordnung ist sein Projektor-Knopf grün
    umrandet. Beim ersten Antrag ist er wie gewohnt grün gefüllt.
  - Im Antrag steht neben dem Titel ein hellgrünes Kamera-Symbol.
  - Der Tooltip sagt „Wird als zweiter Antrag einer Gegenüberstellung
    projiziert“.

**Im [interaktiven Projektor](#interaktiver-projektor)** stellt jede Person
die Gegenüberstellung für sich ein. Die Leiste unten rechts bekommt dafür
weitere Schaltflächen:

- **„1“, „beide“, „2“:** „1“ zeigt nur den linken Antrag in voller Breite,
  „2“ nur den rechten, das geteilte Rechteck wieder beide. So springt man
  zwischen den beiden Anträgen. Das gilt bis zur nächsten Projektion oder bis
  „Zurück zur projizierten Ansicht“.
- **Getrennt scrollen:** Beim eigenen Scrollen scrollt jeder Antrag für sich,
  mit Mausrad oder Wischen über dem Antrag. Die Pfeile der Leiste scrollen
  beide. Wer zwischen „1“ und „2“ wechselt, findet jeden Antrag an seiner
  eigenen Stelle wieder.
- **Zeilen markieren (Stift):** Ist der Stift eingeschaltet, markiert ein
  Klick oder Tippen auf eine Zeile eines Antragstexts die ganze Zeile gelb.
  Ein zweiter Klick nimmt die Markierung wieder weg. Ein weiterer Klick auf den
  Stift schaltet das Markieren aus. „Alle Markierungen entfernen“
  (durchgestrichenes T) löscht alle Markierungen.
  - Die Markierungen sieht nur man selbst, in diesem Browser-Tab. Sie bleiben
    bis zur nächsten Projektion; „Zurück zur projizierten Ansicht“ lässt sie
    stehen.
  - Markieren geht bei jedem projizierten Antragstext, auch ohne
    Gegenüberstellung und auch bei ausgeblendeten Zeilennummern.
  - Es braucht einen aktuellen Browser (Chrome und Edge ab Version 105,
    Safari ab 17.2, Firefox ab 140). In älteren Browsern fehlt der Stift.

**Technik** (für die Weiterentwicklung):

- Kein neues Feld im Datenmodell. Der Client legt den zweiten Antrag in den
  Optionen der Projektion ab (`projection.options.gruene_compare_motion_id`).
  Logik in
  `openslides-client/client/src/app/site/pages/meetings/modules/meetings-component-collector/projection-dialog/gruene-compare-options.ts`,
  eingebunden in `projection-dialog.component.*` und
  `projection-dialog.module.ts` (Stellen mit `GRUENE:`). Die Auswahl lädt die
  Anträge der Veranstaltung über ein eigenes Abo
  (`getMotionListMinimalSubscriptionConfig`).
- Projektor-Dienst: `pkg/projector/slide/gruene_motion_comparison.go`. Hat die
  Projektion die Option, gibt `MotionSlideHandler` in `motion.go` an ihn ab
  (Stelle mit `GRUENE:`). Er erzeugt beide Anträge mit dem normalen
  Antrags-Template `motion.html` ohne Seitenkasten und setzt sie in
  `templates/slides/gruene_motion_comparison.html` nebeneinander (Stylesheet
  `web/src/slide/gruene_motion_comparison.css`). Gehört der zweite Antrag zu
  einer anderen Veranstaltung oder fehlt er, erscheint nur der Hinweis.
  `grueneRenderSlideTemplate` braucht dieselben Template-Funktionen wie der
  Router in `slide.go`; beide gleich halten.
- Im Browser: `web/src/projector/gruene_interactive.js` schaltet die Ansicht
  um (Klassen `gruene-only-left` und `gruene-only-right`). Beim eigenen
  Scrollen wird jede Spalte (`.gruene-comparison-column`) ein Scrollbereich.
  `web/src/projector/gruene_marks.js` markiert Zeilen mit der CSS Custom
  Highlight API, ohne den Text zu ändern. Eine Zeile ist der Text zwischen
  zwei Zeilennummern (`.os-line-number`); die gibt es auch, wenn sie
  ausgeblendet sind. `gruene_fit.js` misst die Höhe beider Spalten.
- Beschriftungen der neuen Schaltflächen: `pkg/projector/gruene_interactive.go`,
  Übersetzungen in `locale/de/gruene.po`.
- Autopilot (`pages/autopilot/components/autopilot/`):
  - `autopilot.component.*` (Stellen mit `GRUENE:`) folgt dem zweiten Antrag
    mit einem eigenen Abo und zeigt beide Titel.
  - Ein Klick-Listener am Element um den Projektor fragt
    `grueneComparisonSideOf` (`gruene-autopilot-compare.ts`), welche Spalte
    getroffen wurde. Dafür nutzt er `data-side` der Spalten. Er läuft nach
    den Listenern des interaktiven Projektors im Shadow Root, Markieren und
    Leiste bleiben also unberührt.
- „Wird projiziert“:
  - `ProjectorControllerService.grueneIsCompared` prüft, ob eine aktuelle
    Projektion den Antrag in `gruene_compare_motion_id` hat.
  - Darauf greifen zu: `projector-button.component.*` (Klasse
    `gruene-compared`) und `projectable-title.component.*` (Klasse
    `gruene-compared-icon`).
  - Die Optionen der aktuellen Projektionen lädt der Client mit den Daten der
    Veranstaltung (`active-meeting.subscription.ts`). Sonst kennen
    Antragsliste, Antrag und Tagesordnung `gruene_compare_motion_id` nicht,
    denn sie haben kein eigenes Abo für die Projektoren.
- Tests: `gruene_motion_comparison_test.go`, `gruene_interactive_test.go`,
  `gruene-compare-options.spec.ts`, `gruene-autopilot-compare.spec.ts`,
  `gruene-active-meeting.subscription.spec.ts`.

## Bewerbungen

Wer kandidieren möchte, kann sich direkt in OpenSlides auf eine Wahl bewerben:
mit Texten, einem Bild und PDF-Dateien. Was zu einer Bewerbung gehört, legen
die Admins der Veranstaltung fest.

- **Einschalten:** Einstellungen → Wahlen → Bewerbungen → „Bewerbungen
  einschalten“. Anfangs ist das aus. Dann steht in jeder Wahl „Bewerben“
  statt „Füge mich hinzu“. Wer es wieder ausschaltet, blendet alles aus; die
  Bewerbungen bleiben gespeichert.
- **Felder festlegen:** Darunter unter „Felder einer Bewerbung“. Ohne eigene
  Felder gelten die Standardfelder: Bewerbungstext (Pflicht), Bild, Politische
  Vita, Votum, Transparenzerklärung und Bewerbung als PDF. Jedes Feld hat
  - eine Bezeichnung (bis 200 Zeichen),
  - einen Typ: einfacher Text, formatierter Text (mit Editor), Bild (JPG, PNG,
    GIF oder WebP, bis 10 MB) oder PDF-Datei (bis 20 MB),
  - „Erforderlich“: Ohne Inhalt in diesem Feld lässt sich die Bewerbung nicht
    speichern,
  - „Nur Wahlleitung“: Das Feld sehen nur Personen, die Wahlen verwalten
    dürfen, und die Person, die sich bewirbt, z. B. für eine Telefonnummer.

  Bis zu 30 Felder, mit den Pfeilen sortierbar. „Standardfelder verwenden“
  stellt die Standardfelder wieder her. Die Felder gelten für alle Wahlen der
  Veranstaltung.
- **Bewerben:** In der Wahl „Bewerben“ wählen. Das dürfen alle mit dem Recht
  „Darf selbst für Wahlen kandidieren“, solange die Wahl in der Phase „Offen“
  ist. Das Formular zeigt die festgelegten Felder. Pflichtfelder haben einen
  Stern, Felder mit Schloss sind „Nur Wahlleitung“. „Bewerbung einreichen“
  trägt die Person als Kandidat*in ein und speichert die Bewerbung.
- **Ändern und zurückziehen:** Danach stehen in der Wahl „Bewerbung
  bearbeiten“ und „Bewerbung zurückziehen“, solange die Wahl offen ist.
  Zurückziehen löscht die Kandidatur mit allen Texten und Dateien. Wer schon
  ohne Bewerbung auf der Liste steht, z. B. weil die Wahlleitung die Person
  eingetragen hat, sieht „Bewerbung vervollständigen“.
- **Ansehen:** In der Liste der Kandidat*innen steht neben dem Namen ein
  Symbol „Bewerbung ansehen“. Eingereichte Bewerbungen sehen alle, die die Wahl
  sehen dürfen, Felder „Nur Wahlleitung“ aber nur die Wahlleitung und die
  Person selbst. Die Ansicht zeigt, wann die Bewerbung eingereicht und zuletzt
  geändert wurde. Bilder erscheinen direkt, PDF-Dateien öffnen sich per Klick.
- **Wahlleitung:** Wer Wahlen verwalten darf, kann die Bewerbungen aller
  Kandidat*innen bearbeiten, bis die Wahl abgeschlossen ist, z. B. für
  Personen, die ihre Unterlagen per E-Mail geschickt haben: die Person wie
  bisher als Kandidat*in eintragen, dann „Bewerbung ansehen“ → „Bewerbung
  erstellen“. Im Verlauf der Wahl steht jedes Speichern als „Bewerbung
  gespeichert“.
- **Dateien:** Bilder und PDF-Dateien liegen in den Dateien der Veranstaltung
  im Ordner „Bewerbungen“ und darin in einem Ordner je Wahl, mit Namen wie
  „Anna Beispiel – Bild“. In der Dateiverwaltung sehen diese Ordner nur die
  Admins. Wer eine Bewerbung sehen darf, kann ihre Dateien aber öffnen, auch
  ohne das Recht, Dateien zu sehen. Eine neue Datei ersetzt die alte. Wird
  eine Kandidatur zurückgezogen oder eine Wahl gelöscht, löscht OpenSlides die
  Dateien mit. Den leeren Ordner einer gelöschten Wahl können Admins selbst
  löschen.
- **E-Mail über neue Bewerbungen:** Mit „Per E-Mail über neue Bewerbungen
  benachrichtigen“ (gleiche Stelle in den Einstellungen) bekommen die Admins
  und alle Gruppen mit dem Recht „Erhält E-Mails über neue Bewerbungen“
  (schließt „Darf Wahlen sehen“ ein) bei jeder neuen Bewerbung eine E-Mail mit
  dem Betreff „Neue Bewerbung in ‹Veranstaltung›: ‹Name› (‹Wahl›)“ und einem
  Link zur Wahl, außer der Person, die sich beworben hat. Änderungen an einer
  Bewerbung lösen keine E-Mail aus. Empfänger*innen, Absender, Sprache und Link
  wie bei [neuen Anträgen](#e-mails-über-neue-anträge).
- **Felder später ändern:** Neue Felder gelten sofort für alle Bewerbungen.
  Wird ein Feld nachträglich Pflicht, muss es eine bestehende Bewerbung erst
  beim nächsten Speichern enthalten. Entfernte Felder verschwinden aus der
  Anzeige. Ihre Inhalte bleiben gespeichert, zugänglich nur noch für die
  Wahlleitung und die Person selbst; Dateien bleiben im Ordner
  „Bewerbungen“.

**Technik** (für die Weiterentwicklung):

- Einstellungen `meeting.gruene_applications_enabled`,
  `meeting.gruene_application_fields` (JSON-Liste der Felder, `null` heißt
  Standardfelder) und `meeting.gruene_notify_admins_new_application`.
  Die Bewerbung steht an `assignment_candidate`: `gruene_application`
  (öffentliche Texte), `gruene_application_private` (Felder „Nur
  Wahlleitung“, neuer Leserechte-Modus B), `gruene_application_submitted_at`
  und `gruene_application_updated_at`. Dateien sind Mediendateien mit
  `meeting_mediafile.gruene_application_candidate_id` und
  `gruene_application_field`. Migration `mig_0905_gruene_applications`.
- Backend: neue Aktion `assignment_candidate.gruene_save_application` in
  `openslides-backend/openslides_backend/action/actions/assignment_candidate/gruene_application.py`,
  Beschreibung in
  `openslides-backend/docs/actions/assignment_candidate.gruene_save_application.md`.
  `meeting.update` prüft die Felder (`update.py`), `assignment_candidate.delete`
  löscht die Dateien mit (`delete.py`), die E-Mail nutzt den Versand aus
  `motion/gruene_notify.py`. Stellen mit `GRUENE:`.
- `openslides-backend/openslides_backend/services/database/database_writer.py`
  (Stelle mit `GRUENE:`): Aufgeschobene Prüfungen der Datenbank gelten jetzt
  ab dem ersten Ereignis eines Schreibvorgangs. Nötig, weil eine neue Datei
  den Titel der ersetzten bekommt und OpenSlides Anlegen vor Löschen schreibt.
- Fehlermeldungen mit Werten (z. B. Feldnamen) schickt das Backend mit
  `message_args`, damit der Client sie übersetzen kann.
- Autoupdate: `openslides-autoupdate-service/internal/restrict/collection/gruene_assignment_candidate.go`
  (Modus B und Sichtbarkeit der Dateien), eingebunden in
  `assignment_candidate.go` und `meeting_mediafile.go`.
- Client: `openslides-client/client/src/app/site/pages/meetings/pages/assignments/modules/gruene-application/`
  (Dienst, Formular, Ansicht; Logik des Formulars in
  `gruene-application-form.ts`), Feld-Editor
  `meeting-settings/pages/meeting-settings-group-detail/components/gruene-application-fields/`,
  Schaltflächen in `assignment-detail.component.*`, Felder in
  `domain/models/assignments/gruene-application.ts`. Stellen mit `GRUENE:`.
- Tests: `openslides-backend/tests/system/action/assignment_candidate/test_gruene_application.py`,
  `gruene_assignment_candidate_test.go` und die Client-Tests
  `gruene-application*.spec.ts`.

## Wahlblöcke

Ein Wahlblock fasst mehrere Wahlen einer Veranstaltung zusammen, z. B. „Wahl
Landesvorstand“ mit „Wahl der Landessprecherin“, „Wahl der/des
Landessprecher*in (offener Platz)“ und „Wahl der/des Schatzmeister*in“. Wer
einen Wahlblock öffnet, sieht alle seine Wahlen und deren Kandidierende auf
einer Seite.

- **Wo:** Wahlen → Menü (⋮) → „Wahlblöcke“. Die Seite listet alle Wahlblöcke
  mit der Zahl ihrer Wahlen und Kandidierenden und den Titeln der Wahlen. Ein
  Klick öffnet den Wahlblock.
- **Wer:** Wahlblöcke sehen alle, die Wahlen sehen dürfen („Darf Wahlen
  sehen“). Anlegen, umbenennen, löschen und Wahlen zuordnen darf, wer Wahlen
  verwalten darf („Darf Wahlen verwalten“).
- **Anlegen:** Auf der Seite „Wahlblöcke“ den Plus-Knopf, einen Titel
  eingeben, „Erstellen“. Danach öffnet sich der neue Wahlblock.
- **Wahlen zuordnen:** Im Wahlblock unten „Wahl zum Wahlblock hinzufügen“. Die
  Auswahl bietet alle Wahlen der Veranstaltung an, die nicht in diesem Block
  sind. Eine Wahl ist in höchstens einem Wahlblock; steht sie schon in einem
  anderen, steht das dahinter („bisher in …“), und sie wechselt in diesen.
  Neue Wahlen kommen ans Ende. Alternativ im Formular einer Wahl das Feld
  „Wahlblock“ (erscheint, sobald es Wahlblöcke gibt); auch dort kommt die Wahl
  ans Ende des Blocks.
- **Reihenfolge:** Mit den Pfeilen neben einer Wahl. Mit ✕ („Aus dem Wahlblock
  nehmen“) verlässt eine Wahl den Block; sie selbst bleibt erhalten.
- **Ansicht eines Wahlblocks:** Oben Titel und z. B. „3 Wahlen · 7
  Kandidierende“. Darunter jede Wahl in ihrer Reihenfolge, nummeriert, mit
  Phase (z. B. „Offen“ oder „Im Wahlvorgang“), „Anzahl der zu wählenden
  Personen“ und der Liste der Kandidierenden in ihrer Reihenfolge. Ein Symbol
  neben dem Namen zeigt eine eingereichte [Bewerbung](#bewerbungen). Ein Klick
  auf den Titel einer Wahl öffnet sie wie gewohnt, dort laufen Kandidaturen
  und Wahlgänge unverändert.
- **In der Liste der Wahlen** steht unter dem Titel einer Wahl ihr Wahlblock.
  Der Filter „Wahlblock“ zeigt nur die Wahlen eines Blocks (oder die ohne
  Block). In der Wahl selbst steht der Wahlblock als Link.
- **Umbenennen und löschen:** Im Wahlblock über das Menü (⋮). Löschen fragt
  vorher nach; die Wahlen bleiben erhalten, nur ohne Wahlblock.
- **Kopieren:** Wird die Veranstaltung kopiert (z. B. aus einer Vorlage) oder
  importiert, kommen die Wahlblöcke mit ihren Wahlen in derselben Reihenfolge
  mit.
- **Nicht enthalten:** Ein Wahlblock hat keinen eigenen Tagesordnungspunkt,
  keine Redeliste und keine Folie für den Projektor. Projiziert werden wie
  bisher die einzelnen Wahlen.

**Technik** (für die Weiterentwicklung):

- Neue Sammlung `gruene_assignment_block` mit `title`, `assignment_ids` und
  `meeting_id`, dazu `assignment/gruene_assignment_block_id` und
  `assignment/gruene_assignment_block_weight` (Position im Block) und
  `meeting/gruene_assignment_block_ids`. Migration
  `mig_0917_gruene_assignment_blocks`.
- Backend: Aktionen `gruene_assignment_block.create`, `.update` und `.delete`
  in `openslides-backend/openslides_backend/action/actions/gruene_assignment_block/`.
  `.update` mit `assignment_ids` setzt Block und Position der Wahlen über
  `assignment.update`. `assignment.create` und `assignment.update` nehmen
  `gruene_assignment_block_id` an und hängen die Wahl ans Ende des Blocks
  (`assignment/gruene_assignment_block.py`, Stellen mit `GRUENE:` in
  `assignment/create_update_delete.py`). Beschreibung in
  `openslides-backend/docs/actions/gruene_assignment_block.*.md`.
- Leserechte: `openslides-autoupdate-service/internal/restrict/collection/gruene_assignment_block.go`
  (wie Wahlen: `assignment.can_see`), eingebunden in `collection.go` und
  `restrict.go`. Test `gruene_assignment_block_test.go`.
- Client: `openslides-client/client/src/app/site/pages/meetings/pages/assignments/modules/gruene-assignment-blocks/`
  (Liste, Wahlblock, Logik mit Tests in `gruene-assignment-block-logic.ts`),
  Modell in `domain/models/gruene-assignment-blocks/`, Repository in
  `gateways/repositories/gruene-assignment-blocks/`. Route `blocks` in
  `assignments-routing.module.ts`, Menüeintrag, Zeile unter dem Titel und
  Filter in der Liste der Wahlen, Anzeige und Feld in der Wahl, Beziehungen in
  `relations.ts`, Titel der Blöcke im Abo der Veranstaltung
  (`active-meeting.subscription.ts`). Stellen mit `GRUENE:`.
- Tests: `openslides-backend/tests/system/action/gruene_assignment_block/test_gruene_assignment_block.py`,
  `gruene_assignment_block_test.go` und `gruene-assignment-block-logic.spec.ts`.

## Frauenvotum

Bei einem Frauenvotum stimmen nur die Frauen der stimmberechtigten Gruppen ab.
Das geht bei Abstimmungen zu Anträgen, Wahlen und Themen.

**Einschalten:** im Dialog der Abstimmung mit der Checkbox „Frauenvotum“.
Darunter steht: „Es zählen nur Frauen der stimmberechtigten Gruppen: Abstimmen
darf nur, wer das Geschlecht „weiblich“ hat.“

- Bei elektronischen Abstimmungen lässt sich das ändern, bis die Abstimmung
  beginnt. Danach fehlt die Checkbox, nach „Zurücksetzen“ ist sie wieder da.
- Bei analogen Abstimmungen ist es nur eine Kennzeichnung und lässt sich
  jederzeit ändern. Gezählt wird von Hand. Der Hinweis lautet: „Nur eine
  Kennzeichnung: Zählen Sie nur die Stimmen der Frauen.“

**Wer abstimmen darf:**

- Als Frau zählt, wer im Konto das Geschlecht „weiblich“ hat.
- Es zählt die Person, die abstimmt. Bei einer übertragenen Stimme
  (Stimmrechtsübertragung, auch die [Stimmkarte](#stimmkarte)) ist das die
  Person, die die Stimme hält. Eine Frau kann also mit der übertragenen Stimme
  eines Mannes abstimmen, ein Mann nicht mit der einer Frau.
- Wer nicht abstimmen darf, sieht statt der Knöpfe den Grund: „Bei einem
  Frauenvotum stimmen nur Frauen ab.“ Auch der Abstimmungsdienst lehnt solche
  Stimmen ab.

**Anzeige:**

- Neben Art und Status der Abstimmung steht „Frauenvotum“: beim Antrag, bei
  der Wahl und beim Thema, auf den Seiten mit dem Ergebnis, in der Liste der
  Abstimmungen und auf dem Projektor unter dem Titel.
- Der Fortschritt „Abgegebene Stimmen“ zählt nur Stimmen, die eine Frau
  abgeben kann.
- „Stimmberechtigte“ im Ergebnis zählt nur, wessen Stimme eine Frau abgeben
  kann: Frauen, die selbst abstimmen dürfen, und alle, deren Stimme bei einer
  Frau liegt. Wer abgestimmt hat, zählt immer. Damit stimmen auch die
  Prozentwerte mit der Basis „Alle Stimmberechtigten“.

**Technik** (für die Weiterentwicklung):

- Feld `poll/gruene_women_vote`, Migration `mig_0915_gruene_women_vote`.
  `poll.create` und `poll.update` nehmen es an. `poll.update` lehnt eine
  Änderung bei begonnenen elektronischen Abstimmungen ab (Stelle mit
  `GRUENE:` in `poll/update.py`).
- Abstimmungsdienst: `openslides-vote-service/vote/gruene_women_vote.go`
  prüft die Person, die abstimmt, und lädt die Geschlechter beim Start der
  Abstimmung vor, damit eine Stimme keine Datenbankabfrage braucht (Stellen
  mit `GRUENE:` in `vote.go`). Tests in `gruene_women_vote_test.go`.
- Backend: `poll/gruene_women_vote.py` filtert `entitled_users_at_stop`
  (Aufruf in `poll/mixins.py`). Tests in
  `openslides-backend/tests/system/action/poll/test_gruene_women_vote.py`,
  mit einem Stub für den Abstimmungsdienst.
- Client: `openslides-client/client/src/app/site/pages/meetings/modules/poll/gruene-women-vote/`
  (Logik mit Tests und die Kennzeichnung), die Checkbox in `base-poll-form`,
  der Grund in `voting.service.ts`, der Fortschritt in
  `poll-progress.component.ts`.
- Projektor: `openslides-projector-service/pkg/projector/slide/gruene_poll.go`
  und die Folien `templates/slides/poll*.html`.

## Eigene Seiten

Wer das Recht dazu hat, kann der Veranstaltung eigene Seiten hinzufügen, z. B.
eine Sponsorenwand, einen Hilfebereich, eine Wegbeschreibung oder das
Programm. Jede veröffentlichte Seite bekommt einen eigenen Eintrag in der
Seitenleiste, unter den übrigen Einträgen und durch eine Linie getrennt. Auf
dem Handy steht er im Menü (☰).

- **Recht:** „Darf eigene Seiten verwalten“ (Teilnehmende → Gruppen, Bereich
  „Allgemein“). Admins haben es immer. Wer es hat, sieht in der Seitenleiste
  den Eintrag „Eigene Seiten“: die Liste aller Seiten der Veranstaltung, auch
  der Entwürfe und der Seiten für andere Gruppen.
- **Anlegen:** „Eigene Seiten“ → Plus-Knopf. Eine Seite hat
  - einen Titel,
  - ein Symbol für das Menü (Auswahl aus einer Liste, sonst ein
    Standardsymbol),
  - „Sichtbar für“: die Gruppen, die die Seite sehen. Ohne Gruppe sehen sie
    alle, die die Veranstaltung sehen dürfen. Admins sehen alle Seiten,
  - „Veröffentlicht (im Menü sichtbar)“: Erst dann erscheint die Seite im
    Menü. Bis dahin ist sie ein Entwurf, den nur die Verwaltung sieht.
- **Bausteine:** Der Inhalt besteht aus Bausteinen, die untereinander stehen.
  „Baustein hinzufügen“ bietet:
  - **Text:** formatierter Text mit dem Editor von OpenSlides, wie bei
    Anträgen. Skripte im Text führt OpenSlides nicht aus.
  - **Datei:** eine Datei aus „Dateien“, mit Beschriftung. Bilder, Videos und
    Audiodateien erscheinen direkt auf der Seite, PDF-Dateien in der
    PDF-Ansicht des Browsers mit einem Link zum Herunterladen darunter. Hat
    der Browser keine PDF-Ansicht (oft auf dem Handy), steht nur der Link da.
    Andere Dateien bietet die Seite zum Herunterladen an.
  - **Bildergalerie:** mehrere Bilder als Raster, z. B. für eine
    Sponsorenwand. Kleine, mittelgroße oder große Bilder, jedes mit
    Beschriftung und auf Wunsch einem Link, der sich in einem neuen Tab
    öffnet. Die Bilder erscheinen vollständig, nichts wird abgeschnitten.
  - **HTML-Code:** eigener Code mit Styles und Skripten, z. B. ein FAQ zum
    Aufklappen oder ein Widget. Die Höhe passt sich dem Inhalt an oder lässt
    sich in Pixeln festlegen.
  - **Eingebettete Webseite:** eine andere Webseite in einem Rahmen (iframe),
    z. B. eine Karte oder ein Video. Höhe in Pixeln (vorgegeben 600) und eine
    Beschreibung für Screenreader. Manche Webseiten verbieten das Einbetten.
    Deshalb steht unter dem Rahmen immer „In neuem Tab öffnen“.

  Die Pfeile verschieben einen Baustein, der Papierkorb entfernt ihn.
  „Vorschau“ zeigt die Seite vor dem Speichern so, wie sie erscheinen wird.
  Eine Seite hat bis zu 100 Bausteine, eine Galerie bis zu 100 Bilder.
  Dateien und Bilder vorher unter „Dateien“ hochladen.
- **Externe Links** (Weiterentwicklungen II, Ä3): Eine eigene Seite kann
  statt Inhalt auf eine andere Webseite verweisen, z. B. auf Antragsgrün, die
  Webseite des Landesverbands oder ein Formular. Im Editor unter „Art der
  Seite“ „Externer Link“ wählen und die „Adresse des Links“ eintragen. Sie muss
  mit `http://` oder `https://` beginnen. Titel, Symbol, „Sichtbar für“ und
  „Veröffentlicht“ gelten wie bei anderen Seiten.
  - Im Menü steht hinter dem Titel ein ↗. Ein Klick öffnet die Adresse in
    einem neuen Tab, OpenSlides bleibt offen.
  - In der Liste „Eigene Seiten“ hat der Eintrag ebenfalls ein ↗ und den
    Hinweis „Link zu ‹Adresse›“. Ein Klick auf den Titel öffnet den Link,
    „Bearbeiten“ steht wie bisher im Menü (⋮).
  - Ruft jemand die Seite selbst auf (z. B. über ein Lesezeichen), steht dort
    „Link öffnen ↗“.
  - Bausteine, die eine Seite schon hatte, bleiben gespeichert, werden aber
    nicht angezeigt. Mit „Seite mit Inhalt“ ist die Seite wieder wie vorher.
    Dateien in diesen Bausteinen bleiben für alle, die die Seite sehen,
    zugänglich; wer das nicht möchte, entfernt die Bausteine vor dem Umstellen.
  - Datenschutz: Erst der Klick führt zur anderen Webseite. Beim Anzeigen des
    Menüs wird nichts von dort geladen.
- **Reihenfolge:** In der Liste „Eigene Seiten“ die Seiten am Griff links
  neben dem Symbol ziehen. In dieser Reihenfolge stehen sie auch im Menü.
- **Veröffentlichen, zurückziehen, löschen:** über das Menü (⋮) einer Seite in
  der Liste. Löschen fragt vorher nach. Die Dateien der Seite bleiben unter
  „Dateien“.
- **Dateien:** Wer eine Seite sehen darf, darf auch die Dateien darauf sehen
  und herunterladen. Das gilt auch ohne das Recht, Dateien zu sehen, und auch,
  wenn der Ordner nur für bestimmte Gruppen freigegeben ist. Deshalb kann eine
  Datei nur einbinden, wer sie selbst sehen darf. Ist die Seite zurückgezogen
  oder gelöscht, gilt wieder nur die Freigabe unter „Dateien“. Wird eine Datei
  gelöscht, steht auf der Seite „Die Datei ist nicht verfügbar.“, und der
  Editor zeigt das auch an. Gespeichert werden kann die Seite erst wieder,
  wenn der Baustein eine andere Datei hat oder entfernt ist.
- **Sicherheit:** HTML-Code läuft in einem abgeschotteten Rahmen. Er kann
  Skripte ausführen und Formulare abschicken, kommt aber nicht an OpenSlides,
  die Cookies oder die Anmeldung der Teilnehmenden. Links darin öffnen sich in
  einem neuen Tab. Eingebettete Webseiten anderer Anbieter laufen unter ihrer
  eigenen Adresse und kommen ebenfalls nicht an OpenSlides. Trotzdem können
  HTML-Code und eingebettete Webseiten beliebige Inhalte zeigen, auch
  Formulare, die nach Passwörtern fragen. Gebt das Recht deshalb nur Personen,
  denen ihr vertraut.
- **Datenschutz:** Eingebettete Webseiten (z. B. Videos oder Karten) und
  HTML-Code, der Inhalte von anderen Servern lädt, schicken beim Öffnen der
  Seite die IP-Adresse der Teilnehmenden an diese Anbieter. Nutzt, wo es geht,
  datenschutzfreundliche Varianten (z. B. `youtube-nocookie.com`) oder setzt
  nur einen Link.
- **Kopieren:** Wird die Veranstaltung kopiert (z. B. aus einer Vorlage) oder
  importiert, kommen die Seiten mit. Ihre Bausteine zeigen dann auf die
  kopierten Dateien.

**Technik** (für die Weiterentwicklung):

- Neue Sammlung `gruene_custom_page` mit `title`, `icon`, `weight`,
  `published`, `content` (JSON-Liste der Bausteine), `group_ids`,
  `meeting_mediafile_ids` und `meeting_id`. Gegenfelder
  `meeting.gruene_custom_page_ids`, `group.gruene_custom_page_ids` und
  `meeting_mediafile.gruene_custom_page_ids`. Neues Recht
  `gruene_custom_page.can_manage` in `meta/permission.yml`, daraus erzeugt für
  Backend, Client und Go. Migration `mig_0906_gruene_custom_pages`.
- Backend: Aktionen `gruene_custom_page.create`, `.update`, `.delete` und
  `.sort` in
  `openslides-backend/openslides_backend/action/actions/gruene_custom_page/`,
  die Prüfung der Bausteine in `content.py`. Beschreibung in
  `openslides-backend/docs/actions/gruene_custom_page.*.md`.
  `meeting_mediafile_ids` setzt das Backend aus den Bausteinen.
  `meeting.import` und `meeting.clone` tragen die neuen Datei-IDs in die
  Bausteine ein (`meeting/import_.py`, Stelle mit `GRUENE:`).
- Autoupdate: `openslides-autoupdate-service/internal/restrict/collection/gruene_custom_page.go`
  (wer Seiten und ihre Dateien sieht), eingebunden in `collection.go`,
  `meeting_mediafile.go` und `restrict.go` (Seiten vor Dateien prüfen).
- Client: `openslides-client/client/src/app/site/pages/meetings/pages/gruene-custom-pages/`
  (Liste, Seite, Editor und Anzeige der Bausteine; Logik in
  `gruene-custom-page-logic.ts`), Modell in
  `domain/models/gruene-custom-pages/`, Repository in
  `gateways/repositories/gruene-custom-pages/`. Menüeinträge in
  `meetings-navigation-wrapper.component.*`, Route in
  `meetings-routing.module.ts`, Beziehungen in `relations.ts`, Felder der
  Seiten für das Menü in `active-meeting.subscription.ts`. Stellen mit
  `GRUENE:`.
- HTML-Code: Der Client setzt den Code als `srcdoc` in ein iframe mit
  `sandbox="allow-scripts allow-forms allow-popups allow-popups-to-escape-sandbox"`
  (ohne `allow-same-origin`) und hängt ein kleines Skript an, das die Höhe
  per `postMessage` meldet (`gruene-custom-page-html-frame`). Fremde Webseiten
  bekommen `allow-same-origin`, Adressen von OpenSlides selbst nicht. PDF-Dateien
  lädt der Client als Blob, weil der Mediendienst Dateien nur zum
  Herunterladen ausliefert.
- Externe Links (Ä3): Feld `gruene_custom_page/external_url`, Migration
  `mig_0916_gruene_custom_page_link`. `content.py` prüft die Adresse
  (`gruene_check_external_url`), leer heißt `null`. Im Client
  `grueneExternalUrl` in `gruene-custom-page-logic.ts` (nimmt nur http und
  https), der Menüeintrag mit `target="_blank"` und `rel="noopener noreferrer"`
  in `meetings-navigation-wrapper.component.html` (Stelle mit `GRUENE:`), das
  Feld im Abo des Menüs in `active-meeting.subscription.ts`.
- Tests: `openslides-backend/tests/system/action/gruene_custom_page/test_gruene_custom_page.py`,
  `gruene_custom_page_test.go` und `gruene-custom-page-logic.spec.ts`.

## Teilnehmende über den Sherpa-Import

Teilnehmende kommen nicht mehr nur einzeln oder per CSV-Import in eine
Veranstaltung, sondern auch über den Sherpa-Import aus der
Mitgliederdatenbank Sherpa. Dafür legt man Berechtigungsgruppen fest, z. B.
„Kreisvorstand im KV Jena“ oder „Mitglieder der BAG Europa im
Bundesverband“, und gibt jeder Berechtigungsgruppe Gruppen der Veranstaltung.
Die Berechtigungsgruppen bleiben gespeichert. Ein regelmäßiger Abgleich hält
die Teilnehmenden aktuell: Wer neu dazukommt, wird hinzugefügt, wer zu keiner
Berechtigungsgruppe mehr gehört, wird entfernt.

- **Wo:** Teilnehmende → Menü (⋮) → „Sherpa-Import“. Das braucht das Recht
  „Darf Teilnehmende verwalten“.
- **Berechtigungsgruppe:** besteht aus einer Gliederung und einer Gruppe
  dieser Gliederung in Sherpa. Dazu kommen die Gruppen der Veranstaltung, die
  ihre Mitglieder bekommen.
  - **Gliederung:** der Bundesverband, die 16 Landesverbände und die
    Kreisverbände. Die Liste zeigt die Kreisverbände unter ihrem
    Landesverband. Die Suche im Feld findet Namen auch ohne Umlaute
    („thuringen“ findet „Thüringen“) und über den Landesverband: „kreis
    thüringen“ zeigt alle Kreisverbände in Thüringen. Die Grüne Jugend und
    die Ortsverbände sind (noch) nicht dabei.
  - **Gruppe:** je nach Gliederung.
    - Bundesverband: „Alle Mitglieder der Gliederung“, „Bundesvorstand“,
      „BDK-Antragskommission“, dazu für jede Bundesarbeitsgemeinschaft
      „Mitglieder der BAG ‹Name›“ und „Sprecher*innen-Team der BAG ‹Name›“.
    - Landesverband: „Alle Mitglieder der Gliederung“, „Landesvorstand“,
      „LDK-Antragskommission“, dazu für jede Landesarbeitsgemeinschaft dieses
      Landesverbands „Mitglieder der LAG ‹Name›“ und „Sprecher*innen-Team der
      LAG ‹Name›“.
    - Kreisverband: „Alle Mitglieder der Gliederung“ und „Kreisvorstand“.

    Das Sprecher*innen-Team umfasst die Sprecher*innen und, wo es sie gibt,
    die stellvertretenden Sprecher*innen. Mitglieder eines Kreisverbands
    gehören auch zu „Alle Mitglieder der Gliederung“ ihres Landesverbands und
    des Bundesverbands. Wer die Gliederung wechselt, behält die Gruppe, wenn
    es sie dort auch gibt (z. B. „Alle Mitglieder der Gliederung“).
  - **Gruppen der Veranstaltung:** eine oder mehrere, alle außer der
    Admin-Gruppe und der Gruppe für anonyme Nutzer*innen. Neue
    Berechtigungsgruppen bekommen die Standardgruppe.
  - Wer zu mehreren Berechtigungsgruppen gehört, bekommt die Gruppen aller
    dieser Berechtigungsgruppen.
  - Unter jeder Berechtigungsgruppe steht, wie viele Mitglieder aus Sherpa
    gerade dazugehören.
  - Gibt es eine Gliederung oder Gruppe in Sherpa nicht mehr, steht ein
    Warnzeichen davor („Diesen Eintrag gibt es in Sherpa nicht.“). Über diese
    Berechtigungsgruppe kommt dann niemand mehr in die Veranstaltung.
  - Eine Veranstaltung kann bis zu 100 Berechtigungsgruppen haben.
- **Speichern und abgleichen:** Änderungen an den Berechtigungsgruppen werden
  erst mit „Speichern und abgleichen“ wirksam. Vorher zeigt ein Fenster, was
  sich ändert: neue Konten, hinzugefügte bestehende Konten, geänderte Gruppen
  und entfernte Teilnehmende, jeweils mit Namen. Erst nach „Speichern und
  abgleichen“ in diesem Fenster wird gespeichert und abgeglichen, beides
  zusammen. „Nur speichern“ im selben Fenster speichert nur die
  Berechtigungsgruppen; die Teilnehmenden ändern sich dann erst beim nächsten
  Abgleich (automatisch oder mit „Jetzt abgleichen“). „Änderungen verwerfen“
  stellt den gespeicherten Stand wieder her.
- **Abgleich:** läuft automatisch alle 15 Minuten (siehe unten) und mit
  „Jetzt abgleichen“, das vorher dieselbe Vorschau zeigt. Oben auf der Seite
  stehen Zeit und Zahlen des letzten Abgleichs.
  - Konten werden über die SSO-ID oder die Mitgliedsnummer gefunden. Fehlt ein
    Konto, legt der Abgleich es an: Benutzername ist der GrünesNetz-Name (ist
    er schon vergeben, mit angehängter Zahl), dazu Vor- und Nachname, E-Mail,
    Geschlecht, Mitgliedsnummer und SSO-ID.
  - Bei bestehenden Konten füllt der Abgleich nur leere Felder (Name, E-Mail,
    Geschlecht, Mitgliedsnummer). Benutzername, Passwort und alles andere
    bleiben, wie sie sind.
  - Entfernt werden nur Gruppen, die über eine Berechtigungsgruppe kamen. Von
    Hand vergebene Gruppen bleiben, auch bei Personen, die über eine
    Berechtigungsgruppe kamen. Bleibt keine Gruppe übrig, verlässt die Person
    die Veranstaltung. Konten werden nie gelöscht.
  - Wer von Hand aus einer dieser Gruppen genommen wird, bekommt sie beim
    nächsten Abgleich zurück, solange die Person zur Berechtigungsgruppe
    gehört. Wer jemanden dauerhaft ausschließen will, ändert die
    Berechtigungsgruppe.
  - Während einer Abstimmung gleicht OpenSlides nicht ab. Die Vorschau weist
    darauf hin, Berechtigungsgruppen lassen sich mit „Nur speichern“
    trotzdem speichern. Der automatische Abgleich holt den Abgleich nach dem
    Ende der Abstimmung nach (spätestens 15 Minuten später).
- **Von den Sherpa-Regeln zu Berechtigungsgruppen:** Bis Dezember 2026 hieß
  die Seite „Sherpa-Regeln“. Eine Regel hatte einen Namen und frei
  kombinierbare Bedingungen (Gliederung, Rolle, Geschlecht). Beim
  Aktualisieren (Migration 0913) werden die Regeln umgestellt, die genau einer
  Berechtigungsgruppe entsprechen. Ihre Gruppen der Veranstaltung bleiben.
  - Nur eine Gliederung (Bundesverband, Landes- oder Kreisverband) wird „Alle
    Mitglieder der Gliederung“.
  - Eine Rolle wird die passende Gruppe, auch wenn die Regel zusätzlich die
    passende Gliederung nannte: Bundes-, Landes- oder Kreisvorstand,
    Mitglieder einer BAG oder LAG, Sprecher*innen einer LAG. Die
    Sprecher*innen einer BAG werden das Sprecher*innen-Team nur zusammen mit
    den stellvertretenden Sprecher*innen.
  - Alle anderen Regeln werden gelöscht, z. B. Regeln mit Geschlecht, mit
    mehreren Gliederungen oder Rollen, mit Grüner Jugend, Delegierten oder
    Mandaten. Wer über eine gelöschte Regel kam, bleibt bis zum nächsten
    Abgleich in der Veranstaltung. Gehört die Person dann zu keiner
    Berechtigungsgruppe, entfernt der Abgleich sie, wie oben beschrieben.
    Wer das nicht will, legt vorher passende Berechtigungsgruppen an.
- **Veranstaltung klonen:** Die Berechtigungsgruppen werden mitkopiert (mit
  den Gruppen des Klons), und der Klon gleicht dann ebenfalls automatisch ab.
  Wer das nicht will, löscht im Klon die Berechtigungsgruppen.
- **Anmeldung der neuen Konten:** Konten mit SSO-ID melden sich über das
  GrünesNetz an und haben kein eigenes Passwort. Auf der Test-VM gibt es kein
  SSO, diese Konten können sich dort nicht anmelden. Konten ohne SSO-ID
  bekommen ein zufälliges Startpasswort, das wie üblich über die
  Teilnehmendenliste verschickt oder gedruckt werden kann.
- **Automatischer Abgleich auf dem Server:**

  ```bash
  gruene/scripts/instanz.sh sherpa-abgleich an      # alle 15 Minuten (cron)
  gruene/scripts/instanz.sh sherpa-abgleich         # Stand und Protokoll
  gruene/scripts/instanz.sh sherpa-abgleich jetzt   # sofort, alle Veranstaltungen und Gremien
  gruene/scripts/instanz.sh sherpa-abgleich aus
  ```

  Abgeglichen werden alle aktiven (nicht archivierten) Veranstaltungen mit
  mindestens einer Berechtigungsgruppe oder mit Teilnehmenden, die über den
  Sherpa-Import kamen. So verlassen diese Teilnehmenden die Veranstaltung
  auch dann, wenn die letzte Berechtigungsgruppe gelöscht wurde. Dazu kommen
  die Admins aller Gremien mit Sherpa-Rollen (siehe
  [Gremienadmins aus Sherpa-Rollen](#gremienadmins-aus-sherpa-rollen)).
  Das Protokoll steht in `~/openslides-instanz/sherpa-abgleich.log`.
- **Testdaten:** Auf der Test-VM gibt es keine Verbindung zu Sherpa. Das
  Backend liest stattdessen 608 erfundene Mitglieder aus
  `openslides-backend/openslides_backend/services/sherpa/testdaten.json`:
  alle 16 Landesverbände mit je zwei bis fünf Kreisverbänden, Grüne Jugend,
  Vorstände, BDK- und LDK-Antragskommissionen, 20
  Bundesarbeitsgemeinschaften und drei bis vier Landesarbeitsgemeinschaften
  je Landesverband, jeweils mit Sprecher*innen, dazu Delegierte und Mandate.
  Die Gruppen je Gliederung stehen unter `groups`. Neu erzeugen mit
  `python3 gruene/sherpa/testdaten-erzeugen.py` (gleicher Startwert, gleiches
  Ergebnis). Die 290 Mitglieder aus der ersten Fassung der Testdaten sind
  unverändert, die Ergänzungen kommen aus einem zweiten Startwert. So bleiben
  Testkonten und die Gremienadmins der Test-VM gültig. Eingeschaltet ist das
  mit `GRUENE_SHERPA: testdaten` in `gruene/instanz/config.yml`. Ohne diese
  Einstellung meldet die Seite „Sherpa ist nicht angebunden“.
- **Datenschutz:** Wer Teilnehmende verwalten darf, kann über
  Berechtigungsgruppen Mitglieder aus ganz Sherpa in die Veranstaltung holen
  und sieht ihre Namen in der Vorschau. Für das Livesystem ist noch zu klären,
  wer Berechtigungsgruppen anlegen darf. Die Berechtigungsgruppen selbst
  sehen nur Personen mit dem Recht „Darf Teilnehmende verwalten“ (oder der
  Verwaltung der Organisation).

**Technik** (für die Weiterentwicklung):

- Sammlung `gruene_sherpa_rule` (der Name stammt aus der Zeit der Regeln) mit
  `unit` (Schlüssel der Gliederung, z. B. `kv-jena`), `sherpa_group`
  (Schlüssel der Gruppe, z. B. `mitglieder`, `vorstand`, `bag-europa`,
  `bag-europa-sprecher`), `group_ids` und `meeting_id`. Neue Felder
  `meeting.gruene_sherpa_synced_at`, `meeting.gruene_sherpa_sync_result` und
  `meeting_user.gruene_sherpa_group_ids` (die Gruppen, die über
  Berechtigungsgruppen kamen; Gegenfeld `group.gruene_sherpa_meeting_user_ids`).
  Migrationen `mig_0907_gruene_sherpa_rules` (Wunsch 3) und
  `mig_0913_gruene_sherpa_import`: Sie ersetzt `name` und `conditions` durch
  `unit` und `sherpa_group` und stellt die Regeln wie oben beschrieben um.
  Die Zuordnung steht in `migration.py` und hängt nur an den Schlüsseln, nicht
  am Katalog.
- Sherpa-Anbindung: `openslides-backend/openslides_backend/services/sherpa/`
  mit der Schnittstelle `SherpaAdapter` und dem Adapter für die Testdaten.
  Der Katalog enthält Gliederungen, Rollen und die Gruppen je Gliederung
  (`groups`). `find_group_members(unit, group)` liefert die Mitglieder einer
  Gruppe, `find_members(conditions)` sucht weiter nach Bedingungen (für die
  Gremienadmins), dazu die Suche nach GrünesNetz-Name. Welcher Adapter gilt,
  steuert die Umgebungsvariable `GRUENE_SHERPA`. Ein Adapter für die echte
  Sherpa fehlt noch. Er muss die Gruppen je Gliederung liefern.
- Backend: Aktionen `gruene_sherpa_rule.create`, `.update`, `.delete` und
  `meeting.gruene_sherpa_sync` in
  `openslides-backend/openslides_backend/action/actions/gruene_sherpa_rule/`
  (Prüfungen in `checks.py`, die Berechnung des Abgleichs in `plan.py`),
  Presenter `gruene_sherpa_catalog` und `gruene_sherpa_preview` in
  `presenter/gruene_sherpa.py`. Beschreibung in
  `openslides-backend/docs/actions/` und `docs/presenters/`.
- Autoupdate: `openslides-autoupdate-service/internal/restrict/collection/gruene_sherpa_rule.go`
  (Berechtigungsgruppen und die Gruppen, die über sie kamen, sieht nur, wer
  Teilnehmende verwalten darf), eingebunden in `collection.go`, `group.go`
  und `restrict.go`.
- Client: `openslides-client/client/src/app/site/pages/meetings/pages/participants/pages/gruene-sherpa/`
  (Seite, Vorschau; Logik mit Suche und Abschnitten in
  `gruene-sherpa-logic.ts`), Modell in `domain/models/gruene-sherpa/`,
  Repository in `gateways/repositories/gruene-sherpa/`, Presenter in
  `gateways/presenter/gruene-sherpa-presenter.service.ts`. Route in
  `participants-routing.module.ts`, Menüeintrag in
  `participant-list.component.html`, Beziehungen in `relations.ts`. Stellen
  mit `GRUENE:`.
- Zeitplan: `instanz.sh sherpa-abgleich` legt einen cron-Eintrag an, der
  `instanz.sh sherpa-abgleich zeitplan` aufruft. Das liest die Veranstaltungen
  aus der Datenbank (`sherpa_veranstaltungen`) und ruft je Veranstaltung
  `osmanage action meeting.gruene_sherpa_sync` auf.
- Tests: `openslides-backend/tests/system/action/gruene_sherpa_rule/`,
  `tests/system/presenter/test_gruene_sherpa.py`,
  `tests/system/migrations/test_0913_gruene_sherpa_import.py`,
  `gruene_sherpa_rule_test.go` und `gruene-sherpa-logic.spec.ts`.

## Gremienadmins aus Sherpa-Rollen

Die Admins eines Gremiums lassen sich an Rollen aus der Mitgliederdatenbank
Sherpa binden. Beispiel: Das Gremium „Bundesarbeitsgemeinschaft Europa“ (BAG
Europa) soll von den Sprecher*innen der BAG Europa verwaltet werden. Dafür
bekommt es die Rollen „Sprecher*innen BAG Europa“ und „stellv.
Sprecher*innen BAG Europa“. Wer eine dieser Rollen hat, wird Admin des
Gremiums. Wer sie verliert, ist beim nächsten Abgleich kein Admin mehr.

- **Wo:** Gremium anlegen oder bearbeiten → Feld „Gremienadmins aus
  Sherpa-Rollen“ direkt unter „Gremienadmin“. Das Feld darf ändern, wer auch
  die Gremienadmins ändern darf: die Verwaltung der Organisation und die
  Admins des Gremiums oder eines übergeordneten Gremiums. Ist in den
  Einstellungen der Organisation festgelegt, dass Gremienadmins nur die
  Admins ihrer Untergremien setzen dürfen, gilt das auch für die Rollen.
- **Rollen wählen:** Die Suche im Feld findet Rollen, Funktionen und Mandate
  aus Sherpa, auch ohne Umlaute. Mehrere Rollen bedeuten: mindestens eine
  davon (oder).
- **Vorschau:** Unter dem Feld steht, wer mit den gewählten Rollen Admin ist:
  „ist schon Admin“, „wird Admin“ oder „neues Konto, wird Admin“. Darunter
  steht, wer kein Admin mehr bleibt.
- **Speichern:** Beim Speichern des Gremiums werden die Admins sofort
  abgeglichen: beim Bearbeiten zusammen mit den anderen Änderungen am
  Gremium, beim Anlegen direkt nach dem Anlegen.
- **Abgleich:** läuft außerdem automatisch alle 15 Minuten (derselbe
  Zeitplan wie beim [Sherpa-Import](#teilnehmende-über-den-sherpa-import)) und
  mit „Jetzt abgleichen“ in der Ansicht des Gremiums.
  - Konten werden wie beim Sherpa-Import über die SSO-ID oder die
    Mitgliedsnummer gefunden. Fehlt ein Konto, legt der Abgleich es an (ohne
    Veranstaltung). Bei bestehenden Konten füllt er nur leere Felder.
  - Von Hand gesetzte Admins bleiben immer Admins. Wer schon Admin war, als
    die Rollen dazukamen, bleibt ein von Hand gesetzter Admin, auch wenn die
    Person eine der Rollen hat.
  - Entfernt werden nur Admins, die der Abgleich gesetzt hat, sobald sie keine
    der Rollen mehr haben. Konten werden nie gelöscht.
  - Wer von Hand als Admin entfernt wird, aber eine der Rollen hat, wird
    beim nächsten Abgleich wieder Admin. Wer jemanden dauerhaft ausschließen
    will, ändert die Rollen.
  - Alle Rollen entfernen und speichern nimmt allen über Sherpa gesetzten
    Admins die Admin-Rechte. Das geht auch, wenn Sherpa nicht angebunden ist.
- **Anzeige:** In der Ansicht des Gremiums stehen unter „Gremienadmin“ die
  Sherpa-Rollen, die über Sherpa gesetzten Admins und die Zeit des letzten
  Abgleichs.
- **Testdaten:** In den Testdaten haben Svenja Jung und Ida Engel die Rolle
  „Sprecher*innen BAG Europa“, Sarah Voigt und Sarah Beck „stellv.
  Sprecher*innen BAG Europa“. Wie beim Sherpa-Import können sich Konten
  mit SSO-ID auf der Test-VM nicht anmelden.
- **Zum Ausprobieren auf der Test-VM:** Das Gremium „Test Wunsch 6: BAG
  Europa“ hat beide Sprecher*innen-Rollen, das übergeordnete Gremium „Test
  Wunsch 6: Bundesverband“ die Rolle „Bundesvorstand“ (sechs Personen, drei
  davon bekamen beim ersten Abgleich ein neues Konto).

**Technik** (für die Weiterentwicklung):

- Neue Felder `committee.gruene_sherpa_manager_roles` (Schlüssel der
  Rollen), `committee.gruene_sherpa_manager_ids` (die Admins, die der
  Abgleich gesetzt hat) und `committee.gruene_sherpa_synced_at`, sichtbar wie
  die übrigen Admin-Daten (Modus B). Migration
  `mig_0908_gruene_committee_sherpa_managers`.
- Backend: Aktion `committee.gruene_sherpa_sync` (speichert die Rollen und
  gleicht ab) in
  `openslides-backend/openslides_backend/action/actions/gruene_sherpa_committee/`
  (die Berechnung in `plan.py`; die Zuordnung von Mitglied und Konto teilt sie
  mit `gruene_sherpa_rule/plan.py`), Presenter `gruene_sherpa_committee` in
  `presenter/gruene_sherpa_committee.py`. Beschreibung in
  `openslides-backend/docs/actions/` und `docs/presenters/`.
- Client: `openslides-client/client/src/app/site/pages/organization/pages/committees/modules/gruene-sherpa-committee/`
  (Feld im Formular, Block in der Ansicht; Logik in
  `gruene-sherpa-committee-logic.ts`), Aufruf der Aktion in
  `gateways/repositories/gruene-sherpa/gruene-sherpa-committee.service.ts`.
  Eingebunden mit `GRUENE:` im Formular `committee-detail-edit` (die Aktion
  geht im selben Request wie `committee.update`), in `committee-detail-view`,
  im Modell `committee.ts` und in `committees.subscription.ts`. Das Formular
  füllt sich nicht neu, wenn sich nur die Zeit des letzten Abgleichs ändert,
  damit der Zeitplan keine Eingaben überschreibt.
- Zeitplan: `instanz.sh sherpa-abgleich zeitplan` ruft zusätzlich je Gremium
  mit Rollen oder über Sherpa gesetzten Admins
  `osmanage action committee.gruene_sherpa_sync` auf.
- Tests: `openslides-backend/tests/system/action/gruene_sherpa_committee/`,
  `tests/system/presenter/test_gruene_sherpa_committee.py` und
  `gruene-sherpa-committee-logic.spec.ts`.

## Teilnehmende über den GrünesNetz-Namen hinzufügen

Im Livesystem melden sich alle über das GrünesNetz an (SSO über Keycloak).
Bisher trägt man beim Hinzufügen einer Person deren SSO-ID als
Mitgliedsnummer ein, und OpenSlides holt sich die übrigen Daten. Jetzt reicht
stattdessen der GrünesNetz-Name, den die Leute kennen. Name, E-Mail,
Mitgliedsnummer und SSO-ID kommen aus der Mitgliederdatenbank Sherpa.

- **Wo:** Teilnehmende → „Neue*r Teilnehmer*in“ (Plus-Symbol). Unter
  „Persönliche Informationen“ folgen eine Trennlinie mit „ODER“ und die
  Sektion „GrünesNetz“ mit dem Feld „GrünesNetz-Name“. Die Sektion erscheint
  nur, wenn Sherpa angebunden ist und man „Darf Teilnehmende verwalten“ hat.
  Ohne dieses Recht lässt sich ohnehin niemand in die Veranstaltung
  aufnehmen.
- **Ablauf:**
  1. GrünesNetz-Namen eintragen und „Weiter“ klicken. Groß- und
     Kleinschreibung sind egal. Ist ein GrünesNetz-Name eingetragen, zählen
     die Felder unter „Persönliche Informationen“ nicht.
  2. Der Schritt „Auswahl“ zeigt das Mitglied mit E-Mail, GrünesNetz-Name und
     Mitgliedsnummer, dazu „Vorhandener Account: …“ (und gegebenenfalls „Ist
     schon in dieser Veranstaltung“) oder „Noch kein Account“. Gibt es kein
     Mitglied mit diesem Namen, bleibt der Assistent im ersten Schritt und
     schreibt das unter das Feld.
  3. „Auswählen“ übernimmt den Account des Mitglieds. Hat es noch keinen,
     legt OpenSlides ihn jetzt an: mit SSO-ID, Name, E-Mail, Mitgliedsnummer
     und Geschlecht aus Sherpa. Bei einem vorhandenen Account werden nur leere
     Felder ergänzt.
  4. Im Schritt „Erstellung“ wie gewohnt Gruppen, Gliederungsebene usw.
     wählen und speichern. Erst dann ist die Person in der Veranstaltung. Die
     persönlichen Daten kann dort nur ändern, wer den Account auch sonst
     bearbeiten darf (z. B. die Verwaltung der Organisation).
- **Account finden:** wie beim Sherpa-Abgleich über die SSO-ID, sonst über
  die Mitgliedsnummer (auch wenn dort die SSO-ID steht). So entsteht kein
  zweiter Account für dieselbe Person.
- **Nur der ganze Name:** Gesucht wird nur mit dem vollständigen
  GrünesNetz-Namen, nie mit einem Teil davon. So lässt sich Sherpa über das
  Feld nicht durchsuchen.
- **Abbrechen und Zurück:** Bricht man nach „Auswählen“ ab, bleibt ein neu
  angelegter Account bestehen, aber ohne Veranstaltung. Geht man aus dem
  letzten Schritt zurück, steht der Account unter „Passende Accounts
  gefunden“, wie bei der Suche mit den persönlichen Daten.
- **Ohne Sherpa:** Ist Sherpa nicht angebunden, fehlt die Sektion, und der
  Assistent arbeitet wie bisher.
- **Testdaten:** Die GrünesNetz-Namen haben die Form `vorname.nachname` in
  Kleinbuchstaben, Umlaute umschrieben (z. B. `franziska.oeztuerk`). Wie beim
  Sherpa-Import können sich Accounts mit SSO-ID auf der Test-VM nicht
  anmelden.
- **Zum Ausprobieren auf der Test-VM:** Veranstaltung „Test Wunsch 4:
  Mitgliederversammlung“ im Gremium „Test Wunsch 4: GrünesNetz-Name“. Dort
  kamen im Test Sebastian Groß, Ida Hahn, Mehmet Schäfer und Svenja Jung über
  den GrünesNetz-Namen dazu. Noch keinen Account haben zum Beispiel
  `johanna.zimmermann`, `agnieszka.lang` und `lukas.kuhn`.

**Technik** (für die Weiterentwicklung):

- Kein neues Feld, keine Migration.
- Backend: Presenter `gruene_sherpa_member` (sucht, ändert nichts) in
  `presenter/gruene_sherpa_member.py` und Aktion `user.gruene_sherpa_account`
  (gibt den Account zurück und legt ihn bei Bedarf an) in
  `openslides-backend/openslides_backend/action/actions/gruene_sherpa_member/`.
  Beide brauchen `user.can_manage` in der Veranstaltung. Die Aktion legt den
  Account intern an, weil `user.create` die SSO-ID sonst nur mit dem
  Organisationsrecht `can_manage_users` erlaubt. Die Suche steht in
  `gruene_sherpa_member/lookup.py`; die Zuordnung von Mitglied und Account
  teilt sie mit `gruene_sherpa_rule/plan.py`. Beschreibung in
  `openslides-backend/docs/actions/user.gruene_sherpa_account.md` und
  `docs/presenters/gruene_sherpa_member.md`.
- Client: `openslides-client/client/src/app/site/pages/meetings/pages/participants/pages/participant-detail/pages/participant-detail-manage/components/gruene-netz-name/`
  (Feld im ersten Schritt, Karte im Schritt „Auswahl“, Logik in
  `gruene-netz-name-lookup.ts`), Aufrufe in
  `gateways/presenter/gruene-sherpa-presenter.service.ts` und
  `gateways/repositories/gruene-sherpa/gruene-sherpa-member.service.ts`.
  Eingebunden mit `GRUENE:` im Assistenten `participant-create-wizard`
  (Vorlage und `onChooseAccount`) und in `participant-detail-manage.module.ts`.
- Livesystem: Der Sherpa-Adapter liefert zum GrünesNetz-Namen auch die
  SSO-ID (`get_member_by_gruenes_netz_name`). Kommt die SSO-ID im Livesystem
  aus Keycloak statt aus Sherpa, ist das die Stelle für die Anbindung.
- Tests: `openslides-backend/tests/system/action/gruene_sherpa_member/`,
  `tests/system/presenter/test_gruene_sherpa_member.py` und
  `gruene-netz-name-lookup.spec.ts`.

## Stimmkarte

Delegierte können ihre Stimmkarte an eine ersatzdelegierte Person ihrer
Gliederungsebene übertragen und sie jederzeit zurückholen. Die Seite
„Stimmkarte“ zeigt dazu die eigene Gliederungsebene: wer delegiert und wer
ersatzdelegiert ist, Geschlecht, Anwesenheit und wer welche Stimmkarte hält.

- **Wo:** Menüpunkt „Stimmkarte“ in der Seitenleiste der Veranstaltung. Er
  erscheint, wenn die Stimmkarte eingeschaltet ist und man delegiert oder
  ersatzdelegiert ist oder „Darf Teilnehmende sehen“ hat.
- **Einstellungen:** Einstellungen → Teilnehmende → Stimmkarte:
  - „Stimmkarte einschalten“ blendet die Seite ein oder aus.
  - „Gruppen der Delegierten“ und „Gruppen der Ersatzdelegierten“: Wer in
    einer dieser Gruppen ist, ist delegiert bzw. ersatzdelegiert. Wer in
    beiden ist, zählt als delegiert. Eine Gruppe kann nicht beides sein. So
    funktionieren auch Import und Sherpa-Import, die Personen Gruppen
    zuweisen.
  - „Mindestquotierung“ (siehe unten).
  - Unter „Stimmrechtsübertragung“ muss „Stimmrechtsübertragung aktivieren“
    eingeschaltet sein, sonst lässt sich nichts übertragen. Empfohlen ist
    außerdem „Vollmachtgeber*innen dürfen nicht abstimmen“: Sonst können
    Delegierte nach dem Übertragen weiterhin selbst abstimmen. Fehlt eine der
    beiden Einstellungen, weist die Seite die Teilnehmendenverwaltung darauf
    hin.
- **Gliederungsebene und Kontingent:** Die Gliederung einer Person ist ihre
  Gliederungsebene im Formular der Person. Um die Stimmkarte zu übertragen,
  braucht eine delegierte Person genau eine Gliederungsebene. Unter
  Teilnehmende → Gliederungsebenen lässt sich je Gliederungsebene „Plätze für
  Delegierte (Kontingent)“ eintragen. Die Seite zeigt dann zum Beispiel
  „Delegierte: 4 von 4 Plätzen“ und warnt, wenn es mehr Delegierte als Plätze
  gibt. Das Kontingent ist eine Anzeige und sperrt nichts.
- **Übertragen:** Unter „Meine Stimmkarte“ stehen die Ersatzdelegierten der
  eigenen Gliederungsebene mit Geschlecht und Anwesenheit. Nach „Übertragen“
  und einer Rückfrage liegt die Stimmkarte bei der ersatzdelegierten Person.
  Sie stimmt dann bei Abstimmungen für die delegierte Person ab und muss dafür
  anwesend sein. Technisch ist das die Stimmrechtsübertragung von OpenSlides;
  die Abstimmungen selbst laufen unverändert. Ist eine Übertragung nicht
  möglich, steht der Grund neben dem Namen, zum Beispiel „Hält schon eine
  Stimmkarte“ oder „Wegen der Mindestquotierung nicht möglich“.
- **Wann nicht übertragen werden kann:** während einer Abstimmung; an
  Ersatzdelegierte einer anderen Gliederungsebene; an Ersatzdelegierte, die
  schon eine Stimmkarte halten oder ihre eigene Stimme übertragen haben; wenn
  die eigene Stimmkarte schon übertragen ist oder man selbst die Stimmkarte
  einer anderen Person hält; gegen die Mindestquotierung.
- **Zurückholen:** „Stimmkarte zurückholen“ geht jederzeit und unabhängig von
  der Quote, nur nicht während einer Abstimmung.
- **Mindestquotierung:** Ist sie eingeschaltet, muss nach einer Übertragung
  mindestens die Hälfte der Stimmkarten der Gliederungsebene bei Frauen
  liegen, aufgerundet (bei 3 Stimmkarten also 2, bei 4 Stimmkarten 2).
  Stimmkarten sind die Delegierten der Gliederungsebene; eine Stimmkarte zählt
  für die Person, die sie gerade hält. Als Frau zählt das Geschlecht
  „weiblich“. Eine Übertragung, durch die die Zahl der Frauen nicht sinkt, ist
  immer erlaubt, zum Beispiel von einer Frau an eine Frau oder von einem Mann
  an eine Person beliebigen Geschlechts. Die Seite zeigt den Stand, etwa
  „Stimmkarten bei Frauen: 2 von 4, mindestens 2“, und warnt, wenn er schon
  unter der Quote liegt.
- **Während einer Abstimmung:** Solange eine Abstimmung der Veranstaltung
  läuft, kann niemand übertragen oder zurückholen, auch die
  Teilnehmendenverwaltung auf dieser Seite nicht. Die Seite zeigt dann einen
  Hinweis. Sie aktualisiert sich von selbst, wenn eine Abstimmung beginnt
  oder endet, nach jeder eigenen Änderung und alle 10 Sekunden, solange sie
  im Browser sichtbar ist.
- **Wer was sieht:**
  - Delegierte und Ersatzdelegierte sehen ihre eigene Gliederungsebene, auch
    wenn sie Teilnehmende sehen dürfen. Delegierte übertragen und holen nur
    ihre eigene Stimmkarte zurück.
  - Wer „Darf Teilnehmende verwalten“ hat, sieht alle Gliederungsebenen und
    kann über „Übertragen“ (mit Auswahl der Person) und „Zurückholen“ für
    alle Delegierten handeln, mit denselben Prüfungen wie die Delegierten
    selbst. Gedacht zum Beispiel für Delegierte, die nicht da sind.
  - Wer „Darf Teilnehmende sehen“ hat und selbst keine Rolle, sieht alle
    Gliederungsebenen ohne Schaltflächen.
- **Gliederungsebenen suchen** (Weiterentwicklungen II, Ä2): Wer alle
  Gliederungsebenen sieht, findet über den Karten das Feld „Gliederungsebenen
  suchen“, sobald es mehr als eine gibt. Es zeigt nur die Gliederungsebenen,
  deren Name jedes eingegebene Wort enthält, egal in welcher Reihenfolge und
  ohne auf Groß- und Kleinschreibung oder Akzente zu achten („kv land“ findet
  „KV Weimarer Land“, „grune“ findet „Grüne Jugend“). Darunter steht, wie
  viele Gliederungsebenen passen, z. B. „3 von 40 Gliederungsebenen“.
  Während der Suche ist „Ohne Gliederungsebene“ ausgeblendet. Das ✕ im Feld
  oder die Escape-Taste leert die Suche. Die Suche bleibt beim automatischen
  Aktualisieren der Seite erhalten.
- **Profil:** Ist die Stimmkarte eingeschaltet, können Delegierte und
  Ersatzdelegierte ihre Stimmrechtsübertragung nicht mehr selbst im Profil
  ändern, auch nicht mit „Darf eigene Stimmrechtsübertragung anpassen“. So
  lässt sich die Quote nicht umgehen.
- **Ausnahmen:** Im Formular einer Person („Stimmrecht übertragen an
  (Vollmachtnehmer*in)“) kann die Teilnehmendenverwaltung weiterhin jede
  Stimmrechtsübertragung eintragen. Dort gelten die Prüfungen der Stimmkarte
  nicht. Die Seite „Stimmkarte“ zeigt auch solche Übertragungen richtig an.
- **Zum Ausprobieren auf der Test-VM:** Veranstaltung „Test Wunsch 8:
  Landesdelegiertenkonferenz“ im Gremium „Test Wunsch 8: Stimmkarte“.
  - KV Erfurt (4 Plätze): Delegierte Anna Arnold (weiblich), Berta Brandt
    (weiblich, abwesend), Carl Conrad (männlich) und Dirk Dietrich (keine
    Angabe); Ersatzdelegierte Frida Fuchs (weiblich) und Max Maier (divers).
  - KV Weimar (2 Plätze): Delegierte Emil Engel (männlich) und Hanna Hartmann
    (weiblich, abwesend); Ersatzdelegierte Greta Graf (weiblich).
  - Stand: Carls Stimmkarte liegt bei Max, Emils bei Greta. Anna kann ihre
    Stimmkarte an Frida übertragen, an Max wegen der Mindestquotierung nicht.
  - Die Konten heißen `test8.anna`, `test8.carl` usw. und haben
    Zufallspasswörter. Zum Ausprobieren als Superadmin in der
    Teilnehmendenliste bei einer Person ein Passwort setzen. `test8.verwaltung`
    darf Teilnehmende verwalten, `test8.admin` ist Admin der Veranstaltung.

**Technik** (für die Weiterentwicklung):

- Neue Felder: `meeting/gruene_vote_card_enabled`,
  `gruene_vote_card_delegate_group_ids`,
  `gruene_vote_card_substitute_group_ids` und `gruene_vote_card_gender_quota`
  (mit den Gegenstücken `group/gruene_vote_card_delegate_for_meeting_id` und
  `group/gruene_vote_card_substitute_for_meeting_id`), dazu
  `structure_level/gruene_delegate_seats`. Migration
  `mig_0909_gruene_vote_card`.
- Abweichung vom ursprünglichen Plan: Die Rollen kommen aus Gruppen statt aus
  einem eigenen Feld an der Person. So lassen sie sich wie alle Gruppen über
  den Import, den Sherpa-Import und die Teilnehmendenliste pflegen, und
  Delegierte brauchen ohnehin eine Gruppe mit Stimmrecht.
- Backend: Aktionen `meeting_user.gruene_vote_card_transfer` und
  `meeting_user.gruene_vote_card_revoke` in
  `openslides-backend/openslides_backend/action/actions/gruene_vote_card/`.
  Die Regeln stehen in `logic.py`, die Übertragung selbst setzt
  `meeting_user/vote_delegated_to_id` über `meeting_user.set_data`. Der
  Presenter `gruene_vote_card` (`presenter/gruene_vote_card.py`) liefert die
  Daten der Seite mit denselben Regeln, weil Delegierte ohne „Darf
  Teilnehmende sehen“ die anderen Personen sonst nicht bekommen. Prüfungen
  der Einstellungen und die Sperre im Profil in `settings.py`, eingebunden
  mit `GRUENE:` in `meeting/update.py` und `user/update_self.py`.
  Beschreibung in `openslides-backend/docs/actions/meeting_user.gruene_vote_card_transfer.md`,
  `meeting_user.gruene_vote_card_revoke.md` und
  `docs/presenters/gruene_vote_card.md`.
- Abstimmungsdienst: unverändert.
- Client: Seite unter
  `openslides-client/client/src/app/site/pages/meetings/pages/gruene-vote-card/`
  (Logik in `gruene-vote-card-logic.ts`, Menüeintrag über
  `services/gruene-vote-card-menu.service.ts`), Aufrufe in
  `gateways/presenter/gruene-vote-card-presenter.service.ts` und
  `gateways/repositories/gruene-vote-card/gruene-vote-card-action.service.ts`.
  Eingebunden mit `GRUENE:` in `meetings-routing.module.ts`, der Seitenleiste
  (`meetings-navigation-wrapper`), den Einstellungen
  (`meeting-settings-definitions.ts`) und dem Dialog der Gliederungsebenen
  (`structure-level-list`, Abo in `participants.subscription.ts`).
- Suche nach Gliederungsebenen (Ä2): `grueneFilterLevels` in
  `gruene-vote-card-logic.ts`, nur im Client.
- Tests: `openslides-backend/tests/system/action/gruene_vote_card/`,
  `tests/system/presenter/test_gruene_vote_card.py` und
  `gruene-vote-card-logic.spec.ts`.

## KI-Schnittstelle (MCP)

Superadmins können OpenSlides mit einer KI steuern, zum Beispiel mit Claude.
Die KI liest Veranstaltungen, Tagesordnung, Anträge, Wahlen und Teilnehmende.
Sie kann auch handeln, etwa Tagesordnungspunkte und Anträge anlegen,
projizieren oder Abstimmungen starten und stoppen. KI-Programme verbinden sich
dafür über das Model Context Protocol (MCP) mit OpenSlides.

Die KI handelt immer mit den Rechten der Person, der der KI-Zugang gehört, und
nur über die normalen Aktionen von OpenSlides. Alle Prüfungen von OpenSlides
gelten also auch für sie, und die Chronik zeigt ihre Änderungen unter dem
Namen dieser Person.

- **Wo:** Organisation → „KI-Schnittstelle“ in der Seitenleiste. Den
  Menüpunkt sehen nur Superadmins.
- **Einschalten:** „KI-Schnittstelle einschalten“ (Standard: aus). Der
  Schalter ist zugleich der Not-Aus: Ist er aus, funktioniert kein KI-Zugang,
  auch nicht mit gültigem Schlüssel.
- **Adresse:** Die Seite zeigt die Adresse der Schnittstelle zum Kopieren, zum
  Beispiel `https://openslides.example.org/system/mcp`.
- **KI-Zugang anlegen:** Plus-Knopf oben („Neuer KI-Zugang“):
  - „Name“: wofür der Zugang ist, zum Beispiel „Claude Code auf dem Laptop“.
  - „Nur Daten lesen“: Die KI liest dann alles, was die Person lesen kann,
    außer Passwörtern und Schlüsseln. Ändern kann sie nichts.
  - „Gültig bis“: Vorschlag in 90 Tagen. Der Zugang gilt bis zum Ende des
    gewählten Tages. Leer bedeutet: ohne Ablaufdatum.
  - „Schlüssel erzeugen“ zeigt den Schlüssel (`osmcp_…`) **nur dieses eine
    Mal**, dazu fertige Zeilen für KI-Programme (siehe unten). Den Schlüssel
    sofort sicher ablegen, etwa in einem Passwortmanager, und wie ein Passwort
    behandeln: Wer ihn hat, kann mit den Rechten der Person in OpenSlides
    arbeiten. OpenSlides speichert nur einen Fingerabdruck (SHA-256) und kann
    den Schlüssel nicht noch einmal zeigen. Ist er verloren, einen neuen
    Zugang anlegen und den alten widerrufen.
  - Der Schlüssel entsteht im Browser. Das geht nur über eine sichere
    Verbindung (HTTPS).
- **Liste der KI-Zugänge:** Name mit den letzten vier Zeichen des Schlüssels,
  Person, „Nur lesen“ oder „Lesen und ändern“, „Gültig bis“ und „Zuletzt
  verwendet“ (höchstens alle 5 Minuten aktualisiert). Funktioniert ein Zugang
  nicht, steht der Grund dabei: Der Schlüssel ist abgelaufen, der Account ist
  inaktiv oder hat keine Superadmin-Rechte mehr.
- **Bearbeiten und widerrufen:** Name, „Nur Daten lesen“ und „Gültig bis“
  lassen sich ändern, Schlüssel und Person nicht. „Widerrufen“ löscht den
  Zugang, sein Schlüssel funktioniert sofort nicht mehr. Jeder Superadmin kann
  jeden KI-Zugang bearbeiten und widerrufen.

**KI-Programm einrichten.** Nach „Schlüssel erzeugen“ zeigt OpenSlides drei
fertige Varianten mit Adresse und Schlüssel:

- **Claude Code:** den angezeigten Befehl in einem Terminal ausführen:

  ```bash
  claude mcp add --transport http openslides https://openslides.example.org/system/mcp --header "Authorization: Bearer osmcp_…"
  ```

  Der Zugang gilt dann für das aktuelle Verzeichnis, mit `--scope user`
  (direkt nach `add`) für alle. In Claude Code zeigt `/mcp`, ob „openslides“
  verbunden ist.
- **Programme, die sich über HTTP verbinden** (zum Beispiel die Datei
  `.mcp.json` von Claude Code oder die MCP-Einstellungen von Cursor): die
  angezeigte JSON-Konfiguration mit Adresse und Kopfzeile `Authorization`.
  Die Datei enthält dann den Schlüssel, also nicht in Git einchecken oder
  weitergeben.
- **Claude Desktop:** Die angezeigte Konfiguration kommt in die Datei
  `claude_desktop_config.json` (in den Einstellungen von Claude Desktop unter
  „Entwickler“). Sie startet das Hilfsprogramm `mcp-remote` und braucht dafür
  Node.js. Danach Claude Desktop neu starten.

**Eigenes Zertifikat, zum Beispiel auf der Test-VM.** Die Test-VM nutzt ein
selbst signiertes Zertifikat für den Namen `localhost`. KI-Programme vertrauen
ihm nicht von selbst:

- Die Adresse muss `https://localhost:8000/system/mcp` sein: auf der VM
  selbst, bei VirtualBox über die Port-Weiterleitung oder vom eigenen Rechner
  über einen SSH-Tunnel (`ssh -L 8000:localhost:8000 ubuntu@<IP-der-VM>`,
  siehe [Zugang per SSH](01-vm-einrichten.md#zugang-per-ssh-und-vs-code-zum-entwickeln)).
  Die Adresse mit der IP der VM passt nicht zum Zertifikat.
- Das Zertifikat liegt auf der VM in `~/openslides-instanz/secrets/cert_crt`.
  Diese eine Datei ist öffentlich und darf auf den eigenen Rechner kopiert
  werden. Alle anderen Dateien in `secrets/` bleiben geheim.
- Claude Code und `mcp-remote` vertrauen dem Zertifikat über die
  Umgebungsvariable `NODE_EXTRA_CA_CERTS`. Auf der VM zum Beispiel:

  ```bash
  NODE_EXTRA_CA_CERTS=~/openslides-instanz/secrets/cert_crt claude
  ```

  Bei Claude Desktop kommt sie in der Konfiguration zu `env`:
  `"NODE_EXTRA_CA_CERTS": "<Pfad zur kopierten Datei>"`.

Mit einem Zertifikat einer bekannten Stelle, etwa Let's Encrypt, entfällt das.

**Was die KI kann.** Die KI bekommt eine kurze Einführung in OpenSlides und
diese Werkzeuge:

| Werkzeug | Zweck |
|---|---|
| `overview` | Überblick: Organisation, Gremien, Veranstaltungen und der eigene KI-Zugang |
| `meeting_overview` | Eine Veranstaltung auf einen Blick: Einstellungen, Gruppen, Gliederungsebenen, Tagesordnung, Anträge, Wahlen, Abstimmungen und Projektoren |
| `get_models` | Beliebige Daten lesen, nach IDs, Veranstaltung oder Filter, höchstens 500 auf einmal |
| `describe_collection` | Die Felder einer Datenart erklären |
| `list_actions`, `describe_action` | Die Aktionen von OpenSlides und ihre Beschreibung |
| `execute_actions` | Aktionen ausführen, standardmäßig alle oder keine. Fehlt bei „Nur Daten lesen“. |

`execute_actions` ist als ändernd gekennzeichnet. KI-Programme wie Claude
fragen deshalb je nach Einstellung vor jeder Änderung nach. Beispiele für
Aufträge:

- „Welche Anträge der Landesdelegiertenkonferenz haben mit Klimaschutz zu
  tun?“
- „Lege in der Veranstaltung ‚Landesdelegiertenkonferenz‘ die
  Tagesordnungspunkte Begrüßung, Bericht des Vorstands und Verschiedenes an.“
- „Projiziere Antrag A3 auf den Standardprojektor.“
- „Starte die Abstimmung zu Antrag A3.“

**Schutz:**

- Passwörter und Schlüssel sieht die KI nie: Passwörter der Accounts, den
  SAML-Schlüssel, Jitsi- und WLAN-Passwort von Veranstaltungen und die
  Abstimmungs-Tokens. KI-Zugänge sieht sie gar nicht.
- Immer gesperrt, auch mit Superadmin-Rechten: KI-Zugänge verwalten,
  Organisationsrechte vergeben, Passwörter setzen oder zurücksetzen, die
  Anmeldung (SAML) ändern, Accounts zusammenführen (das kann
  Organisationsrechte übertragen) und die KI-Schnittstelle aus- oder
  einschalten. Das schützt auch davor, dass ein präparierter Antragstext die
  KI zu solchen Schritten verleitet.
- Abstimmen kann die KI nicht. Stimmen gibt nur die angemeldete Person selbst
  ab.
- Bei jeder Anfrage prüft OpenSlides: Die Schnittstelle ist eingeschaltet, der
  Schlüssel ist bekannt und nicht abgelaufen, die Person ist aktiv und hat
  Superadmin-Rechte. Verliert jemand die Superadmin-Rechte, funktionieren die
  Zugänge dieser Person sofort nicht mehr.
- Nachvollziehbar: Die Chronik zeigt jede Änderung unter der Person. Das
  Protokoll des Backends hat je Werkzeugaufruf eine Zeile mit Zugang, Person
  und den Namen der Aktionen, ohne Inhalte:
  `gruene/scripts/instanz.sh logs backendAction | grep KI-Zugang`.

**Grenzen, vorerst:**

- Nur Superadmins können KI-Zugänge anlegen und nutzen.
- Ein KI-Zugang gilt immer für die ganze Organisation, nicht für einzelne
  Veranstaltungen.
- Die Anmeldung geht nur mit Schlüssel. Connectoren in claude.ai, der
  Claude-App oder ChatGPT brauchen stattdessen eine Anmeldung per OAuth und
  eine aus dem Internet erreichbare Instanz. Das kommt später.

**Technik** (für die Weiterentwicklung):

- Neue Sammlung `gruene_ai_access` (`name`, `user_id`, `token_hash`,
  `token_hint`, `read_only`, `expires_at`, `created_at`, `last_used_at`) und
  neue Felder `organization/gruene_ai_enabled` und `gruene_ai_access_ids`.
  Migration `mig_0910_gruene_ai_access`. `user_id` ist bewusst eine Zahl ohne
  Relation zu `user`. So bleiben das Zusammenführen von Accounts und der
  Export von Veranstaltungen unberührt.
- Backend: MCP-Endpunkt `/system/mcp` in
  `openslides-backend/openslides_backend/gruene_ai/` (`server.py` für HTTP
  und JSON-RPC, `access.py` für die Schlüsselprüfung, `tools.py` für die
  Werkzeuge, `guard.py` für ausgeblendete Felder und Sperren), eingebunden mit
  `GRUENE:` in `http/application.py`. Er versteht die MCP-Versionen
  2026-07-28 (`server/discover`) und 2025-11-25, 2025-06-18 und 2025-03-26
  (`initialize`), zustandslos und nur mit JSON-Antworten. Aktionen
  `gruene_ai_access.create`, `update` und `delete` sowie die interne Aktion
  `touch` für „Zuletzt verwendet“. Der Schalter steht in
  `organization/update.py` bei den Superadmin-Feldern. Das `Dockerfile`
  kopiert `docs/actions` ins Image, damit `describe_action` die
  Beschreibungen findet. Beschreibung des Endpunkts:
  `openslides-backend/docs/gruene_ai_mcp.md`.
- Proxy: Route für `/system/mcp` in `openslides-proxy/services/action.router`.
- Autoupdate: Restricter `gruene_ai_access.go`. Er zeigt KI-Zugänge nur
  Superadmins und `token_hash` niemandem.
- Client: Seite unter
  `openslides-client/client/src/app/site/pages/organization/pages/gruene-ai/`
  (Schlüssel, Konfigurationszeilen und Datumslogik in `gruene-ai-logic.ts`),
  Modell und Repository unter `domain/models/gruene-ai/` und
  `gateways/repositories/gruene-ai/`. Eingebunden mit `GRUENE:` in
  `organization-routing.module.ts`, `organization-navigation.component.ts`,
  `organization.ts`, `view-organization.ts`, `relations.ts` und
  `app-load.service.ts`.
- Startdaten: Felder mit Standardwert müssen auch in
  `openslides-backend/data/initial-data.json` (neue Instanzen) und
  `data/example-data.json` (Entwicklungsmodus) stehen, sonst bricht der erste
  Start einer neuen Instanz in `organization.initial_import` ab. Beide Dateien
  sind jetzt vollständig; in den Beispieldaten fehlten auch Felder früherer
  Wünsche.
- Tests: `openslides-backend/tests/system/action/gruene_ai_access/`,
  `openslides-autoupdate-service/internal/restrict/collection/gruene_ai_access_test.go`
  und `gruene-ai-logic.spec.ts`. Die Testumgebung
  (`gruene/testumgebung/backend.yml`) bindet dafür `openslides-backend/docs`
  ein.

## Datenbank-Migrationen neuer OpenSlides-Versionen

**Der Fehler:** Unsere eigenen Datenbank-Migrationen haben die Nummern ab 0900,
damit sie nie mit denen von OpenSlides zusammenstoßen (siehe [3.
Weiterentwickeln](03-weiterentwickeln.md#änderungen-am-datenmodell)).
OpenSlides 4.3.9 endet bei 0103. Bringt eine neue OpenSlides-Version eine
Migration 0104 mit, liegt sie also unter unserer höchsten Nummer. OpenSlides
geht aber davon aus, dass die Nummern lückenlos aufsteigen. Deshalb wäre die
0104 nie gelaufen:

- **Neu eingerichtete Instanzen** haben beim ersten Start jede Nummer von 0100
  bis zur höchsten Migration als erledigt eingetragen, auch die Nummern 0104
  bis 0899, die es gar nicht gibt. Eine spätere 0104 galt dort von Anfang an
  als erledigt.
- **Instanzen, die schon vor unseren Migrationen liefen** und sie mit
  `instanz.sh aktualisieren` bekommen haben: Hier hätte `aktualisieren` die
  0104 zwar als nötig erkannt, die Migration aber mit einem Fehler
  abgebrochen (`max() iterable argument is empty`). Danach hätte das Backend
  alle Änderungen abgelehnt („Migration has failed for 104.“).

Bemerkt hätte man das erst beim ersten OpenSlides-Update mit einer neuen
Migration.

**Jetzt:**

- Eine neue Instanz trägt beim ersten Start nur die Migrationen ein, die es
  gibt.
- Das Backend führt jede Migration aus, die in der Datenbank nicht als
  erledigt vermerkt ist, auch wenn ihre Nummer unter der höchsten liegt.

Eine neue OpenSlides-Migration läuft damit wie vorgesehen mit
`gruene/scripts/instanz.sh aktualisieren` (siehe [4. Neue OpenSlides-Version
übernehmen](04-upstream-aktualisieren.md#5-testen-und-übernehmen)).

**Bestehende Instanzen:** Vom ersten Punkt betroffen sind nur Instanzen, die
neu eingerichtet oder mit `instanz.sh zuruecksetzen` geleert wurden, nachdem
unsere erste Migration (0900 aus Wunsch 10) dazukam und bevor diese Korrektur
übernommen war. Prüfen, im Verzeichnis der Instanz:

```bash
cd ~/openslides-instanz
docker compose exec -T --user postgres postgres psql -U openslides -d openslides -c \
  "SELECT count(*) FROM version WHERE migration_index = 899"
```

Bei `0` ist nichts zu tun. Bei `1` ist die Instanz betroffen. Dann einmal die
überzähligen Einträge löschen, vorher eine Sicherung anlegen
(`gruene/scripts/instanz.sh sicherung`):

```bash
docker compose exec -T --user postgres postgres psql -U openslides -d openslides -c "
  DELETE FROM version
   WHERE migration_index BETWEEN 104 AND 899
     AND migration_state = 'finalized'
     AND replace_tables IS NULL
     AND EXISTS (SELECT 1 FROM version WHERE migration_index = 899)"
```

Der Befehl löscht nur Einträge, die der Fehler angelegt hat, und ändert auf
anderen Instanzen nichts. Am besten vor dem nächsten OpenSlides-Update
ausführen. War das Update schon übernommen, danach noch einmal
`gruene/scripts/instanz.sh aktualisieren`, erst dann läuft die neue
Migration.

**Technik** (für die Weiterentwicklung):

- `fill_empty_version` in
  `openslides-backend/openslides_backend/services/postgresql/create_schema.py`
  und `MigrationHandler.__init__` in
  `openslides-backend/openslides_backend/migrations/migration_handler.py`
  (Stellen mit `GRUENE:`). Bei einem Merge-Konflikt dort unsere Änderung
  behalten.
- Tests: `openslides-backend/tests/system/migrations/test_gruene_upstream_migrations.py`.
  Sie spielen eine spätere OpenSlides-Migration 0104 nach, die es nur im Test
  gibt, und prüfen den Befehl zum Reparieren.
- Weiterhin gilt: Bis `migrations migrate` läuft, vergleicht das Backend nur
  die höchste Nummer. Eine neue 0104 bemerkt es erst dabei, auch
  `migrations stats` zeigt sie vorher nicht an. Deshalb nach einem Update
  immer `aktualisieren`, nicht nur `start`.
