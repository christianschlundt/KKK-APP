# KKK-App – Kein KofferKaos | Zentrale Projektbeschreibung
Stand: V0.14, konsolidierte Übergabe · 30.11.2026

## 1. Auftrag und Produktidee
Eine browserbasierte, KI-unterstützte Reise- und Outfitplanung mit persönlichem digitalem Kleiderschrank. Nutzer erfassen ihre eigene Kleidung einmal mit Fotos und planen damit wiederholt Reisen. Die App verbindet Stilberatung, Wetter, Aktivitäten, Gepäckgrenzen und Mehrfachnutzung der Kleidungsstücke. Sie liefert nach Freigabe nachvollziehbare getrennte Packlisten und hilft auch bei Gepäckverlust, verschmutzter Kleidung oder zusätzlichen Souvenirs. Keine bloße generische Packlisten-App und kein reiner Outfitgenerator: Der geschlossene Kreislauf von Inventar über Planung, Freigabe, Packen und Umplanung ist das zentrale Produktmerkmal.

## 2. Problem und Nutzen
Beispiel: Eine Woche Ägypten, tagsüber Strand und Stadt, abends schick essen. Dieselbe Hose soll zu T-Shirt und Hemd passen. Regen, Gepäckgewicht und Schnorchelausrüstung müssen berücksichtigt werden. Wenn das Aufgabegepäck 48 Stunden fehlt, braucht der Nutzer tragbare Handgepäck-Outfits; wenn Kaffee auf die einzige passende Hose gerät, eine Alternative aus tatsächlich eingepackten Sachen. Fünf Kilogramm Souvenirs erfordern eine neue Rückflugrechnung. Optional entsteht eine ausdrücklich als KI-generiert erkennbare Reisegalerie auch dann, wenn die Reise ausfällt.

Zielgruppe: private Reisende; initial deutschsprachiger, geschützter Pilot. PC, Tablet und Smartphone per Browser. Für den fünfminütigen KI-Manager-Pitch sollen die Hauptabläufe anschaulich demonstrierbar sein. Öffentliche Produktfreigabe erst nach Sicherheits-, Rechts-, Kosten- und Live-Abnahme. Kein Anspruch auf perfekte Modeberatung oder physische Gepäckpassform.

## 3. Die acht zusammenhängenden Benutzerabläufe
1. Kleidung und Avatar erfassen: mehrere Teile je Foto erkennen, einzeln bestätigen, bearbeiten, wiegen und speichern. Optional eigenes Personenfoto für fotorealistische Outfitvorschauen.
2. Reise und Gepäck beschreiben: Text oder Sprache, Ziel und Zeitraum, mehrere Stationen, Aktivitäten, Taschenanzahl, Maße, Leergewicht und Limits getrennt für Hin- und Rückflug.
3. Rückfragen beantworten: Anlass, Dresscode, Wechsel, Wäsche, Pflichtstücke und fehlende Angaben klären. Nutzer bestätigt Profil; KI darf fehlende Fakten nicht erfinden.
4. Outfits planen und freigeben: Wetter, Stil, Präferenzen und tatsächliches Inventar berücksichtigen; Mehrfachnutzung optimieren. Nummerierte Outfits und parallele Handgepäck-Variante ansehen, per Sprache/Text ändern, optional Kombi Plus verwenden. Beide Varianten bestätigen.
5. Getrennte Packlisten erstellen: Hand-/Aufgabegepäck, persönlicher Gegenstand und getragene Kleidung getrennt; Utensilien und importierte Listen ergänzen; Gewichte je Tasche einschließlich Leergewicht prüfen. Bei Änderung der Looks erneut freigeben.
6. Packplan prüfen und abhaken: Pack or Pass und Koffer Odyssee ausprobieren, tatsächliche Taschenbelegung dokumentieren. Optional Reisegalerie planen.
7. Unterwegs und Rückflug: Offline-Packliste abrufen; Outfit Rescue bei Ausfall eines Teils; Souvenirzwiebel bei zusätzlichen Gegenständen und abweichenden Rückfluglimits.
8. Reise archivieren: Freigegebene Outfits, Packplan und Zuordnungen erhalten; als Vorlage kopieren, neue Daten/Wetter/Limits bestätigen. Historisches Original nicht überschreiben.

## 4. Spezialfunktionen (Namen verbindlich)
- **Kombi Plus:** Maximal zwei zusätzliche Kleidungsstücke finden, die innerhalb eines Budgets besonders viele neue sinnvolle Looks ermöglichen. Vergleich mit vorhandenem Inventar und denselben Bewertungsmaßstäben; reale Angebote nur aus überprüfbaren Quellen.
- **Pack or Pass:** Ein Teil probeweise weglassen; Auswirkungen auf Anlässe, alternative Looks, Gepäck und Ersparnis sichtbar machen.
- **Koffer Odyssee:** Vor Abreise Ausfall des Aufgabegepäcks für 48 Stunden oder die gesamte Reise simulieren; nur tatsächlich verfügbare Handgepäck-/getragene Teile nutzen, Umpackvorschläge prüfen.
- **Outfit Rescue:** Unterwegs ein Teil als untragbar markieren; betroffene restliche Anlässe aus tatsächlich mitgeführten Teilen und Waschmöglichkeiten neu planen.
- **Souvenirzwiebel:** Zusätzliche Souvenirs mit Gewicht und ggf. Maßen berücksichtigen; tragbare Schichten für den Rückflug auswählen, verbleibende Überschreitung je Tasche ausweisen.
- **Fake it till you make it:** Optionale fotorealistische synthetische Reisegalerie aus Reiseprofil, freigegebenen Outfits und eigenen bzw. berechtigt verwendeten Personenreferenzen, bis zu 10–20 ausgewählte Motive. Ein Vorschaubild vor weiteren kostenpflichtigen Bildern, klare KI-Kennzeichnung, keine automatische Veröffentlichung.

## 5. Technisches und wirtschaftliches Ziel
ChatGPT hat den vorhandenen Quellcode bis V0.14 entwickelt. Codex soll ihn unabhängig prüfen, korrigieren und vervollständigen. Geprüften Pitch-Quellcode öffentlich auf GitHub bereitstellen, anschließenden Betrieb direkt bei Abacus.AI SuperComputer schützen; kein AWS, keine vorgelagerte lokale Installation beim Auftraggeber. Lokale/isolierte Testumgebungen für Entwickler sind zulässig. Eigenständiges, geschütztes Hosting durch Pitch-Teilnehmende per README und Masterprompt; QR-Code im Pitch führt erst bei existierendem Repository zu dessen verifizierter Anleitung.
Normale Programmlogik und mathematische Optimierung zuerst; KI nur bei tatsächlichem Zusatznutzen. RouteLLM bevorzugt, Modelle explizit freigeben und austauschbar halten; echte Preise, Fähigkeiten und Abrechnung vor Aktivierung prüfen. App-interne Reservierungen sind keine bestätigten Abacus-Credits.

## 6. Was liegt wirklich vor?
V0.14 ist eine private Entwicklungsfassung mit FastAPI, SQLite, MILP-Gepäcksolver, heuristischer Outfitplanung, responsiver Weboberfläche und vorbereiteten bzw. simuliert getesteten KI-Adaptern. Vorhandener Bericht: 236 bestandene pytest-Fälle, Browserabnahme blockiert. Die vier neuen Projektdokumente ändern keinen Code. Kein Live-Hosting, keine echten kostenpflichtigen Modellaufrufe, kein verifizierter SMTP-Versand, keine garantierte Abrechnung oder Rechtsfreigabe. Status im Code, STATUS.md und TESTREPORT.txt nachprüfen. Details und Abnahmen: 01-FEATURES-IM-DETAIL.md; verbindliche Entscheidungen: 02-PROJEKTENTSCHEIDUNGEN.md; Gates: 03-VERBINDLICHE-ANFORDERUNGEN.md.
