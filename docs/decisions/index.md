# Decision records

* [Native install instead of Flatpak](native-install.md) - The app runs host commands and pkexec, which a sandboxed app may not; it is installed with meson and uses the toolkit as a submodule.
* [Push server through the management interface](push-server-via-management.md) - The server is changed with KUnifiedPush's `setPushProvider`, never by writing its config file, so every app gets a new endpoint.
