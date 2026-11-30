# v0.19-pitch.5 · Runde 5

Geschützte Pitch-Vorschau mit manuellem Kleiderschrank, Reiseprofil, Outfitentwurf, Freigabe, Packplan und dateibasiertem Offline-Rundlauf. Parallele Online-Häkchen für verschiedene Teile bleiben erhalten. Ein inzwischen veralteter Offline-Dateistand wird mit einem Konflikthinweis abgelehnt. Der Browser zeigt Reisetag und Station am jeweiligen Outfit. Bis zu acht Gepäckstücke und getrennte Hin- und Rückfluglimits sind im Browser und in der Offline-Liste nachvollziehbar. Optionale Einzelmaße steuern die Taschenzuordnung und weisen zu große Teile und fehlende Maße aus. Eine separate Rückflug-Vorschau verteilt bereits eingeplante Teile neu und zeigt nötiges Umpacken sowie offene Platzprobleme. KI, externer Modellkatalog, Wetter, Sitzungen und optionale Registrierungs-/Mailwege sind im Pitch-Profil aus. Die Startkonfiguration verlangt einen starken Betreiberzugang, privaten persistenten Speicher, HTTPS und Edge-Schutz.

Docker-Build, unprivilegierter Start, Neustart, SQLite-Persistenz und Backup-Restore sind mit dem neuen Container-Smoke-Test nachgewiesen. Der Abacus-Betrieb und Anbieterleistungen sind live abzunehmen. Offene Fachpunkte sind unter anderem automatische Offline-Synchronisierung, Live-Angebote, gemeinsame räumliche Packanordnung, tatsächliche Foto-/Avatarqualität, dynamischer Sprachdialog, Bildprovenienz sowie vollständige Datenschutz- und Löschprozesse. Die 25 Anforderungen in `docs/01-FEATURES-IM-DETAIL.md` sind das Zielbild. Der Testbericht nennt die konkret überprüften Abläufe.

| Kategorie | Runde 4 | Runde 5 | Δ Prozentpunkte |
| --- | ---: | ---: | ---: |
| Fachliche Konzeption | 98 % | 98 % | 0 |
| Technische Architektur | 99 % | 99 % | 0 |
| Grundlegender Programmcode | 99 % | 99 % | 0 |
| Mathematische Algorithmen | 93 % | 94 % | +1 |
| Spezialfunktionen | 88 % | 88 % | 0 |
| KI-Kostenoptimierung | 99 % | 99 % | 0 |
| Benutzeroberfläche | 97 % | 98 % | +1 |
| Benutzerverwaltung | 94 % | 94 % | 0 |
| Datenschutzfunktionen | 92 % | 92 % | 0 |
| Tatsächliche KI-Integration | 76 % | 76 % | 0 |
| Tests und Qualitätssicherung | 98 % | 98 % | 0 |
| Onlinehosting | 0 % | 0 % | 0 |
| Gesamtfortschritt | 93 % | 94 % | +1 |

Schätzwerte. Der Solver prüft den Rückflug separat und erhält nach den Prioritäten Pflichtteile und Anzahl möglichst viele bestehende Taschenzuordnungen. Die Vorschau zeigt daraus folgende Änderungen je Tasche.

[Code-Commit, Tag, Archiv und versionierter Prompt](CHECKPOINT.md) · [Testbericht](TESTREPORT.txt) · [Änderungen](CHANGELOG.md)
