# Release 20261208.180000

## 20261208.180000 – automatische Dashboard-Ressourcen
- Registriert lokal aus ZIP installierte Dashboard-Karten über Home Assistants Lovelace-WebSocket-API.
- Erkennt JavaScript/CSS im Hauptordner und dist/ mit hacs.json.
- Aktualisiert eigene Einträge bei Updates und verhindert doppelte Registrierungen.
- Lässt HACS-, Marketplace- und manuell verwaltete Ressourcen unangetastet.
- Stellt bei fehlerhafter Registrierung bisherige Dateien wieder her.
- Entfernt beim Deinstallieren nur eigene Ressourcen.
- Bietet einen Reparaturknopf für bereits installierte lokale Frontend-Karten.
- Unterstützt ältere Home-Assistant-Versionen ohne lovelace/info per API-Fallback, soweit deren Ressourcen-API verfügbar ist.
- Bei YAML-verwalteten Ressourcen wird ein sicherer Fehler angezeigt.


## Upgrade

1. Feature-Zweig prüfen und in main übernehmen.
2. In Home Assistant den App-Store neu laden, HACS Erweiterungsmanager aktualisieren und App neu starten.
3. Bereits installierte Energy Flow Card über „Fehlende Ressourcen reparieren“ nachregistrieren.
4. Ressourcenliste in Einstellungen → Dashboards kontrollieren und Dashboard hart neu laden.

Tests mit simulierten Home-Assistant-Clients ersetzen keine realen Upgrade-/Versionsprüfungen. Ältere Home-Assistant-Versionen werden bestmöglich unterstützt, soweit die Lovelace-Ressourcen-WebSocket-API vorhanden ist.
