import cairo, math, sys
S = 1024
def rrect(cr, x, y, w, h, r):
    cr.new_sub_path()
    cr.arc(x+w-r, y+r, r, -math.pi/2, 0); cr.arc(x+w-r, y+h-r, r, 0, math.pi/2)
    cr.arc(x+r, y+h-r, r, math.pi/2, math.pi); cr.arc(x+r, y+r, r, math.pi, 3*math.pi/2)
    cr.close_path()
def hexc(h, a=1):
    h=h.lstrip('#'); return (int(h[0:2],16)/255, int(h[2:4],16)/255, int(h[4:6],16)/255, a)
def m_glyph(cr, cx, cy, h, lw):
    # Mainuan-like bold M: two legs joined by a rounded valley
    w = h*1.05
    x0, x1 = cx-w/2, cx+w/2
    top, bot = cy-h/2, cy+h/2
    cr.set_line_width(lw); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_join(cairo.LINE_JOIN_ROUND)
    cr.move_to(x0, bot); cr.line_to(x0, top+lw*0.2)
    cr.line_to(cx, cy+h*0.12)
    cr.line_to(x1, top+lw*0.2); cr.line_to(x1, bot)
    cr.stroke()

out=sys.argv[1]
surf = cairo.SVGSurface(out, S, S) if out.endswith('.svg') else cairo.ImageSurface(cairo.FORMAT_ARGB32, S, S)
cr = cairo.Context(surf)
# --- round teal badge (Mainuan logo colours) ---
cx = cy = S/2; R = 488
g = cairo.LinearGradient(160, 60, 820, 980)
g.add_color_stop_rgba(0, *hexc('#14D6DF')); g.add_color_stop_rgba(0.55, *hexc('#08BAC6')); g.add_color_stop_rgba(1, *hexc('#01858F'))
cr.arc(cx, cy, R, 0, 2*math.pi); cr.set_source(g); cr.fill()
# soft top highlight
hl = cairo.RadialGradient(360, 250, 20, 360, 250, 520)
hl.add_color_stop_rgba(0, 1, 1, 1, 0.16); hl.add_color_stop_rgba(1, 1, 1, 1, 0)
cr.arc(cx, cy, R, 0, 2*math.pi); cr.set_source(hl); cr.fill()

# --- monitor (white like the logo's M) ---
mx, my, mw, mh = 196, 238, 632, 452
# drop shadow
for i in range(14):
    a = 0.018
    rrect(cr, mx-2+i*0.5, my+18+i*1.2, mw+4-i, mh+10, 64); cr.set_source_rgba(0, 0.25, 0.28, a); cr.fill()
rrect(cr, mx, my, mw, mh, 60); cr.set_source_rgba(1, 1, 1, 1); cr.fill()
# stand
cr.move_to(452, mh+my-2); cr.line_to(572, mh+my-2); cr.line_to(592, 772); cr.line_to(432, 772); cr.close_path()
cr.set_source_rgba(1, 1, 1, 1); cr.fill()
rrect(cr, 352, 760, 320, 44, 22); cr.fill()
# screen
sx, sy, sw, sh = mx+30, my+30, mw-60, mh-60
rrect(cr, sx, sy, sw, sh, 32); cr.set_source_rgba(*hexc('#1C2833')); cr.fill()

# --- GRUB boot menu on the screen ---
# title bar ("GNU GRUB")
rrect(cr, sx+sw/2-110, sy+34, 220, 22, 11); cr.set_source_rgba(*hexc('#7E8B96')); cr.fill()
rows_x, row_w, row_h = sx+36, sw-72, 74
ys = [sy+86, sy+86+row_h+16, sy+86+2*(row_h+16)]
# selected row (teal highlight with the Mainuan M)
rrect(cr, rows_x, ys[0], row_w, row_h, 20)
sg = cairo.LinearGradient(rows_x, 0, rows_x+row_w, 0)
sg.add_color_stop_rgba(0, *hexc('#14D6DF')); sg.add_color_stop_rgba(1, *hexc('#08AEB9'))
cr.set_source(sg); cr.fill()
cr.set_source_rgba(1, 1, 1, 1)
m_glyph(cr, rows_x+52, ys[0]+row_h/2, 34, 11)
rrect(cr, rows_x+104, ys[0]+row_h/2-11, 250, 22, 11); cr.fill()
# chevron on the right of the selected row
cr.set_line_width(10); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_join(cairo.LINE_JOIN_ROUND)
ex = rows_x+row_w-40; ey = ys[0]+row_h/2
cr.move_to(ex-10, ey-16); cr.line_to(ex+6, ey); cr.line_to(ex-10, ey+16); cr.stroke()
# other rows
for y, wbar in ((ys[1], 300), (ys[2], 220)):
    rrect(cr, rows_x, y, row_w, row_h, 20); cr.set_source_rgba(*hexc('#2A3947')); cr.fill()
    cr.set_source_rgba(*hexc('#5E6E7C'))
    cr.arc(rows_x+52, y+row_h/2, 14, 0, 2*math.pi); cr.fill()
    rrect(cr, rows_x+104, y+row_h/2-11, wbar, 22, 11); cr.fill()

surf.write_to_png(out) if not out.endswith('.svg') else surf.finish()
