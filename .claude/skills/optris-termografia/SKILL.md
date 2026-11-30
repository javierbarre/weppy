---
name: optris-termografia
description: Simula cómo vería una escena una cámara termográfica Optris (Xi 410, Xi 400, PI 450i, PI 640i, Xi 640, PI 160, Xi 80) con cada una de sus lentes, a partir de una foto de iPhone 15 Pro; y genera cuadrículas milimetradas a escala real para el monitor LG 34UC88 con los campos de visión de las lentes a una distancia dada, para comprobarlas con una foto o con Optris LensCalc. Usar cuando el usuario pida "pasar una foto a térmica/termografía", "cómo se vería con una Xi 410 / lente 53°", comparar lentes Optris, calcular campo de visión o tamaño de píxel a una distancia, o una cuadrícula/plantilla en mm para el monitor.
---

# Termografía Optris simulada + cuadrícula de lentes

Dos scripts en `scripts/` (Python 3 + Pillow + NumPy; `pip install pillow numpy`, y `pillow-heif` si hay fotos HEIC).
Los datos de cámaras, lentes, paletas y monitor están en `scripts/optris_data.py`
(Xi 410 contrastada con su ficha técnica; el resto, aproximados: avisalo si el usuario pide precisión).

## 1. Foto de iPhone → termografía simulada

```bash
python3 scripts/simulate.py --list                       # cámaras y lentes
python3 scripts/simulate.py FOTO.jpg --camera xi410 --lens 53 --palette iron -o termo.png
```

Qué hace: lee la focal equivalente del EXIF (13/24/28/35/48/77 mm; si no está usa 24 o `--iphone-mm`),
recorta el campo de visión real de la lente sobre la foto, lo baja a la resolución del detector,
convierte brillo + tonos cálidos en "temperatura" (cielo/azules fríos), aplica difusión óptica, ruido
según NETD, viñeteo, paleta, escala en °C y puntos máx/mín/centro. Si la lente ve más que la foto,
la zona sin datos sale sombreada (avisalo).

Opciones útiles: `--palette iron|rainbow|rainbowhc|whitehot|blackhot|medical|alarm`,
`--tmin/--tmax` (°C de lo más frío/caliente), `--range 20,45` (escala fija), `--invert`
(foto nocturna: lo oscuro caliente), `--vertical yes|no|auto`, `--blur`, `--noise`, `--pixelated`.

Guardar todas las lentes y la foto real con recuadros:

```bash
python3 scripts/simulate.py FOTO.jpg --camera xi410 --all-lenses --frame --distance 1.5 -o salida/x.png
```

- `--all-lenses`: una termografía por lente, en la carpeta de `-o`, con nombre
  `FOTO_xi410_53x31_iphone24mm_1.5m_iron.png` (cámara, lente, focal iPhone, distancia, paleta).
- `--frame [ruta.jpg]`: guarda la foto original SIN procesar térmicamente, a resolución completa, con el
  recuadro de cada lente (la elegida con `--lens` en naranja, más gruesa), el campo que cubre a esa
  distancia y un pie con cámara, focal, distancia y fecha de la foto.
- `--distance`: distancia al objeto en metros. Si no se pasa, se usa el EXIF `SubjectDistance` si la foto
  lo trae. El iPhone casi nunca lo guarda: en ese caso pedile la distancia al usuario (puede medirla con
  la app Medidas del iPhone, que usa el LiDAR) y avisá que sin ella no se calcula el campo en metros.
Dejá claro siempre que es una simulación visual: la temperatura no se mide en una foto visible.

## 2. Cuadrícula a escala real para el monitor (LG 34UC88)

```bash
python3 scripts/grid.py -o cuadricula.png                                 # sólo cuadrícula
python3 scripts/grid.py --camera xi410 --distance 0.4 -o xi410_40cm.png   # + FOV de cada lente
python3 scripts/grid.py --dark ...                                         # fondo negro
python3 scripts/grid.py --px 2560x1440 --mm 597x336 ...                    # otro monitor
```

LG 34UC88: 3440×1440 px, área activa 799,8×334,8 mm (1 px = 0,2325 mm). Cuadrícula de 1 mm, 5 mm,
1 cm y 10 cm con origen en el centro, números en cm y una barra de 100 mm para verificar con regla.
Con `--camera` dibuja, centrado, el rectángulo que cubre cada lente a esa distancia
(ancho = 2·d·tan(FOVh/2)) y avisa si no entra en la pantalla.

Instrucciones para el usuario en macOS:
1. Ajustes del Sistema › Pantallas › LG ULTRAWIDE › resolución **3440 × 1440 (Predeterminada)**
   (con 2560×1080 u otra la escala deja de ser real).
2. Abrir el PNG en Vista Previa › Visualización › Pantalla completa (el PNG mide exactamente 3440×1440,
   así que se ve 1:1). Medir la barra roja con una regla: debe dar 100 mm.
3. Poner la cámara perpendicular a la pantalla, centrada en el punto rojo, a la distancia indicada
   (medida desde la lente) y sacar la foto/termografía: el borde de la imagen debe coincidir con el
   rectángulo de esa lente. Comparar con el campo que da Optris LensCalc a la misma distancia.
   Distancias que caben: 18° hasta ~2,5 m; 29° ~1,5 m; 53° ~0,8 m; 80° ~0,45 m (Xi 410).

Importante con la cámara térmica real: lo que muestra el monitor no se ve en infrarrojo de onda
larga (el vidrio lo bloquea), así que la cuadrícula no aparece en la termografía. Para comprobar el FOV
térmico, marcá las esquinas del rectángulo de la lente con algo más caliente o más frío que la pantalla
(la yema del dedo, cinta de aluminio, un vaso con hielo) y mirá si quedan justo en el borde de la imagen.
La cuadrícula sí sirve tal cual para la foto del iPhone y para la simulación del punto 1.
