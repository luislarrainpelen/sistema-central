# Reglas de funcionamiento de la bóveda

Este documento define cómo organizar, conectar y mantener las notas de la bóveda de Obsidian. Se lee junto con `Nota.md`.

- `Reglas_boveda.md`: explica la lógica del sistema, la estructura, las relaciones y el flujo de revisión.
- `Nota.md`: es la referencia práctica para crear notas; contiene los formatos y ejemplos de propiedades YAML y contenido por tipo.
- Qué hace la aplicación y cómo protege tus datos está en `docs/como_funciona.md`, en el repositorio del código.

---

## 1. Propósito y principios

La bóveda es la **fuente de verdad en archivos Markdown** para proyectos, áreas, hábitos, listas, recursos y contexto personal de trabajo. Obsidian es la interfaz principal para crear, editar, consultar y conectar esas notas. La aplicación, hecha en Python y Streamlit, lee los mismos archivos para mostrar el estado del sistema y facilitar su gestión.

El sistema debe ayudar a responder tres preguntas:

1. ¿En qué estoy trabajando?
2. ¿Cuál es el próximo paso de cada proyecto activo?
3. ¿Qué información vale la pena conservar y cómo podré encontrarla después?

Se aplican estos principios:

1. **Archivos primero:** los datos viven en Markdown dentro de la bóveda; la aplicación y las herramientas de IA son piezas intercambiables.
2. **Una fuente de verdad por dato:** el estado y próximo paso de un proyecto se mantienen en su nota; los eventos y recordatorios se administran en Google Calendar y Google Tasks, respectivamente.
3. **Minimalismo:** crear solo las notas y relaciones que aporten valor. La bóveda debe mostrar lo activo y permitir recuperar recursos sin convertir cada idea en una tarea.
4. **Proactividad:** todo proyecto activo debe tener un próximo paso concreto. Las notas sin procesar se revisan periódicamente.
5. **Sin carpeta de archivados:** el estado se mantiene dentro de cada nota. Los proyectos pausados o terminados permanecen en `Proyectos/`.
6. **IA opcional y con permisos mínimos:** el sistema no necesita ninguna IA. Si algún día conectas una, que sea de solo lectura, solo con carpetas expresamente permitidas y nunca con `privado/`.
7. **Compatibilidad:** nombres de propiedades, valores y formatos deben mantenerse consistentes para que Python pueda leerlos de forma predecible.

## 2. Estructura de carpetas

La estructura inicial es:

```text
Boveda/
├── Nota.md
├── Reglas_boveda.md
│
├── Proyectos/
├── Areas/
├── Habitos/
├── Listas/
├── Recursos/
│
├── ia/
│   ├── Manuales/
│   ├── Prompts/
│   └── Contexto/
│
└── privado/
```

`Nota.md` y `Reglas_boveda.md` son documentos de referencia del sistema, no proyectos ni registros operativos.

### Reglas de nombres y crecimiento

- Usar nombres descriptivos, estables y fáciles de reconocer.
- Evitar `#` y `%` en nombres de archivos y carpetas por posibles problemas con Obsidian móvil y sincronizadores externos.
- Escribir nombres de archivos y carpetas sin tildes ni ñ, para facilitar enlaces, sincronización y lectura desde Python. El texto dentro de las notas sí lleva tildes.
- Al inicio, mantener **un archivo por proyecto** directamente dentro de `Proyectos/`.
- No crear una subcarpeta por proyecto mientras el lector de Python esté diseñado para el formato de un archivo por proyecto. Si más adelante se necesitan subcarpetas, actualizar primero las reglas y el lector.
- No agregar carpetas como `Archivados`, `Ideas`, `Inbox` o `Notas diarias` sin una necesidad demostrada. La captura temporal se realiza en la lista `Listas/Entrada y revision.md`.
- No crear notas vacías por anticipado. Las carpetas pueden permanecer vacías hasta que exista información que guardar.

## 3. Qué guardar en cada carpeta

Las notas de `Proyectos/`, `Areas/`, `Habitos/` y `Recursos/` se pueden ver desde la app (página Notas) y editar completas solo en el computador. Las notas de Proyectos, Areas, Listas y Recursos se crean con «Crear nota», solo en el computador, o en Obsidian. Los hábitos se crean en la página Hábitos. Renombrar y borrar notas de Proyectos, Areas y Recursos se hace en Obsidian.

### `Proyectos/`

Contiene **un archivo por proyecto**, entendido como un esfuerzo con un resultado concreto que se quiere alcanzar.

Cada nota de proyecto registra su resultado esperado, situación actual, estado, área principal, próximo paso y, cuando corresponda, fecha límite y decisiones relevantes.

Estados permitidos:

- `activo`: se está trabajando en el proyecto y debe tener un próximo paso.
- `pausado`: no requiere avance inmediato; se conserva para retomarlo más adelante.
- `terminado`: el resultado esperado se alcanzó. La nota permanece en esta carpeta.

`proximo_paso` debe ser una acción específica y ejecutable, no una intención vaga. `vence` se utiliza solo cuando exista una fecha límite real. `auto_ia` está reservada para una función futura: déjala en `false`.

### `Areas/`

Contiene un archivo por **área de responsabilidad continua**, por ejemplo, salud, organización personal, finanzas o desarrollo profesional.

Un área no tiene un resultado final como un proyecto. Su nota explica su propósito y qué significa mantener esa responsabilidad bajo control. Puede enlazar proyectos y hábitos relevantes. No es necesario mantener manualmente una lista exhaustiva de todos ellos, porque Obsidian muestra los enlaces entrantes.

### `Habitos/`

Contiene un archivo por hábito que se quiera medir o mantener.

La nota define qué cuenta como cumplimiento y su frecuencia. El cumplimiento se registra con una línea `- [x] DD/MM/AAAA` bajo `## Registro`, al final de la nota, desde la app o a mano; no se crea una nota diaria.

Empezar con pocos hábitos y añadir otros solo cuando realmente se vayan a registrar y revisar.

### `Listas/`

Contiene un archivo por lista o checklist que agrupe elementos relacionados. Las listas son apropiadas para colecciones, inventarios y pendientes de baja complejidad que no necesitan recordatorios.

Listas iniciales:

- `Entrada y revision.md`: captura temporal de ideas o asuntos que aún no se han clasificado. Debe procesarse periódicamente y no convertirse en un depósito permanente.
- `Pendientes.md`: tareas generales sin fecha ni recordatorio.

Los elementos de las listas se pueden marcar, desmarcar y agregar desde la app (en el computador también editar, borrar y agregar subcasillas). Las listas se crean con «Crear nota» en el computador o en Obsidian, y se eliminan en Obsidian.

Las tareas que necesitan fecha de ejecución, notificación o recordatorio se crean en Google Tasks, no se duplican en una lista de Obsidian.

### `Recursos/`

Contiene información que puede ser útil en el futuro, aunque no implique una acción actual: conceptos, métodos, referencias, herramientas, fuentes o aprendizajes.

Un recurso debe tener, cuando sea posible, un resumen breve en palabras propias y una indicación de para qué podría servir. Puede enlazarse con proyectos o áreas relacionadas, pero no necesita un próximo paso ni una revisión semanal. Los recursos generales pueden no tener enlaces y seguir siendo válidos.

### `ia/`

Es opcional y empieza vacía. Sirve para guardar instrucciones y contexto que quieras darle a una IA, por ejemplo copiándolos en un chat. Si no usas IA, déjala vacía.

### `ia/Manuales/`

Contiene manuales reutilizables, con **una nota por función o procedimiento**. Un manual explica cuándo usar un procedimiento, qué información de entrada necesita, qué pasos o criterios seguir y qué formato de salida se espera.

Los manuales son instrucciones revisables para la IA. No deben otorgar permisos para crear, modificar o borrar archivos de la bóveda.

### `ia/Prompts/`

Al inicio se mantiene un único archivo: `Prompts.md`. Cada prompt debe indicar su propósito, contexto necesario, texto reutilizable y campos que se pueden adaptar.

Dividirlo en varias notas solo cuando el volumen haga difícil encontrar o mantener los prompts.

### `ia/Contexto/`

Contiene información breve y revisable que ayuda a la IA a comprender preferencias estables, criterios de trabajo y decisiones vigentes del sistema.

Las preferencias y decisiones deben mantenerse actualizadas, fechando las decisiones importantes e indicando cuando una decisión fue reemplazada. No copiar documentos completos si basta con registrar las reglas que la IA necesita conocer.

### `privado/`

Empieza vacía. Es para información personal que no debe ver ninguna IA. La app tampoco la lee: sus notas se abren solo en Obsidian. No enlazar notas de esta carpeta desde notas ubicadas en carpetas compartidas con IA.

No guardar contraseñas, tokens, claves ni secretos en la bóveda: deben permanecer fuera de ella y fuera del repositorio de código.

### Eventos y tareas: Google Calendar y Google Tasks

- Google Calendar es la fuente de verdad de eventos y Google Tasks es la fuente de verdad de tareas y recordatorios.
- Si conectas tu cuenta, la aplicación los lee directamente, en solo lectura; no se copian a la bóveda.

## 4. Cómo se conectan las notas

### Enlaces `[[Nombre de nota]]`: mecanismo principal

Los enlaces representan relaciones concretas entre notas. Sirven para navegar por el conocimiento, y la aplicación los usa para mostrar a qué notas enlaza cada una y cuáles la enlazan.

Relaciones recomendadas:

| Nota de origen | Conectar con | Criterio |
|---|---|---|
| Proyecto | Área principal | Todo proyecto debe señalar su área principal mediante `area`. |
| Proyecto | Recursos | Enlazar solo recursos que aporten información al proyecto. |
| Proyecto | Lista | Enlazar listas o checklists que se utilicen para ese proyecto. |
| Hábito | Área principal | Enlazar el área a la que contribuye el hábito. |
| Lista | Proyecto o área | Enlazar cuando la lista tenga un contexto concreto. |
| Recurso | Proyecto o área | Enlazar cuando el recurso sea pertinente para ese contexto. |
| Área | Proyectos o hábitos relevantes | Se pueden enlazar los más importantes; los enlaces entrantes completan la relación. |
| Manual o prompt | Proyecto o contexto relacionado | Enlazar cuando ayude a encontrar o aplicar ese procedimiento. |

No es necesario duplicar todos los enlaces en ambas notas. Si `Proyecto A` enlaza a `Área B`, Obsidian mostrará `Proyecto A` entre los enlaces entrantes de `Área B`. Se pueden usar los enlaces entrantes para descubrir relaciones sin mantener listas manuales redundantes.

En propiedades YAML, los enlaces deben escribirse como cadenas entre comillas, por ejemplo:

```yaml
area: "[[Organizacion personal]]"
```

### Hashtags `#`: uso secundario y excepcional

No utilizar hashtags para repetir información que ya está expresada por la carpeta, `tipo`, `estado` o `area`.

La única etiqueta inicial es `#revisar`. Es temporal y sirve para identificar una nota que todavía necesita clasificación, decisión o procesamiento. Se elimina una vez revisada.

No crear por ahora un sistema amplio de etiquetas temáticas o de estado. Incorporar una nueva etiqueta solo si existe una necesidad transversal de búsqueda que no se resuelva bien con enlaces, propiedades o búsqueda normal.

### Cuándo no crear enlaces

No forzar conexiones. Un recurso general puede no estar relacionado con ningún proyecto actual. Una nota debe enlazarse cuando la relación ayude a comprender su contexto, encontrarla o utilizarla; no para conseguir que todas las notas estén conectadas artificialmente.

## 5. Formato general de cada tipo de nota

`Nota.md` es la **referencia definitiva para el formato exacto**. Antes de crear o modificar una nota estructurada, consultar allí el bloque correspondiente y conservar los nombres de propiedades y tipos definidos.

Reglas comunes:

- Las notas estructuradas llevan un encabezado YAML con `tipo`.
- Los nombres de propiedades deben ser consistentes; no crear sinónimos para un mismo dato.
- Las fechas en propiedades YAML se escriben en formato ISO `AAAA-MM-DD` sin comillas (propiedad de tipo fecha en Obsidian, compatible con Google Calendar). Dentro del texto de la nota se escriben `DD/MM/AAAA`.
- Los enlaces en YAML se escriben entre comillas, por ejemplo `area: "[[Salud]]"`.
- Cada nota tiene una sola función y evita duplicar datos que ya tienen una fuente de verdad.
- El contenido debe ser breve, comprensible y orientado al uso futuro.

Tipos previstos y su función:

| Tipo (`tipo`) | Carpeta | Información central |
|---|---|---|
| `proyecto` | `Proyectos/` | Estado, área, próximo paso, situación actual, resultado esperado y fechas relevantes. |
| `area` | `Areas/` | Responsabilidad continua, propósito y condiciones para mantenerla bajo control. |
| `habito` | `Habitos/` | Frecuencia, definición de cumplimiento, área y registro de fechas en `## Registro`. |
| `lista` | `Listas/` | Elementos pendientes y completados mediante casillas Markdown. |
| `recurso` | `Recursos/` | Idea central, posible utilidad, fuente y relaciones relevantes. |
| `manual_ia` | `ia/Manuales/` | Propósito, cuándo usarlo, entradas, pasos, criterios y salida esperada. |
| `prompts` | `ia/Prompts/` | Prompts reutilizables y su contexto de uso. |
| `contexto` | `ia/Contexto/` | Preferencias, criterios y decisiones vigentes para la IA. |

Las notas de referencia `Nota.md` y `Reglas_boveda.md`, en la raíz, no son notas de datos de ninguno de esos tipos.

Si se cambia un nombre de carpeta, una propiedad YAML, un valor permitido o una convención de enlaces, actualizar primero `Nota.md` y este documento.

## 6. Flujo para capturar, procesar y revisar notas

### Captura

- Si surge una idea o asunto breve y todavía no se sabe dónde corresponde, anotarlo en `Listas/Entrada y revision.md`.
- Si ya se sabe que es información independiente que vale la pena conservar, crearla directamente en la carpeta apropiada.
- Si la nota nueva todavía requiere una decisión, clasificación o revisión, marcarla temporalmente con `#revisar`.
- No transformar automáticamente cada idea en un proyecto, tarea o recurso.

### Procesamiento de una nota nueva

Al revisar cada elemento capturado:

1. **Decidir si merece conservarse.** Si no aporta valor o no tiene utilidad razonable, descartarlo.
2. **Elegir su tipo.** Proyecto, área, hábito, lista, recurso, manual, prompt o contexto.
3. **Moverlo o crearlo en la carpeta correspondiente.** Mantener nombres claros y evitar duplicados.
4. **Aplicar el formato de `Nota.md`.** Completar las propiedades pertinentes; las opcionales pueden quedar vacías.
5. **Crear enlaces útiles.** Conectar con el área, proyecto, hábito, lista o recurso relacionado cuando exista una relación real.
6. **Retirar `#revisar`.** La etiqueta se elimina una vez resuelto el procesamiento.
7. **Separar acciones de información.** Si surge una tarea que requiere fecha o recordatorio, crearla en Google Tasks; si es un evento, usar Google Calendar.

### Revisión semanal

Realizar una revisión breve, idealmente una vez por semana. No es necesario recorrer toda la bóveda.

1. **Proyectos activos:** comprobar que cada uno tenga un `proximo_paso` concreto y que el estado siga siendo correcto.
2. **Proyectos sin movimiento:** revisar los proyectos activos cuyo `actualizado` tenga más de 14 días y decidir si corresponde avanzar, cambiar el próximo paso, pausar o terminar el proyecto.
3. **Entrada y revision:** procesar los elementos pendientes; evitar que la lista se convierta en un depósito permanente.
4. **Hábitos:** comprobar que los registros estén al día y que la frecuencia siga siendo realista.
5. **Listas:** retirar o marcar los elementos completados y confirmar que las tareas con recordatorios estén en Google Tasks.
6. **Sincronización**, si la usas: buscar archivos `sync-conflict` y resolverlos según la sección 7.

Los recursos generales no requieren una revisión semanal. Se consultan cuando resultan pertinentes y se pueden recuperar mediante enlaces o búsqueda.

### Estados y cierre de proyectos

- Un proyecto activo debe tener un próximo paso.
- Un proyecto sin prioridad o que no puede avanzar pasa a `pausado`; no se deja activo indefinidamente sin una decisión.
- Un proyecto cuyo resultado se alcanzó pasa a `terminado`.
- No mover proyectos a una carpeta de archivo. El estado dentro del YAML determina cómo debe mostrarse en la aplicación.

## 7. Sincronización, respaldo y conflictos

Todo esto es opcional. El sistema funciona completo en un solo computador, sin teléfono ni copia en la nube; en ese caso, haz tú una copia de la bóveda con frecuencia.

Para usarlo también en el teléfono, sin costo:

- **Syncthing** sincroniza la bóveda entre el computador y el teléfono, incluida la carpeta `.obsidian`, para verla y editarla en Obsidian.
- **Google Drive** la respalda desde el computador. La versión web de la app también lee la bóveda desde ahí.

Obsidian Sync, de pago, es otra forma de llevar la bóveda al teléfono. No está probada con esta app.

### Respaldo en Google Drive

- La copia en Drive es **solo respaldo**. No se edita, mueve ni borra a mano desde drive.google.com. Única excepción: la versión web escribe a través de Drive en `Habitos/` (marcar hábitos) y en `Listas/` (marcar, desmarcar y agregar elementos); ese cambio llega al computador y luego al teléfono.
- El respaldo es bidireccional: lo que se cambie en Drive baja al computador y al teléfono.
- No abrir notas `.md` con Google Docs: al editarlas ahí se altera el formato Markdown y las propiedades YAML.
- Lo editado solo en el teléfono queda respaldado cuando Syncthing lo trae al computador.

### Evitar conflictos

- Antes de editar en otro equipo, esperar a que la carpeta aparezca como actualizada («Up to Date») en Syncthing.
- Después de marcar un hábito o cambiar una lista en la versión web, no editar esa nota en Obsidian del teléfono hasta que el computador haya sincronizado.
- Abrir Syncthing-Fork en el teléfono con el computador encendido al menos una vez al día o antes de apagar el computador.

### Resolver un conflicto

Si un archivo se edita en los dos equipos antes de sincronizar, Syncthing conserva como original la versión modificada más recientemente y guarda la otra como `Nombre.sync-conflict-FECHA-HORA-EQUIPO.md`. Ese archivo también se sincroniza a todos los equipos.

1. **Detectar:** aparece una alerta en Syncthing, o se busca `sync-conflict` en Obsidian.
2. **Comparar** el original con el archivo de conflicto.
3. **Conservar en el archivo original** el contenido correcto, copiando lo que falte desde el conflicto.
4. **Borrar** el archivo de conflicto.

No se renombra el archivo de conflicto al nombre original. Así el nombre de la nota y sus enlaces no cambian y no se mezclan versiones. En la revisión semanal se comprueba que no queden archivos `sync-conflict`.
