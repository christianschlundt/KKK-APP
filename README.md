# KKK-App – Kein KofferKaos

KKK-App verbindet einen digitalen Kleiderschrank mit Reise- und Outfitplanung und gewichtsbasierter Gepäckoptimierung. Die Pitch-Vorschau läuft im Browser und unterstützt den manuellen Kernablauf mit abgeschalteter KI. Der Reiseplan unterstützt mehrere Stationen und bis zu acht Taschen mit getrennten Hin- und Rückfluglimits. Jede teilnehmende Person betreibt ihre eigene geschützte Abacus-Instanz mit eigenem Konto, Speicher und Budget.

| Spezialfunktion | In der Pitch-Vorschau |
| --- | --- |
| Kombi Plus | Vergleicht bis zu zwei zusätzliche Stücke anhand manuell erfasster Angebote und eines Budgets. |
| Pack or Pass | Zeigt Ersatzoutfits und den Gewichtseffekt, wenn ein Stück zu Hause bleibt. |
| Koffer Odyssee | Simuliert 48 Stunden oder die gesamte Reise anhand der geplanten Handgepäckbelegung. |
| Outfit Rescue | Plant die Restreise aus den abgehakten oder getragenen Sachen neu und berücksichtigt angegebene Wiederverfügbarkeit. |
| Souvenirzwiebel | Berechnet tragbare Schichten und verbleibendes Übergewicht im Gepäckmodell. |
| Fake it till you make it | Plant bis zu 20 Szenen. Die KI-Bildvorschau bleibt im Pitch-Profil gesperrt. |

## Voraussetzungen und Grenzen

- Abacus AI SuperComputer mit Python 3.13 oder Container-Build, geschütztem HTTPS-Zugang und privatem persistentem Speicher. Für frische Instanzen einen zufälligen Betreiberzugang für `demo` konfigurieren. SQLite läuft mit einem Worker.
- Hosting-, Speicher-, Mail- und KI-Kosten im eigenen Tarif prüfen. Die App startet mit deaktivierter KI und null App-internen Budgeteinheiten. Die Abacus-Abrechnung richtet sich nach dem Betreiberkonto.
- Packgrenzen beziehen sich auf das mathematische Modell. Die Offline-Liste verwendet einen bestätigten Dateiimport. Live-Shop, KI, Wetter, SMTP und Abacus-Betrieb sind in Runde 0 ohne Live-Abnahme. Für die Vorschau synthetische Daten verwenden.
- MIT für den eigenen Code. Die Originalgrafiken werden separat geführt. [Grafik- und Drittanbieterhinweise](ASSETS.md) · [Lizenz](LICENSE)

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

Kopiere den folgenden Prompt vollständig in deinen Abacus AI SuperComputer. [Installationsprompt als Datei](releases/v0.16-pitch.2/INSTALL-ABACUS.md) · [Release und vollständiges Übergabe-ZIP](https://github.com/christianschlundt/KKK-APP/releases/tag/v0.16-pitch.2)

```text
Installiere KKK-App – Kein KofferKaos als geschützte Pitch-Vorschau auf meinem Abacus AI SuperComputer mit meinem eigenen Konto. Verwende den vorhandenen Quellcode. Ziel ist eine private HTTPS-Instanz mit eigenem Speicher und Budget. Die Installation erfolgt vollständig bei Abacus.

Geprüfte Quelle
- Repository https://github.com/christianschlundt/KKK-APP
- Release-Tag v0.16-pitch.2
- Exakter Code-Commit 49b31dc051785b0dba93b8891552ddb165a206ae
- ZIP dieses Code-Commits https://codeload.github.com/christianschlundt/KKK-APP/zip/49b31dc051785b0dba93b8891552ddb165a206ae
- Versionierte Anleitung https://github.com/christianschlundt/KKK-APP/blob/main/releases/v0.16-pitch.2/INSTALL-ABACUS.md

1. Prüfe vor kostenpflichtigen oder externen Schritten meinen Tarif, die Berechtigung für persistentes Hosting und privaten HTTPS-Zugang, die Kosten für Hosting und Speicher, Abrechnung, Auto-Top-up, Anbieterbedingungen, Datenstandort, Auftragsverarbeitung und mögliche Drittlandtransfers. Lege die tatsächlichen Kosten, Limits und offenen Punkte vor und hole meine Freigabe ein. Bei einer fehlenden Voraussetzung melde den konkreten Blocker und halte vor der Bereitstellung an. Begrenze den Start auf synthetische Daten.
2. Hole den Tag v0.16-pitch.2 aus dem Repository und prüfe mit git rev-parse 'v0.16-pitch.2^{commit}', dass er auf 49b31dc051785b0dba93b8891552ddb165a206ae zeigt. Checke diesen Commit als detached HEAD aus. Wenn du das ZIP verwendest, verifiziere den Tag zuerst über Git oder die GitHub-API und prüfe, dass der ZIP-Abruf auf genau denselben Commit festgelegt ist. Lies README.md, AGENTS.md, STATUS.md, TESTREPORT.txt, .env.example, LICENSE und ASSETS.md. Der Startpunkt ist dieser Code-Commit.
3. Installiere unter Python 3.13 die gepinnten Pakete aus requirements-dev.txt für Tests und führe python -m pytest -q sowie python -m compileall -q app scripts aus. Prüfe die JS-Dateien mit node --check. Für den Dienst nutze den Dockerfile oder installiere requirements.txt. Lege DATA_DIR auf einem privaten, beschreibbaren persistenten Volume ab. Verwende SQLite mit genau einem Worker. Lege vor einer Aktualisierung oder Migration einer bestehenden Datenbank ein geprüftes Backup an. Ein frischer Datenbestand wird beim ersten Zugriff angelegt.
4. Setze ein zufälliges DEMO_PASSWORD mit mindestens 16 Zeichen und PUBLIC_ORIGIN auf die tatsächliche HTTPS-Origin. Hinterlege Secrets ausschließlich im geschützten Abacus-Secretstore. Konfiguriere den Zugang zunächst nur für mich, ein Edge-Rate-Limit und einen vertrauenswürdigen Proxy. APP_RATE_LIMIT_ENABLED=1. Lasse AI_ENABLED, AI_CATALOG_ENABLED, MEDIA_AI_ENABLED, IMAGE_AI_ENABLED, CLOTHING_REFS_ENABLED, WEATHER_ENABLED, INVITES_ENABLED, SESSIONS_ENABLED, SESSION_ONLY, RECOVERY_ENABLED, RECOVERY_EMAIL_ENABLED, EMAIL_VERIFY_ENABLED und COMPANION_CONSENT_ENABLED auf 0. Lasse Modellregister, Provider- und SMTP-Konfiguration ungenutzt und alle KI-Budget- und Funktionslimits auf 0. Eine von Abacus automatisch injizierte API-Variable berechtigt zu keinem Aufruf. Führe python scripts/preflight.py in der tatsächlichen Dienstumgebung aus.
5. Starte erst nach der Freigabe den geschützten Dienst mit dem Dockerfile oder mit python -m uvicorn app.main:app --host 0.0.0.0 --workers 1 --port "${PORT:-8000}". Der interne Port liegt hinter dem geschützten HTTPS-Zugang. Prüfe anonym vom tatsächlichen Zugang aus, dass UI, Medien und API gesperrt sind. Melde dich dann als demo an und prüfe Beispielkleidung, Reise, Freigabe, Packliste und Offline-Import, KI aus und Budget 0. Prüfe Neustart, Wiederbereitstellung, Persistenz und Wiederherstellung aus einem privaten Backup. Führe den Chromium-Smoke-Test aus, wenn die Umgebung ihn unterstützt. Melde belegte Ergebnisse und konkrete Blocker.
6. Hole vor Wetter-, SMTP- oder KI-Aktivierung meine separate Freigabe ein. Prüfe vor einem KI-Aufruf die offizielle RouteLLM-Dokumentation, Modell-ID, Endpunkt, Modalität, Preise, providerseitige Budgets und Auto-Top-up. Interne Reservierungen entsprechen keiner garantierten Credit-Grenze. Preis oder Eignung ungeklärt bedeutet gesperrt. Verwende keine automatischen Retries, Modellwechsel oder Nachkäufe. Bild- und Audioqualität, Datenschutz, Löschkette und Kennzeichnung brauchen eine eigene Abnahme.
7. Gib nach erfolgreicher Prüfung die private HTTPS-URL, den geladenen Commit, die Testresultate, tatsächliche und laufende Kosten, den Backup-/Persistenznachweis und offene Punkte aus. Die App ist eine Pitch-Vorschau. Die Übergabe umfasst lokale Tests. Live-KI, SMTP, Wetter und tatsächlicher Abacus-Betrieb stehen zur separaten Abnahme aus. Dokumentiere jede zusätzlich erteilte Betreiberfreigabe in meiner privaten Umgebung.
```
