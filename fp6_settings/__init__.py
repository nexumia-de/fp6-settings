"""FP6 Settings: device settings of a Fairphone 6 under Phosh that the
stock settings apps do not offer."""

try:
    from fp6_settings.config import APP_ID
except ImportError:  # run from the source tree, config.py is not built
    APP_ID = "de.nexumia.Fp6Settings"
VERSION = "0.1.0"
NAME = "FP6 Settings"
REPO = "nexumia-de/fp6-settings"
REPO_URL = f"https://github.com/{REPO}"
# Voluntary support for development (phosh-toolkit docs/support.md).
SUPPORT_URL = "https://liberapay.com/suitably"
# Set to any value: recorded state instead of the phone's
# (docs/architecture.md, demo mode).
DEMO_ENV = "FP6_SETTINGS_DEMO"
