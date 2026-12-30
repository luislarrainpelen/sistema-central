"""Prepara la bóveda: crea sus carpetas y una nota de ejemplo de cada tipo.

Uso (normalmente una sola vez, desde la carpeta codigo):
    ..\\.venv\\Scripts\\python.exe crear_boveda.py
Lee "config.toml" (en la misma carpeta que este archivo).
Nunca borra ni reemplaza nada: si ya existe una nota con el mismo nombre, la deja como está.
"""
import sys
import tomllib  # lector de archivos .toml incluido en Python 3.11+
from datetime import date
from pathlib import Path

# Símbolos que pueden hacer fallar Obsidian móvil con sincronizadores
SIMBOLOS_PROHIBIDOS = "#%"

# Notas iniciales, con el formato de docs/Nota.md. {fecha} se cambia por la fecha de hoy.
# Son inventadas: se pueden editar o borrar en Obsidian.
NOTAS = {
    "Areas/Casa.md": """---
tipo: area
estado: activa
actualizado: {fecha}
---
# Casa

## Propósito
Nota de ejemplo. Mantener la casa ordenada y en buen estado.

## Qué significa mantenerla
Orden diario y arreglos al día.

## Enlaces útiles
- [[Pintar la cocina]]
- [[Ordenar 10 minutos]]
""",
    "Proyectos/Pintar la cocina.md": """---
tipo: proyecto
estado: activo
area: "[[Casa]]"
proximo_paso: "Medir las paredes"
actualizado: {fecha}
auto_ia: false
vence:
---
# Pintar la cocina

## Resultado esperado
Nota de ejemplo. La cocina queda pintada y ordenada.

## Situación actual
Falta medir y elegir el color.

## Decisiones

## Enlaces y recursos
- [[Como elegir pintura]]
""",
    "Habitos/Ordenar 10 minutos.md": """---
tipo: habito
frecuencia: diaria
area: "[[Casa]]"
meta_dias: 30
---
# Ordenar 10 minutos

## Qué cuenta como cumplido
Ordenar una parte de la casa durante al menos 10 minutos.

## Notas
Nota de ejemplo.

## Registro
""",
    "Listas/Entrada y revision.md": """---
tipo: lista
estado: activa
actualizado: {fecha}
---
# Entrada y revisión

- [ ] Ejemplo: idea que todavía no sé dónde guardar
""",
    "Listas/Pendientes.md": """---
tipo: lista
estado: activa
actualizado: {fecha}
---
# Pendientes

- [ ] Ejemplo: ordenar las herramientas
	- [ ] Separar lo que ya no sirve
""",
    "Recursos/Como elegir pintura.md": """---
tipo: recurso
actualizado: {fecha}
area: "[[Casa]]"
fuente:
---
# Cómo elegir pintura

## Idea central
Nota de ejemplo. Probar el color en un trozo de pared antes de comprar toda la pintura.

## Para qué podría servir
Para decidir el color de una habitación.

## Relacionado
- [[Pintar la cocina]]
""",
}


def leer_config(ruta_config):
    # tomllib exige abrir el archivo en modo binario ("rb")
    with open(ruta_config, "rb") as archivo:
        return tomllib.load(archivo)


def validar_nombres(carpetas):
    # Revisa que ningún nombre contenga símbolos prohibidos
    for nombre in carpetas:
        if any(simbolo in nombre for simbolo in SIMBOLOS_PROHIBIDOS):
            sys.exit(f"Nombre no permitido (contiene # o %): {nombre}")


def validar_separacion(boveda, carpeta_codigo):
    # El código y la bóveda deben vivir en carpetas separadas
    if boveda == carpeta_codigo or carpeta_codigo in boveda.parents:
        sys.exit("La bóveda no puede estar dentro de la carpeta del código.")
    if boveda in carpeta_codigo.parents:
        sys.exit("El código no puede estar dentro de la bóveda.")


def crear_estructura(boveda, carpetas):
    # Crea cada carpeta; si ya existe, la deja como está (exist_ok=True)
    for nombre in carpetas:
        destino = boveda / nombre
        existia = destino.exists()
        destino.mkdir(parents=True, exist_ok=True)
        estado = "ya existía" if existia else "creada"
        print(f"{estado:11} {destino}")


def crear_notas(boveda, hoy):
    # Crea las notas de ejemplo que falten. El modo "x" impide reemplazar una nota.
    for nombre, texto in NOTAS.items():
        ruta = boveda / nombre
        ruta.parent.mkdir(parents=True, exist_ok=True)
        try:
            with open(ruta, "x", encoding="utf-8", newline="\n") as archivo:
                archivo.write(texto.replace("{fecha}", hoy.isoformat()))
            estado = "creada"
        except FileExistsError:
            estado = "ya existía"
        print(f"{estado:11} {ruta}")


def main():
    # Carpeta donde está este script (la del código)
    carpeta_codigo = Path(__file__).resolve().parent
    ruta_config = carpeta_codigo / "config.toml"

    if not ruta_config.exists():
        sys.exit("Falta config.toml: copia config.ejemplo.toml como config.toml y ajústalo.")

    config = leer_config(ruta_config)
    try:
        boveda = Path(config["rutas"]["boveda"]).resolve()
        carpetas = config["carpetas"]["estructura"]
    except KeyError as error:
        sys.exit(f"Falta esta clave en config.toml: {error}")

    validar_nombres(carpetas)
    validar_separacion(boveda, carpeta_codigo)
    crear_estructura(boveda, carpetas)
    crear_notas(boveda, date.today())
    print("Listo. Copia docs/Nota.md y docs/Reglas_boveda.md a la carpeta principal de tu bóveda.")


if __name__ == "__main__":
    main()
