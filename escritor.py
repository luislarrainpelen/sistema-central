"""Única parte de la app que escribe en la bóveda (Fases 2, 3 y 4).

Reglas (decididas el 21/12/2026):
- Solo escribe en notas dentro de las carpetas de [carpetas] escritura de config.toml.
- Marcar: agrega "- [x] DD/MM/AAAA" bajo "## Registro" (o marca una casilla
  vacía de esa fecha). Solo hoy o ayer. Nunca desmarca.
- Hábitos: crea la nota con la plantilla de Nota.md, cambia frecuencia, meta de
  días, área y las secciones de texto, o borra la nota (con confirmación en la app).
  No renombra notas ni toca el registro al editar.
- Listas: marca, desmarca, agrega, edita y borra casillas, y pone la fecha de hoy
  en actualizado. No borra listas. Antes de cambiar una casilla la busca
  de nuevo en la nota, por si la lista cambió mientras la página estaba abierta.
- Notas (solo en el PC): reemplaza la nota completa por el texto editado y pone la
  fecha de hoy en actualizado. Antes revisa el encabezado y que la nota no haya
  cambiado desde que se abrió. Un hábito no lleva actualizado: se revisan su
  frecuencia y su meta de días. No renombra ni borra notas.
- Crear nota (solo en el PC): crea proyectos, áreas, listas y recursos con la
  plantilla de Nota.md. Nunca reemplaza una nota que ya existe.
- Respeta el fin de línea de cada nota (Windows "\r\n" o Android "\n").
"""
import re
import unicodedata
from datetime import date, timedelta

import yaml

import habitos
import lector
import listas
import plantillas

CARPETA_HABITOS = "Habitos"
SECCION_DEFINICION = "## Qué cuenta como cumplido"
SECCION_NOTAS = "## Notas"
CARACTERES_PROHIBIDOS = re.compile(r'[#%/\\:*?"<>|\[\]^]')


# ---------- Comunes ----------

def ruta_permitida(ruta, boveda, carpetas_escritura):
    # True si la nota está dentro de alguna carpeta de escritura de la bóveda
    ruta = ruta.resolve()
    for nombre in carpetas_escritura:
        carpeta = (boveda / nombre).resolve()
        if ruta.is_relative_to(carpeta):
            return True
    return False


def revisar_permiso(ruta, boveda, carpetas_escritura):
    # Lanza ValueError si la app no puede escribir en esa ruta
    if not ruta_permitida(ruta, boveda, carpetas_escritura):
        raise ValueError(f"la app no tiene permiso para escribir en {ruta}")


def leer(ruta):
    # newline="" lee los saltos de línea tal como están en el archivo
    with open(ruta, encoding="utf-8", newline="") as archivo:
        return archivo.read()


def guardar(ruta, texto, nuevo=False):
    # "xb" crea el archivo y falla si ya existe; "wb" lo reemplaza.
    # Convierte el texto antes de abrir: si eso falla, la nota queda intacta.
    datos = texto.encode("utf-8")
    with open(ruta, "xb" if nuevo else "wb") as archivo:
        archivo.write(datos)


def fin_de_linea(texto):
    return "\r\n" if "\r\n" in texto else "\n"


def es_titulo(linea):
    # Títulos de nivel 1 o 2, que cierran una sección
    return linea.startswith("# ") or linea.startswith("## ")


def limites_seccion(lineas, titulo):
    # (inicio, fin) de una sección: índice de su título y del siguiente título; None si no existe
    inicio = next((i for i, l in enumerate(lineas) if l.strip() == titulo), None)
    if inicio is None:
        return None
    fin = next((i for i in range(inicio + 1, len(lineas)) if es_titulo(lineas[i])), len(lineas))
    return inicio, fin


# ---------- Marcar ----------

def agregar_al_registro(texto, fecha_texto):
    # Devuelve el texto nuevo con la fecha marcada, o None si ya estaba marcada
    salto = fin_de_linea(texto)
    lineas = texto.split(salto)
    marcada = f"- [x] {fecha_texto}"
    vacia = f"- [ ] {fecha_texto}"

    limites = limites_seccion(lineas, habitos.TITULO_REGISTRO)
    if limites is None:
        # Sin sección: se agrega al final de la nota
        while lineas and lineas[-1].strip() == "":
            lineas.pop()
        return salto.join(lineas + ["", habitos.TITULO_REGISTRO, marcada, ""])

    inicio, fin = limites
    for i in range(inicio + 1, fin):
        if habitos.PATRON_MARCADA.match(lineas[i]) and fecha_texto in lineas[i]:
            return None  # ya estaba marcada
        if lineas[i].strip() == vacia:
            lineas[i] = lineas[i].replace("[ ]", "[x]", 1)  # marca la casilla vacía
            return salto.join(lineas)

    # Inserta después de la última línea con texto de la sección
    ultima = inicio
    for i in range(inicio + 1, fin):
        if lineas[i].strip():
            ultima = i
    lineas.insert(ultima + 1, marcada)
    return salto.join(lineas)


def revisar_fecha(fecha, hoy):
    # Lanza ValueError si la fecha no es hoy ni ayer
    if fecha not in (hoy, hoy - timedelta(days=1)):
        raise ValueError("solo se puede marcar hoy o ayer")


def marcar_habito(ruta, fecha, boveda, carpetas_escritura, hoy=None):
    # Marca el hábito en la fecha dada. Devuelve True si escribió, False si ya estaba.
    # Lanza ValueError si la nota o la fecha no están permitidas.
    revisar_fecha(fecha, hoy or date.today())
    revisar_permiso(ruta, boveda, carpetas_escritura)
    nuevo = agregar_al_registro(leer(ruta), fecha.strftime("%d/%m/%Y"))
    if nuevo is None:
        return False
    guardar(ruta, nuevo)
    return True


# ---------- Crear ----------

def nombre_archivo(nombre):
    # "Meditación diaria" -> "Meditacion diaria" (sin tildes, ñ ni símbolos problemáticos)
    sin_tildes = unicodedata.normalize("NFKD", nombre)
    sin_tildes = "".join(c for c in sin_tildes if not unicodedata.combining(c))
    limpio = CARACTERES_PROHIBIDOS.sub("", sin_tildes)
    return " ".join(limpio.split()).strip(" .")


def valor_area(area):
    # Área como enlace entre comillas, igual que en Nota.md
    return f'"[[{area}]]"'


def revisar_metas(frecuencia, meta_dias):
    # Lanza ValueError si la frecuencia o la meta de días (opcional) no son válidas
    if frecuencia not in habitos.FRECUENCIAS:
        raise ValueError(f"frecuencia no válida: {frecuencia}")
    if meta_dias is not None and not habitos.es_meta_dias(meta_dias):
        raise ValueError(f"meta de días no válida: {meta_dias}")


def plantilla_habito(nombre, frecuencia, meta_dias, area, definicion):
    # Bloque de hábito de Nota.md, sin registro en el YAML y con ## Registro al final
    lineas = ["---", "tipo: habito", f"frecuencia: {frecuencia}"]
    if meta_dias:
        lineas.append(f"meta_dias: {meta_dias}")
    if area:
        lineas.append(f"area: {valor_area(area)}")
    lineas += ["---", f"# {' '.join(nombre.split())}", "", SECCION_DEFINICION, definicion.strip(), "",
               SECCION_NOTAS, "", habitos.TITULO_REGISTRO, ""]
    return "\n".join(lineas)


def crear_habito(boveda, carpetas_escritura, nombre, frecuencia, meta_dias, area, definicion):
    # Crea Habitos/<nombre>.md. Devuelve la ruta. Lanza ValueError si algo no es válido.
    archivo = nombre_archivo(nombre)
    if not archivo:
        raise ValueError("escribe un nombre para el hábito")
    revisar_metas(frecuencia, meta_dias)
    ruta = boveda / CARPETA_HABITOS / f"{archivo}.md"
    revisar_permiso(ruta, boveda, carpetas_escritura)
    if ruta.exists():
        raise ValueError(f"ya existe una nota {ruta.name}")
    ruta.parent.mkdir(exist_ok=True)  # solo si Habitos/ aún no existe en la bóveda
    guardar(ruta, plantilla_habito(nombre, frecuencia, meta_dias, area, definicion), nuevo=True)
    return ruta


# ---------- Editar ----------

def poner_propiedad(lineas, clave, valor):
    # Cambia "clave: ..." dentro del encabezado YAML; valor None quita la línea.
    # Devuelve las líneas nuevas. Lanza ValueError si la nota no tiene encabezado.
    if not lineas or lineas[0].strip() != "---":
        raise ValueError("la nota no tiene encabezado YAML")
    cierre = next((i for i in range(1, len(lineas)) if lineas[i].strip() == "---"), None)
    if cierre is None:
        raise ValueError("el encabezado no tiene la línea de cierre '---'")
    posicion = next((i for i in range(1, cierre) if lineas[i].startswith(f"{clave}:")), None)
    if posicion is not None and valor is None:
        return lineas[:posicion] + lineas[posicion + 1:]
    if posicion is not None:
        return lineas[:posicion] + [f"{clave}: {valor}"] + lineas[posicion + 1:]
    if valor is None:
        return lineas
    return lineas[:cierre] + [f"{clave}: {valor}"] + lineas[cierre:]


def poner_seccion(lineas, titulo, texto):
    # Reemplaza el contenido de una sección "## ...". Si no existe y hay texto,
    # la crea antes de ## Registro (o al final de la nota).
    contenido = texto.strip().splitlines()
    limites = limites_seccion(lineas, titulo)
    if limites:
        inicio, fin = limites
        separador = [""] if fin < len(lineas) else []
        return lineas[:inicio + 1] + contenido + separador + lineas[fin:]
    if not contenido:
        return lineas
    registro = limites_seccion(lineas, habitos.TITULO_REGISTRO)
    if registro:
        posicion = registro[0]
        return lineas[:posicion] + [titulo] + contenido + [""] + lineas[posicion:]
    while lineas and lineas[-1].strip() == "":
        lineas = lineas[:-1]
    return lineas + ["", titulo] + contenido + [""]


def editar_habito(ruta, boveda, carpetas_escritura, frecuencia, meta_dias, area, definicion, notas):
    # Cambia frecuencia, meta de días, área y las secciones de texto. No toca el registro ni el nombre.
    revisar_metas(frecuencia, meta_dias)
    revisar_permiso(ruta, boveda, carpetas_escritura)
    texto = leer(ruta)
    salto = fin_de_linea(texto)
    lineas = texto.split(salto)
    lineas = poner_propiedad(lineas, "registro", None)  # propiedad antigua: el registro va en el cuerpo
    lineas = poner_propiedad(lineas, "frecuencia", frecuencia)
    lineas = poner_propiedad(lineas, "meta_dias", meta_dias)  # None quita la línea
    lineas = poner_propiedad(lineas, "area", valor_area(area) if area else None)
    lineas = poner_seccion(lineas, SECCION_DEFINICION, definicion)
    lineas = poner_seccion(lineas, SECCION_NOTAS, notas)
    guardar(ruta, salto.join(lineas))


# ---------- Eliminar ----------

def eliminar_habito(ruta, boveda, carpetas_escritura):
    # Borra la nota del hábito de verdad (no pasa por la papelera)
    revisar_permiso(ruta, boveda, carpetas_escritura)
    ruta.unlink()


# ---------- Listas ----------

def texto_elemento(texto):
    # Texto de una casilla, en una sola línea
    limpio = " ".join(texto.split())
    if not limpio:
        raise ValueError("escribe un texto")
    return limpio


def ubicar(lineas, elemento):
    # Busca la casilla en la versión actual de la nota: mismo texto y misma posición,
    # o la única con ese texto. Lanza ValueError si ya no está o hay dudas.
    principales = listas.leer_elementos(lineas)
    todas = principales + [s for e in principales for s in e["subcasillas"]]
    iguales = [c for c in todas if (c["texto"], c["principal"]) == (elemento["texto"], elemento["principal"])]
    misma = [c for c in iguales if c["numero"] == elemento["numero"]]
    if misma:
        return misma[0]
    if len(iguales) != 1:
        raise ValueError("la lista cambió mientras la mirabas; inténtalo de nuevo")
    return iguales[0]


def marcar_elemento(lineas, elemento, hecho):
    # Marca o desmarca solo esa casilla. None si ya estaba así.
    actual = ubicar(lineas, elemento)
    if actual["hecho"] == hecho:
        return None
    nueva = listas.PATRON_CASILLA.sub(lambda m: f"{m[1]}{m[2]}{'x' if hecho else ' '}{m[4]}{m[5]}{m[6]}",
                                      lineas[actual["linea"]])
    return lineas[:actual["linea"]] + [nueva] + lineas[actual["linea"] + 1:]


def agregar_elemento(lineas, texto):
    # Agrega un elemento principal después del último de la lista
    nueva = f"- [ ] {texto_elemento(texto)}"
    elementos = listas.leer_elementos(lineas)
    if elementos:
        fin = elementos[-1]["fin"]
        return lineas[:fin] + [nueva] + lineas[fin:]
    while lineas and not lineas[-1].strip():
        lineas = lineas[:-1]
    return lineas + ["", nueva, ""]


def agregar_subcasilla(lineas, elemento, texto):
    # Agrega una subcasilla al final del elemento, con la sangría de las que ya tiene
    actual = ubicar(lineas, elemento)
    sangria = actual["subcasillas"][0]["sangria"] if actual["subcasillas"] else "\t"
    nueva = f"{sangria}- [ ] {texto_elemento(texto)}"
    return lineas[:actual["fin"]] + [nueva] + lineas[actual["fin"]:]


def editar_elemento(lineas, elemento, texto):
    # Cambia solo el texto de la casilla. None si es el mismo.
    nuevo = texto_elemento(texto)
    if nuevo == elemento["texto"]:
        return None
    actual = ubicar(lineas, elemento)
    nueva = listas.PATRON_CASILLA.sub(lambda m: f"{m[1]}{m[2]}{m[3]}{m[4]}{nuevo}{m[6]}", lineas[actual["linea"]])
    return lineas[:actual["linea"]] + [nueva] + lineas[actual["linea"] + 1:]


def borrar_elemento(lineas, elemento):
    # Borra la casilla y, si es principal, todo lo que tiene con sangría debajo
    actual = ubicar(lineas, elemento)
    if actual["fin"] - actual["linea"] != elemento["fin"] - elemento["linea"]:
        raise ValueError("el elemento cambió mientras lo mirabas; inténtalo de nuevo")
    return lineas[:actual["linea"]] + lineas[actual["fin"]:]


def cambiar_lista(texto, hoy, accion, *datos):
    # Aplica una de las acciones anteriores al texto de la nota y actualiza la fecha.
    # Devuelve el texto nuevo, o None si no hay nada que cambiar.
    lineas = accion(re.split(r"\r?\n", texto), *datos)
    if lineas is None:
        return None
    return fin_de_linea(texto).join(poner_propiedad(lineas, "actualizado", hoy.isoformat()))


def modificar_lista(ruta, boveda, carpetas_escritura, hoy, accion, *datos):
    # Cambia una lista de la bóveda local. Devuelve True si escribió.
    revisar_permiso(ruta, boveda, carpetas_escritura)
    nuevo = cambiar_lista(leer(ruta), hoy, accion, *datos)
    if nuevo is None:
        return False
    guardar(ruta, nuevo)
    return True


# ---------- Notas ----------

def revisar_encabezado(texto):
    # Lanza ValueError, diciendo qué corregir, si el encabezado no está bien escrito
    encabezado, _ = lector.separar_encabezado(texto)
    if encabezado is None:
        raise ValueError("falta el encabezado: la nota debe empezar con una línea '---'")
    try:
        propiedades = yaml.safe_load(encabezado)
    except yaml.YAMLError as error:
        marca = getattr(error, "problem_mark", None)
        donde = f" cerca de la línea {marca.line + 2}" if marca else ""  # +2: cuenta desde 0 y falta el "---"
        raise ValueError(f"el encabezado tiene un error{donde}") from error
    except ValueError as error:  # una fecha imposible, como 2027-02-31
        raise ValueError("el encabezado tiene una fecha que no existe") from error
    if not isinstance(propiedades, dict):
        raise ValueError("el encabezado no tiene el formato 'propiedad: valor'")
    if not propiedades.get("tipo"):
        raise ValueError("falta tipo en el encabezado")
    vence = propiedades.get("vence")
    if vence not in (None, "") and not isinstance(vence, date):
        raise ValueError(f"vence no es una fecha válida ({vence}); usa AAAA-MM-DD")
    return propiedades


def revisar_habito(propiedades):
    # Lanza ValueError si la página Hábitos no podría leer el hábito
    if propiedades["tipo"] != "habito":
        raise ValueError("el tipo de esta nota debe ser habito")
    if not habitos.meta_semanal(propiedades.get("frecuencia")):
        raise ValueError(f"frecuencia no válida ({propiedades.get('frecuencia')}); usa diaria o N/semana")
    meta_dias = propiedades.get("meta_dias")
    if meta_dias is not None and not habitos.es_meta_dias(meta_dias):
        raise ValueError(f"meta_dias no válida ({meta_dias}); usa un número entero mayor que 0")


def en_una_forma(texto):
    # Texto con saltos "\n" y sin marca BOM, como lo entrega el cuadro de texto
    return texto.removeprefix("\ufeff").replace("\r\n", "\n")


def editar_nota(ruta, boveda, carpetas_escritura, original, nuevo, hoy):
    # Reemplaza la nota completa. original = contenido exacto del archivo al empezar a editar.
    # Devuelve True si escribió, False si no había cambios.
    revisar_permiso(ruta, boveda, carpetas_escritura)
    nuevo = en_una_forma(nuevo)
    if nuevo == en_una_forma(original):
        return False
    lineas = nuevo.split("\n")
    if ruta.is_relative_to(boveda / CARPETA_HABITOS):
        revisar_habito(revisar_encabezado(nuevo))  # un hábito no lleva actualizado
    else:
        lineas = poner_propiedad(lineas, "actualizado", hoy.isoformat())
        revisar_encabezado("\n".join(lineas))
    if not ruta.exists():
        raise ValueError("la nota ya no está en su carpeta: se movió, se renombró o se borró")
    if leer(ruta) != original:
        raise ValueError("la nota cambió en Obsidian mientras la editabas y no la sobrescribí. "
                         "Copia tu texto, pulsa Cancelar y edítala de nuevo")
    guardar(ruta, fin_de_linea(original).join(lineas))
    return True


# ---------- Crear nota ----------

def ruta_nueva(boveda, carpetas_escritura, tipo, titulo):
    # Dónde se guardará la nota. Lanza ValueError si falta el título, el permiso o ya existe.
    archivo = nombre_archivo(titulo)
    if not archivo:
        raise ValueError("escribe un título con letras o números")
    carpeta = plantillas.CARPETAS[tipo]
    ruta = boveda / carpeta / f"{archivo}.md"
    if not ruta_permitida(ruta, boveda, carpetas_escritura):
        raise ValueError(f'agrega "{carpeta}" a escritura en config.toml')
    if ruta.exists():
        raise ValueError(f"ya existe {carpeta}/{ruta.name}; usa otro título")
    return ruta


def revisar_nueva(propiedades, tipo):
    # Lanza ValueError si cambió el tipo, o si a un proyecto le falta el área o el próximo paso
    if propiedades["tipo"] != tipo:
        raise ValueError(f"el tipo de esta nota debe ser {tipo}")
    if tipo != "proyecto":
        return
    area = lector.limpiar_enlace(propiedades.get("area"))
    if not isinstance(area, str) or not area.strip():
        raise ValueError('falta el área; escríbela con comillas y corchetes, como "[[Salud]]"')
    if not str(propiedades.get("proximo_paso") or "").strip():
        raise ValueError("falta el próximo paso (proximo_paso)")


def crear_nota(boveda, carpetas_escritura, tipo, titulo, texto, hoy):
    # Crea la nota con el texto escrito y la fecha de hoy. Devuelve la ruta.
    ruta = ruta_nueva(boveda, carpetas_escritura, tipo, titulo)
    texto = "\n".join(poner_propiedad(en_una_forma(texto).split("\n"), "actualizado", hoy.isoformat()))
    revisar_nueva(revisar_encabezado(texto), tipo)
    ruta.parent.mkdir(exist_ok=True)  # solo si la carpeta aún no existe en la bóveda
    guardar(ruta, texto, nuevo=True)
    return ruta
