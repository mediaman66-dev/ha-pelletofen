"""Konstanten der Pelletofen-Integration."""
from __future__ import annotations

DOMAIN = "pelletofen"

# Konfigurationsschluessel
CONF_HOST = "host"               # lokale IP des Ofenmoduls (z. B. 192.168.2.113)
CONF_SERIAL = "serial"           # Modul-Seriennummer (z. B. 5ccf7f49d971)
CONF_EMAIL = "email"             # Zugang Hersteller-Portal
CONF_PASSWORD = "password"       # Zugang Hersteller-Portal
CONF_PORTAL = "portal"           # Basis-URL des Hersteller-Servers
CONF_SCAN_INTERVAL = "scan_interval"

# Standardwerte
DEFAULT_PORTAL = "http://wifi.smartelectronic.eu:3000"
DEFAULT_SCAN_INTERVAL = 120      # Sekunden
MIN_TEMP = 10
MAX_TEMP = 30

# Betriebscode (op_mode) -> Klartext
OP_MODE_MAP = {
    -1: "Nicht lesbar",
    0: "Handbetrieb",
    1: "Start",
    2: "Erste Pelletzufuhr",
    3: "Zündung",
    4: "Aufwärmen",
    5: "Heizbetrieb",
    6: "Automatische Reinigung",
    7: "Pausiert",
    8: "Reinigung beim Stoppen",
    9: "Stoppt",
    10: "Leerlauf",
    11: "Zeitschaltbetrieb",
    12: "ECO",
    13: "Reinigung",
    14: "Blockiert",
    15: "Testbetrieb",
}

# op_mode-Werte, bei denen der Ofen als "heizt/laeuft" gilt (fuer die Klima-Entitaet)
RUNNING_OP_MODES = {1, 2, 3, 4, 5, 6, 11, 12, 13}
