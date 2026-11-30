# KKK-App – Kein KofferKaos

KKK-App verbindet einen digitalen Kleiderschrank mit Reise- und Outfitplanung und gewichtsbasierter Gepäckoptimierung. Die Pitch-Vorschau läuft im Browser und unterstützt den manuellen Kernablauf mit abgeschalteter KI. Der Reiseplan unterstützt mehrere Stationen und bis zu acht Taschen mit getrennten Hin- und Rückfluglimits sowie einer Rückflug-Vorschau mit vorgeschlagenem Umpacken. Jede teilnehmende Person betreibt ihre eigene geschützte Abacus-Instanz mit eigenem Konto, Speicher und Budget.

| Spezialfunktion | In der Pitch-Vorschau |
| --- | --- |
| Kombi Plus | Vergleicht bis zu zwei zusätzliche Stücke anhand manuell erfasster Angebote und eines Budgets. |
| Pack or Pass | Zeigt Ersatzoutfits und den Gewichtseffekt, wenn ein Stück zu Hause bleibt. |
| Koffer Odyssee | Simuliert 48 Stunden oder die gesamte Reise anhand der geplanten oder bestätigten Handgepäckbelegung. |
| Outfit Rescue | Plant die Restreise aus den abgehakten oder getragenen Sachen neu und berücksichtigt angegebene Wiederverfügbarkeit. |
| Souvenirzwiebel | Berechnet tragbare Schichten und verbleibendes Übergewicht im Gepäckmodell. |
| Fake it till you make it | Plant bis zu 20 Szenen. Die KI-Bildvorschau bleibt im Pitch-Profil gesperrt. |

## Voraussetzungen und Grenzen

- Abacus AI SuperComputer mit Python 3.13 oder Container-Build, geschütztem HTTPS-Zugang und privatem persistentem Speicher. Für frische Instanzen einen zufälligen Betreiberzugang für `demo` konfigurieren. SQLite läuft mit einem Worker.
- Hosting-, Speicher-, Mail- und KI-Kosten im eigenen Tarif prüfen. Die App startet mit deaktivierter KI und null App-internen Budgeteinheiten. Die Abacus-Abrechnung richtet sich nach dem Betreiberkonto.
- `AI_TEXT_*`, `AI_IMAGE_*` und `AI_AUDIO_*` aus `.env.example` begrenzen jede Modalität zusätzlich pro UTC-Tag und Monat. Bilderkennung, Avatar und Galerie teilen das Bildbudget. Für eine spätere Freigabe brauchen bestehende Installationen auch positive Modalitätslimits. Fehlende Werte sperren die jeweilige Gruppe.
- Text-Aufrufe benötigen eine gültige, im Browser bestätigte Kostenfreigabe. APIs reichen dafür neben Modell und Einheiten das neue `quote_token` aus `/api/text-quote` unverändert an den Aufruf weiter. Die Gültigkeit beträgt fünf Minuten.
- Gewicht, eingegebenes Volumen und optionale Einzelmaße begrenzen die Zuordnung. Die gemeinsame räumliche Anordnung bleibt offen. Je eingepacktem Teil lässt sich eine tatsächliche Tasche festhalten. Die Offline-Liste zeigt Abweichungen und verwendet einen bestätigten Dateiimport für Häkchen. Live-Shop, KI, Wetter, SMTP und Abacus-Betrieb sind in Runde 0 ohne Live-Abnahme. Für die Vorschau synthetische Daten verwenden.
- MIT für den eigenen Code. Die Originalgrafiken werden separat geführt. [Grafik- und Drittanbieterhinweise](ASSETS.md) · [Lizenz](LICENSE)

## Kontobezogene Datenschutzauskunft

Die App bietet die Auskunft nach Art. 15 Abs. 1 und eine eigene herunterladbare Datenkopie nach Abs. 3 inklusive Kleidungsfotos. Die Auskunft leitet die Kategorien aus dem aktuell gespeicherten Kontostand ab. Eine KI-Reservierung ist kein Nachweis einer erfolgreichen Anbieterübermittlung.

`PRIVACY_INFO_JSON` ergänzt die überprüften Angaben des Betreibers. Für die synthetische Pitch-Demo kann der Wert leer bleiben. In die private Dienstkonfiguration gehören nur die Informationen, die den betroffenen Konten angezeigt werden sollen. Die folgende Struktur zeigt synthetische Werte. Eigene Datenstandorte, Rechtsgrundlagen, Löschfristen einschließlich Backups, Datenherkunft und Garantien vor Freigabe prüfen und eintragen.

```json
{
  "controller": {"name": "Beispielbetrieb", "contact": "datenschutz@example.test"},
  "purposes": [{"purpose": "Reiseplanung", "legal_basis": "Vom Betreiber geprüft und dokumentiert"}],
  "recipients": [{"name": "Beispielhosting", "purpose": "App-Betrieb", "processing_location": "Verifizierter Speicherort"}],
  "retention": "Veröffentlichte Löschfristen für Konto, Anbieter und Sicherungen",
  "data_sources": "Eigene Kontoeingaben und dokumentierte Anbieterdaten",
  "transfer_safeguards": "Ermittelte Drittlandtransfers und anwendbare Garantien"
}
```

Die Standardkonfiguration kennzeichnet die Auskunft als Entwurf. Anbieterprotokolle und Backups können zusätzliche Auskünfte erfordern.

## Entwicklung und Prüfung

```sh
python -m pip install -r requirements-browser.txt
python -m pytest -q
python -m compileall -q app scripts
for f in app/static/*.js; do node --check "$f" || exit 1; done
CHROMIUM_BIN=/usr/bin/chromium python scripts/browser_smoke.py
```

`.env.example` ist die Referenz für die Umgebungskonfiguration. `python scripts/preflight.py` im konfigurierten Pilot ausführen.

Der Container-Smoke-Test baut auf einem frisch gebauten Image auf. Er verwendet nur synthetische Daten, temporäre SQLite-Volumes und internes Loopback.

```sh
docker build -t kkk-app:smoke .
bash scripts/container_smoke.sh kkk-app:smoke
```

In einer Build-Umgebung mit verwalteter CA kann Docker das passende CA-Bundle über `--secret id=pip_ca,src=/pfad/zum/ca-bundle` für den Paketabruf nutzen. Die TLS-Prüfung bleibt aktiv. Das Bundle wird im Build-Schritt gemountet.

[Status](STATUS.md) · [Testbericht](TESTREPORT.txt) · [Checkpoint](CHECKPOINT.md) · [Entwicklungsregeln](AGENTS.md)

## Abacus AI SuperComputer

Kopiere den folgenden Prompt vollständig in deinen Abacus AI SuperComputer. [Installationsprompt als Datei](releases/v0.25-pitch.11/INSTALL-ABACUS.md) · [Release und vollständiges Übergabe-ZIP](https://github.com/christianschlundt/KKK-APP/releases/tag/v0.25-pitch.11)

```text
Installiere KKK-App – Kein KofferKaos als geschützte Pitch-Vorschau ausschließlich auf meinem Abacus AI SuperComputer. Verwende mein Konto, ein eigenes Budget und privaten persistenten Speicher. Übernimm den vorhandenen Quellcode.

Quelle
- Repository https://github.com/christianschlundt/KKK-APP
- Tag v0.25-pitch.11
- Code-Commit f7f72e3042e64e025107d206ab6f9f1d9b2a81de
- Code-ZIP https://codeload.github.com/christianschlundt/KKK-APP/zip/f7f72e3042e64e025107d206ab6f9f1d9b2a81de
- Anleitung https://github.com/christianschlundt/KKK-APP/blob/main/releases/v0.25-pitch.11/INSTALL-ABACUS.md

1. Bestätige Tarif und Berechtigung für privates HTTPS und persistentes Hosting. Nenne Hosting-, Speicher- und mögliche Zusatzkosten, Quoten, Auto-Top-up, Datenstandort, Datenschutzbedingungen, Auftragsverarbeitung und mögliche Drittlandtransfers. Hole vor kostenpflichtigen oder externen Schritten meine Freigabe ein. Melde fehlende Voraussetzungen und halte vor der Bereitstellung an.
2. Rufe den Tag ab und verifiziere mit git rev-parse 'v0.25-pitch.11^{commit}', dass er exakt auf f7f72e3042e64e025107d206ab6f9f1d9b2a81de zeigt. Checke den Commit detached aus oder nutze nach derselben Tag-Prüfung das festgeschriebene ZIP. Lies README.md, AGENTS.md, STATUS.md, TESTREPORT.txt, .env.example, LICENSE und ASSETS.md.
3. Installiere unter Python 3.13 die Pins aus requirements-dev.txt und führe pytest, Python-Kompilierung und node --check für app/static/*.js aus. Nutze den Dockerfile oder requirements.txt für den Dienst. Führe bei verfügbarem Docker bash scripts/container_smoke.sh mit dem gebauten Image aus. Setze DATA_DIR auf privaten, beschreibbaren persistenten Speicher. Verwende SQLite mit genau einem Worker. Sichere und prüfe Altbestände vor Migrationen.
4. Setze ein zufälliges DEMO_PASSWORD mit mindestens 16 Zeichen im Abacus-Secretstore und PUBLIC_ORIGIN auf die tatsächliche HTTPS-Origin. Richte privaten Plattformzugang, vertrauenswürdigen Proxy und Edge-Rate-Limits ein. Setze APP_RATE_LIMIT_ENABLED=1. Setze AI_ENABLED, AI_CATALOG_ENABLED, MEDIA_AI_ENABLED, IMAGE_AI_ENABLED, CLOTHING_REFS_ENABLED, WEATHER_ENABLED, INVITES_ENABLED, SESSIONS_ENABLED, SESSION_ONLY, RECOVERY_ENABLED, RECOVERY_EMAIL_ENABLED, EMAIL_VERIFY_ENABLED und COMPANION_CONSENT_ENABLED auf 0. Setze KI-Budgets und Funktionslimits einschließlich der Tages- und Monatsgrenzen für Text, Bild und Audio aus .env.example auf 0. Lasse Provider- und SMTP-Zugänge ungenutzt. Führe python scripts/preflight.py in der tatsächlichen Dienstumgebung aus.
5. Starte nach Freigabe per Dockerfile oder mit python -m uvicorn app.main:app --host 0.0.0.0 --workers 1 --port "${PORT:-8000}". Halte den Port hinter dem privaten HTTPS-Zugang. Prüfe Zugriffsschutz für UI, Medien und API vor der Anmeldung. Prüfe danach mit synthetischen Daten Inventar, Reise, Freigabe, Offline-Import, KI aus, Budget 0, Neustart und Wiederherstellung aus Backup. Prüfe die kontobezogene Auskunft und Datenkopie. Echte Betreiberangaben gehören vor einem Betrieb mit realen Daten in die private Konfiguration PRIVACY_INFO_JSON. Gib private HTTPS-URL, Commit, Testresultate, Persistenznachweis, laufende Kosten und Blocker aus.
6. KI, Wetter und SMTP bleiben bis zur separaten Betreiberfreigabe aus. Prüfe vor KI-Aktivierung offizielle RouteLLM-Endpunkte, geeignete freigegebene Modelle, Modalitäten, Tarife, Kostenquote, Providerlimits und Auto-Top-up. Ungeklärte Preise oder Fähigkeiten halten die Funktion gesperrt. Keine automatischen Retries, Modellwechsel oder Nachkäufe. Interne Einheiten sind keine Abacus-Credit-Garantie. Live-Anbieter, Bild-/Audioqualität, Löschkette, Kennzeichnung und Betreiberpflichten separat abnehmen.
```
