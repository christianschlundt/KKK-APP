# KKK-App entwickeln

Die vier Kernunterlagen unter `docs/` beschreiben das Zielbild. `STATUS.md`, `TESTREPORT.txt` und `CHECKPOINT.md` erfassen den geprüften Stand und bekannte Lücken. Arbeite am bestehenden FastAPI-/SQLite-System und erhalte Name und Originalgrafiken gemäß `ASSETS.md`.

- Installiere die gepinnten Abhängigkeiten, führe die vorhandene pytest-Suite, die Syntaxprüfungen und bei UI-Änderungen den Browserablauf aus. Nutze synthetische Daten.
- Betreibe SQLite mit einem Worker und privatem persistentem Speicher. Prüfe Änderungen an Zugriffsschutz, Nutzertrennung, Uploads, Datenlöschung und Reservierungen mit passenden Regressionstests.
- Belasse KI und externe Dienste in der Pitch-Standardkonfiguration deaktiviert. Prüfe Tarife, Modellfähigkeiten, Betreiberzustimmung und Datenschutz vor Aktivierung. Kostenpflichtige Modellaufrufe brauchen eine frische Quote und atomare Reservierung.
- Prüfe Quellcode, Assets, Abhängigkeiten und neue Git-Historie vor jeder Veröffentlichung auf Sicherheitsprobleme, Secrets, personenbezogene Daten und Rechte. Arbeite bis zur Prüfung lokal oder privat. Öffentliche Stände bleiben durch unveränderliche Release-Tags abrufbar.
- Sichere je freigegebener Runde den geprüften Code-Commit, einen neuen Tag, Quellcode-Download, Testbericht und commitgebundenen Installationsprompt. Aktualisiere den stabilen Pitch-Link erst mit vollständigen Übergabedaten. Dokumentiere veröffentlichungsrelevante Blocker im Checkpoint.
- Zielplattform ist Abacus AI SuperComputer. Plattformzugriff, HTTPS, Edge-Limits, Backup und Wiederherstellung vor dem geschützten Pilot belegen.
