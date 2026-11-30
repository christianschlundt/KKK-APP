# v0.25-pitch.11 · Runde 11

Geschützte Pitch-Vorschau mit manuellem Kleiderschrank, Reiseprofil, Outfitentwurf, Freigabe, Packplan und dateibasiertem Offline-Rundlauf. Parallele Online-Häkchen für verschiedene Teile bleiben erhalten. Ein inzwischen veralteter Offline-Dateistand wird mit einem Konflikthinweis abgelehnt. Der Browser zeigt Reisetag und Station am jeweiligen Outfit. Bis zu acht Gepäckstücke und getrennte Hin- und Rückfluglimits sind im Browser und in der Offline-Liste nachvollziehbar. Optionale Einzelmaße steuern die Taschenzuordnung und weisen zu große Teile und fehlende Maße aus. Abgehakte Teile können einer tatsächlichen Tasche zugeordnet werden. Der Offline-Export macht Abweichungen vom Plan sichtbar. Koffer Odyssee kann eine bestätigte Handgepäckbelegung für 48 Stunden oder die gesamte Reise als Grundlage verwenden. Eine separate Rückflug-Vorschau verteilt bereits eingeplante Teile neu und zeigt nötiges Umpacken sowie offene Platzprobleme. KI, externer Modellkatalog, Wetter, Sitzungen und optionale Registrierungs-/Mailwege sind im Pitch-Profil aus. Die Instanz hat separat begrenzte Text-, Bild- und Audioreservierungen pro UTC-Tag und Monat. Textmodellaufrufe verlangen eine frische, kontogebundene Kostenfreigabe. Art.-15-Auskunft und Datenkopie zeigen einen konsistenten, kontobezogenen Stand. Die optionale E-Mail-Wiederherstellung liefert die generische Antwort ohne auf SMTP zu warten. Die Startkonfiguration verlangt einen starken Betreiberzugang, privaten persistenten Speicher, HTTPS und Edge-Schutz.

Docker-Build, unprivilegierter Start, Neustart, SQLite-Persistenz und Backup-Restore sind mit dem neuen Container-Smoke-Test nachgewiesen. Der Abacus-Betrieb und Anbieterleistungen sind live abzunehmen. Offene Fachpunkte sind unter anderem automatische Offline-Synchronisierung, Live-Angebote, gemeinsame räumliche Packanordnung, tatsächliche Foto-/Avatarqualität, dynamischer Sprachdialog, Bildprovenienz sowie vollständige Datenschutz- und Löschprozesse. Die 25 Anforderungen in `docs/01-FEATURES-IM-DETAIL.md` sind das Zielbild. Der Testbericht nennt die konkret überprüften Abläufe.

| Kategorie | Runde 10 | Runde 11 | Δ Prozentpunkte |
| --- | ---: | ---: | ---: |
| Fachliche Konzeption | 98 % | 98 % | 0 |
| Technische Architektur | 99 % | 99 % | 0 |
| Grundlegender Programmcode | 99 % | 99 % | 0 |
| Mathematische Algorithmen | 94 % | 94 % | 0 |
| Spezialfunktionen | 89 % | 89 % | 0 |
| KI-Kostenoptimierung | 99 % | 99 % | 0 |
| Benutzeroberfläche | 98 % | 98 % | 0 |
| Benutzerverwaltung | 94 % | 95 % | +1 |
| Datenschutzfunktionen | 94 % | 94 % | 0 |
| Tatsächliche KI-Integration | 76 % | 76 % | 0 |
| Tests und Qualitätssicherung | 98 % | 98 % | 0 |
| Onlinehosting | 0 % | 0 % | 0 |
| Gesamtfortschritt | 94 % | 94 % | 0 |

Schätzwerte. Die Wiederherstellung prüft vor verzögertem Versand Konto, bestätigte Adresse und Gültigkeit des Codes erneut. SMTP-Liveabnahme und vollständige Timing-Analyse bleiben offen.

[Code-Commit, Tag, Archiv und versionierter Prompt](CHECKPOINT.md) · [Testbericht](TESTREPORT.txt) · [Änderungen](CHANGELOG.md)
