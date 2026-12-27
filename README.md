# Cover-hands
Efecto interactivo en tiempo real para TouchDesigner. Dibujas un cuadro en el aire con las dos manos, juntas los dedos y aparece una portada de álbum en ese lugar, contigo dentro.

Hecho con **TouchDesigner**, **MediaPipe** y **Python**.

<!-- Agrega aquí un GIF o video del resultado:
![Demo](demo.gif)
-->

## Qué hace

- **Cuadro con las manos:** una esquina sigue los dedos de cada mano.
- **Pellizco:** al juntar pulgar e índice en ambas manos, la portada queda fija en el cuadro.
- **Tú dentro de la portada:** la cámara aparece donde iba la persona original.
- **Encuadre automático:** al entrar a una portada, tu cara se ajusta una sola vez al tamaño y lugar correctos.
- **Un efecto por portada:** blanco y negro, tono cálido, pixelado, cámara normal y silueta recortada en rojo.
- **Portadas anteriores congeladas:** solo la más reciente está en vivo; las demás conservan tu última imagen.

## Requisitos

- Windows o Mac, de preferencia con tarjeta gráfica dedicada
- [TouchDesigner](https://derivative.ca/download) (probado en Windows con 2025.33230, licencia no comercial)
- [Plugin de MediaPipe para TouchDesigner](https://github.com/torinmb/mediapipe-touchdesigner/releases)
- Una webcam, o un iPhone como cámara con una app como Camo

## Estructura

```text
release/
├── portadas.toe          Proyecto de TouchDesigner
├── portadas.py           Script que arma y configura el efecto
├── toxes/                Componentes del plugin (se descargan aparte)
└── portadas/
    ├── 1.png             Portadas
    ├── 2.png
    ├── 3.png
    ├── 4.png
    ├── 5.png             Fondo sin persona, para la silueta recortada
    ├── 1_mascara.png     Zona donde aparece la cámara
    ├── 2_mascara.png
    ├── 3_mascara.png
    └── 4_mascara.png
```

La carpeta `toxes` no se incluye en el repositorio: `MediaPipe.tox` pesa más de 100 MB, el límite de GitHub por archivo.

## Instalación

1. Descarga `release.zip` del [plugin de MediaPipe](https://github.com/torinmb/mediapipe-touchdesigner/releases) y descomprímelo.
2. Copia `portadas.toe`, `portadas.py` y la carpeta `portadas` dentro de la carpeta descomprimida, junto a `toxes`.
3. Agrega tus imágenes a `portadas` con los nombres de la estructura anterior.
4. Abre `portadas.toe`.
5. En el nodo `MediaPipe`, elige tu cámara en **Webcam** y usa una resolución de 1280 × 720.
6. Arrastra `portadas.py` a la red, haz clic derecho sobre el nodo y elige **Run Script**.
7. Abre **Dialogs > Textport and DATs** y espera estos mensajes:

```text
LISTO 11: 1280 x 720
SILUETA LISTA: sil2
```

Quédate frente a la cámara, con la cara y el pecho visibles, hasta que aparezca `SILUETA LISTA`. El número de la silueta puede variar.

El resultado se ve en el nodo `final`: clic derecho > **View**.

> `portadas.py` actualiza un proyecto que ya tiene la red base. No funciona en un proyecto vacío; parte siempre de `portadas.toe`.

## Cómo se usa

1. Pon una mano arriba y otra abajo, en diagonal, con los dedos abiertos.
2. Mueve las manos para ajustar el cuadro verde.
3. Junta pulgar e índice en las dos manos para colocar la portada.
4. Mete la cara en la portada.
5. Abre los dedos y repite con la siguiente.

| Pellizco | Portada | Efecto |
|:---:|---|---|
| 1 | `1.png` | Blanco y negro |
| 2 | `2.png` | Tono cálido |
| 3 | `3.png` | Pixelado |
| 4 | `4.png` | Cámara normal |
| 5 | `5.png` | Silueta recortada en tonos rojos |
| 6 | | Borra todo |

## Ajustes

Están en las primeras líneas del nodo `gestos`:

| Ajuste | Valor inicial | Para qué sirve |
|---|:---:|---|
| `CERRADO` | 0.45 | Sensibilidad del pellizco. Súbelo si le cuesta detectarlo |
| `ABIERTO` | 0.62 | Cuánto hay que abrir los dedos antes del siguiente pellizco |
| `JUNTAS` | 6 | Cuadros de tolerancia entre el pellizco de una mano y el de la otra |
| `ELASTICO` | 1.15 | Cuánto puede estirarse la portada para llenar el cuadro. Con 1.0 nunca se estira |
| `AJUSTAR` | `True` | Encuadre automático de la cara |

Al volver a correr `portadas.py` se conservan `CERRADO` y `ABIERTO`, salvo que sean menores que el valor inicial. Los demás regresan a su valor inicial.

## Usar tus propias portadas

1. Reemplaza las imágenes de `portadas`. La 2 debe tener proporción 3:2; las demás, cuadradas.
2. Crea la máscara de las portadas 1 a 4: un PNG transparente con la misma proporción que la portada, y en blanco solo la zona donde debe aparecer la cámara.
3. En `portadas.py`, actualiza `LUGAR` con la posición de la cara y de la ventana. Los valores son fracciones de la portada, medidas desde arriba a la izquierda:

```python
# número: ((cara x, cara y, alto de la cara), (izquierda, arriba, derecha, abajo))
4: ((0.49, 0.46, 0.23), (0.262, 0.153, 0.738, 0.866)),
```

4. Si cambias la proporción de alguna portada, actualízala también en `PORTADAS`.
5. Corre `portadas.py` otra vez.

## Cómo funciona

```text
Cámara
  └─ MediaPipe
       ├─ Manos ──── cuadro verde y pellizco
       ├─ Cara ───── encuadre dentro de la portada
       └─ Silueta ── recorte de la portada 5
             ↓
  Efecto + máscara + portada
             ↓
           final
```

- El nodo `gestos` se ejecuta en cada cuadro: sigue las manos, detecta el pellizco y coloca las portadas.
- La detección de silueta se enciende solo cuando se necesita, para no hacer lento el proyecto.
- El proyecto corre a 30 cuadros por segundo.

## Problemas comunes

**No aparece `SILUETA LISTA`**
En `MediaPipe`, apaga y vuelve a prender **Image segmentation**. Si sigue igual, presiona **Pulse** en **Reset**.

**No sale la portada al pellizcar**
Evita tener las manos a la misma altura: el cuadro queda demasiado delgado. Revisa también que se vean el pulgar y el índice.

**Se traba**
Cierra otras apps, conecta el teléfono por USB o baja la resolución de `MediaPipe` a 960 × 540. Después corre `portadas.py` otra vez.

**La cámara está en vertical**
Cambia la resolución de `MediaPipe` a 720 × 1280 y vuelve a correr `portadas.py`. El script detecta la orientación.

**Una portada quedó sin tu cara**
Se congela con la última imagen. Mete la cara en cada portada antes de colocar la siguiente.

## Créditos

- [MediaPipe TouchDesigner](https://github.com/torinmb/mediapipe-touchdesigner), de Torin Blankensmith y Dom Scott
- [MediaPipe](https://developers.google.com/mediapipe), de Google
- Idea inspirada en un reel de [@wxll.hx](https://www.instagram.com/wxll.hx/)

Las portadas de álbumes pertenecen a sus respectivos artistas y sellos. Este es un proyecto personal, sin relación con ellos.
