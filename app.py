"""Centro de control, módulo Proyectos (Fase 1). Solo lee la bóveda.

Layout: centered y sin sidebar (por ahora hay una sola vista; la navegación
multipágina llega en la Fase 2).
Abrir (desde la carpeta codigo):
    ..\\.venv\\Scripts\\python.exe -m streamlit run app.py
"""
from pathlib import Path

import streamlit as st

import lector
import ui

ui.setup_page("Proyectos")


def cargar_datos():
    # Lee config.toml y la bóveda en cada recarga (sin caché: así se ven los cambios de Obsidian)
    config = lector.cargar_config()
    boveda = Path(config["rutas"]["boveda"])
    if not boveda.is_dir():
        raise FileNotFoundError(f"no encuentro la bóveda en {boveda}")
    notas, errores, conflictos = lector.leer_boveda(boveda, config["carpetas"]["datos"])
    return boveda, notas, errores, conflictos


def filas_tabla(proyectos):
    # Una fila por proyecto, con nombres de columna en español y fechas DD/MM/AAAA
    return [
        {
            "Proyecto": p["nombre"],
            "Área": p["area"] or "",
            "Próximo paso": p["proximo_paso"] or "",
            "Actualizado": lector.fecha_texto(p["actualizado"]),
            "Vence": lector.fecha_texto(p["vence"]),
        }
        for p in proyectos
    ]


def mostrar_proyectos(proyectos):
    # Estado vacío, o la cantidad de proyectos y la tabla
    if not proyectos:
        st.info("No hay proyectos activos. Crea uno en Proyectos/ con estado: activo.",
                icon=":material/info:")
        return
    cantidad = len(proyectos)
    st.caption(f"{cantidad} proyecto activo" if cantidad == 1 else f"{cantidad} proyectos activos")
    st.dataframe(filas_tabla(proyectos), hide_index=True)
    for p in proyectos:
        for aviso in p["avisos"]:
            st.warning(f"{p['nombre']}: {aviso}", icon=":material/warning:")


def mostrar_problemas(boveda, errores, conflictos):
    # Notas que el lector saltó: errores de formato y conflictos de Syncthing
    total = len(errores) + len(conflictos)
    if total == 0:
        return
    with st.expander(f"Notas por revisar ({total})", icon=":material/error:"):
        for ruta, mensaje in errores:
            st.text(f"Error de formato · {ruta.relative_to(boveda)}: {mensaje}")
        for ruta in conflictos:
            st.text(f"Conflicto de Syncthing · {ruta.relative_to(boveda)}")


# Vista: título → contexto → resultado
st.title("Proyectos")
try:
    boveda, notas, errores, conflictos = cargar_datos()
except (SystemExit, FileNotFoundError, KeyError) as error:
    st.error(f"No pude leer la bóveda ({error}). Revisa config.toml.", icon=":material/error:")
    st.stop()

mostrar_proyectos(lector.proyectos_activos(notas))
mostrar_problemas(boveda, errores, conflictos)
