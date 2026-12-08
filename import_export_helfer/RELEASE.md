# Import / Export Helfer – Release 20261208.174236

Datum: 08.12.2026

## Änderungen
- Einzelne YAML-Automationen erhalten beim ZIP-Export einen lesbaren Dateinamen aus ihrem Alias anstelle der numerischen Automations-ID.
- Auch JSON-Automationen aus dem Storage-Export werden nach ihrem Alias benannt.
- Umlaute werden transliteriert, problematische Zeichen und Pfadtrennzeichen entfernt.
- Mehrfach vorkommende Aliasnamen werden mit einem eindeutigem Zusatz versehen, um Dateikonflikte im ZIP zu vermeiden.
- Fehlt ein verwendbarer Alias, wird die bisherige ID-basierte Benennung verwendet.
- Die Automations-ID in der YAML-/JSON-Datei und die Zuordnung in export_manifest.json bleiben erhalten.
- Der ZIP-Import bleibt mit älteren Exporten kompatibel, da er das Manifest als Datenquelle nutzt.

## Installation
Die aktualisierte Home-Assistant-App liegt unter
[Q14siX/homeassistant-apps/import_export_helfer](https://github.com/Q14siX/homeassistant-apps/tree/main/import_export_helfer).
Das ältere Einzelrepository Q14siX/ha_import_export_helfer ist archiviert und wurde nicht geändert.

## Kompatibilität
Keine Änderung an der YAML-Syntax, den Home-Assistant-APIs oder dem Importformat. Regressionstests für Dateinamen, Duplikate, Pfadbereinigung und beide Dateitypen sind in tests/ enthalten.
