# Cover Hands: portadas de albumes en vivo que colocas con las manos.
# TouchDesigner + MediaPipe
#
# Uso: abre portadas.toe, arrastra este archivo a la red, clic derecho > Run Script.
# Espera "SILUETA LISTA" en el Textport. Instrucciones completas en README.md.
#
# Necesita la red base de portadas.toe y las imagenes en la carpeta "portadas".
# Los ajustes (CERRADO, ABIERTO, ELASTICO...) quedan en el nodo "gestos".

import os, re
p = op('/project1')
CARPETA = project.folder + '/portadas/'
TOTAL = 5
archivos = ['%d.png' % n for n in range(1, 6)] + ['%d_mascara.png' % n for n in range(1, 5)]
faltan = [a for a in archivos if not os.path.exists(CARPETA + a)]

def crear(tipo, nombre, i, j):
    viejo = p.op(nombre)
    if viejo:
        viejo.destroy()
    n = p.create(tipo, nombre)
    n.nodeX, n.nodeY = X + i * 180, Y - j * 130
    return n

def unidad(par, texto):
    for i, l in enumerate(par.menuLabels):
        if l.lower().startswith(texto):
            par.menuIndex = i
            return

def tamano(n):
    n.par.outputresolution = 'custom'
    n.par.resolutionw, n.par.resolutionh = W, H
    n.par.outputaspect = 'resolution'

if faltan:
    print('ERROR: en', CARPETA, 'faltan', faltan)
elif not (p.op('video') and p.op('gestos') and p.op('caja')):
    print('ERROR: primero hay que correr estampar.py')
else:
    X = p.op('caja').nodeX + 1000
    Y = p.op('caja').nodeY
    video, gris, pixel = p.op('video'), p.op('gris'), p.op('pixel')
    # Detecta solo si la camara esta vertical u horizontal
    W, H = (720, 1280) if video.height > video.width else (1280, 720)

    # Prender deteccion de cara (ajuste automatico) y silueta (portada 5)
    mp = p.op('MediaPipe')
    # El plugin solo avisa un cambio a la vez: van separados en el tiempo
    base = "op('/project1/MediaPipe').par."
    mp.par.Detectsegments = False
    run(base + 'Detectfaces = False', delayFrames=30)
    run(base + 'Detectfaces = True', delayFrames=60)
    run(base + 'Showoverlays = False', delayFrames=90)
    run(base + 'Detectsegments = True', delayFrames=120)
    p.op('image_segmentation').allowCooking = True

    p.op('mezcla').setInputs([p.op('caja'), video])
    for o in list(p.children):
        if re.match(r'p[1-9]_', o.name):
            o.destroy()
    # Caja verde: solo contorno, sin relleno
    cj = p.op('caja')
    cj.par.resolutionw, cj.par.resolutionh = W, H
    cj.par.fillcolorr = cj.par.fillcolorg = cj.par.fillcolorb = 1
    cj.par.bgcolorr = cj.par.bgcolorg = cj.par.bgcolorb = 0
    cj.par.bgalpha = 0
    cj.par.borderwidth = 0
    cj.par.borderalpha = 0
    cj.par.multrgbbyalpha = True
    cj.par.fillalpha = 0
    cc = crear(textDAT, 'contorno_codigo', 0, 18)
    cc.text = '''
layout(location = 0) out vec4 fragColor;
void main()
{
	// Solo la orilla: lo que esta dentro menos lo que sigue dentro 3 px mas alla
	vec2 g = 3.0 / vec2(textureSize(sTD2DInputs[0], 0));
	vec2 u = vUV.st;
	float a = texture(sTD2DInputs[0], u).a;
	float m = min(min(texture(sTD2DInputs[0], u + vec2(g.x, 0.0)).a,
		texture(sTD2DInputs[0], u - vec2(g.x, 0.0)).a),
		min(texture(sTD2DInputs[0], u + vec2(0.0, g.y)).a,
		texture(sTD2DInputs[0], u - vec2(0.0, g.y)).a));
	float o = clamp(a - m, 0.0, 1.0);
	fragColor = TDOutputSwizzle(vec4(vec3(0.2, 1.0, 0.2) * o, o));
}
'''
    contorno = crear(glslTOP, 'contorno', 1, 18)
    contorno.par.pixeldat = cc.name
    contorno.setInputs([cj])
    tamano(contorno)
    tamano(pixel)

    # Camara propia de cada portada: se acerca o aleja por separado
    def camara(n, entrada, borde):
        t = crear(transformTOP, 'p%d_cam' % n, 0, 9 + n)
        t.setInputs([entrada])
        unidad(t.par.tunit, 'fraction')
        t.par.extend = borde
        return t

    gris.setInputs([camara(1, video, 'hold')])
    tono = crear(constantTOP, 'tono', 1, 12)
    tamano(tono)
    tono.par.colorr, tono.par.colorg, tono.par.colorb = 1, 0.95, 0.86
    calido = crear(multiplyTOP, 'calido', 2, 11)
    calido.setInputs([camara(2, video, 'hold'), tono])
    chico = p.op('chico')
    chico.setInputs([camara(3, video, 'hold')])
    cam4 = camara(4, video, 'hold')

    # Recorte de la persona en tonos rojos
    codigo = crear(textDAT, 'recorte_codigo', 0, 16)
    codigo.text = '''
layout(location = 0) out vec4 fragColor;
void main()
{
	vec3 c = texture(sTD2DInputs[0], vUV.st).rgb;
	float m = smoothstep(0.35, 0.75, texture(sTD2DInputs[1], vUV.st).r);
	float l = smoothstep(0.03, 0.85, dot(c, vec3(0.3, 0.59, 0.11)));
	vec3 a = vec3(0.25, 0.01, 0.03);
	vec3 b = vec3(0.86, 0.13, 0.12);
	vec3 d = vec3(1.0, 0.52, 0.34);
	vec3 r = l < 0.5 ? mix(a, b, l * 2.0) : mix(b, d, l * 2.0 - 1.0);
	fragColor = TDOutputSwizzle(vec4(r * m, m));
}
'''
    # Todas las siluetas que entrega el plugin; 'gestos' elige la correcta
    for o in list(p.children):
        if re.match(r'sil\d+$', o.name):
            o.destroy()
    siluetas = []
    for c in p.op('image_segmentation').outputConnectors:
        if c.outOP and c.outOP.family == 'TOP':
            q = crear(nullTOP, 'sil%d' % (len(siluetas) + 1), 2 + len(siluetas), 17)
            q.inputConnectors[0].connect(c)
            siluetas.append(q)
    recorte = crear(glslTOP, 'recorte', 1, 16)
    recorte.par.pixeldat = codigo.name
    recorte.setInputs([video, siluetas[min(1, len(siluetas) - 1)]])
    tamano(recorte)
    cam5 = camara(5, recorte, 'zero')

    PORTADAS = [(1.0, gris), (1.5, calido), (1.0, pixel), (1.0, cam4), (1.0, cam5)]
    abajo = video
    for k, (prop, efecto) in enumerate(PORTADAS):
        n = k + 1
        r = crear(rectangleTOP, 'p%d_forma' % n, 3, k * 2)
        tamano(r)
        unidad(r.par.sizeunit, 'fraction')
        unidad(r.par.centerunit, 'fraction')
        r.par.fillcolorr = r.par.fillcolorg = r.par.fillcolorb = 1
        r.par.fillalpha = 0
        r.par.bgalpha = 0
        r.par.borderwidth = 0
        r.par.multrgbbyalpha = True
        r.store('prop', prop)
        for m, (cual, archivo) in enumerate(
                [('img', '%d.png' % n), ('mas', '%d_mascara.png' % n)]):
            j = k * 2 + m
            x = r
            if archivo in archivos:
                f = crear(moviefileinTOP, 'p%d_%s' % (n, cual), 0, j)
                f.par.file = CARPETA + archivo
                s = crear(resolutionTOP, 'p%d_%s_res' % (n, cual), 1, j)
                s.setInputs([f])
                tamano(s)
                t = crear(transformTOP, 'p%d_%s_mov' % (n, cual), 2, j)
                t.setInputs([s])
                unidad(t.par.tunit, 'fraction')
                t.par.extend = 'zero'
                x = crear(multiplyTOP, 'p%d_%s_x' % (n, cual), 4, j)
                x.setInputs([r, t])
            if cual == 'mas':
                y = crear(multiplyTOP, 'p%d_cam_x' % n, 5, j)
                # Guarda tu ultima imagen cuando la portada queda debajo
                foto = crear(cacheTOP, 'p%d_foto' % n, 4, 9 + n)
                foto.setInputs([efecto])
                foto.par.cachesize = 1
                foto.par.outputindex = 0
                foto.par.active = True
                y.setInputs([x, foto])
                x = y
            ov = crear(overTOP, 'p%d_%s_over' % (n, cual), 6, j)
            ov.setInputs([x, abajo])
            abajo = ov
    p.op('mezcla').setInputs([contorno, abajo])

    # Conservar la sensibilidad que ya tenias
    g = p.op('gestos')
    def ajuste(nombre, base):
        m = re.search(nombre + r'\s*=\s*([\d.]+)', g.text)
        return m.group(1) if m else base
    cab = '''CERRADO = %s   # sube este numero si le cuesta detectar
ABIERTO = %s   # hay que abrir mas que esto para volver a usar
JUNTAS = 6       # cuadros de tolerancia entre el pellizco de una mano y la otra
ELASTICO = 1.15  # 1.0 = el album nunca se estira; 1.3 = se estira mas para llenar
AJUSTAR = True   # False para apagar el ajuste automatico de la cara
W, H, TOTAL = %d, %d, %d
''' % (max(float(ajuste('CERRADO', '0.45')), 0.45),
       max(float(ajuste('ABIERTO', '0.62')), 0.62), W, H, TOTAL)
    g.text = cab + '''
import json

# Por portada: cara (x, y desde arriba, alto) y ventana (izq, arriba, der, abajo),
# todo como fraccion de la portada
LUGAR = {
	1: ((0.46, 0.42, 0.25), (0.115, 0.145, 0.905, 0.862)),
	2: ((0.265, 0.55, 0.32), (0.06, 0.175, 0.482, 0.835)),
	3: ((0.50, 0.50, 0.24), (0.31, 0.31, 0.69, 0.69)),
	4: ((0.49, 0.46, 0.23), (0.262, 0.153, 0.738, 0.866)),
	5: ((0.50, 0.55, 0.45), None),
}

def dist(h, a, b):
	c = op('puntos')
	dx = c['h%d:%s:x' % (h, a)] - c['h%d:%s:x' % (h, b)]
	dy = (c['h%d:%s:y' % (h, a)] - c['h%d:%s:y' % (h, b)]) * H / W
	return (dx * dx + dy * dy) ** 0.5

def apertura(h):
	palma = dist(h, 'wrist', 'middle_finger_mcp')
	if palma < 0.005:
		return None
	return dist(h, 'thumb_tip', 'index_finger_tip') / palma

def dibujar_caja():
	# Una esquina del cuadro en cada mano: sigue ancho y alto por separado
	r = op('manos_raw')
	v = [float(r['h%d:pinch_midpoint:%s' % (h, q)]) for h in (1, 2) for q in 'xy']
	k = op('caja').par
	if v[0] == 0 or v[2] == 0:
		# Si se pierde una mano un instante, el cuadro espera en su lugar
		f = me.fetch('sin_mano', 99) + 1
		me.store('sin_mano', f)
		if f == 10:
			k.fillalpha = 0
			me.store('manos', None)
		return
	me.store('sin_mano', 0)
	a = me.fetch('manos', None)
	if a:
		v = list(v)
		for i in (0, 2):
			# Quieto: suave para que no tiemble. Rapido: casi sin retraso
			salto = abs(v[i] - a[i]) + abs(v[i + 1] - a[i + 1])
			g = min(1.0, 0.35 + salto * 12)
			v[i] = a[i] + (v[i] - a[i]) * g
			v[i + 1] = a[i + 1] + (v[i + 1] - a[i + 1]) * g
	me.store('manos', v)
	k.sizex, k.sizey = abs(v[0] - v[2]), abs(v[1] - v[3])
	k.centerx, k.centery = (v[0] + v[2]) / 2 - 0.5, (v[1] + v[3]) / 2 - 0.5
	k.fillalpha = 1

def estampar():
	n = me.fetch('num', 0) + 1
	if n > TOTAL:
		for i in range(1, TOTAL + 1):
			op('p%d_forma' % i).par.fillalpha = 0
		me.store('num', 0)
		return
	c = op('caja')
	w, h = c.par.sizex.eval() * W, c.par.sizey.eval() * H
	x, y = c.par.centerx.eval(), c.par.centery.eval()
	if w < 60 or h < 60:
		return
	r = op('p%d_forma' % n)
	prop = r.fetch('prop')
	aw, ah = w, h
	if n == 5:
		# Los edificios llenan el cuadro exacto y se recorta lo que sobra
		if w / h > prop:
			ah = w / prop
		else:
			aw = h * prop
	else:
		# Sin rellenos: el album toma la forma del cuadro hasta donde permite
		# ELASTICO; si el cuadro es mas alargado, conserva su misma area
		forma = limitar(w / h, prop / ELASTICO, prop * ELASTICO)
		area = w * h
		h = (area / forma) ** 0.5
		w = h * forma
		aw, ah = w, h
	r.par.sizex, r.par.sizey = w / W, h / H
	r.par.centerx, r.par.centery = x, y
	r.par.fillalpha = 1
	w, h = aw, ah
	if n == 3:
		# Unos 11 cuadros dentro del marco dorado
		cuadro = max(w * 0.38 / 11, 4)
		op('chico').par.resolutionw = max(int(W / cuadro), 8)
		op('chico').par.resolutionh = max(int(H / cuadro), 8)
	w, h = w / W, h / H
	for cual in ('img', 'mas'):
		t = op('p%d_%s_mov' % (n, cual))
		if t:
			t.par.sx, t.par.sy = w, h
			t.par.tx, t.par.ty = x, y
	# Solo la portada nueva queda en vivo; las de abajo se congelan
	for i in range(1, TOTAL + 1):
		f = op('p%d_foto' % i)
		if i == n:
			f.lock = False
			f.par.active = True
		elif not f.lock:
			f.par.active = False
			f.lock = True
	t = op('p%d_cam' % n)
	t.par.sx, t.par.sy, t.par.tx, t.par.ty = 1, 1, 0, 0
	me.store('ajustada', False)
	me.store('dentro', False)
	me.store('num', n)

def leer_cara():
	"""Cara mas grande: centro x, y (0 = centro de la pantalla) y alto."""
	ruta = me.fetch('ruta_cara', None)
	d = op(ruta) if ruta else None
	if d is None:
		# Se busca una sola vez: recorrer el plugin en cada cuadro es lento
		d = op('MediaPipe').findChildren(name='face_detector_results')
		if not d:
			return None
		d = d[0]
		me.store('ruta_cara', d.path)
	try:
		msg = json.loads(d.text)
		cajas = [k['boundingBox'] for k in msg['faceDetectorResults']['detections']]
		b = max(cajas, key=lambda k: k['height'])
		rw, rh = msg['resolution']['width'], msg['resolution']['height']
		return ((b['originX'] + b['width'] / 2) / rw - 0.5,
			0.5 - (b['originY'] + b['height'] / 2) / rh, b['height'] / rh)
	except (IndexError, KeyError, TypeError, ValueError):
		return None

def limitar(v, a, b):
	return max(a, min(b, v))

def encuadrar(n, cara):
	# Se calcula UNA vez por portada y queda fijo: sin zoom mientras te mueves
	(u, v, alto), ven = LUGAR[n]
	if ven:
		r = op('p%d_img_mov' % n).par
		w, h, x, y = r.sx.eval(), r.sy.eval(), r.tx.eval(), r.ty.eval()
	else:
		r = op('p%d_forma' % n).par
		w, h, x, y = r.sizex.eval(), r.sizey.eval(), r.centerx.eval(), r.centery.eval()
	s = limitar(alto * h / max(cara[2], 0.02), 0.25, 4)
	if ven:
		# El video siempre debe tapar toda la ventana
		a, b = x + (ven[0] - 0.5) * w, x + (ven[2] - 0.5) * w
		c, d = y + (0.5 - ven[3]) * h, y + (0.5 - ven[1]) * h
		s = max(s, b - a, d - c)
	tx = x + (u - 0.5) * w - s * cara[0]
	ty = y + (0.5 - v) * h - s * cara[1]
	if ven:
		tx = limitar(tx, b - s / 2, a + s / 2)
		ty = limitar(ty, d - s / 2, c + s / 2)
	else:
		# El cuerpo recortado debe llegar hasta abajo de la portada
		ty = min(ty, y - h / 2 + s / 2)
	t = op('p%d_cam' % n)
	t.par.sx, t.par.sy, t.par.tx, t.par.ty = s, s, tx, ty

def ajustar():
	nueva = leer_cara()
	if nueva:
		ultimas = (me.fetch('ultimas', []) + [nueva])[-9:]
		me.store('ultimas', ultimas)
		# Mediana: ignora brincos cuando una mano tapa la cara
		cara = tuple(sorted(q)[len(q) // 2] for q in zip(*ultimas))
		me.store('cara', cara)
		me.store('perdida', 0)
	else:
		me.store('perdida', me.fetch('perdida', 0) + 1)
	cara = me.fetch('cara', None)
	n = me.fetch('num', 0)
	if n == 0 or cara is None:
		return
	r = op('p%d_forma' % n)
	antes = me.fetch('dentro', False)
	k = 0.62 if antes else 0.5
	dentro = (me.fetch('perdida', 0) < 12
		and abs(cara[0] - r.par.centerx.eval()) < r.par.sizex.eval() * k
		and abs(cara[1] - r.par.centery.eval()) < r.par.sizey.eval() * k)
	if dentro and AJUSTAR and not me.fetch('ajustada', False):
		encuadrar(n, cara)
		me.store('ajustada', True)
	if dentro != antes:
		me.store('dentro', dentro)
		# Si te sales, la portada conserva tu ultima imagen
		op('p%d_foto' % n).par.active = dentro

def pellizco():
	# Cada mano recuerda unos cuadros su pellizco: no tienen que ser simultaneos
	a, b = apertura(1), apertura(2)
	if a is None or b is None:
		return
	ca = 0 if a < CERRADO else me.fetch('ca', 99) + 1
	cb = 0 if b < CERRADO else me.fetch('cb', 99) + 1
	if a > ABIERTO and b > ABIERTO:
		# Manos abiertas: listo para otro, y se olvida el pellizco anterior
		me.store('listo', True)
		ca = cb = 99
	me.store('ca', ca)
	me.store('cb', cb)
	if ca <= JUNTAS and cb <= JUNTAS and me.fetch('listo', True):
		me.store('listo', False)
		me.store('ca', 99)
		me.store('cb', 99)
		estampar()

def buscar_silueta():
	# Prueba las salidas hasta hallar la que marca cara y cuerpo, no el fondo
	if me.fetch('silueta', None) or me.fetch('perdida', 99) > 0:
		return
	k = me.fetch('intentos', 0) + 1
	me.store('intentos', k)
	if k % 20 or k > 6000:
		return
	x, y, h = me.fetch('cara')
	puntos = ((x, y), (x, y - h * 1.1), (-0.47, 0.45), (0.47, 0.45))
	notas = []
	for i in range(1, 20):
		o = op('sil%d' % i)
		if not o:
			break
		v = [o.sample(u=limitar(a + 0.5, 0.02, 0.98), v=limitar(b + 0.5, 0.02, 0.98))[0]
			for a, b in puntos]
		notas.append((o.name, [round(q, 2) for q in v]))
		if v[0] > 0.6 and v[1] > 0.6 and v[2] < 0.3 and v[3] < 0.3:
			op('recorte').setInputs([op('video'), o])
			me.store('silueta', o.name)
			print('SILUETA LISTA:', o.name)
			return
	if k in (600, 1800):
		print('SIN SILUETA [cara, cuerpo, esquina, esquina]:', notas)

def silueta_si_hace_falta():
	# Es lo mas pesado: solo se prende para la portada 5 (desde que sale la 4)
	if not me.fetch('silueta', None):
		return
	quiere = me.fetch('num', 0) >= TOTAL - 1
	if me.fetch('sil_on', True) != quiere:
		me.store('sil_on', quiere)
		op('MediaPipe').par.Detectsegments = quiere
		op('image_segmentation').allowCooking = quiere

def onFrameStart(frame=0):
	dibujar_caja()
	pellizco()
	ajustar()
	buscar_silueta()
	silueta_si_hace_falta()
'''
    g.store('num', 0)
    g.store('silueta', None)
    g.store('intentos', 0)
    g.store('sil_on', True)
    g.store('ruta_cara', None)
    g.store('ultimas', [])
    g.store('perdida', 99)
    g.store('dentro', False)
    g.par.framestart = True
    # Aligerar: sin miniaturas y a 30 cuadros parejos
    for o in p.children:
        o.viewer = False
    p.op('final').viewer = True
    for n in range(1, TOTAL + 1):
        p.op('p%d_foto' % n).par.active = False
        p.op('p%d_foto' % n).lock = True
    project.cookRate = 30
    print('LISTO 11:', W, 'x', H)
