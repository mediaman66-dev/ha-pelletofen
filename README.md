# Pelletofen (Vittoria / Smart Electronics) – Home-Assistant-Integration

Custom Integration für Pelletöfen mit WLAN-Modul von **Smart Electronics**
(z. B. Vittoria 8). Liest die Ofenwerte lokal aus dem Modul und steuert den Ofen
über das Hersteller-Portal. Einrichtung komplett über die Oberfläche (Config
Flow) – keine YAML-Konfiguration nötig.

> ⚠️ **Hinweis:** Inoffizielle Integration, nicht vom Hersteller. Die Steuerung
> nutzt den (per Reverse Engineering ermittelten) Zugang des Hersteller-Servers
> und kann brechen, wenn der Hersteller seine Schnittstelle ändert. Nutzung auf
> eigene Verantwortung – ein Heizgerät.

## Funktionen

- **Thermostat-Entität** (`climate.pelletofen`): Solltemperatur stellen,
  Ofen starten/stoppen (Heizen/Aus).
- **Sensoren:** Raumtemperatur, Solltemperatur, Leistungsstufe, Lüfter,
  Betriebscode, Meldecode und **Zustand** (Betriebscode als Klartext).
- Alle Entitäten unter einem Gerät „Pelletofen" gebündelt.

## Wie es funktioniert

- **Lesen:** zyklischer Abruf von `http://<Modul-IP>/log`; aus der Seite wird
  der JSON-Block mit den Ofenwerten gelesen (Standard: alle 120 s).
- **Steuern:** Login am Hersteller-Portal (`/api/login` → Token), dann Kommando
  per WebSocket (Socket.IO v2 / Engine.IO v3). Den Signatur-Schlüssel, den der
  Ofen verlangt, setzt der Server.
- Nur `aiohttp` (in Home Assistant enthalten) – keine zusätzlichen Pakete.

> 🔒 **Transportverschlüsselung:** Der Hersteller-Server ist nur über `http`
> (Port 3000) erreichbar; eine TLS-Variante ist nicht bekannt. E-Mail, Passwort
> und Token laufen daher unverschlüsselt. Die Integration leitet das WebSocket-
> Schema aus der Portal-Adresse ab – trägt man ein `https`-Portal ein, wird
> automatisch `wss` genutzt, sobald der Hersteller das anbietet.

## Installation über HACS / Marketplace

1. In Home Assistant **HACS** bzw. den **Marketplace** öffnen und nach
   **„Pelletofen"** suchen.
2. „Pelletofen" installieren, Home Assistant neu starten.
3. **Einstellungen → Geräte & Dienste → Integration hinzufügen → „Pelletofen"**.

### Alternativ: benutzerdefiniertes Repository
Falls die Integration (noch) nicht im Katalog erscheint:

1. HACS → oben rechts **⋮ → Benutzerdefinierte Repositories**.
2. Dieses GitHub-Repo eintragen, Typ **Integration**.
3. Dann wie oben installieren.

### Manuell (ohne HACS)
Ordner `custom_components/pelletofen/` nach `/config/custom_components/`
kopieren und Home Assistant neu starten.

## Einrichtung

Im Dialog eintragen:

| Feld | Beispiel | Bedeutung |
|---|---|---|
| IP des Ofenmoduls | `192.168.2.113` | lokale Adresse im WLAN |
| Seriennummer | `5ccf7f49d971` | steht auf/ im Modul |
| E-Mail / Passwort | – | Zugang zum Hersteller-Portal |
| Portal-Adresse | `http://wifi.smartelectronic.eu:3000` | normalerweise unverändert |
| Abfrageintervall | `120` | Sekunden |

## Betriebscodes

`0` Handbetrieb · `1` Start · `2` Erste Pelletzufuhr · `3` Zündung ·
`4` Aufwärmen · `5` Heizbetrieb · `6` Automatische Reinigung · `7` Pausiert ·
`8` Reinigung beim Stoppen · `9` Stoppt · `10` Leerlauf · `11` Zeitschaltbetrieb ·
`12` ECO · `13` Reinigung · `14` Blockiert · `15` Testbetrieb · `-1` Nicht lesbar

## Validierung (GitHub Actions)

Der Workflow `.github/workflows/validate.yaml` prüft bei jedem Push automatisch:

- **hassfest** – Home Assistants eigene Integrations-Prüfung (manifest u. a.).
- **HACS Action** – prüft, ob das Repo HACS-konform ist.

## Status

`0.1.3`.

- **Lesen (Sensoren + Zustand):** entspricht der erprobten Scrape-Lösung des
  `/log`-Endpunkts.
- **Steuern (Start/Stopp, Solltemperatur über das Hersteller-Portal):** an echter
  Hardware getestet (**Vittoria 8**): „Start" löst Zündung/Hochlauf aus, „Stopp"
  fährt den Ofen sauber herunter, die gesetzte Solltemperatur wird übernommen –
  keine Auffälligkeiten.

## Lizenz

MIT – Copyright © 2026 mediaman66-dev, siehe `LICENSE`.
