# KKK-App – Kein KofferKaos

KKK-App verbindet einen digitalen Kleiderschrank mit Reise- und Outfitplanung und gewichtsbasierter Gepäckoptimierung. Die Pitch-Vorschau läuft im Browser und unterstützt den manuellen Kernablauf mit abgeschalteter KI. Jede teilnehmende Person betreibt ihre eigene geschützte Abacus-Instanz mit eigenem Konto, Speicher und Budget.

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

`.env.example` ist die Referenz für die Umgebungskonfiguration. `python scripts/preflight.py` im konfigurierten Pilot ausführen. [Status](STATUS.md) · [Testbericht](TESTREPORT.txt) · [Checkpoint](CHECKPOINT.md) · [Entwicklungsregeln](AGENTS.md)
