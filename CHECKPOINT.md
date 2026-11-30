# Checkpoint · v0.14-pitch.0 · Runde 0

- Repository und QR-Ziel: https://github.com/christianschlundt/KKK-APP#readme
- Code-Commit: https://github.com/christianschlundt/KKK-APP/commit/fe484e19d6427f842ab923234da8cd305d36ad4b
- Release: https://github.com/christianschlundt/KKK-APP/releases/tag/v0.14-pitch.0
- Code-ZIP: https://codeload.github.com/christianschlundt/KKK-APP/zip/fe484e19d6427f842ab923234da8cd305d36ad4b
- Übergabe-ZIP einschließlich Installation und Status: im Abschnitt Downloads der [Release-Notizen](https://github.com/christianschlundt/KKK-APP/releases/tag/v0.14-pitch.0)
- Versionierter Prompt: https://github.com/christianschlundt/KKK-APP/blob/main/releases/v0.14-pitch.0/INSTALL-ABACUS.md

Runde 0 stellt den überprüften Quellcode für eine geschützte Pitch-Vorschau bereit. Das Tag fixiert den Code-Commit. Die GitHub-README und der Installationsprompt wurden danach im Dokumentationscommit ergänzt. Code-Tag, README, versionierte Promptdatei und Code-ZIP wurden ohne Anmeldung abgerufen. Alle Dateien im Code-ZIP stimmen mit dem Tag überein. Testergebnisse und Fortschritt stehen in [TESTREPORT.txt](TESTREPORT.txt) und [STATUS.md](STATUS.md).

**Geprüft**. 236 Eingangstests reproduziert, 241 Tests des Pitch-Codes, Chromium-Reiseablauf mit Offline-Rundlauf und Layout bei 390 px, Abhängigkeitsaudit für 28 Pins, Docker-Build sowie Preflight, Neustart und SQLite-Restore mit lokalem Uvicorn. Der finale Containerstart war durch den Speicher des Docker-Hosts blockiert. Chromium hat die Offline-Datei als eingelesenes HTML im Offline-Kontext ausgeführt, weil die Umgebung lokale Datei-URLs blockiert.

**GitHub Actions**. Die Suite auf dem ersten veröffentlichten Dokumentationscommit war erfolgreich. [CI-Lauf](https://github.com/christianschlundt/KKK-APP/actions/runs/46374346188)

**Freigaben**. Eigener Code unter MIT. Sechs Originalgrafiken byteidentisch gemäß ASSETS.md. Historische interne Arbeitsunterlagen sind im Ausgangspaket archiviert. Für Abacus sind Betreiberfreigaben zu Tarif, Kosten, Zugangsschutz, Persistenz und Datenverarbeitung erforderlich. Wetter, SMTP und KI brauchen eine eigene Live-Abnahme und Freigabe.

**Nächstes Arbeitspaket**. Gleichzeitige Änderungen am Online-Packstatus und Wechselwirkungen mit dem Offline-Import prüfen. Danach den Reiseablauf mit mehreren Stationen und getrennten Hin- und Rückfluglimits durchgängig abnehmen.
