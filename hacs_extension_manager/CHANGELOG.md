# Änderungsprotokoll

## 20261217.102021 – Neue Oberfläche und Neustartprüfung

- Die neue Tabelle unterstützt Live-Suche, Quellen- und Kategoriefilter, sechs Sortierspalten und ein Menü pro Zeile. Auf kleinen Bildschirmen sind alle Sortierfelder über die kompakte Auswahl verfügbar.
- Tag- und Nachtansicht folgen dem System.
- ZIPs werden automatisch erkannt und vorhandene Versionen nach einer Sicherung ersetzt. Der Upload benötigt keine Typauswahl oder Überschreibfreigabe.
- Wiederherstellungen prüfen das Ziel und die Prüfsumme. Fehler bei der Registrierung einer Dashboard-Karte führen zur Rücknahme des Austauschs.
- Der Manager liest den Marketplace aus und unterstützt ältere HACS-Installationen. Eine abgelehnte Deinstallation über die Schnittstelle führt zum Abbruch.
- Die optionale HACS Manager Bridge meldet, ob neue Integrationen zur Einrichtung bereitstehen. Für bereits geladenen Python-Code bleibt der Neustart erforderlich.
- Neustarthinweise werden gesammelt. Themes, Templates und Python-Skripte nutzen die jeweiligen Aktionen zum Neuladen.

## 20261208.171100 – automatische Dashboard-Ressourcen
- Registriert lokal aus ZIP installierte Dashboard-Karten über Home Assistants Lovelace-WebSocket-API.
- Erkennt JavaScript/CSS im Hauptordner und dist/ mit hacs.json.
- Aktualisiert eigene Einträge bei Updates und verhindert doppelte Registrierungen.
- Lässt HACS-, Marketplace- und manuell verwaltete Ressourcen unangetastet.
- Stellt bei fehlerhafter Registrierung bisherige Dateien wieder her.
- Entfernt beim Deinstallieren nur eigene Ressourcen.
- Bietet einen Reparaturknopf für bereits installierte lokale Frontend-Karten.
- Unterstützt ältere Home-Assistant-Versionen ohne lovelace/info per API-Fallback, soweit deren Ressourcen-API verfügbar ist.
- Bei YAML-verwalteten Ressourcen wird ein sicherer Fehler angezeigt.


## 20260726.190947

- automatische Update-Prüfung über die Home-Assistant-Supervisor-API ergänzt
- App-Store wird vor planmäßigen und manuellen Prüfungen aktualisiert
- installierte und neueste verfügbare App-Version werden angezeigt
- auffälliger Update-Hinweis und Schaltfläche **Jetzt prüfen** ergänzt
- Prüfintervall über die App-Konfiguration einstellbar
- Quellenfilter **Alle Quellen**, **Nur HACS** und **Nur lokal** ergänzt
- Quellenfilter mit Suche und Kategoriefilter kombinierbar
- lokale Installationen farblich eindeutig gekennzeichnet
- Repository- und Dokumentationsverweise auf `Q14siX/homeassistant-apps` umgestellt


## 20260726.142202

- neues ICON im Kopfbereich der Ingress-Weboberfläche eingebunden
- bisherigen Platzhalterbuchstaben `H` entfernt
- App-ICON als Browser-Favicon ergänzt
- ICON und LOGO den statischen Webressourcen hinzugefügt
- neues ICON und neues LOGO integriert
- Grafiken für die Home-Assistant-App-Store-Darstellung zugeschnitten und mit Innenabstand aufbereitet
- JavaScript-Fehler `Cannot read properties of null (reading 'reset')` nach erfolgreicher ZIP-Installation behoben
- Uploadformular wird nach der Installation korrekt zurückgesetzt
- Neustartdialog wird nach der Installation zuverlässig geöffnet

## 20260726.133642

- GitHub-Repository-Struktur für die Installation über den Home-Assistant-App-Store ergänzt
- Repository-Metadaten und direkte Installationsverweise hinzugefügt
- Repository-URL in die App-Konfiguration aufgenommen
- README und Dokumentation für die GitHub-Installation überarbeitet
- Docker-Metadaten um Quellcode- und Dokumentationsverweise erweitert

## 20260726.125208

- Erste Version
- HACS-WebSocket-Erkennung und Dateisystem-Fallback
- Sicherung, Download, Löschen und Sichern-und-Löschen
- automatischer ZIP-Installer für mehrere Paketstrukturen
- Wiederherstellung eigener Sicherungsarchive mit Prüfsummenprüfung
- Unterstützung der aktuellen HACS-Kategorie für Jinja-Templates unter `custom_templates`
- Sicherheitskopien und transaktionaler Austausch vorhandener Erweiterungen
- Supervisor-Neustartdialog
- responsive Ingress-Weboberfläche
- CSRF-Schutz für alle schreibenden Ingress-Aktionen
