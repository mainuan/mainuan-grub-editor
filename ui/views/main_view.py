"""
Main ("Principal") view for Mainuan Grub Editor.

Shows the GRUB of the system (detected, with its real image) followed by the
two GRUB themes shipped with the application (GRUB MAINUAN 1 and GRUB
MAINUAN 2). Applying a Mainuan theme installs it into /boot/grub/themes, sets
it as GRUB_THEME and runs update-grub straight away. Choosing SYSTEM GRUB
always brings back the system's own GRUB (saved before the first Mainuan
theme was applied).
"""

import threading
from pathlib import Path

import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, GLib, GdkPixbuf

from core.i18n_manager import _
from core import system_grub
from utils.logger import log_error, log_info

ASSETS_DIR = Path(__file__).resolve().parent.parent.parent / 'assets'
THEMES_SRC = ASSETS_DIR / 'grub-themes'

PREVIEW_WIDTH = 256
PREVIEW_HEIGHT = 144

SYSTEM_ID = 'system'


# (folder name, display name, description). The display names are brand
# names and are intentionally not translated.
THEMES = [
    ('mainuan-1', 'GRUB MAINUAN 1',
     "Dark grey style with a rounded menu, blue scrollbar and the Mainuan logo."),
    ('mainuan-2', 'GRUB MAINUAN 2',
     "Dark style with a blue curved background and a large Mainuan logo."),
]


class MainView(Gtk.Box):
    """Main tab: choose and apply the default GRUB theme."""

    def __init__(self, parent_window):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.parent_window = parent_window
        self.grub_manager = parent_window.grub_manager

        self._radios = {}          # theme id -> Gtk.RadioButton
        self._active_labels = {}   # theme id -> Gtk.Label ("currently active")
        self._desc_labels = {}     # theme id -> Gtk.Label (description)
        self._images = {}          # theme id -> Gtk.Image (preview)
        self._busy = False
        self._pulse_id = None

        self._create_ui()
        self._load_data()

    # ------------------------------------------------------------------ UI
    def _create_ui(self):
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.pack_start(scrolled, True, True, 0)

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=15)
        content.set_margin_start(20)
        content.set_margin_end(20)
        content.set_margin_top(20)
        content.set_margin_bottom(20)
        scrolled.add(content)

        title = Gtk.Label()
        title.set_markup("<b>%s</b>" % GLib.markup_escape_text(_("Choose the GRUB to use")))
        title.set_halign(Gtk.Align.START)
        content.pack_start(title, False, False, 0)

        subtitle = Gtk.Label(label=_("The first option is the GRUB of your system. Choose it at any time to go back to it, or choose one of the two Mainuan themes, then press Apply."))
        subtitle.set_halign(Gtk.Align.START)
        subtitle.set_line_wrap(True)
        subtitle.get_style_context().add_class('dim-label')
        content.pack_start(subtitle, False, False, 0)

        cards = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
        cards.set_homogeneous(True)
        content.pack_start(cards, False, False, 0)

        # 1st: the GRUB of the system, then the two Mainuan themes
        card, radio = self._create_card(SYSTEM_ID, _("SYSTEM GRUB"), "", None)
        self._radios[SYSTEM_ID] = radio
        self.system_desc_label = self._desc_labels[SYSTEM_ID]
        cards.pack_start(card, True, True, 0)

        group_leader = radio
        for theme_id, name, desc in THEMES:
            card, radio = self._create_card(theme_id, name, desc, group_leader)
            self._radios[theme_id] = radio
            cards.pack_start(card, True, True, 0)

        # Bottom row: Apply button
        bottom = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.status_label = Gtk.Label(label="")
        self.status_label.set_halign(Gtk.Align.START)
        self.status_label.set_line_wrap(True)
        self.status_label.get_style_context().add_class('dim-label')
        bottom.pack_start(self.status_label, True, True, 0)

        self.apply_button = Gtk.Button(label=_("Apply"))
        self.apply_button.get_style_context().add_class('suggested-action')
        self.apply_button.set_size_request(140, -1)
        self.apply_button.connect('clicked', self._on_apply_clicked)
        bottom.pack_end(self.apply_button, False, False, 0)
        content.pack_start(bottom, False, False, 0)

    def _create_card(self, theme_id, name, desc, group_leader):
        frame = Gtk.Frame()
        frame.get_style_context().add_class('mainuan-card')

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.set_margin_start(12)
        box.set_margin_end(12)
        box.set_margin_top(10)
        box.set_margin_bottom(12)
        frame.add(box)

        radio = Gtk.RadioButton.new_with_label_from_widget(group_leader, name)
        radio.get_child().set_markup("<b>%s</b>" % GLib.markup_escape_text(name))
        box.pack_start(radio, False, False, 0)

        image = Gtk.Image()
        image.set_size_request(PREVIEW_WIDTH, PREVIEW_HEIGHT)
        self._images[theme_id] = image
        if theme_id != SYSTEM_ID:
            self._load_preview(image, theme_id)
        # Clicking the preview also selects the theme
        event_box = Gtk.EventBox()
        event_box.add(image)
        event_box.connect('button-press-event',
                          lambda _w, _e, r=radio: r.set_active(True))
        box.pack_start(event_box, False, False, 0)

        desc_label = Gtk.Label(label=_(desc) if desc else "")
        desc_label.set_halign(Gtk.Align.START)
        desc_label.set_xalign(0)
        desc_label.set_line_wrap(True)
        desc_label.set_max_width_chars(34)
        desc_label.get_style_context().add_class('dim-label')
        box.pack_start(desc_label, False, False, 0)
        self._desc_labels[theme_id] = desc_label

        active_label = Gtk.Label(label="")
        active_label.set_halign(Gtk.Align.START)
        box.pack_start(active_label, False, False, 0)
        self._active_labels[theme_id] = active_label

        return frame, radio

    def _load_preview(self, image, theme_id):
        path = THEMES_SRC / 'previews' / f'{theme_id}.png'
        try:
            pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(
                str(path), PREVIEW_WIDTH, PREVIEW_HEIGHT, True)
            image.set_from_pixbuf(pixbuf)
        except Exception as e:
            log_error(_("Could not load preview {path}: {err}").format(path=path, err=e))
            image.set_from_icon_name('image-missing', Gtk.IconSize.DIALOG)

    # ---------------------------------------------------------------- data
    def _load_system_card(self):
        """Detect the GRUB of the system and show its real image."""
        try:
            info = system_grub.system_grub_info(self.grub_manager)
        except Exception as e:
            log_error(_("Error: {}").format(e))
            info = {'kind': 'plain', 'origin': 'estimated', 'os': system_grub.os_name()}
        text = system_grub.describe(info)
        origin = info.get('origin')
        if origin == 'snapshot':
            text += "\n" + _("Saved before the Mainuan theme was applied.")
        elif origin == 'estimated':
            text += "\n" + _("Estimated: the original GRUB was not saved by an older version.")
        self.system_desc_label.set_text(text)
        try:
            pixbuf = system_grub.preview_pixbuf(self.grub_manager, info,
                                                PREVIEW_WIDTH, PREVIEW_HEIGHT)
            self._images[SYSTEM_ID].set_from_pixbuf(pixbuf)
        except Exception as e:
            log_error(_("Could not render the system GRUB preview: {}").format(e))
            self._images[SYSTEM_ID].set_from_icon_name('image-missing', Gtk.IconSize.DIALOG)

    def _load_data(self):
        """Mark the GRUB currently in use and pre-select it."""
        self._load_system_card()
        try:
            active = self.grub_manager.get_active_theme_name()
        except Exception as e:
            log_error(_("Error reading GRUB config: {}").format(e))
            active = ''
        known = [t[0] for t in THEMES]
        if active not in known:
            active = SYSTEM_ID

        for theme_id, label in self._active_labels.items():
            if theme_id == active:
                label.set_markup("<small>\u25cf %s</small>" %
                                 GLib.markup_escape_text(_("Currently active")))
            else:
                label.set_text("")

        self._radios[active].set_active(True)

    def _selected_theme(self):
        for theme_id, radio in self._radios.items():
            if radio.get_active():
                return theme_id
        return None

    # --------------------------------------------------------------- apply
    def _on_apply_clicked(self, _button):
        if self._busy:
            return
        theme_id = self._selected_theme()
        if not theme_id:
            return
        if theme_id == SYSTEM_ID:
            return self._apply_system()
        name = dict((t[0], t[1]) for t in THEMES)[theme_id]
        src_dir = str(THEMES_SRC / theme_id)

        self._set_busy(True)
        self.parent_window.show_progress(_("Applying theme {}...").format(name))
        self._pulse_id = GLib.timeout_add(150, self._pulse)

        thread = threading.Thread(target=self._apply_worker,
                                  args=(theme_id, name, src_dir), daemon=True)
        thread.start()

    def _apply_worker(self, theme_id, name, src_dir):
        stage = 'theme'
        ok = False
        info = {'reason': '', 'os': [], 'os_prober': True}
        try:
            if self.grub_manager.apply_bundled_theme(src_dir, theme_id):
                stage = 'update'
                GLib.idle_add(self.parent_window.progress_label.set_text,
                              _("Updating GRUB..."))
                ok = self.grub_manager.update_grub()
                if ok:
                    # update-grub returns 0 even when the theme was skipped,
                    # so check the generated grub.cfg really loads it.
                    stage = 'verify'
                    verified, reason = self.grub_manager.verify_theme_applied(theme_id)
                    info['reason'] = reason
                    info['os'] = self.grub_manager.detected_other_os()
                    info['os_prober'] = self.grub_manager.has_os_prober()
                    info['os_prober_failed'] = self.grub_manager.os_prober_failed
                    info['removed_empty'] = self.grub_manager.removed_empty_entries
                    info['error'] = self.grub_manager.last_error
                    ok = verified
        except Exception as e:
            log_error(_("Error applying theme: {err}").format(err=e))
            ok = False
        GLib.idle_add(self._apply_done, theme_id, name, ok, stage, info)

    # ------------------------------------------------------- system GRUB
    def _apply_system(self):
        name = _("SYSTEM GRUB")
        active = ''
        try:
            active = self.grub_manager.get_active_theme_name()
        except Exception:
            pass
        if not system_grub.is_mainuan_theme(active):
            self._show_message(Gtk.MessageType.INFO, name,
                               _("The system GRUB is already in use."))
            return
        self._set_busy(True)
        self.parent_window.show_progress(_("Restoring the system GRUB..."))
        self._pulse_id = GLib.timeout_add(150, self._pulse)
        threading.Thread(target=self._system_worker, args=(name,), daemon=True).start()

    def _system_worker(self, name):
        stage = 'theme'
        ok = False
        info = {'reason': ''}
        try:
            if self.grub_manager.restore_system_grub():
                stage = 'update'
                GLib.idle_add(self.parent_window.progress_label.set_text,
                              _("Updating GRUB..."))
                ok = self.grub_manager.update_grub()
                if ok:
                    stage = 'verify'
                    ok, info['reason'] = self.grub_manager.verify_system_restored()
                    info['os'] = self.grub_manager.detected_other_os()
                    info['os_prober'] = self.grub_manager.has_os_prober()
                    info['os_prober_failed'] = self.grub_manager.os_prober_failed
                    info['removed_empty'] = self.grub_manager.removed_empty_entries
                    info['error'] = self.grub_manager.last_error
        except Exception as e:
            log_error(_("Error restoring the system GRUB: {}").format(e))
            ok = False
        GLib.idle_add(self._apply_done, SYSTEM_ID, name, ok, stage, info)

    def _pulse(self):
        if not self._busy:
            return False
        try:
            self.parent_window.progress_bar.pulse()
        except Exception:
            pass
        return True

    def _apply_done(self, theme_id, name, ok, stage, info=None):
        info = info or {}
        self._busy = False
        self._pulse_id = None
        self.parent_window.hide_progress()
        self._set_busy(False)

        if ok:
            log_info(_("Theme {} applied").format(name))
            self._load_data()
            self._refresh_other_views()
            if theme_id == SYSTEM_ID:
                self.status_label.set_text(_("The system GRUB is in use again."))
                text = _("The system GRUB was restored and GRUB was updated.")
            else:
                self.status_label.set_text(_("{} is now the active GRUB theme.").format(name))
                text = _("{} was applied and GRUB was updated.").format(name)
            found = info.get('os') or []
            if info.get('removed_empty'):
                text += "\n\n" + _("{} empty custom boot entry was removed from /etc/grub.d/40_custom because it made GRUB fail.").format(info['removed_empty'])
            if info.get('os_prober_failed'):
                text += "\n\n" + _("The theme was applied, but detection of other systems was turned off because os-prober generated an invalid entry:") + "\n" + (info.get('error') or '')[-500:]
            elif found:
                text += "\n\n" + _("Other systems detected:") + "\n" + "\n".join(
                    "\u2022 " + n for n in found)
            elif not info.get('os_prober', True):
                text += "\n\n" + _("os-prober is not installed, so other systems cannot be detected. Install it with: sudo apt install os-prober")
            self._show_message(Gtk.MessageType.INFO, _("Success"), text)
        else:
            if theme_id == SYSTEM_ID and stage == 'theme':
                detail = _("Failed to restore the system GRUB. Check logs for details.")
            elif theme_id == SYSTEM_ID and stage == 'verify':
                detail = _("update-grub finished, but grub.cfg still loads a Mainuan theme.")
            elif stage == 'theme':
                detail = _("Failed to apply the theme. Check logs for details.")
            elif stage == 'verify':
                reasons = {
                    'overridden': _("update-grub finished, but grub.cfg still loads a different theme. Another file overrides GRUB_THEME."),
                    'noterminal': _("update-grub finished, but the graphical terminal is not enabled in grub.cfg, so the theme cannot be drawn."),
                    'nothemefound': _("update-grub finished, but grub.cfg does not load the theme (GRUB could not read it)."),
                    'nocfg': _("Could not read grub.cfg to confirm the theme."),
                }
                detail = reasons.get(info.get('reason'), reasons['nothemefound'])
            elif theme_id == SYSTEM_ID:
                detail = _("The system GRUB settings were restored but update-grub failed. Check logs for details.")
                tail = (getattr(self.grub_manager, 'last_error', '') or '').strip()
                if tail:
                    detail += "\n\n" + tail[-700:]
            else:
                detail = _("The theme was applied but update-grub failed. Check logs for details.")
                tail = (getattr(self.grub_manager, 'last_error', '') or '').strip()
                if tail:
                    detail += "\n\n" + tail[-700:]
            self.status_label.set_text("")
            self._show_message(Gtk.MessageType.ERROR, _("Error"), detail)
        return False

    def _refresh_other_views(self):
        """Keep the Appearance tab in sync with the new GRUB_THEME."""
        try:
            view = getattr(self.parent_window, 'appearance_view', None)
            if view is not None and hasattr(view, '_load_data'):
                view._load_data()
        except Exception as e:
            log_error(_("Error: {}").format(e))

    def _set_busy(self, busy):
        self._busy = busy
        self.apply_button.set_sensitive(not busy)
        for radio in self._radios.values():
            radio.set_sensitive(not busy)

    def _show_message(self, message_type, title, text):
        dialog = Gtk.MessageDialog(
            transient_for=self.parent_window,
            flags=0,
            message_type=message_type,
            buttons=Gtk.ButtonsType.OK,
            text=title,
        )
        dialog.format_secondary_text(text)
        dialog.run()
        dialog.destroy()
