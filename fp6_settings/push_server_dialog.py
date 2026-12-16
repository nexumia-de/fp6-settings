"""The dialog that changes the push server: an address field and the
suggested servers, which fill it in."""

from gi.repository import Adw, Gtk

from fp6_settings import push


class ServerDialog(Adw.AlertDialog):
    def __init__(self, url, on_change):
        """`url` is filled in; on_change(text) runs for "Change"."""
        super().__init__(
            heading="Push Server",
            body="An ntfy server. Apps using push get new addresses from it; "
            "apps that need it renew their registration.",
        )
        self.add_response("cancel", "Cancel")
        self.add_response("change", "Change")
        self.set_response_appearance("change", Adw.ResponseAppearance.SUGGESTED)
        self.set_default_response("change")
        self.set_close_response("cancel")

        servers = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        servers.add_css_class("boxed-list")
        self.entry = Adw.EntryRow(title="Server Address", text=url or "")
        self.entry.set_input_purpose(Gtk.InputPurpose.URL)
        self.entry.connect("changed", lambda _: self._check())
        self.entry.connect("entry-activated", lambda _: self._activate())
        servers.append(self.entry)
        for preset, title, note in push.PRESETS:
            row = Adw.ActionRow(title=title, subtitle=note, activatable=True, use_markup=False)
            row.connect("activated", lambda _, preset=preset: self.entry.set_text(preset))
            servers.append(row)
        self.set_extra_child(servers)
        self._check()
        self.connect("response", lambda _, response: response == "change" and self._change())
        self._on_change = on_change

    def _check(self):
        self.set_response_enabled("change", push.normalize(self.entry.get_text()) is not None)

    def _activate(self):
        if self.get_response_enabled("change"):
            self.close()
            self._change()

    def _change(self):
        self._on_change(self.entry.get_text())
