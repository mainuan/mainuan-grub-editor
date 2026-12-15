# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.0.3] - 2026-12-15

### ✨ Added
- **SYSTEM GRUB** option in the Main tab, shown first and followed by GRUB MAINUAN 1 and GRUB MAINUAN 2. The current GRUB of the system is detected from `grub.cfg` (and `/etc/default/grub` / `/etc/default/grub.d`): its theme, background image or the standard GRUB, with a preview drawn from the real image and the real boot entries.
- Before a Mainuan theme is applied, the system GRUB is saved in `/var/backups/mainuan-grub-editor/system-grub` (`state.json`, `custom.cfg`, a copy of `/etc/default/grub` and `system_preview.png`). The snapshot is only taken while no Mainuan theme is active, so switching between MAINUAN 1 and MAINUAN 2 never overwrites it.
- Choosing **SYSTEM GRUB** and pressing **Apply** restores the theme-related keys (`GRUB_THEME`, `GRUB_BACKGROUND`, colours, font, terminal and graphics mode), `custom.cfg`, the distribution theme scripts in `/etc/grub.d` and the `/etc/default/grub.d` snippets, runs `update-grub` and checks that `grub.cfg` no longer loads a Mainuan theme. Menu timeout and detection of other systems are left as they are.
- If a Mainuan theme was applied by an older version (no snapshot), the system GRUB is estimated and restored with the distribution defaults; the card says so.
- New strings translated into all 9 languages (pt, pt_BR, es, en, fr, de, it, ro, ru).

### 🎨 Changed
- New application icon: round, in the colours and shape of the Mainuan logo, with a GRUB boot menu (the selected entry carries the Mainuan "M"). Shipped as PNG 16–512 px and as a scalable SVG.
- Appearance tab: the preview shows the real image of the GRUB in use (theme background and menu layout, `GRUB_BACKGROUND`, the background in `grub.cfg` or the desktop-base image, or the standard text GRUB with its colours) instead of a "missing image" icon, and a line under it names the current GRUB. Selecting another theme in the list draws it from its `theme.txt`.
- Package version aligned with the application version (2.0.3).

### 🐛 Fixed
- `custom.cfg` and the installed theme list now use the detected GRUB directory (`/boot/grub` or `/boot/grub2`) instead of a fixed `/boot/grub`.
- `setup.py` had a stray `},` that made it a syntax error.

## [2.0.2-16] - 2026-11-06

### 🐛 Fixed
- Root cause of the persistent `40_custom` syntax error: the editor left its own backup (`40_custom.mainuan-bak`) inside `/etc/grub.d`, and `grub-mkconfig` executes every executable file in that directory, so the backup of the file with the empty entry was run as if it were a real script. Backups are now kept in `/var/backups/mainuan-grub-editor` (never in `/etc/grub.d`), and any stray `*.mainuan-bak` left by earlier versions is moved there automatically before `update-grub` runs.

## [2.0.2-15] - 2026-11-06

### 🐛 Fixed
- Empty custom entries in `/etc/grub.d/40_custom` are now removed *before* running `update-grub` (and, as a second try, by title if the pattern did not match), instead of only after a failure.
- The repairs now run in a loop, each at most once, and the error shown is always the one from the last attempt, so a second problem is no longer hidden behind the first.

## [2.0.2-14] - 2026-11-06

### 🐛 Fixed
- `update-grub` failed with a syntax error in `/etc/grub.d/40_custom`: the "Add entry" template (`menuentry 'My custom entry' { }`) had been saved unchanged, and GRUB rejects an empty entry, so no `grub.cfg` was generated at all. Empty entries are now refused when saving, and an existing one is removed automatically (backup `40_custom.mainuan-bak`) before retrying, so the chosen theme is applied.

## [2.0.2-13] - 2026-11-06

### 🐛 Fixed
- `update-grub` aborted with "Syntax errors are detected in generated GRUB config file" once detection of other systems was enabled. The editor now finds the `/etc/grub.d` script (and line) that produced the invalid output and shows it. When it is `30_os-prober`, detection of other systems is turned off and `update-grub` is retried, so the theme is still applied.

## [2.0.2-12] - 2026-11-06

### 🐛 Fixed
- `update-grub` failed after applying a theme (Main and Appearance tabs). Disabling overrides in `/etc/default/grub.d/*.cfg` by commenting lines could leave invalid shell (e.g. an empty `if` block) and break `grub-mkconfig`. Lines are now replaced by a no-op, every file is syntax-checked, and unsafe ones are skipped.
- If `update-grub` fails, the files changed by the editor are restored from their `.mainuan-bak` backups and it is retried once.
- `/etc/default/grub` is syntax-checked before running `update-grub`; non-UTF-8 output from os-prober no longer aborts the update.
- Only `0X_*theme/background/splash*` scripts are disabled, instead of any script containing those words.
- The real `update-grub` error output is now shown in the error dialog.

## [2.0.2-11] - 2026-11-06

### ✨ Added
- New **Portuguese (Brazil)** translation (`pt_BR`). It is selected automatically when the system locale is `pt_BR` (also when listed first in `LANGUAGE`, e.g. `pt_BR:pt:en`); other Portuguese locales keep using European Portuguese (`pt`).

## [2.0.2-10] - 2026-11-06

### 🐛 Fixed
- Applying GRUB MAINUAN 1/2 reported success but the theme did not show after rebooting. `update-grub` exits 0 even when it skips the theme, so the result was never checked. Apply now reads the generated `grub.cfg` and reports the real reason if the theme is not loaded.
- Snippets in `/etc/default/grub.d/*.cfg` (sourced after `/etc/default/grub`) and extra `/etc/grub.d/*theme*` scripts could override the chosen theme; they are now neutralised (backup kept as `*.mainuan-bak`).
- Non-graphical terminal, hidden menu and zero timeout, which prevent any theme from being seen, are corrected on Apply.
- Other systems are now detected: `GRUB_DISABLE_OS_PROBER=false` is written explicitly (Debian-based GRUB disables os-prober by default), `os-prober` is now a dependency and the detected systems are listed after applying.

## [2.0.2-9] - 2026-11-05

### ✨ Added
- New first tab "Main" (Principal) with two ready-made GRUB themes: **GRUB MAINUAN 1** (Big Linux layout with the Mainuan logo) and **GRUB MAINUAN 2** (Soplos OS layout with the Mainuan logo and a blue palette).
- Each theme shows a preview. The **Apply** button installs the chosen theme in `/boot/grub/themes`, sets `GRUB_THEME`, disables the distribution theme scripts and runs `update-grub` immediately.

## [2.0.2-8] - 2026-08-01

### ✨ Added
- New "Default Boot Mode" selector in General settings, with three explicit choices: a fixed entry, the last installed kernel, or the last booted kernel. Until now GRUB's three possible behaviours could only be reached by editing `/etc/default/grub` by hand.
- The boot entry selector is greyed out unless "Fixed entry" is chosen, since in the other two modes GRUB picks the entry itself and any value shown there would be ignored.

### 🐛 Fixed
- Applying changes in General settings pinned the boot entry to the current kernel, even when the boot entry dropdown had never been touched. `GRUB_DEFAULT` was rewritten with the literal menu entry title on every save, so a newly installed kernel was never booted after a reboot. The stored value is now left untouched unless the user actually selects a different entry.

---

## [2.0.2-7] - 2026-07-29

### 🐛 Fixed
- Screen resolution was written to `/etc/default/grub` using its translated label instead of its actual value. On a German system this produced `GRUB_GFXMODE=automatisch`, which GRUB does not understand. The combo now keeps the raw value separate from the text shown to the user.
- Custom entries created with "Add entry" could not be removed: the Boot Entries tab classified them as kernel entries and refused, claiming they belonged to an installed kernel. They can now be enabled, disabled and deleted, with a confirmation prompt before removal.
- Disabled custom entries stay visible in the list instead of vanishing from the tab, so they can be re-enabled or deleted later — same behaviour memtest entries already had.
- The launcher wrapper registered the window under `com.mainuan.grubeditor` while the desktop file declares `org.mainuan.grubeditor`, so the window did not associate with its launcher in the taskbar and could show a generic icon.

---

## [2.0.2-6] - 2026-07-23

### 🐛 Fixed
- Boot entries parser no longer lists duplicate memtest entries generated by GRUB's `pc`/`efi` platform conditionals.
- Boot entry type label now correctly recognizes "Memory test" titles instead of falling back to "system".
- Fixed a broken regex that prevented the boot entry path column from ever showing a value.

### ✨ Added
- Memtest entries in the Boot Entries tab can now be disabled (commented out) or permanently removed (binary deleted from `/boot`) for real, instead of only updating the on-screen list.
- Disabled memtest entries stay visible (dimmed) in the list so they can be re-enabled or deleted later.
- Boot Entries tab now shows the real kernel/binary path loaded by each entry.
- "Add entry" now writes a real custom `menuentry` block to `/etc/grub.d/40_custom` instead of doing nothing.

### 🔧 Changed
- Recovery-mode and other-OS entries are no longer listed in the Boot Entries tab, since they're already managed as a category in "General settings" — avoids a second, redundant control for the same GRUB switch.
- Kernel/OS entries in the Boot Entries tab now show a specific explanation instead of a generic "not supported" message.

---

## [2.0.2-5] - 2026-07-07

### 🔧 Changed
- Build dependency `python3-all` replaced with `python3`.

---

## [2.0.2-4] - 2026-05-22

### 📚 Documentation
- Aligned Tyson legacy 1.x release timeline to correct July 2025 timestamps.
- Cleaned up obsolete metadata tags in metainfo.xml.

---

## [2.0.2-3] - 2026-05-18

### 📚 Documentation
- **Historical correction (Tyron legacy):** The August 2025 package mislabelled as `1.0.4` is now correctly documented as `1.0.9`. The original Tyron `1.0.4` from the May 2025 sequence has also been restored to the changelog (its `.deb` was overwritten and lost when the packaging error reused the version number).

---

## [2.0.2-2] - 2026-04-30

### 💄 Changed
- Simplified the footer UI text to match the modern Mainuan standard layout (`XFCE · X11`).

---

## [2.0.2-1] - 2026-03-21

### ✨ Added
- **F1 — About dialog**: Press F1 to open the About dialog with version, author, license and website.
- **GNOME menu About**: Application menu About action now opens the actual dialog.
- **Ctrl+Shift+Tab**: Keyboard shortcut to navigate to the previous tab.

### 🐛 Fixed
- Notebook tab labels no longer appear orange in inactive tabs — removed `color: inherit` rule that incorrectly propagated the active tab color to all labels.
- Icon files renamed from `com.mainuan` to `org.mainuan` for naming consistency.
- Duplicate `GTK_THEME` environment variable entry in the pkexec launcher eliminated.
- Wrong i18n domain default (`mainuan-repo-selector`) corrected to `mainuan-grub-editor`.
- Inline `import subprocess` statements moved to module level in `appearance_view.py`.
- Debug `[DEBUG]` print statement removed from production code.
- Version string in `main.py` docstring and `.desktop` file updated to 2.0.2.

### 🎨 Improved
- CSS architecture refactored to `base.css` (structural styles) + `dark.css`/`light.css` (color variables only), matching the Mainuan standard used by Sys Cleaner.
- About dialog appearance standardized across XFCE, GNOME and KDE to match all other Mainuan apps.

---

## [2.0.2] - 2026-03-11

### ✨ New Features
- **Hierarchical Submenu Support** - Full parsing and display of GRUB submenus (e.g., "Advanced > Kernel").
- **Submenu Toggle** - New option in Advanced Settings to enable/disable submenus (`GRUB_DISABLE_SUBMENU`).
- **Auto-Sync on Startup** - Implementation of a silent `update-grub` on application launch for better synchronization.
- **Enhanced Path Display** - Hierarchical naming in Boot Entries list and Default Entry selection.
- **Updated Translations** - Full support for all 8 languages updated with new features.

### 🐛 Fixes
- **Selection Bug** - Fixed issue where choosing alternative kernels incorrectly defaulted to the primary one.
- **UI Visual Optimization** - Compacted Boot Entries table by removing excessive padding for a cleaner look.

## [2.0.1] - 2026-03-07

### 🐛 Fixes
- **Robust Theme Management** - Now correctly disables both `05_debian_theme` and `05_mainuan_theme` to prevent system conflicts.
- **Cache Cleanup** - Automatically removes problematic `.background_cache.*` images (like progressive JPEGs) that caused the "invalid argument" GRUB crash.
- **Smart UI Automation** - "Show boot menu" checkbox is now automatically disabled and unchecked when Timeout is set to 0.

## [2.0.0] - 2026-01-10

### 🎉 Major Release - Complete Rewrite

#### ✨ New Features
- **Complete Internationalization** - Native support for 8 languages (ES, EN, DE, FR, IT, PT, RO, RU)
- **Smart Light/Dark Theme Detection** - Automatically detects user theme (GNOME, KDE, XFCE) before privilege elevation
- **Improved Desktop Detection** - Accurate identification of Desktop Environment and Display Protocol
- **Refined UI Layout** - New compact split-view for Advanced Options and Kernel Parameters
- **GRUB Theme Installer** - Install themes from .tar.gz, .tar.xz, .tar.bz2, .zip archives
- **GRUB Theme Remover** - Remove installed themes with confirmation
- **UUID Option** - Checkbox to enable/disable GRUB_DISABLE_LINUX_UUID
- **Expanded Resolutions** - Support for 16:9, 16:10, 4:3, and legacy resolutions (up to 4K)
- **Enhanced Theme Preview** - Checks for preview.png, preview.jpg, background.png/jpg

#### 🔧 Improvements
- **Rewritten save_config** - Updates existing lines in place, handling commented lines correctly
- **Colors loaded from GRUB** - Color buttons now reflect actual GRUB_COLOR_* values
- **State Synchronization** - read_config() called after save to keep internal state in sync
- **Optimized get_config** - Only sends keys that have changed or already exist

#### 🐛 Fixes
- **Duplicate Lines Removed** - No longer adds duplicate lines to GRUB config
- **Empty Lines Handling** - Prevents accumulation of blank lines
- **Dynamic Preview** - Background preview updates correctly when typing path
- **Default Colors on Disable** - Sets white/black defaults when a theme is disabled

#### 📦 Documentation
- **Man Page Added** - docs/mainuan-grub-editor.1
- **Debian Copyright** - debian/copyright
- **Updated Metainfo** - 8 languages with v2.0.0 release notes

---

## Legacy 1.x — Prior to Unification

Before version 2.0.0, the project existed as two separate branches:

- **Tyron** (XFCE + X11): versions 1.0.0 – 1.0.9, released April–August 2025
- **Tyson** (Plasma 6 + Wayland): versions 1.0.0 – 1.0.5, released May–July 2025

Both branches were merged and unified into version 2.0.0 (January 2026).

---

### Tyron branch

#### [1.0.9] - 2025-08-03

> ⚠️ **Packaging note:** This release was published under the label `1.0.4` by mistake — the project was already at `1.0.8` in May 2025. The correct version number is `1.0.9`.

##### ✨ Added
- **Complete internationalisation:** 8 languages natively supported via `translations/strings.py` and `app_locale/`.
- **Full Tyron desktop integration:** Native integration with the Tyron window manager and taskbars.
- **Asset optimisation:** Massive optimisation of screenshots and icon assets; multi-size icon packaging (48×48, 64×64, 128×128).
- **Updated authorship:** `setup.py` updated to David Caixinha &lt;tugatechlab.contacto@gmail.com&gt;.

#### [1.0.8] - 2025-05-08

##### 🐛 Fixed
- Stability and compatibility: Internal fixes and improvements for the Tyron environment.

#### [1.0.7] - 2025-05-08

##### 🐛 Fixed
- **Application ID restored** to `com.mainuan.grubeditor`.
- **Strings module relocated** back to `translations/strings.py`.

#### [1.0.6] - 2025-05-07

##### 🐛 Fixed
- Minor UI and compatibility fixes for the Tyron build.

#### [1.0.5] - 2025-05-07

##### 🐛 Fixed
- Internal cleanup and minor corrections for the Tyron build.

#### [1.0.4] - 2025-05-07

> ⚠️ **Package lost:** The `.deb` file for this release was overwritten and is no longer available. It was destroyed when a packaging error in August 2025 reused this version number for what should have been `1.0.9`.

#### [1.0.3] - 2025-05-06

##### 🔧 Changed
- **Metainfo updated** for AppStream/DEP-11 compliance.
- **Screenshots renamed** to `screenshot1.png`, `screenshot2.png`, etc.
- Minor documentation and metadata improvements.

#### [1.0.2] - 2025-05-05

##### 🔧 Changed
- **Strings module:** UI strings extracted to `strings.py` in the project root.
- **Application ID:** Changed to `com.mainuangrubeditor`.

#### [1.0.1] - 2025-04-25

##### 🌟 Improved
- **Font conversion system:** More robust TTF/OTF → PF2 conversion pipeline.
- **Error handling:** Improved during font installation.
- **User interface:** More responsive under heavy operations.
- **Theme installation:** Optimised process.

##### 🐛 Fixed
- TTF/OTF conversion errors during font processing.
- Permission issues in `/boot/grub/fonts/`.
- UI crashes when loading large themes.
- Memory errors when processing fonts.

#### [1.0.0] - 2025-04-13

##### 🎉 Initial Tyron Release
- **Complete graphical GRUB2 editor** with intuitive GTK3 interface and organised tabs.
- **GRUB Theme management:** Install and apply themes.
- **Font conversion:** TTF/OTF → PF2 for GRUB fonts.
- **Background wallpaper** configuration.
- **Custom boot entries** management.
- **Advanced kernel configuration** (parameters, timeout, default entry, resolution).
- **Automatic OS detection.**
- **Automatic backup system** before applying changes.
- **Secure integration** with `update-grub` using minimum privileges.
- **Keyboard shortcuts** and configuration validation before applying.

---

### Tyson branch

#### [1.0.5] - 2025-07-27

##### 🌟 Improved
- **Metainfo finalized** for AppStream/DEP-11 compliance.
- **Program icons:** Added in 48×48, 64×64 and 128×128 for software center compatibility.
- **Program icon updated.**

#### [1.0.4] - 2025-07-15

##### 🌟 Improved
- **Metainfo finalized** for AppStream/DEP-11 compliance.
- **Program icons:** Added in 48×48, 64×64 and 128×128 for software center compatibility.
- Minor structure and tag improvements.

#### [1.0.3] - 2025-07-14

##### 🐛 Fixed
- **Metainfo corrections:** Final fixes to ensure full visibility in software centers.
- Validated across Plasma Discover, GNOME Software and other AppStream-compatible centers.
- Minor AppStream structure improvements.

#### [1.0.2] - 2025-06-24

##### ✨ Added
- **Dynamic translation system** with on-demand loading.
- **8 languages fully supported:** ES, EN, FR, PT, DE, IT, RU, RO.
- **Automatic language detection** based on `$LANG` with English fallback.
- **`set_language()` and `get_available_languages()`** functions for runtime language management.

##### 🐛 Fixed
- **Hardcoded strings** completely removed from all UI elements.

##### 🔧 Changed
- **New `translations/` module structure** with centralised `strings.py` and separate per-language modules in `locales/`.
- **Plasma Discover compatibility:** Package now visible via updated AppStream metainfo.

#### [1.0.1] - 2025-06-15

##### 🌟 Improved
- **Font conversion system:** More robust TTF/OTF → PF2 conversion pipeline.
- **Error handling:** Improved during font installation.
- **User interface:** More responsive under heavy operations.
- **Theme installation:** Optimised process.

##### 🐛 Fixed
- TTF/OTF conversion errors during font processing.
- Permission issues in `/boot/grub/fonts/`.
- UI crashes when loading large themes.
- Memory errors when processing fonts.

#### [1.0.0] - 2025-05-09

##### 🎉 Initial Tyson Release
- **Complete graphical GRUB2 editor** with intuitive GTK3 interface and organised tabs.
- **GRUB Theme management:** Install and apply themes.
- **Font conversion:** TTF/OTF → PF2 for GRUB fonts.
- **Background wallpaper** configuration.
- **Custom boot entries** management.
- **Advanced kernel configuration** (parameters, timeout, default entry, resolution).
- **Automatic OS detection.**
- **Automatic backup system** before applying changes.
- **Secure integration** with `update-grub` using minimum privileges.
- **Keyboard shortcuts** and configuration validation before applying.

---

## Types of Changes

- **Added** for new features
- **Changed** for changes in existing functionality
- **Deprecated** for features soon to be removed
- **Removed** for now removed features
- **Fixed** for any bug fixes
- **Security** in case of vulnerabilities

## Contribute

To report bugs or request features:
- **Issues**: https://github.com/MainuanLinux/mainuan-grub-editor/issues
- **Discussions**: https://github.com/MainuanLinux/mainuan-grub-editor/discussions
- **Email**: info@mainuanlinux.com

To contribute translations:
1. Create file `translations/locales/XX.py` (XX = language code)
2. Copy structure from `translations/locales/en.py`
3. Translate all `STRINGS`
4. Add language to `SUPPORTED_LANGUAGES` in `strings.py`
5. Submit Pull Request

## Support

- **Documentation**: https://mainuan.org/docs/mainuan-grub-editor
- **Community**: https://mainuan.org/community
- **Support**: support@mainuanlinux.com
