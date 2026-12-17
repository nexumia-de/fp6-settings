"""The dialog that picks a saved Wi-Fi network to trust: one row per
network; tapping a row closes the dialog and trusts that network."""

from gi.repository import Adw, Gtk


class TrustDialog(Adw.AlertDialog):
    def __init__(self, networks, current, on_choose):
        """`networks` in the order shown, `current` marked "Connected";
        on_choose(network) runs for the tapped row."""
        super().__init__(
            heading="Trust Network",
            body="Choose a saved Wi-Fi network",
        )
        self.add_response("cancel", "Cancel")
        self.set_close_response("cancel")
        self._on_choose = on_choose
        # Rows by the UUID of their network.
        self.rows = {}
        networks_list = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        networks_list.add_css_class("boxed-list")
        for network in networks:
            row = Adw.ActionRow(
                title=network.name,
                subtitle="Connected" if network == current else "",
                activatable=True,
                use_markup=False,
            )
            row.add_prefix(Gtk.Image(icon_name="network-wireless-symbolic"))
            row.connect("activated", lambda _, network=network: self._choose(network))
            networks_list.append(row)
            self.rows[network.uuid] = row
        # Many saved networks scroll inside the dialog, which stays on
        # a 720 px screen.
        scrolled = Gtk.ScrolledWindow(
            child=networks_list,
            hscrollbar_policy=Gtk.PolicyType.NEVER,
            propagate_natural_height=True,
            max_content_height=320,
        )
        self.set_extra_child(scrolled)

    def _choose(self, network):
        self.close()
        self._on_choose(network)
