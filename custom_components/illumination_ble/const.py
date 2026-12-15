DOMAIN = "illumination_ble"
CONF_DEVICES = "devices"
CONF_DASHBOARD = "create_dashboard"
CONF_DASHBOARD_NAME = "dashboard_name"
LEGACY_EFFECTS = {
    "Kombinacja": 1,
    "Falowe": 2,
    "Sekwencyjne": 3,
    "Powolne świecenie": 4,
    "Błyskanie": 5,
    "Powolne gaszenie": 6,
    "Miganie": 7,
    "Stałe": 8,
}
EFFECTS = dict(zip(("combination", "waves", "sequential", "slow_glow", "chasing", "slow_fade", "twinkle", "steady"), range(1, 9), strict=True))
EFFECT_ALIASES = EFFECTS | LEGACY_EFFECTS
SPEEDS = {"0.5×": 1, "1×": 2, "2×": 3}
DASHBOARD_PATH = "illumination-lights"
