"""Única parte de la app que escribe en la bóveda (Fase 2).

Reglas (decididas el 21/12/2026):
- Solo escribe en notas dentro de las carpetas de [carpetas] escritura de config.toml.
- Marcar: agrega "- [x] DD/MM/AAAA" bajo "## Registro" (o marca una casilla
  vacía de esa fecha). Solo hoy o ayer. Nunca desmarca.
- Hábitos: crea la nota con la plantilla de Nota.md, cambia frecuencia, meta de
  días, área y las secciones de texto, o borra la nota (con confirmación en la app).
  No renombra notas ni toca el registro al editar.
- Listas: marca, desmarca, agrega, edita y borra casillas, y pone la fecha de hoy
  en actualizado. No crea ni borra listas. Antes de cambiar una casilla la busca
  de nuevo en la nota, por si la lista cambió mientras la página estaba abierta.
- Respeta el fin de línea de cada nota (Windows "\r\n" o Android "\n").
"""
import re
import unicodedata
from datetime import date, timedelta

import habitos
import listas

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
    # "x" crea el archivo y falla si ya existe; "w" lo reemplaza
    with open(ruta, "x" if nuevo else "w", encoding="utf-8", newline="") as archivo:
        archivo.write(texto)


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
