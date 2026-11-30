# Projektentscheidungen – verbindlicher Kontext für Codex
Stand V0.14. Neuere Entscheidungen haben Vorrang gegenüber historischen Chat-/Dokumentständen.

## Entscheidungen des Auftraggebers
| Thema | Entscheidung |
|---|---|
| Name | KKK-App – Kein KofferKaos. Bewusst gewählter Name im Pitch; keine Umbenennung ohne Auftrag. |
| Produkt | Persönlicher digitaler Kleiderschrank plus vollständige Reise-/Outfit-/Gepäckplanung, sechs benannte Spezialfunktionen. |
| Hosting | Direkt bei Abacus.AI, bevorzugt SuperComputer; ausdrücklich kein AWS und keine vorherige lokale Installation beim Auftraggeber. |
| Arbeitsfolge | Bestehender ChatGPT-Quellcode V0.14 → Codex unabhängig prüfen/weiterentwickeln → bereinigter öffentlicher GitHub-Pitch-Stand → geschütztes Abacus-Hosting nach Betreiberfreigabe. Entwickler-Tests im Container oder Cloud zulässig. |
| KI | Möglichst über Abacus RouteLLM, nur soweit funktional notwendig; laufende Kosten begrenzen. Keine ungeprüften Providerpreise oder automatischen Nachkäufe. |
| Veröffentlichung | Quellcode plus Installationsprompt für eigenständiges Hosting durch Pitch-Teilnehmende. Entwicklungsstände vor der Freigabe lokal oder privat prüfen. QR auf die verifizierte öffentliche README. Code und Grafiken siehe LICENSE und ASSETS.md. |
| Design | Original-Logo im Retro-Look und fünf gewählte Spezialgrafiken aus Pitch-Unterlagen erhalten. Sechs Spezialfunktionen; für Pack or Pass existiert im Paket kein sechstes eigenes PNG-Icon. Bestehende UI-Darstellung beibehalten, nicht versehentlich als fehlendes Original ausgeben. |
| Datenschutz | DSGVO-Information, Art.15(1)-Auskunft, Art.15(3)-Kopie und Kontolöschung automatisierbar; AVV/Anbieterrollen und Transfers prüfen. KI-VO-Rollen und Transparenz/Markierung getrennt nach persönlichem Selbsthosting und Bereitstellung für andere beurteilen. |
| Kosten im Entwicklungsprozess | Codex-Kontingent schonen: vorhandenen Code übernehmen, kurze priorisierte Pakete, Tests je Änderung, keine endlosen Neuanalysen. |
| Fortschritt | Dieselben zwölf Kategorien und Delta in Prozentpunkten pro Runde, farbige Balken soweit möglich. Schätzungen korrigierbar, keine Freigabe allein anhand Prozentwerten. |

## Technische Entscheidungen der bisherigen Entwicklung (änderbar mit Begründung)
- Python/FastAPI, statisches HTML/CSS/JavaScript, SQLite mit relationalen Tabellen und verbleibenden JSON-Fachattributen; ein Worker, persistenter privater Datenpfad; Bilder derzeit in Datenbank. Migration zu PostgreSQL nur bei Bedarf und mit getesteter Datensicherung.
- HiGHS/MILP statt ursprünglich erwogenem CP-SAT für Gepäckzuordnung; Outfitplanung heuristisch mit Alternativen, keine Behauptung globaler Optimalität. Solver beibehalten, sofern korrekt, Wechsel nur begründet.
- Private Einladung, optional verifizierter E-Mail-Versand via SMTP/TLS, sichere Sessions; öffentliche Anmeldung derzeit nicht freigegeben. Keine echten personenbezogenen Daten im Pilot vor Freigabe.
- WAV-Transkription und Browser-Mikrofon; deterministische Outfitbefehle mit Vorschau und Revision vor Änderung. Optionaler KI-Dialog als Ziel, nicht bereits vollständig verfügbar.
- Offline-HTML mit explizitem Dateiimport und Schutz vor Überschreiben neuerer Pläne; automatische Sync als offene Komfortfunktion.
- Bilder standardmäßig gesperrt, einzelne kostenbestätigte Vorschau und Wiederverwendung, optionale Mehrbildreferenzen. Begleitpersonen-Erklärung dokumentierbar, tatsächliche Drittpersonenfotoverarbeitung nicht aktiviert. Sichtbarer Hinweis und unsigned PNG-Metadaten sind keine C2PA-Signatur.
- Open-Meteo für Wetter/Geocoding, Lizenz und Livebetrieb prüfen; keine erfundenen Daten. Einkauf bislang manuelle Produktkandidaten, live nur mit zulässiger Quelle.
- Interne Kostenreservierungen, freigegebene Modell-IDs, Gateway, Cache, keine stillen Retries/Fallbacks. Nicht mit Anbieter-Creditgrenze verwechseln.

## Referenzmaterial und Priorität
Fachliches Zielbild basiert auf Pitch-Folien 1–5, Pitch-mit-roten-Aenderungen, den Logo-/Icon-, Technik- und Rechtsentscheidungen des Projekts Pitch sowie bisherigen Entwicklungsrunden. Die Original-Chats sind nicht Bestandteil dieses Pakets; die relevanten bekannten Vorgaben sind konsolidiert. Keine Garantie, dass jedes historische Detail erfasst ist. Alte Namen (Outfit-Domino, Koffergericht, Koffer-Crash-Test) nicht als zusätzliche aktuelle Features einführen. Namensform „Pack or Pass“ gemäß aktueller Code-/Übergabeentscheidung; in älterer Pitch-Fassung „Pack or a Pass“.
Bei Widerspruch: explizite neuere Nutzerentscheidung → diese konsolidierte Spezifikation → ältere fachliche Unterlagen. Für Ist-Stand zählt der tatsächliche Quellcode mit reproduzierten Tests, nicht ein früherer Statusbericht. Unklarheiten dokumentieren; keine stillen Änderungen an Nutzerzielen.
