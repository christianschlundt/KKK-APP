# v0.18-pitch.4 · Runde 4

Geschützte Pitch-Vorschau mit manuellem Kleiderschrank, Reiseprofil, Outfitentwurf, Freigabe, Packplan und dateibasiertem Offline-Rundlauf. Parallele Online-Häkchen für verschiedene Teile bleiben erhalten. Ein inzwischen veralteter Offline-Dateistand wird mit einem Konflikthinweis abgelehnt. Der Browser zeigt Reisetag und Station am jeweiligen Outfit. Bis zu acht Gepäckstücke und getrennte Hin- und Rückfluglimits sind im Browser und in der Offline-Liste nachvollziehbar. Optionale Einzelmaße steuern die Taschenzuordnung und weisen zu große Teile und fehlende Maße aus. KI, externer Modellkatalog, Wetter, Sitzungen und optionale Registrierungs-/Mailwege sind im Pitch-Profil aus. Die Startkonfiguration verlangt einen starken Betreiberzugang, privaten persistenten Speicher, HTTPS und Edge-Schutz.

Docker-Build, unprivilegierter Start, Neustart, SQLite-Persistenz und Backup-Restore sind mit dem neuen Container-Smoke-Test nachgewiesen. Der Abacus-Betrieb und Anbieterleistungen sind live abzunehmen. Offene Fachpunkte sind unter anderem automatische Offline-Synchronisierung, Live-Angebote, gemeinsame räumliche Packanordnung, tatsächliche Foto-/Avatarqualität, dynamischer Sprachdialog, Bildprovenienz sowie vollständige Datenschutz- und Löschprozesse. Die 25 Anforderungen in `docs/01-FEATURES-IM-DETAIL.md` sind das Zielbild. Der Testbericht nennt die konkret überprüften Abläufe.

| Kategorie | Runde 3 | Runde 4 | Δ Prozentpunkte |
| --- | ---: | ---: | ---: |
| Fachliche Konzeption | 98 % | 98 % | 0 |
| Technische Architektur | 99 % | 99 % | 0 |
| Grundlegender Programmcode | 99 % | 99 % | 0 |
| Mathematische Algorithmen | 91 % | 93 % | +2 |
| Spezialfunktionen | 88 % | 88 % | 0 |
| KI-Kostenoptimierung | 99 % | 99 % | 0 |
| Benutzeroberfläche | 96 % | 97 % | +1 |
| Benutzerverwaltung | 94 % | 94 % | 0 |
| Datenschutzfunktionen | 92 % | 92 % | 0 |
| Tatsächliche KI-Integration | 76 % | 76 % | 0 |
| Tests und Qualitätssicherung | 98 % | 98 % | 0 |
| Onlinehosting | 0 % | 0 % | 0 |
| Gesamtfortschritt | 93 % | 93 % | 0 |

Schätzwerte. Die Änderungen betreffen die Einzelmaßbedingungen im Solver und die Eingabe samt Statusanzeige. Die räumliche Anordnung mehrerer Teile bleibt als Modellgrenze sichtbar.

[Code-Commit, Tag, Archiv und versionierter Prompt](CHECKPOINT.md) · [Testbericht](TESTREPORT.txt) · [Änderungen](CHANGELOG.md)
