"""Datos de cámaras Optris y del iPhone 15 Pro usados por los scripts de la skill.

FOV de lentes: (horizontal°, vertical°, focal mm o None).
Xi 410 contrastada con la ficha técnica del fabricante; el resto, valores aproximados.
"""

CAMERAS = {
    "xi410":  {"name": "Optris Xi 410",  "cols": 384, "rows": 240, "netd": 0.08,
               "lenses": [(18, 12, 20), (29, 18, 13), (53, 31, 8), (80, 44, 6)]},
    "xi400":  {"name": "Optris Xi 400",  "cols": 382, "rows": 288, "netd": 0.08,
               "lenses": [(18, 14, 20), (29, 22, 13), (53, 38, 8), (80, 54, 6)]},
    "pi450i": {"name": "Optris PI 450i", "cols": 382, "rows": 288, "netd": 0.04,
               "lenses": [(13, 10, None), (18, 14, 20), (29, 22, 13), (53, 38, 8), (80, 54, 6)]},
    "pi640i": {"name": "Optris PI 640i", "cols": 640, "rows": 480, "netd": 0.04,
               "lenses": [(15, 11, 41), (33, 25, 18.7), (60, 45, 10.5), (90, 64, 7.7)]},
    "xi640":  {"name": "Optris Xi 640",  "cols": 640, "rows": 480, "netd": 0.08,
               "lenses": [(15, 11, 41), (33, 25, 18.7), (60, 45, 10.5), (90, 64, 7.7)]},
    "pi160":  {"name": "Optris PI 160",  "cols": 160, "rows": 120, "netd": 0.08,
               "lenses": [(6, 5, None), (23, 17, None), (48, 37, None), (72, 52, None)]},
    "xi80":   {"name": "Optris Xi 80",   "cols": 80,  "rows": 80,  "netd": 0.10,
               "lenses": [(12, 12, None), (30, 30, None), (55, 55, None), (80, 80, None)]},
}

# Focales equivalentes 35 mm de las cámaras del iPhone 15 Pro
IPHONE_15_PRO_MM = [13, 24, 28, 35, 48, 77]

# LG 34UC88: 3440x1440, pitch 0.2325 mm -> área activa 799.8 x 334.8 mm
LG_34UC88 = {"px": (3440, 1440), "mm": (799.8, 334.8)}

PALETTES = {
    "iron":   [(0, "#000000"), (.12, "#1c0074"), (.32, "#82009d"), (.52, "#d0302e"),
               (.72, "#f48a00"), (.88, "#fdd300"), (1, "#ffffff")],
    "rainbow": [(0, "#14004c"), (.17, "#0000ff"), (.34, "#00c8ff"), (.5, "#00e050"),
                (.67, "#ffff00"), (.84, "#ff3000"), (1, "#ff9f9f")],
    "rainbowhc": [(0, "#000000"), (.1, "#5a00a0"), (.2, "#0000ff"), (.3, "#00ffff"),
                  (.4, "#00ff00"), (.5, "#ffff00"), (.6, "#ff0000"), (.7, "#ff00ff"),
                  (.8, "#0000ff"), (.9, "#ffff00"), (1, "#ffffff")],
    "whitehot": [(0, "#000000"), (1, "#ffffff")],
    "blackhot": [(0, "#ffffff"), (1, "#000000")],
    "medical": [(0, "#00002a"), (.2, "#0030ff"), (.4, "#00c0c0"), (.55, "#00d000"),
                (.7, "#ffff00"), (.85, "#ff6000"), (1, "#ff0000")],
    "alarm": None,  # gris con rojo por encima del 80 % de la escala
}


def get_lens(cam, fov):
    """Devuelve la lente cuya FOV horizontal está más cerca de `fov`."""
    return min(CAMERAS[cam]["lenses"], key=lambda l: abs(l[0] - fov))
