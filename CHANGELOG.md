# Änderungen

## v0.25-pitch.11

- Optionale E-Mail-Wiederherstellung antwortet generisch und verarbeitet SMTP separat.
- Vor dem Versand werden Konto, bestätigte Adresse und Code erneut geprüft. Eine Löschung vor der Verarbeitung verwirft den vorbereiteten Versand.

## v0.24-pitch.10

- Die getrennte Art.-15-Auskunft zeigt die gespeicherten Datenkategorien des eigenen Kontos. Die Datenkopie übernimmt die Angaben aus derselben SQLite-Lesesicht.
- Betreiber können Verantwortlichen, Zwecke, Rechtsgrundlagen, Empfänger, Herkunft, Löschfristen und Transferangaben per privater Konfiguration hinterlegen. Fehlende oder ungültige Angaben werden als Entwurf ausgewiesen.

## v0.23-pitch.9

- Verbindliche, signierte und fünf Minuten gültige Kostenfreigabe für Textmodelle. Konto, Löschgeneration, Anfrage, Modell und Betrag müssen übereinstimmen.
- Dieselbe Freigabe kann maximal eine bezahlte Reservierung auslösen. Eine neue Freigabe ist nach Fehler oder Ablauf erforderlich.

## v0.22-pitch.8

- Atomare Tages- und Monatsgrenzen für Text, Bild und Audio zusätzlich zu den bisherigen Gesamt-, Nutzer- und Aufgabengrenzen.
- Fehlende Modalitätsgrenzen sperren Modellreservierungen. Der Browser zeigt die unabhängigen Budgets und die für den jeweiligen Nutzer sichtbaren Reservierungen.

## v0.21-pitch.7

- Koffer Odyssee berechnet 48 Stunden oder die gesamte Reise mit geplanter oder bestätigter Handgepäckbelegung.
- Der Ist-Modus berücksichtigt die tatsächlich gewählte Tasche und weist die verfügbaren Teile aus.

## v0.20-pitch.6

- Tatsächliche Tasche für jedes als gepackt markierte Teil wählen. Die geplante Zuordnung bleibt erhalten.
- Alte Änderungen an derselben Tasche werden erkannt. Offline-Exporte zeigen die gespeicherte Abweichung an. Veraltete Offline-Importe bleiben gesperrt.
- Die SQLite-Sicherung und -Wiederherstellung prüfen jetzt auch eine vom Plan abweichende tatsächliche Zuordnung.

## v0.19-pitch.5

- Separate Rückflug-Vorschau der für den Hinflug untergebrachten Teile mit Rückfluglimits, Umlagerungen und offener Restliste.
- Nach Erhalt von Pflichtteilen und Gesamtstückzahl priorisiert der Solver vorhandene Zuordnungen. Die Vorschau ändert den Hinflugplan nicht.

## v0.18-pitch.4

- Optionale Packmaße für Kleidungsstücke und Utensilien sowie Innenmaße je Tasche. Die Zuordnung berücksichtigt Einzelmaße und Drehungen um 90 Grad.
- Browser und Offline-Plan zeigen fehlende Maße sowie Teile, die in keine vollständig vermessene Tasche passen. Gewicht, Volumen und Maße werden getrennt geprüft.
- Tests für unbekannte oder zu große Maße, Eingabevalidierung, mehrtaschigen Browserablauf und Speicherung nach Containerneustart beziehungsweise Restore.

## v0.17-pitch.3

- Reproduzierbarer Docker-Smoke-Test mit unprivilegiertem Start, verweigertem anonymen Zugriff, Budget 0, Neustart und SQLite-Wiederherstellung in neuem Volume.
- GitHub Actions führt den Container-Test zusätzlich zur Python-Suite aus. Das Dockerfile unterstützt ein optionales BuildKit-Secret für das CA-Bundle.

## v0.16-pitch.2

- Reiseformular für bis zu acht Taschen, einschließlich persönlicher Gegenstände und mehrerer Taschen derselben Art.
- Reisetag und Station je Outfit. Browser und Offline-Packliste zeigen Hin- und Rückfluglimits pro Tasche und weisen mögliches Rückflugübergewicht aus.
- Reiseablauf mit zwei Stationen und drei Taschen durch API- und Browsertests abgedeckt.

## v0.15-pitch.1

- Online-Packhäkchen werden als einzelne Änderungen gespeichert. Unabhängige parallele Klicks erhalten beide Änderungen.
- Geänderte Packpläne weisen alte Anfragen zurück. Der Offline-Dateiimport behält seine Prüfung auf den vollständigen Reisestand.
- Vier Regressionstests und aktualisierter Chromium-Ablauf.

## v0.14-pitch.0

- Der RouteLLM-Modellkatalog benötigt eine separate Betreiberfreigabe. Das Pitch-Preflight weist aktivierte externe Dienste und optionale Zugangswege zurück.
- Sicherheitsaktualisierungen für FastAPI/Starlette, AnyIO, Pillow, pytest und certifi.
- Einzelner SQLite-Worker im Docker-Startbefehl. Datenpfade und lokale Konfiguration bleiben außerhalb des Docker-Build-Kontexts.
- Der Chromium-Test kontrolliert jetzt den vollständigen Offline-Dateiimport und verwendet beobachtbare Wartebedingungen.
- Öffentliche Kurzbeschreibung, MIT-Lizenz für den Code und gesonderte Grafikhinweise.
