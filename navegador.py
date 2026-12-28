"""Navegador de notas: lectura de la página Notas (Fase 3). Solo lee: no escribe archivos.

Muestra las notas de Proyectos, Areas, Habitos y Recursos, busca texto en ellas y
resuelve sus enlaces [[...]]. Los enlaces a listas también cuentan;
los que apuntan a otras carpetas o a notas que no existen quedan como no disponibles.
"""
import re
import unicodedata

# Carpeta: (título en la página, nombre de una nota de esa carpeta)
CARPETAS = {
    "Proyectos": ("Proyectos", "Proyecto"),
    "Areas": ("Áreas", "Área"),
    "Habitos": ("Hábitos", "Hábito"),
    "Recursos": ("Recursos", "Recurso"),
}
# Carpetas a las que puede llevar un enlace
TIPOS = {**{carpeta: tipo for carpeta, (_, tipo) in CARPETAS.items()}, "Listas": "Lista"}

# Un bloque de código o un trozo de `código`: ahí dentro no hay enlaces ni títulos
CODIGO = r"^[ \t]*(?P<valla>```|~~~).*?(?:^[ \t]*(?P=valla)|\Z)|`[^`\n]+`"
PATRON_ENLACE = re.compile(CODIGO + r"|!?\[\[(?P<enlace>[^\[\]\n]+)\]\]", re.MULTILINE | re.DOTALL)
PATRON_TITULO = re.compile(CODIGO + r"|^(?P<titulo>#{1,5}[ \t])", re.MULTILINE | re.DOTALL)
# Marcas al inicio de una línea: título, cita, lista o casilla
PATRON_MARCAS = re.compile(r"^\s*(?:(?:#{1,6}|>|[-*+]|\d+\.)\s+)*(?:\[.\]\s+)?")
LARGO_ANTES, LARGO_FRAGMENTO = 50, 140


# ---------- Notas ----------

def preparar(notas, boveda):
    # Notas de las carpetas de TIPOS, con su carpeta y su id ("Proyectos/Mudanza.md").
    # El id no cambia en la web, donde la ruta es una carpeta temporal.
    preparadas = []
    for nota in notas:
        relativa = nota["ruta"].relative_to(boveda)
        if relativa.parts[0] in TIPOS:
            preparadas.append({**nota, "id": relativa.as_posix(), "carpeta": relativa.parts[0]})
    return preparadas


def notas_de(notas, carpeta):
    # Notas de una carpeta: primero las activas y después el resto, por nombre
    propias = [n for n in notas if n["carpeta"] == carpeta]
    return sorted(propias, key=lambda n: (n["propiedades"].get("estado") not in ("activo", "activa"),
                                          sin_tildes(n["nombre"])))


def titulo_y_contenido(nota):
    # El primer "# ..." es el título (lleva tildes, a diferencia del nombre del archivo)
    cuerpo = nota["cuerpo"].lstrip("\n")
    primera, _, resto = cuerpo.partition("\n")
    if primera.startswith("# ") and primera[2:].strip():
        return primera[2:].strip(), resto.strip("\n")
    return nota["nombre"], cuerpo.rstrip()


def bajar_titulos(texto):
    # "## Sección" -> "### Sección": en la página, el título grande es el nombre de la nota
    return PATRON_TITULO.sub(lambda m: f"#{m[0]}" if m["titulo"] else m[0], texto)


# ---------- Enlaces ----------

def partir_enlace(enlace):
    # "Nota#Sección|alias" -> ("Nota", "alias"); sin alias, el texto es el enlace
    destino, _, alias = enlace.partition("|")
    destino = destino.rstrip("\\").strip()  # en las tablas, la barra se escribe \|
    return destino.split("#")[0].strip(), alias.strip() or destino


def cambiar_enlaces(texto, cambiar):
    # Reemplaza cada [[enlace]] por cambiar(destino, texto visible), sin tocar el código
    return PATRON_ENLACE.sub(lambda m: cambiar(*partir_enlace(m["enlace"])) if m["enlace"] else m[0], texto)


def destinos(nota):
    # Nombres a los que enlaza la nota, sin repetir: primero los del encabezado
    encontrados = {}

    def anotar(destino, visible):
        if destino:
            encontrados.setdefault(clave(destino), destino)
        return visible

    for valor in nota["propiedades"].values():
        for texto in valor if isinstance(valor, list) else [valor]:
            if isinstance(texto, str):
                cambiar_enlaces(texto, anotar)
    cambiar_enlaces(nota["cuerpo"], anotar)
    return list(encontrados.values())


def clave(destino):
    # Obsidian no distingue mayúsculas en los enlaces, y ".md" es opcional
    return unicodedata.normalize("NFC", destino).lower().removesuffix(".md")


def crear_indice(notas):
    # Busca una nota por su nombre o por su ruta ("Mudanza" o "Proyectos/Mudanza")
    indice = {}
    for nota in notas:
        indice.setdefault(clave(nota["nombre"]), nota)
        indice[clave(nota["id"])] = nota
    return indice


def enlaza_a(nota, indice):
    # [(destino, nota o None)] sin repetir notas; None = no disponible
    enlaces, vistas = [], {nota["id"]}
    for destino in destinos(nota):
        otra = indice.get(clave(destino))
        if otra and otra["id"] in vistas:
            continue
        if otra:
            vistas.add(otra["id"])
        enlaces.append((destino, otra))
    return enlaces


def la_enlazan(nota, notas, indice):
    return [otra for otra in notas if otra is not nota
            and any(indice.get(clave(destino)) is nota for destino in destinos(otra))]


# ---------- Búsqueda ----------

def sin_tildes(texto):
    # Minúsculas y sin tildes, con el mismo largo que el texto original en forma NFC
    return "".join(unicodedata.normalize("NFD", c)[0].lower()[:1] for c in unicodedata.normalize("NFC", texto))


def lineas_visibles(nota):
    # Próximo paso y texto de la nota (sin su título), sin marcas de Markdown ni corchetes de enlaces
    texto = f"{nota['propiedades'].get('proximo_paso') or ''}\n{titulo_y_contenido(nota)[1]}"
    texto = cambiar_enlaces(unicodedata.normalize("NFC", texto), lambda destino, visible: visible)
    return [PATRON_MARCAS.sub("", linea).replace("**", "").strip() for linea in texto.split("\n")]


def fragmento(nota, buscado):
    # Primera línea que coincide, como (antes, coincidencia, después); None si no hay
    for linea in lineas_visibles(nota):
        inicio = sin_tildes(linea).find(buscado)
        if inicio < 0:
            continue
        fin = inicio + len(buscado)
        desde = max(0, inicio - LARGO_ANTES)
        hasta = max(fin, desde + LARGO_FRAGMENTO)
        return (("…" if desde else "") + linea[desde:inicio], linea[inicio:fin],
                linea[fin:hasta] + ("…" if hasta < len(linea) else ""))
    return None


def buscar(notas, texto):
    # [(nota, fragmento)] en las carpetas de la página; primero las que coinciden en el nombre
    buscado = sin_tildes(" ".join(texto.split()))
    if not buscado:
        return []
    por_nombre, por_texto = [], []
    for carpeta in CARPETAS:
        for nota in notas_de(notas, carpeta):
            parte = fragmento(nota, buscado)
            nombres = f"{nota['nombre']}\n{titulo_y_contenido(nota)[0]}"
            if buscado in sin_tildes(nombres):
                por_nombre.append((nota, parte))
            elif parte:
                por_texto.append((nota, parte))
    return por_nombre + por_texto
