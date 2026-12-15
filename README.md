<div align="center">

<img src="assets/icons/128x128/org.mainuan.grubeditor.png" width="96" alt="Ícone do Mainuan GRUB Editor">

# Mainuan GRUB Editor

Editor gráfico da configuração do GRUB: inicialização, entradas do menu, temas, fundo, cores e fontes.

[![CI](https://github.com/mainuan/mainuan-grub-editor/actions/workflows/ci.yml/badge.svg)](https://github.com/mainuan/mainuan-grub-editor/actions/workflows/ci.yml)
![Versão](https://img.shields.io/badge/versão-2.0.3-0fb5c4)
[![Licença](https://img.shields.io/github/license/mainuan/mainuan-grub-editor)](LICENSE)
![Plataforma](https://img.shields.io/badge/Kubuntu%2026.04%20%7C%20Plasma%206.6-0079c1)

</div>

---

<p align="center"><img src="assets/screenshots/grub-editor.png" width="760" alt="Editor GRUB Mainuan, aba Configuração geral"></p>

Advanced graphical editor for GRUB2 configuration, compatible with XFCE, Plasma and GNOME.

*Editor gráfico avanzado para la configuración de GRUB2, compatible con XFCE, Plasma y GNOME.*

## 📝 Description

A GTK3 graphical interface to configure and customize the GRUB2 bootloader: entries, themes, fonts, backgrounds, advanced parameters and more, with complete internationalization support.

## ✨ Features

- 🗂️ Visual editing of GRUB2 configuration
- 🎨 Theme and background management and installation
- 🔤 Custom font conversion and installation
- 📝 Custom boot entry management
- ⚙️ Advanced kernel parameter configuration

### 🚀 Recent Updates (v2.0.3)
- **New icon**: round icon in the Mainuan logo colours, with a GRUB boot menu.
- **SYSTEM GRUB**: the Main tab detects the GRUB of your system and shows it first, with its real image, followed by GRUB MAINUAN 1 and GRUB MAINUAN 2. Choosing SYSTEM GRUB always brings your system GRUB back.
- **Real preview in Appearance**: the preview shows the image of the GRUB in use (theme, background image or standard GRUB with your boot entries).

### 🚀 Updates in v2.0.2
- **Hierarchical Submenus**: Full support for selecting kernels in submenus.
- **Submenu Toggle**: Option to enable/disable GRUB submenus (`GRUB_DISABLE_SUBMENU`).
- **Background Sync**: Automatic silent `update-grub` on startup.
- **UI Optimizations**: Compact layouts and improved path selection.
- **Localization**: Updated translations for all 8 supported languages.
- 💾 Automatic backup and restore
- 🌍 Complete internationalization (8 languages)
- 🖥️ Compatible with XFCE, Plasma and GNOME
- 🌊 **Full support for Wayland and X11**
- ⌨️ Keyboard shortcuts for all actions

## 🛠️ Requirements

- Python 3.8+
- GTK 3.0
- GRUB 2.x installed
- Dependencies: PyGObject, pycairo, python-xlib, polib, python-dbus, Pillow

## Instalação

O Mainuan GRUB Editor já vem instalado na ISO do Mainuan Linux.

Em outro sistema Kubuntu/Ubuntu 26.04, baixe o `.deb` e o `SHA256SUMS` da
[última release](https://github.com/mainuan/mainuan-grub-editor/releases/latest),
confira e instale:

```bash
sha256sum --check --ignore-missing SHA256SUMS
sudo apt install ./mainuan-grub-editor_2.0.3_all.deb
```

O `apt` instala as dependências (`python3-gi`, `gir1.2-gtk-3.0`,
`grub2-common`, `pkexec`, `unzip`).

## Uso

Abra **Mainuan GRUB Editor** no menu de aplicativos (categoria Sistema/Configurações) ou execute:

```bash
mainuan-grub-editor
```

O programa não tem opções de linha de comando; tudo é feito pela interface
(`man mainuan-grub-editor`). A senha de administrador é pedida pelo `pkexec`.

| Arquivo | Uso |
|---|---|
| `/etc/default/grub` | configuração principal alterada pelo programa |
| `/etc/grub.d/40_custom` | entradas personalizadas |
| `/boot/grub/themes/` | temas instalados |
| `/boot/grub/fonts/` | fontes convertidas |

Se a interface não acompanhar o tema da sessão, force-o por variável de ambiente:

```bash
MAINUAN_THEME_TYPE=dark mainuan-grub-editor   # dark ou light
GTK_THEME=Breeze-Dark mainuan-grub-editor
```

## Informações técnicas

| Item | Valor |
|---|---|
| Linguagem | Python 3 |
| Toolkit | GTK 3 (PyGObject) |
| Base | Kubuntu 26.04 LTS, KDE Plasma 6.6 |
| Pacote | `mainuan-grub-editor`, `Architecture: all` |
| Dependências | `python3-gi`, `gir1.2-gtk-3.0`, `grub2-common`, `pkexec`, `unzip` |
| Privilégios | root via `pkexec` |
| Arquitetura do sistema | amd64 |
| ID do aplicativo | `org.mainuan.grubeditor` (`.desktop` e metainfo AppStream) |

## Compilação e testes

O pacote é gerado a partir de `debian/` (debhelper 13) num Kubuntu/Ubuntu 26.04:

```bash
git clone https://github.com/mainuan/mainuan-grub-editor.git
cd mainuan-grub-editor
sudo apt build-dep ./
dpkg-buildpackage -us -uc -b      # gera ../mainuan-grub-editor_<versão>_all.deb
```

A versão vem de `debian/changelog`. O `debian/rules` executa os testes
(`python3 -m unittest discover -s tests -v`) durante o build. Antes dele, o CI
executa:

```bash
po/i18n.sh check-pot     # o POT está em dia com o código
po/i18n.sh validate      # catálogos válidos e marcadores preservados
bash -n packaging/mainuan-grub-editor packaging/build-data.sh po/i18n.sh
```

e confere a sintaxe de todos os arquivos `.py`.

O workflow [`CI`](.github/workflows/ci.yml) usa o pipeline Debian comum da
organização: build num contêiner Ubuntu 26.04 fixado por digest, `lintian`,
`SHA256SUMS`, instalação num Ubuntu 26.04 limpo, teste de fumaça (valida o
`.desktop` e o metainfo e abre o aplicativo instalado sob Xvfb, em português e
em inglês), reinstalação, remoção e expurgo. A release só é publicada por uma
tag `v*` e nunca substitui uma existente.

## Traduções

A interface, o `.desktop` e o metainfo AppStream usam gettext (domínio
`mainuan-grub-editor`, textos-fonte em inglês) e estão disponíveis em 33
idiomas: ar, bn, cs, da, de, el, es, fa, fi, fr, he, hi, hu, id, it, ja, ko,
nb, nl, pl, pt, pt_BR, ro, ru, sv, sw, th, tr, uk, ur, vi, zh_CN e zh_TW.

Os catálogos ficam em `locale/<idioma>/LC_MESSAGES/`. Como atualizar, validar
e acrescentar idiomas: [docs/i18n/README.md](docs/i18n/README.md).

## Contribuição

Relate problemas em [Issues](https://github.com/mainuan/mainuan-grub-editor/issues)
e envie mudanças por pull request para `main`. Todo PR passa pelo
[CI](https://github.com/mainuan/mainuan-grub-editor/actions/workflows/ci.yml),
que precisa estar verde. Registre mudanças visíveis no
[CHANGELOG.md](CHANGELOG.md) e em `debian/changelog`.

## Créditos

- David Caixinha ([@tugatechlabDC](https://github.com/tugatechlabDC)): desenvolvedor e mantenedor do pacote (`debian/control`).
- Daigo ([@daigoasuka](https://github.com/daigoasuka)): versão original publicada neste repositório.
- Rafael Ruscher ([@ruscher](https://github.com/ruscher)): internacionalização, empacotamento Debian, CI e correções.

Origem: derivado do **Soplos GRUB Editor**, de Sergi Perich, Conceito e tradução.

## Licença

[GPL-3.0-or-later](LICENSE).

## 🌊 Wayland Compatibility

The application is **fully compatible with Wayland** and works perfectly on:

- **Plasma 6 + Wayland** (Mainuan Linux)
- **GNOME + Wayland**
- **Sway** and other Wayland compositors
- **X11** (all traditional environments)

### Wayland Specific Features:
- ✅ Automatic window protocol detection
- ✅ Automatic theme application (including dark theme on Plasma 6)
- ✅ Correct scaling on HiDPI monitors
- ✅ Native integration with the compositor

### Theme Troubleshooting:

If the application is not using the correct theme:

```bash
# Force dark theme
GTK_THEME=Adwaita:dark mainuan-grub-editor

# Force light theme
GTK_THEME=Adwaita mainuan-grub-editor

# For Plasma with Breeze theme
GTK_THEME=Breeze-Dark mainuan-grub-editor
```

## 🖥️ Main Features

- **Main**: SYSTEM GRUB (detected and restorable), GRUB MAINUAN 1 and GRUB MAINUAN 2 with previews
- **General**: Timeout, default entry, resolution, kernel parameters, OS detection
- **Appearance**: Themes, fonts, colors, backgrounds, with a preview of the GRUB in use
- **Entries**: Add, edit and manage custom boot entries
- **Security**: Automatic backups before applying changes
- **Validation**: Syntax and structure verification before saving

## 🌐 Supported Languages

- 🇪🇸 Spanish
- 🇺🇸 English
- 🇵🇹 Portuguese
- 🇧🇷 Portuguese (Brazil)
- 🇫🇷 French
- 🇩🇪 German
- 🇮🇹 Italian
- 🇷🇴 Romanian
- 🇷🇺 Russian

## 📄 License

This project is licensed under [GPL-3.0+](https://www.gnu.org/licenses/gpl-3.0.html).

## 👥 Developers

Developed by David Caixinha

## 🆕 New in version 2.0.3 (December 15, 2026)
- **New application icon**: round, in the colours and shape of the Mainuan logo, with a GRUB boot menu on a screen (PNG 16–512 px and SVG).
- **SYSTEM GRUB** in the Main tab: the current GRUB of the system (its theme, background image or the standard GRUB) is detected and shown first, followed by GRUB MAINUAN 1 and GRUB MAINUAN 2.
- Before a Mainuan theme is applied, the system GRUB is saved in `/var/backups/mainuan-grub-editor/system-grub` (theme-related keys of `/etc/default/grub`, `custom.cfg`, enabled theme scripts and a preview). Choosing **SYSTEM GRUB** and pressing **Apply** puts it back and runs `update-grub`. Boot menu timeout and detection of other systems are kept.
- **Appearance tab**: the preview now shows the real image of the GRUB in use, with your boot entries, and names it under the preview.

## 🆕 New in version 2.0.2-8 (August 1, 2026)

- **Added**: "Default Boot Mode" selector with three explicit choices: fixed entry, last installed kernel, or last booted kernel.
- **Added**: The boot entry selector is greyed out unless "Fixed entry" is chosen.
- **Fixed**: Applying changes in General settings no longer pins the boot entry to the current kernel, which prevented newly installed kernels from ever being booted.

