#!/usr/bin/env python3
"""Cuadrícula milimetrada a escala real para un monitor (por defecto LG 34UC88).

Genera un PNG del tamaño exacto del panel en píxeles: abierto a pantalla completa
(macOS, resolución 3440×1440 "Predeterminada") cada píxel mide 0,2325 mm, así que
la cuadrícula es real: 1 mm, 5 mm, 1 cm y 10 cm, con el origen en el centro.

Con --camera/--distance dibuja además el campo de visión de cada lente a esa
distancia, centrado, para sacarle una foto con la cámara y compararla con LensCalc.

  python3 grid.py -o cuadricula.png
  python3 grid.py --camera xi410 --distance 0.4 -o xi410_40cm.png
  python3 grid.py --dark ...
"""
import argparse, math, os, sys
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from optris_data import CAMERAS, LG_34UC88


def font(size, bold=False):
    names = (["/System/Library/Fonts/Menlo.ttc"] +
             ["/usr/share/fonts/truetype/dejavu/DejaVuSansMono%s.ttf" % ("-Bold" if bold else "")])
    for p in names:
        if os.path.exists(p):
            return ImageFont.truetype(p, size, index=1 if (bold and p.endswith(".ttc")) else 0)
    try:
        return ImageFont.load_default(size)
    except TypeError:
        return ImageFont.load_default()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-o", "--out", default="cuadricula_LG34UC88.png")
    ap.add_argument("--px", default="%dx%d" % LG_34UC88["px"], help="resolución del panel, p. ej. 3440x1440")
    ap.add_argument("--mm", default="%gx%g" % LG_34UC88["mm"], help="área activa en mm, p. ej. 799.8x334.8")
    ap.add_argument("--dark", action="store_true", help="líneas claras sobre fondo negro")
    ap.add_argument("--camera", choices=CAMERAS, help="dibujar el FOV de las lentes de esta cámara")
    ap.add_argument("--distance", type=float, default=0.4, help="distancia cámara–pantalla en metros")
    ap.add_argument("--vertical", action="store_true", help="cámara girada 90°")
    a = ap.parse_args()

    W, H = (int(v) for v in a.px.lower().split("x"))
    MW, MH = (float(v) for v in a.mm.lower().split("x"))
    ppm_x, ppm_y = W / MW, H / MH  # píxeles por mm
    cx, cy = W / 2, H / 2
    bg, c1, c5, c10, c100, ink = (("#000000", "#262626", "#4a4a4a", "#8a8a8a", "#ffffff", "#ffffff") if a.dark else
                                  ("#ffffff", "#e3e3e3", "#b5b5b5", "#5c5c5c", "#000000", "#000000"))
    im = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(im)

    def lines(axis):
        n = int((MW if axis == "x" else MH) / 2) + 1
        for k in range(-n, n + 1):
            col, w = (c100, 3) if k % 100 == 0 else (c10, 2) if k % 10 == 0 else (c5, 1) if k % 5 == 0 else (c1, 1)
            if axis == "x":
                x = round(cx + k * ppm_x)
                if 0 <= x < W: d.line((x, 0, x, H), fill=col, width=w)
            else:
                y = round(cy + k * ppm_y)
                if 0 <= y < H: d.line((0, y, W, y), fill=col, width=w)
    lines("x"); lines("y")
    for k in range(-400, 401, 10):  # redibujar cm y 10 cm encima de las de mm
        for axis in "xy":
            col, w = (c100, 3) if k % 100 == 0 else (c10, 2)
            if axis == "x":
                x = round(cx + k * ppm_x)
                if 0 <= x < W: d.line((x, 0, x, H), fill=col, width=w)
            else:
                y = round(cy + k * ppm_y)
                if 0 <= y < H: d.line((0, y, W, y), fill=col, width=w)

    f, fb = font(15), font(20, True)
    for k in range(-40, 41):  # etiquetas en cm sobre los ejes centrales
        x = cx + k * 10 * ppm_x
        if 8 < x < W - 30 and k:
            t = str(k); ff = fb if k % 10 == 0 else f
            tw = d.textlength(t, font=ff)
            d.rectangle((x - tw / 2 - 2, cy + 4, x + tw / 2 + 2, cy + 24), fill=bg)
            d.text((x - tw / 2, cy + 5), t, font=ff, fill=ink)
        y = cy + k * 10 * ppm_y
        if 20 < y < H - 20 and k:
            t = str(-k); ff = fb if k % 10 == 0 else f
            d.rectangle((cx + 4, y - 10, cx + 6 + d.textlength(t, font=ff), y + 10), fill=bg)
            d.text((cx + 5, y - 9), t, font=ff, fill=ink)
    # cruz central y marcas de esquina
    d.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), outline="#e0201b", width=3)
    # barra de verificación de 10 cm (para comprobar con una regla)
    x0, y0 = round(cx - 50 * ppm_x), round(H - 26 * ppm_y)
    d.rectangle((x0 - 10, y0 - 46, round(x0 + 100 * ppm_x) + 10, y0 + 22), fill=bg)
    d.rectangle((x0, y0, round(x0 + 100 * ppm_x), y0 + 12), fill="#e0201b")
    d.text((x0, y0 - 40), "100 mm: comprobar con regla", font=fb, fill=ink)
    info = f"LG 34UC88 · {W}×{H} px · {MW}×{MH} mm · 1 px = {MW / W:.4f} mm · cuadrícula en cm, origen en el centro"

    if a.camera:
        cam = CAMERAS[a.camera]
        colors = ["#e0201b", "#f08a00", "#0a8f3c", "#1660d8", "#8a2bd6"]
        dist = a.distance * 1000
        legend = [f"{cam['name']} a {a.distance:g} m (desde la lente):"]
        for i, L in enumerate(cam["lenses"]):
            h, v = (L[1], L[0]) if a.vertical else (L[0], L[1])
            fw, fh = 2 * dist * math.tan(math.radians(h) / 2), 2 * dist * math.tan(math.radians(v) / 2)
            col = colors[i % len(colors)]
            box = (cx - fw / 2 * ppm_x, cy - fh / 2 * ppm_y, cx + fw / 2 * ppm_x, cy + fh / 2 * ppm_y)
            fits = fw <= MW and fh <= MH
            d.rectangle(box, outline=col, width=4)
            tag = f"{L[0]}°×{L[1]}°  {fw/10:.1f}×{fh/10:.1f} cm"
            tx, ty = max(10, box[0] + 8), min(H - 34, box[3] - 32)
            d.rectangle((tx - 3, ty - 2, tx + d.textlength(tag, font=fb) + 3, ty + 24), fill=bg)
            d.text((tx, ty), tag, font=fb, fill=col)
            legend.append(f"{tag}{'' if fits else '  (no entra en la pantalla)'}")
        ly = 50
        for j, t in enumerate(legend):
            d.rectangle((16, ly - 2, 22 + d.textlength(t, font=fb), ly + 24), fill=bg)
            d.text((19, ly), t, font=fb, fill=ink if j == 0 else colors[(j - 1) % len(colors)])
            ly += 28
    d.rectangle((16, 12, 26 + d.textlength(info, font=fb), 42), fill=bg)
    d.text((21, 15), info, font=fb, fill=ink)
    im.save(a.out, optimize=True)
    print(f"OK {a.out} ({W}×{H}, {MW / W:.4f} mm/px)")


if __name__ == "__main__":
    main()
