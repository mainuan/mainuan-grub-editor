"""
System GRUB detection, snapshot, preview and restore for Mainuan Grub Editor.

* detect_live(gm)         -> what GRUB really shows now (grub.cfg first, then
                             /etc/default/grub): theme, background image, colours.
* take_snapshot(gm)       -> before a Mainuan theme is applied, the system GRUB
                             (theme-related keys, custom.cfg, enabled theme
                             scripts and a rendered preview) is saved in
                             /var/backups/mainuan-grub-editor/system-grub.
* system_grub_info(gm)    -> the system GRUB to show in the Main tab: the live
                             one, or the saved one while a Mainuan theme is active.
* restore_system_grub(gm) -> puts the system GRUB back (does NOT run update-grub).
* render_preview(info, entries) -> PIL image that imitates the GRUB screen,
                             using the real background image / theme.
"""

import io
import json
import os
import re
import time

from core.i18n_manager import _
from utils.logger import log_info, log_warning, log_error

SNAPSHOT_DIR = "/var/backups/mainuan-grub-editor/system-grub"
STATE_FILE = os.path.join(SNAPSHOT_DIR, "state.json")
PREVIEW_FILE = os.path.join(SNAPSHOT_DIR, "system_preview.png")
CUSTOM_CFG_COPY = os.path.join(SNAPSHOT_DIR, "custom.cfg")
DEFAULT_GRUB_COPY = os.path.join(SNAPSHOT_DIR, "default-grub")

MAINUAN_PREFIX = "mainuan-"

# Keys of /etc/default/grub that decide how GRUB looks. They are the ones the
# Mainuan themes change, so they are the ones saved and put back.
LOOK_KEYS = [
    'GRUB_THEME', 'GRUB_BACKGROUND', 'GRUB_COLOR_NORMAL', 'GRUB_COLOR_HIGHLIGHT',
    'GRUB_FONT', 'GRUB_TERMINAL', 'GRUB_TERMINAL_OUTPUT', 'GRUB_GFXMODE',
    'GRUB_GFXPAYLOAD_LINUX',
]

# Default images used by 05_debian_theme (desktop-base) when nothing is set.
DEBIAN_THEME_IMAGES = [
    "/usr/share/desktop-base/active-theme/grub/grub-16x9.png",
    "/usr/share/desktop-base/active-theme/grub/grub-4x3.png",
    "/usr/share/images/desktop-base/desktop-grub.png",
]

GRUB_COLORS = {
    'black': (0, 0, 0), 'blue': (0, 0, 170), 'green': (0, 170, 0),
    'cyan': (0, 170, 170), 'red': (170, 0, 0), 'magenta': (170, 0, 170),
    'brown': (170, 85, 0), 'light-gray': (170, 170, 170), 'light-grey': (170, 170, 170),
    'dark-gray': (85, 85, 85), 'dark-grey': (85, 85, 85), 'light-blue': (85, 85, 255),
    'light-green': (85, 255, 85), 'light-cyan': (85, 255, 255), 'light-red': (255, 85, 85),
    'light-magenta': (255, 85, 255), 'yellow': (255, 255, 85), 'white': (255, 255, 255),
}


# ---------------------------------------------------------------- helpers
def is_mainuan_theme(path_or_name: str) -> bool:
    if not path_or_name:
        return False
    if '/' in path_or_name:
        path_or_name = os.path.basename(os.path.dirname(path_or_name.rstrip('/')))
    return path_or_name.startswith(MAINUAN_PREFIX)


def os_name() -> str:
    try:
        with open('/etc/os-release', encoding='utf-8') as f:
            data = dict(l.rstrip('\n').split('=', 1) for l in f if '=' in l)
        return (data.get('PRETTY_NAME') or data.get('NAME') or 'Linux').strip('"')
    except Exception:
        return 'Linux'


def _read(path: str) -> str:
    try:
        with open(path, 'r', encoding='utf-8', errors='replace') as f:
            return f.read()
    except Exception:
        return ''


def _resolve_grub_path(gm, p: str) -> str:
    """Turn a path written in grub.cfg into a real path on this system."""
    if not p:
        return ''
    p = p.strip().strip('"').strip("'")
    p = re.sub(r'^\$\{?prefix\}?', gm.grub_dir, p)
    p = re.sub(r'^\([^)]*\)', '', p)          # ($root) / (hd0,gpt2)
    for cand in (p, '/boot' + p if not p.startswith('/boot') else p):
        if cand and os.path.exists(cand):
            return cand
    return p if os.path.exists(p) else ''


def _theme_scripts(gm, only_executable=True):
    """/etc/grub.d scripts that draw their own theme or background."""
    names = []
    try:
        for name in sorted(os.listdir(gm.GRUB_D_DIR)):
            path = os.path.join(gm.GRUB_D_DIR, name)
            low = name.lower()
            if not os.path.isfile(path) or name.endswith(('.bak', '.mainuan-bak', '~')):
                continue
            if re.match(r'^0[1-9]_', low) and ('theme' in low or 'background' in low or 'splash' in low):
                if not only_executable or os.access(path, os.X_OK):
                    names.append(name)
    except Exception:
        pass
    return names


def _write_root(gm, path: str, data: bytes) -> bool:
    """Write a file that may need root."""
    import tempfile
    try:
        if os.geteuid() == 0:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'wb') as f:
                f.write(data)
            return True
        with tempfile.NamedTemporaryFile(delete=False) as tmp:
            tmp.write(data)
            tmp_path = tmp.name
        gm._run_root(['mkdir', '-p', os.path.dirname(path)])
        ok = gm._run_root(['cp', tmp_path, path]).returncode == 0
        os.unlink(tmp_path)
        return ok
    except Exception as e:
        log_error(_("Could not write {}: {}").format(path, e))
        return False


# -------------------------------------------------------------- detection
def _colors_from(text: str, info: dict):
    for key in ('menu_color_normal', 'menu_color_highlight', 'color_normal', 'color_highlight'):
        found = re.findall(r'^\s*set\s+%s=["\']?([\w-]+/[\w-]+)' % key, text, re.M)
        if found:
            info[key] = found[-1]


def detect_live(gm) -> dict:
    """What GRUB shows now. grub.cfg is what really boots, so it comes first."""
    cfg = gm.read_config()
    grub_cfg = _read(f"{gm.grub_dir}/grub.cfg")
    info = {
        'kind': 'plain', 'theme_txt': '', 'theme_name': '', 'background': '',
        'source': '', 'os': os_name(),
        'distributor': cfg.get('GRUB_DISTRIBUTOR', ''),
    }

    themes = re.findall(r'^\s*set\s+theme=(\S+)', grub_cfg, re.M)
    bgs = re.findall(r'^\s*background_image\s+(?:-m\s+\S+\s+)?(\S+)', grub_cfg, re.M)

    theme = _resolve_grub_path(gm, themes[-1]) if themes else ''
    if not theme and cfg.get('GRUB_THEME') and os.path.isfile(cfg['GRUB_THEME']):
        theme = cfg['GRUB_THEME']
        info['source'] = 'config'
    if theme:
        info.update(kind='theme', theme_txt=theme,
                    theme_name=os.path.basename(os.path.dirname(theme)),
                    source=info['source'] or 'grub.cfg')
        bg = theme_background(theme)
        info['background'] = bg
    else:
        bg = _resolve_grub_path(gm, bgs[-1]) if bgs else ''
        if bg:
            info['source'] = 'grub.cfg'
        elif cfg.get('GRUB_BACKGROUND') and os.path.isfile(cfg['GRUB_BACKGROUND']):
            bg = cfg['GRUB_BACKGROUND']
            info['source'] = 'config'
        else:
            for ext in ('png', 'jpg', 'jpeg', 'tga'):
                cache = f"{gm.grub_dir}/.background_cache.{ext}"
                if os.path.isfile(cache):
                    bg = cache
                    info['source'] = 'cache'
                    break
        if bg:
            info.update(kind='background', background=bg)

    _colors_from(grub_cfg, info)
    _colors_from(_read(f"{gm.grub_dir}/custom.cfg"), info)
    if cfg.get('GRUB_COLOR_NORMAL'):
        info.setdefault('color_normal', cfg['GRUB_COLOR_NORMAL'])
    if cfg.get('GRUB_COLOR_HIGHLIGHT'):
        info.setdefault('color_highlight', cfg['GRUB_COLOR_HIGHLIGHT'])
    return info


def estimated_system_info(gm) -> dict:
    """
    A Mainuan theme is active but no snapshot exists (it was applied by a
    version older than 2.0.3). Guess the system GRUB from what is installed.
    """
    info = {'kind': 'plain', 'theme_txt': '', 'theme_name': '', 'background': '',
            'source': 'estimated', 'os': os_name(),
            'distributor': gm.read_config().get('GRUB_DISTRIBUTOR', '')}
    if any(n.startswith('05_debian_theme') for n in _theme_scripts(gm, only_executable=False)):
        for img in DEBIAN_THEME_IMAGES:
            if os.path.isfile(img):
                info.update(kind='background', background=img)
                break
    return info


def theme_background(theme_txt: str) -> str:
    text = _read(theme_txt)
    m = re.search(r'^\s*desktop-image\s*:\s*"([^"]+)"', text, re.M)
    base = os.path.dirname(theme_txt)
    cands = [m.group(1)] if m else []
    cands += ['background.png', 'background.jpg', 'background.jpeg', 'preview.png']
    for c in cands:
        p = c if c.startswith('/') else os.path.join(base, c)
        if os.path.isfile(p):
            return p
    return ''


# --------------------------------------------------------------- snapshot
def load_snapshot():
    try:
        with open(STATE_FILE, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return None


def take_snapshot(gm, entries=None) -> bool:
    """
    Save the system GRUB. Only done while no Mainuan theme is active, so the
    snapshot always holds the distribution's own GRUB (or the user's one).
    """
    cfg = gm.read_config()
    if is_mainuan_theme(cfg.get('GRUB_THEME', '')):
        return False
    info = detect_live(gm)
    if is_mainuan_theme(info.get('theme_txt', '')):
        # grub.cfg still loads a Mainuan theme (update-grub never ran after a
        # restore) - the config is what the system wants.
        info = estimated_system_info(gm)
    custom = f"{gm.grub_dir}/custom.cfg"
    state = {
        'version': 1,
        'created': int(time.time()),
        'os': os_name(),
        'keys': {k: cfg.get(k) for k in LOOK_KEYS},
        'custom_cfg_exists': os.path.isfile(custom),
        'theme_scripts': _theme_scripts(gm),
        'info': info,
    }
    ok = _write_root(gm, STATE_FILE, json.dumps(state, indent=2).encode('utf-8'))
    if os.path.isfile(custom):
        try:
            with open(custom, 'rb') as f:
                _write_root(gm, CUSTOM_CFG_COPY, f.read())
        except Exception:
            pass
    try:
        with open(gm.GRUB_DEFAULT_PATH, 'rb') as f:
            _write_root(gm, DEFAULT_GRUB_COPY, f.read())
    except Exception:
        pass
    # The background may be a cache file that is deleted when the theme
    # scripts are disabled, so the preview is rendered and kept now.
    try:
        img = render_preview(info, entries if entries is not None else _entries(gm))
        buf = io.BytesIO()
        img.save(buf, 'PNG')
        _write_root(gm, PREVIEW_FILE, buf.getvalue())
    except Exception as e:
        log_warning(_("Could not render the system GRUB preview: {}").format(e))
    if ok:
        log_info(_("System GRUB saved in {}").format(SNAPSHOT_DIR))
    return ok


def system_grub_info(gm) -> dict:
    """The system GRUB for the Main tab, plus where it came from."""
    cfg = gm.read_config()
    if not is_mainuan_theme(cfg.get('GRUB_THEME', '')):
        info = detect_live(gm)
        if not is_mainuan_theme(info.get('theme_txt', '')):
            info['origin'] = 'live'
            return info
    snap = load_snapshot()
    if snap and snap.get('info'):
        info = dict(snap['info'])
        info['origin'] = 'snapshot'
        info['saved_preview'] = PREVIEW_FILE if os.path.isfile(PREVIEW_FILE) else ''
        return info
    info = estimated_system_info(gm)
    info['origin'] = 'estimated'
    return info


def describe(info: dict) -> str:
    """One or two translated lines describing a detected GRUB."""
    name = info.get('os') or 'Linux'
    if info.get('kind') == 'theme':
        tname = info.get('theme_name') or os.path.basename(info.get('theme_txt', ''))
        if is_mainuan_theme(tname):
            tname = 'GRUB ' + tname.upper().replace('-', ' ')
        line = _("Theme: {}").format(tname)
    elif info.get('kind') == 'background':
        line = _("Background image: {}").format(os.path.basename(info.get('background', '')))
    else:
        line = _("Standard GRUB, no theme")
    return "%s · %s" % (name, line)


# ---------------------------------------------------------------- restore
def restore_system_grub(gm) -> bool:
    """
    Put the system GRUB back. Menu visibility (timeout) and detection of other
    systems are left as they are. Does NOT run update-grub.
    """
    snap = load_snapshot()
    if snap:
        keys = {k: (v or '') for k, v in (snap.get('keys') or {}).items()}
        scripts = snap.get('theme_scripts') or []
        custom_existed = snap.get('custom_cfg_exists', False)
    else:
        log_warning(_("No saved system GRUB found; restoring the distribution defaults."))
        keys = {k: '' for k in ('GRUB_THEME', 'GRUB_BACKGROUND', 'GRUB_COLOR_NORMAL',
                                 'GRUB_COLOR_HIGHLIGHT', 'GRUB_FONT')}
        scripts = _theme_scripts(gm, only_executable=False)
        custom_existed = None

    if not gm.save_config(keys):
        return False

    custom = f"{gm.grub_dir}/custom.cfg"
    if custom_existed is True and os.path.isfile(CUSTOM_CFG_COPY):
        with open(CUSTOM_CFG_COPY, 'rb') as f:
            _write_root(gm, custom, f.read())
    elif custom_existed is False and os.path.exists(custom):
        gm._run_root(['rm', '-f', custom])
    elif custom_existed is None and os.path.exists(custom):
        text = _read(custom)
        if 'Mainuan GRUB Editor' in text and 'set color' not in text:
            gm._run_root(['rm', '-f', custom])

    for name in scripts:
        path = os.path.join(gm.GRUB_D_DIR, name)
        if os.path.isfile(path):
            gm._run_root(['chmod', '+x', path])
            log_info(_("Set {script} active={active}").format(script=name, active=True))

    gm._restore_dropins()

    if not gm._shell_ok(gm.GRUB_DEFAULT_PATH):
        gm.last_error = _("Invalid shell syntax in {}").format(gm.GRUB_DEFAULT_PATH)
        return False
    return True


def verify_system_restored(gm):
    """(ok, reason). ok when grub.cfg no longer loads a Mainuan theme."""
    text = _read(f"{gm.grub_dir}/grub.cfg")
    if not text:
        try:
            text = gm._run_root(['cat', f"{gm.grub_dir}/grub.cfg"]).stdout
        except Exception:
            text = ''
    if not text:
        return False, 'nocfg'
    themes = re.findall(r'^\s*set\s+theme=(\S+)', text, re.M)
    if any(is_mainuan_theme(t) for t in themes):
        return False, 'stillmainuan'
    return True, ''


# ---------------------------------------------------------------- preview
def _entries(gm):
    titles = []
    try:
        for e in gm.get_menu_entries():
            if not e.get('enabled', True):
                continue
            top = (e.get('display_name') or e.get('name') or '').split(' > ')[0].strip()
            if top and top not in titles:
                titles.append(top)
    except Exception:
        pass
    return titles[:7]


def menu_titles(gm):
    return _entries(gm)


def _font(size, bold=False):
    from PIL import ImageFont
    names = ['DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf',
             'DejaVuSansMono.ttf', 'NotoSans-Regular.ttf', 'Ubuntu-R.ttf']
    dirs = ['/usr/share/fonts/truetype/dejavu', '/usr/share/fonts/dejavu',
            '/usr/share/fonts/truetype/noto', '/usr/share/fonts/truetype/ubuntu']
    for d in dirs:
        for n in names:
            p = os.path.join(d, n)
            if os.path.isfile(p):
                try:
                    return ImageFont.truetype(p, size)
                except Exception:
                    pass
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _color_pair(value, default):
    fg, bg = (value or default).split('/') if '/' in (value or default) else default.split('/')
    return GRUB_COLORS.get(fg, (255, 255, 255)), GRUB_COLORS.get(bg, (0, 0, 0)), bg


def _hex(value, default):
    m = re.match(r'#?([0-9a-fA-F]{6})', (value or '').strip().strip('"'))
    if m:
        h = m.group(1)
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    return GRUB_COLORS.get((value or '').strip().strip('"'), default)


def _dim(value, total, default):
    """Theme dimension: '30%', '200', '50%-120'."""
    if not value:
        return default
    v = value.strip().strip('"')
    m = re.match(r'^(-?\d+(?:\.\d+)?)%\s*([+-]\s*\d+)?$', v)
    if m:
        return int(total * float(m.group(1)) / 100 + (int(m.group(2).replace(' ', '')) if m.group(2) else 0))
    m = re.match(r'^-?\d+$', v)
    return int(v) if m else default


def _parse_theme(theme_txt):
    text = _read(theme_txt)
    glob = dict(re.findall(r'^\s*([\w-]+)\s*:\s*"?([^"\n]*)"?', text, re.M))
    menu = {}
    m = re.search(r'\+\s*boot_menu\s*\{(.*?)\}', text, re.S)
    if m:
        menu = dict((k, v.strip().strip('"')) for k, v in
                    re.findall(r'([\w-]+)\s*=\s*("[^"]*"|[^\s]+)', m.group(1)))
    return glob, menu


def _cover(img, w, h):
    from PIL import Image
    iw, ih = img.size
    s = max(w / iw, h / ih)
    img = img.resize((max(1, int(iw * s)), max(1, int(ih * s))), Image.LANCZOS)
    x, y = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((x, y, x + w, y + h))


def render_preview(info: dict, entries=None, size=(640, 360)):
    """Imitate the GRUB screen described by info. Returns a PIL RGB image."""
    from PIL import Image, ImageDraw
    W, H = size
    entries = list(entries or [])
    if not entries:
        name = (info.get('distributor') or info.get('os') or 'Linux').split(' ')[0]
        entries = [name, _("Advanced options for {}").format(name), _("UEFI Firmware Settings")]

    kind = info.get('kind', 'plain')
    glob, menu = ({}, {})
    if kind == 'theme' and info.get('theme_txt'):
        glob, menu = _parse_theme(info['theme_txt'])

    # Background
    base_color = _hex(glob.get('desktop-color'), (0, 0, 0))
    img = Image.new('RGB', (W, H), base_color)
    bg = info.get('background') or ''
    if bg and os.path.isfile(bg):
        try:
            img = _cover(Image.open(bg).convert('RGB'), W, H)
        except Exception as e:
            log_warning(_("Could not load preview {path}: {err}").format(path=bg, err=e))
    draw = ImageDraw.Draw(img, 'RGBA')

    if kind == 'theme':
        # Approximation of a gfxmenu theme: boot_menu geometry and colours.
        sx, sy = W / 1024.0, H / 576.0
        left = _dim(menu.get('left'), W, int(W * 0.15))
        top = _dim(menu.get('top'), H, int(H * 0.30))
        width = _dim(menu.get('width'), W, int(W * 0.70))
        height = _dim(menu.get('height'), H, int(H * 0.45))
        item_h = max(14, int(_dim(menu.get('item_height'), 576, 30) * sy))
        spacing = max(2, int(_dim(menu.get('item_spacing'), 576, 6) * sy))
        item_col = _hex(menu.get('item_color'), (220, 220, 220))
        sel_col = _hex(menu.get('selected_item_color'), (255, 255, 255))
        f = _font(max(10, int(item_h * 0.55)))
        title = glob.get('title-text', '')
        if title:
            tf = _font(max(12, int(18 * sy)), bold=True)
            tw = draw.textlength(title, font=tf)
            draw.text(((W - tw) / 2, int(H * 0.08)), title, font=tf,
                      fill=_hex(glob.get('title-color'), (255, 255, 255)))
        y = top
        for i, t in enumerate(entries):
            if y + item_h > top + height:
                break
            if i == 0:
                draw.rounded_rectangle([left, y, left + width, y + item_h], radius=int(item_h / 3),
                                       fill=(255, 255, 255, 46), outline=(255, 255, 255, 90))
            draw.text((left + int(10 * sx), y + (item_h - f.size) / 2 - 1), t, font=f,
                      fill=sel_col if i == 0 else item_col)
            y += item_h + spacing
        return img

    # Standard (text-mode look) GRUB menu, optionally over a background image
    n_fg, n_bg, n_bg_name = _color_pair(info.get('menu_color_normal') or info.get('color_normal'),
                                        'white/black')
    h_fg, h_bg, _hb = _color_pair(info.get('menu_color_highlight') or info.get('color_highlight'),
                                  'black/light-gray')
    if not (bg and os.path.isfile(bg)):
        draw.rectangle([0, 0, W, H], fill=_color_pair(info.get('color_normal'), 'white/black')[1])
    f = _font(int(H * 0.034))
    head = _font(int(H * 0.036))
    header = "GNU GRUB  " + _("version") + " 2.12"
    tw = draw.textlength(header, font=head)
    draw.text(((W - tw) / 2, int(H * 0.04)), header, font=head, fill=(255, 255, 255))
    bx0, by0, bx1, by1 = int(W * 0.04), int(H * 0.13), int(W * 0.96), int(H * 0.70)
    if n_bg_name != 'black' or not bg:
        draw.rectangle([bx0, by0, bx1, by1], fill=n_bg + (255 if not bg else 0,))
    draw.rectangle([bx0, by0, bx1, by1], outline=n_fg, width=1)
    line_h = int(H * 0.052)
    y = by0 + 6
    for i, t in enumerate(entries):
        if y + line_h > by1:
            break
        if i == 0:
            draw.rectangle([bx0 + 3, y, bx1 - 3, y + line_h - 2], fill=h_bg)
        draw.text((bx0 + 10, y + 2), ('*' if i == 0 else ' ') + t, font=f,
                  fill=h_fg if i == 0 else n_fg)
        y += line_h
    small = _font(int(H * 0.028))
    help_text = [_("Use the ↑ and ↓ keys to select which entry is highlighted."),
                 _("Press enter to boot the selected OS, 'e' to edit the commands")]
    yy = by1 + int(H * 0.04)
    for line in help_text:
        tw = draw.textlength(line, font=small)
        draw.text(((W - tw) / 2, yy), line, font=small, fill=(255, 255, 255))
        yy += int(H * 0.045)
    return img


def to_pixbuf(img, width, height):
    """PIL image -> GdkPixbuf scaled to fit width x height."""
    from PIL import Image
    import gi
    gi.require_version('GdkPixbuf', '2.0')
    from gi.repository import GdkPixbuf
    im = img.copy()
    im.thumbnail((width, height), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, 'PNG')
    loader = GdkPixbuf.PixbufLoader.new_with_type('png')
    loader.write(buf.getvalue())
    loader.close()
    return loader.get_pixbuf()


def preview_pixbuf(gm, info, width, height):
    """Pixbuf for a detected GRUB (saved preview first, when there is one)."""
    from PIL import Image
    saved = info.get('saved_preview')
    if saved and os.path.isfile(saved):
        try:
            return to_pixbuf(Image.open(saved).convert('RGB'), width, height)
        except Exception:
            pass
    return to_pixbuf(render_preview(info, _entries(gm)), width, height)
