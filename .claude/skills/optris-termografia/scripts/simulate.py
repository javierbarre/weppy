#!/usr/bin/env python3
"""Simula una termografía Optris a partir de una foto de iPhone 15 Pro.

Ejemplo:
  python3 simulate.py foto.jpg --camera xi410 --lens 53 --palette iron -o termo.png
  python3 simulate.py --list

La 'temperatura' sale del brillo y el color de la foto: es una simulación visual,
no una medición.
"""
import argparse, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from optris_data import CAMERAS, IPHONE_15_PRO_MM, PALETTES, get_lens

try:  # fotos HEIC si pillow-heif está instalado
    import pillow_heif
    pillow_heif.register_heif_opener()
except Exception:
    pass


def lut(name):
    t = np.linspace(0, 1, 256)
    if PALETTES[name] is None:
        g = t * 220
        out = np.stack([g, g, g], 1)
        hot = t > .8
        out[hot] = np.stack([np.full(hot.sum(), 255), 40 + (1 - t[hot]) * 300, np.full(hot.sum(), 20)], 1)
        return np.clip(out, 0, 255).astype(np.uint8)
    st = PALETTES[name]
    xs = [s[0] for s in st]
    cols = np.array([[int(s[1][i:i + 2], 16) for i in (1, 3, 5)] for s in st], float)
    return np.stack([np.interp(t, xs, cols[:, k]) for k in range(3)], 1).astype(np.uint8)


def exif_info(img):
    """Focal equivalente 35 mm, distancia al sujeto (m) y fecha, si la foto los trae."""
    out = {}
    try:
        ex = img.getexif().get_ifd(0x8769)
        if ex.get(0xA405): out["f35"] = int(ex[0xA405])
        d = ex.get(0x9206)
        if d and 0 < float(d) < 1000: out["dist"] = float(d)
        if ex.get(0x9003): out["date"] = str(ex[0x9003])[:16].replace(":", "-", 2)
    except Exception:
        pass
    return out


def font(size):
    for p in ("/System/Library/Fonts/Menlo.ttc", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    try:
        return ImageFont.load_default(size)
    except TypeError:
        return ImageFont.load_default()


def gauss_blur(a, s):
    if s < .05:
        return a
    R = int(math.ceil(s * 2.5)); k = np.exp(-np.arange(-R, R + 1) ** 2 / (2 * s * s)); k /= k.sum()
    p = np.pad(a, R, mode="edge")
    p = sum(k[i] * p[:, i:i + a.shape[1]] for i in range(2 * R + 1))
    return sum(k[i] * p[i:i + a.shape[0], :] for i in range(2 * R + 1)).astype(np.float32)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("photo", nargs="?")
    ap.add_argument("-o", "--out", default="termografia.png")
    ap.add_argument("--camera", default="xi410", choices=CAMERAS)
    ap.add_argument("--lens", type=float, default=53, help="FOV horizontal de la lente (°); se toma la más cercana")
    ap.add_argument("--iphone-mm", type=float, help="focal equivalente 35 mm (13, 24, 28, 35, 48, 77). Por defecto: EXIF o 24")
    ap.add_argument("--vertical", choices=["auto", "yes", "no"], default="auto", help="cámara girada 90°")
    ap.add_argument("--palette", default="iron", choices=PALETTES)
    ap.add_argument("--tmin", type=float, default=17, help="°C de lo más frío de la escena")
    ap.add_argument("--tmax", type=float, default=52, help="°C de lo más caliente de la escena")
    ap.add_argument("--w-bright", type=float, default=.7)
    ap.add_argument("--w-warm", type=float, default=.45)
    ap.add_argument("--sky", type=float, default=.6, help="cuánto enfrían cielo y azules (0-1)")
    ap.add_argument("--invert", action="store_true")
    ap.add_argument("--blur", type=float, default=1.0, help="difusión térmica/óptica en píxeles del detector")
    ap.add_argument("--noise", type=float, default=4, help="ruido en múltiplos de NETD")
    ap.add_argument("--range", help="escala fija 'min,max' en °C (por defecto automática)")
    ap.add_argument("--pixelated", action="store_true", help="ampliar sin interpolar")
    ap.add_argument("--no-spots", action="store_true")
    ap.add_argument("--width", type=int, default=1200, help="ancho de la zona de imagen de salida")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--list", action="store_true", help="listar cámaras y lentes")
    ap.add_argument("--distance", type=float, help="distancia al objeto en m (por defecto: EXIF SubjectDistance si existe)")
    ap.add_argument("--all-lenses", action="store_true", help="una imagen por cada lente de la cámara (en la carpeta de -o)")
    ap.add_argument("--frame", nargs="?", const="auto", help="guardar además la foto real (sin tocar) con los recuadros de todas las lentes")
    a = ap.parse_args()

    if a.list or not a.photo:
        for k, c in CAMERAS.items():
            ls = ", ".join(f"{l[0]}°×{l[1]}°" for l in c["lenses"])
            print(f"{k:7s} {c['name']:15s} {c['cols']}×{c['rows']}  NETD {int(c['netd']*1000)} mK  lentes: {ls}")
        print("iPhone 15 Pro (mm equiv.):", IPHONE_15_PRO_MM)
        return

    cam = CAMERAS[a.camera]
    src = Image.open(a.photo)
    info = exif_info(src)
    f35 = a.iphone_mm or info.get("f35") or 24
    dist = a.distance if a.distance is not None else info.get("dist")
    print(f"iPhone {f35:g} mm ({'EXIF' if not a.iphone_mm and info.get('f35') else 'manual/por defecto'}); "
          f"distancia: {f'{dist:g} m' + (' (EXIF)' if a.distance is None else '') if dist else 'sin dato (usa --distance)'}")
    src = ImageOps.exif_transpose(src).convert("RGB")
    stem = os.path.splitext(os.path.basename(a.photo))[0]
    dtag = f"_{dist:g}m" if dist else ""
    lenses = cam["lenses"] if a.all_lenses else [get_lens(a.camera, a.lens)]
    for L in lenses:
        out = a.out
        if a.all_lenses:
            out = os.path.join(os.path.dirname(a.out) or ".", f"{stem}_{a.camera}_{L[0]}x{L[1]}_iphone{f35:g}mm{dtag}_{a.palette}.png")
        render_one(a, cam, L, src, f35, dist, out)
    if a.frame:
        fp = a.frame if a.frame != "auto" else os.path.join(os.path.dirname(a.out) or ".", f"{stem}_{a.camera}_recuadros_iphone{f35:g}mm{dtag}.jpg")
        frame_photo(a, cam, src, f35, dist, info.get("date"), fp)


def fov_rect(W, H, f35, L, vert):
    hT, vT = [math.radians(x) for x in ((L[1], L[0]) if vert else (L[0], L[1]))]
    diag = 43.267; s = math.hypot(W, H)
    hI = 2 * math.atan(diag * W / s / 2 / f35); vI = 2 * math.atan(diag * H / s / 2 / f35)
    cw = W * math.tan(hT / 2) / math.tan(hI / 2); ch = H * math.tan(vT / 2) / math.tan(vI / 2)
    return (W - cw) / 2, (H - ch) / 2, cw, ch


def fmt_m(m):
    return f"{m:.2f} m".replace(".", ",") if m >= 1 else f"{m*100:.1f} cm".replace(".", ",")


def frame_photo(a, cam, src, f35, dist, date, path):
    """Foto real sin procesar con el recuadro de cada lente y su campo a la distancia dada."""
    W, H = src.size
    vert = (H > W) if a.vertical == "auto" else a.vertical == "yes"
    FOOT = round(W * .05)
    im = Image.new("RGB", (W, H + FOOT), "#0d0b0f"); im.paste(src)
    d = ImageDraw.Draw(im, "RGBA")
    fs = max(16, W // 70); f = font(fs)
    cols = ["#ff3b2f", "#ffb000", "#22c55e", "#3b82f6", "#c084fc"]
    sel = get_lens(a.camera, a.lens)
    labels = []
    for i, L in enumerate(cam["lenses"]):
        x0, y0, cw, ch = fov_rect(W, H, f35, L, vert)
        on = L == sel; col = "#f48a00" if on else cols[i % len(cols)]
        lw = max(3, W // (400 if on else 700))
        d.rectangle((x0, y0, x0 + cw, y0 + ch), outline=(0, 0, 0, 150), width=lw + 3)
        d.rectangle((x0, y0, x0 + cw, y0 + ch), outline=col, width=lw)
        t = f"{L[0]}°×{L[1]}°"
        if dist:
            t += f" · {fmt_m(2*dist*math.tan(math.radians(L[0])/2))} × {fmt_m(2*dist*math.tan(math.radians(L[1])/2))}"
        if cw > W * 1.01 or ch > H * 1.01:
            t += " (más que la foto)"
        tw = d.textlength(t, font=f)
        labels.append((t, col, min(W - tw - fs, max(fs * .5, x0 + fs * .5)), min(H - fs * 1.6, max(fs * .5, y0 + ch - fs * 1.7)), tw))
    for t, col, tx, ty, tw in labels:
        d.rectangle((tx - fs * .3, ty - fs * .2, tx + tw + fs * .3, ty + fs * 1.25), fill=(0, 0, 0, 190))
        d.text((tx, ty), t, font=f, fill=col)
    ft = f"{cam['name']} · {cam['cols']}×{cam['rows']} · foto iPhone 15 Pro {f35:g} mm · distancia {fmt_m(dist) if dist else 'sin dato'}"
    if date: ft += " · " + date.replace("_", " ")
    z = round(FOOT * .4)
    while z > 8 and d.textlength(ft, font=font(z)) > W - FOOT * .6: z -= 1
    d.text((FOOT * .3, H + FOOT * .25), ft, font=font(z), fill="#f3ede7")
    im.save(path, quality=92)
    print(f"OK {path}  (foto real con recuadros)")


def render_one(a, cam, L, src, f35, dist, out_path):
    W, H = src.size
    vert = (H > W) if a.vertical == "auto" else a.vertical == "yes"
    cols, rows = (cam["rows"], cam["cols"]) if vert else (cam["cols"], cam["rows"])
    # FOV del iPhone a partir de la diagonal 35 mm (43.27 mm) y el aspecto de la foto
    x0, y0, cw, ch = fov_rect(W, H, f35, L, vert)

    # Muestreo al detector (4x supermuestreo, zonas fuera de la foto marcadas)
    K = 4
    pad = Image.new("RGBA", (W, H)); pad.paste(src)
    # crop admite cajas fuera de la imagen (rellena con transparente)
    crop = pad.crop((round(x0), round(y0), round(x0 + cw), round(y0 + ch))).resize((cols * K, rows * K), Image.LANCZOS)
    arr = np.asarray(crop, np.float32).reshape(rows, K, cols, K, 4).mean((1, 3)) / 255
    valid = arr[..., 3] > .5
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    lum = .299 * r + .587 * g + .114 * b
    warm = (r - b + 1) / 2
    heat = (a.w_bright * lum + a.w_warm * warm) / ((a.w_bright + a.w_warm) or 1)
    heat -= a.sky * np.maximum(0, b - np.maximum(r, g) * .85) * 1.6
    if a.invert:
        heat = 1 - heat
    heat = np.clip(heat, 0, 1)
    if not valid.all():
        ys, xs = np.where(valid)
        if len(xs):
            yy = np.clip(np.arange(rows), ys.min(), ys.max()); xx = np.clip(np.arange(cols), xs.min(), xs.max())
            heat = heat[yy][:, xx]

    span = a.tmax - a.tmin
    T = a.tmin + heat * span
    T = gauss_blur(T, a.blur * max(1, cols / 384))
    rng = np.random.default_rng(a.seed)
    nz = a.noise * cam["netd"]
    yy, xx = np.mgrid[0:rows, 0:cols]
    T = T + rng.normal(0, nz, T.shape) + rng.normal(0, nz * .35, cols)[None, :] \
        - ((xx / cols - .5) ** 2 + (yy / rows - .5) ** 2) * span * .05

    Tv = np.where(valid, T, np.nan)
    mn, mx = np.nanmin(Tv), np.nanmax(Tv)
    imn = np.unravel_index(np.nanargmin(Tv), T.shape); imx = np.unravel_index(np.nanargmax(Tv), T.shape)
    lo, hi = (float(v) for v in a.range.split(",")) if a.range else (mn, mx)
    hi = max(hi, lo + .5)
    P = lut(a.palette)
    idx = np.clip(np.round((T - lo) / (hi - lo) * 255), 0, 255).astype(int)
    therm = Image.fromarray(P[idx])

    IW = a.width; IH = round(IW * rows / cols); BAR, FOOT = 150, 66; sc = IW / cols
    out = Image.new("RGB", (IW + BAR, IH + FOOT), "black")
    out.paste(therm.resize((IW, IH), Image.NEAREST if a.pixelated else Image.BICUBIC), (0, 0))
    d = ImageDraw.Draw(out, "RGBA")
    if not valid.all():
        ys, xs = np.where(valid)
        bx0, by0, bx1, by1 = xs.min() * sc, ys.min() * sc, (xs.max() + 1) * sc, (ys.max() + 1) * sc
        shade = Image.new("L", (IW, IH), 140); ImageDraw.Draw(shade).rectangle((bx0, by0, bx1, by1), fill=0)
        out.paste(Image.new("RGB", (IW, IH)), (0, 0), shade)
        d.rectangle((bx0, by0, bx1, by1), outline=(255, 255, 255, 160), width=2)
    f22, f18, f16 = font(22), font(18), font(16)

    def label(t, x, y, col):
        w = d.textlength(t, font=f22) + 12
        x = min(IW - w - 4, max(4, x)); y = min(IH - 6, max(30, y))
        d.rectangle((x, y - 26, x + w, y + 4), fill=(0, 0, 0, 170)); d.text((x + 6, y - 24), t, font=f22, fill=col)

    def cross(q, col, t):
        x, y = (q[1] + .5) * sc, (q[0] + .5) * sc
        for w_, c_ in ((5, "black"), (2, col)):
            for seg in ((x - 16, y, x - 5, y), (x + 5, y, x + 16, y), (x, y - 16, x, y - 5), (x, y + 5, x, y + 16)):
                d.line(seg, fill=c_, width=w_)
        label(t, x + 16, y - 12, col)

    if not a.no_spots:
        cross(imx, "#ff5a40", f"máx {mx:.1f} °C"); cross(imn, "#5ab4ff", f"mín {mn:.1f} °C")
        cy, cx = rows // 2, cols // 2
        ctr = T[cy - 1:cy + 2, cx - 1:cx + 2].mean()
        d.rectangle(((cx - 1) * sc, (cy - 1) * sc, (cx + 2) * sc, (cy + 2) * sc), outline="white", width=2)
        label(f"{ctr:.1f} °C", (cx + 2) * sc + 8, (cy + 2) * sc + 4, "white")
    bx, by, bh = IW + 40, 40, IH - 80
    for i in range(bh):
        d.line((bx, by + i, bx + 28, by + i), fill=tuple(int(v) for v in P[round((1 - i / bh) * 255)]))
    d.rectangle((bx, by, bx + 28, by + bh), outline="#555")
    d.text((bx, by - 30), "°C", font=f18, fill="#eee")
    for k in range(6):
        t = hi - (hi - lo) * k / 5; y = by + bh * k / 5
        d.line((bx + 28, y, bx + 34, y), fill="#eee"); d.text((bx + 38, y - 10), f"{t:.1f}", font=f18, fill="#eee")
    head = f"{cam['name']} · {cam['cols']}×{cam['rows']} · lente {L[0]}°×{L[1]}°"
    if dist:
        head += f" · a {fmt_m(dist)}: campo {fmt_m(2*dist*math.tan(math.radians(L[0])/2))} × {fmt_m(2*dist*math.tan(math.radians(L[1])/2))}"
    d.text((18, IH + 10), head, font=f22, fill="#f3ede7")
    ifov = math.radians(L[0]) / cam["cols"] * 1000
    d.text((18, IH + 40), f"ε 0,95 · NETD {int(cam['netd']*1000)} mK · IFOV {ifov:.2f} mrad · simulación desde foto iPhone {f35:g} mm",
           font=f16, fill="#a99fa8")
    out.save(out_path)
    print(f"OK {out_path}  cámara={cam['name']} lente={L[0]}°×{L[1]}° iPhone={f35:g}mm "
          f"recorte={cw/W*100:.0f}%×{ch/H*100:.0f}% de la foto  rango={lo:.1f}–{hi:.1f} °C")
    if cw > W * 1.01 or ch > H * 1.01:
        print("Aviso: la lente ve más que la foto; la zona sin datos sale sombreada.")


if __name__ == "__main__":
    main()
