# Sistema central

Centro de control personal para una bóveda de Obsidian, hecho con Python y Streamlit. Muestra los proyectos activos con su próximo paso y permite llevar un registro de hábitos, usar listas con casillas y crear, leer y editar notas. Los datos son notas Markdown que siguen siendo tuyas y se pueden abrir sin la app.

> **In English:** a personal dashboard for an Obsidian vault, built with Python and Streamlit. It lists active projects, tracks habits, manages checklists and lets you create, browse and edit notes, storing everything as plain Markdown notes. It runs locally on your PC, with an optional login-protected web version for your phone. The interface and docs are in Spanish.

Es un proyecto personal en desarrollo, y puedes instalar tu propia copia. Funciona solo en el PC o también en el teléfono, con servicios gratuitos.

## Guías

| Documento | Para qué te sirve |
|---|---|
| [docs/como_funciona.md](docs/como_funciona.md) | Entender las partes del sistema, qué es opcional y dónde quedan tus datos |
| [docs/como_se_instala.md](docs/como_se_instala.md) | Instalar todo desde cero, en el PC y en el teléfono, y actualizarlo |
| [docs/app_telefono.md](docs/app_telefono.md) | Usar la app desde el teléfono (opcional) |
| [docs/google.md](docs/google.md) | Ver tus eventos y tareas de Google en la app (opcional) |
| [docs/Nota.md](docs/Nota.md) | Consultar el formato de cada tipo de nota. Se copia a tu bóveda |
| [docs/Reglas_boveda.md](docs/Reglas_boveda.md) | Saber cómo organizar y revisar tus notas. Se copia a tu bóveda |

## Qué hace

- **Hoy:** la página inicial. Muestra la Agenda (eventos de Google Calendar y tareas de Google Tasks del día), los proyectos atrasados o que vencen en los próximos 7 días y los hábitos, con un botón para marcarlos.
- **Proyectos:** lista los proyectos activos con su área, próximo paso y fechas.
- **Hábitos:** resumen semanal y mensual, gráficos, rachas y registro. Permite crear, editar, marcar (hoy o ayer) y eliminar hábitos.
- **Listas:** muestra cada lista con sus pendientes y completados. Permite marcar, desmarcar, agregar, editar y borrar elementos, con un nivel de subcasillas. Las listas se eliminan en Obsidian. También muestra tus tareas pendientes de Google Tasks, una lista a la vez y solo para ver.
- **Notas:** recorre Proyectos, Áreas, Hábitos y Recursos, busca en sus nombres y texto, y muestra a qué notas enlaza cada una y cuáles la enlazan. En el PC permite editar la nota completa. Las notas se renombran y se eliminan en Obsidian.
- **Crear nota (solo en el PC):** desde el menú lateral, crea un proyecto, un área, una lista o un recurso a partir de su plantilla. El archivo se crea al guardar y nunca reemplaza una nota que ya existe.
- **Versión para el teléfono (opcional):** muestra lo mismo desde Google Drive y permite marcar hábitos, y marcar, desmarcar y agregar elementos en las listas. Las notas solo se ven. Tiene acceso solo para tu cuenta de Google.

La conexión con Google Calendar y Tasks es opcional y de solo lectura.

La app no usa IA: los enlaces a Gemini y Claude solo abren esos sitios. En la bóveda, solo lee las carpetas que indicas en la configuración y solo escribe en las de la clave `escritura`.

## Instalación

Está probada en Windows con Python 3.14, y el teléfono, en Android. Sigue [docs/como_se_instala.md](docs/como_se_instala.md): empieza por la app del PC y suma después lo que quieras. Ahí también se explica cómo actualizarla sin instalar de nuevo.

Tu copia usa solo tus notas, tus cuentas y tu configuración. Nada de eso se guarda en este repositorio.

Si ya tenías notas, haz una copia de tu bóveda antes de usar la app por primera vez. **Eliminar un hábito en la app borra su nota de forma definitiva.**

## Formato de las notas

Estos son ejemplos. El formato completo está en [docs/Nota.md](docs/Nota.md).

Un proyecto es una nota dentro de `Proyectos/`:

```markdown
---
tipo: proyecto
estado: activo
area: "[[Casa]]"
proximo_paso: Pedir presupuesto
actualizado: 2026-01-15
vence: 2026-03-01
---
# Pintar la cocina
```

Un hábito es una nota dentro de `Habitos/`. La frecuencia es `diaria` o `N/semana`, con N de 1 a 6. `meta_dias` es opcional: el total de días que quieres marcar, aunque no sean seguidos. Al cumplir una meta puedes seguir marcando:

```markdown
---
tipo: habito
frecuencia: 3/semana
meta_dias: 100
area: "[[Salud]]"
---
# Leer

## Qué cuenta como cumplido
Leer al menos 10 páginas.

## Notas

## Registro
- [x] 14/01/2026
- [x] 15/01/2026
```

Una lista es una nota dentro de `Listas/`. Las subcasillas van con sangría (tabulación o espacios) debajo de su elemento, en un solo nivel. La app pone la fecha de hoy en `actualizado` con cada cambio:

```markdown
---
tipo: lista
estado: activa
actualizado: 2026-01-15
---
# Mudanza

- [ ] Preparar
	- [x] Medir los muebles
	- [ ] Pedir cajas
- [ ] Avisar el cambio de dirección
```

Áreas y recursos son notas dentro de `Areas/` y `Recursos/`, con `tipo: area` o `tipo: recurso`. Al editar una nota desde la app:

- Se revisa el encabezado: debe ir entre dos líneas `---`, tener `tipo` y, si lleva `vence`, una fecha `AAAA-MM-DD`.
- `actualizado` pasa a la fecha de hoy. Los hábitos no lo llevan: en ellos se revisan `frecuencia` y `meta_dias`.
- Si la nota cambió en Obsidian mientras la editabas, la app no la sobrescribe y conserva tu texto en pantalla.

## Versión para el teléfono

Se publica en Streamlit Community Cloud y lee las notas desde Google Drive. Los pasos están en [docs/app_telefono.md](docs/app_telefono.md).

## Google Calendar y Tasks

Los pasos para conectarlos, en el PC y en el teléfono, están en [docs/google.md](docs/google.md).

## Archivos

| Archivo | Qué hace |
|---|---|
| `app.py` | Páginas de la app y versión web |
| `lector.py` | Lee las notas de la bóveda |
| `habitos.py` | Calcula avances y rachas |
| `listas.py` | Lee las casillas de las listas |
| `plantillas.py` | Plantillas de «Crear nota» |
| `navegador.py` | Busca en las notas y resuelve sus enlaces |
| `escritor.py` | Única parte que escribe en la bóveda local |
| `drive.py` | Lee las notas de Drive y guarda los cambios de la versión web |
| `google_lectura.py` | Lee Google Calendar y Google Tasks |
| `autorizar_google.py` | Autoriza una vez esa lectura |
| `ui.py` | Configuración visual común |
| `crear_boveda.py` | Crea las carpetas de la bóveda y las notas de ejemplo |
| `config.ejemplo.toml` | Plantilla de la configuración del PC |
| `secrets.ejemplo.toml` | Plantilla de los Secrets de la versión web |

## Aportes

Son bienvenidos. Antes de escribir código, abre un *issue* para conversar la idea.

- Es un proyecto personal: el autor decide qué entra y no hay plazos de respuesta.
- Se prefiere código simple, con funciones cortas y comentarios en español.
- No incluyas claves, notas personales, `config.toml` ni `secrets.toml`, tampoco en los *issues*.

## Licencia

[MIT](LICENSE). El código se entrega sin garantía.
