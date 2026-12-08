# Import / Export Helfer – Release 20261208.174943

Datum: 08.12.2026

## Änderungen
- Einzelne YAML-Automationen erhalten beim ZIP-Export einen lesbaren Dateinamen aus ihrem Alias anstelle der numerischen Automations-ID.
- Auch JSON-Automationen aus dem Storage-Export werden nach ihrem Alias benannt.
- Umlaute werden transliteriert, problematische Zeichen und Pfadtrennzeichen entfernt.
- Mehrfach vorkommende Aliasnamen werden mit einem eindeutigem Zusatz versehen, um Dateikonflikte im ZIP zu vermeiden.
- Fehlt ein verwendbarer Alias, wird die bisherige ID-basierte Benennung verwendet.
- Die Automations-ID in der YAML-/JSON-Datei und die Zuordnung in export_manifest.json bleiben erhalten.
- Der ZIP-Import bleibt mit älteren Exporten kompatibel, da er das Manifest als Datenquelle nutzt.

## Installationsquellen und Updates

Die bisherige Einzelquelle `Q14siX/ha_import_export_helfer` ist wieder aktiviert und stellt die Version `20261208.174943` ebenfalls bereit. Bestehende Nutzer können ihre bisherige Repository-Quelle beibehalten, ohne die App zu deinstallieren. Neue Installationen sind sowohl über das ursprüngliche Einzelrepository als auch das Sammelrepository `Q14siX/homeassistant-apps` möglich.

Home Assistant unterscheidet App-Installationen anhand der Repository-ID und des App-Slugs; deshalb müssen Updates stets aus der ursprünglich installierten Quelle kommen. Nach einer Aktualisierung des Quellrepositories ggf. im Home-Assistant-App-Store die Repository-Daten neu laden.

## Kompatibilität
Keine Änderung an der YAML-Syntax, den Home-Assistant-APIs oder dem Importformat. Regressionstests für Dateinamen, Duplikate, Pfadbereinigung und beide Dateitypen sind in tests/ enthalten.
