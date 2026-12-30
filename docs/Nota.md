# Formato de notas de la bóveda

Este archivo es la referencia del formato. No es una nota de proyecto ni una tarea. Al crear una nota nueva, copia solamente el bloque correspondiente a su tipo.

## Reglas generales

1. Una nota representa una sola cosa: un proyecto, un área, un hábito, una lista, un recurso o una instrucción.
2. El nombre del archivo debe ser claro y estable, sin tildes ni ñ (por ejemplo, `Organizacion personal.md`). Evita crear varias notas con nombres casi iguales. El texto dentro de la nota sí lleva tildes.
3. Todas las notas estructuradas deben tener `tipo` en el encabezado YAML. Usa los nombres de tipo definidos abajo.
4. Fechas en propiedades YAML: formato ISO sin comillas (`AAAA-MM-DD`), para que Obsidian las reconozca como propiedad de tipo fecha; es también el formato de Google Calendar. Obsidian las muestra según la configuración regional del sistema. Fechas dentro del texto de la nota: `DD/MM/AAAA`.
5. Usa enlaces `[[Nombre de nota]]` para conectar notas que tengan una relación real.
6. No agregues hashtags por costumbre. `#revisar` se reserva para una nota que todavía necesita clasificación o una decisión; elimínalo cuando la proceses.
7. No crees una tarea en la bóveda si necesita recordatorio o fecha de ejecución: usa Google Tasks. Los eventos van en Google Calendar.
8. No dupliques el mismo dato en varias notas. La nota del proyecto es la fuente de verdad de su estado y próximo paso.
9. `actualizado` (en las notas que lo tienen): si cambias la nota desde la app, la app pone la fecha de hoy; si la cambias en Obsidian, actualízala a mano.

## Proyecto

Guardar en `Proyectos/`, un archivo por proyecto mientras la app lea ese formato.

```yaml
---
tipo: proyecto
estado: activo
area: "[[Nombre del área]]"
proximo_paso: "Acción concreta y pequeña"
actualizado: AAAA-MM-DD
auto_ia: false
vence: AAAA-MM-DD
---
```

Si el proyecto no tiene una fecha límite real, deja `vence` vacío o borra la línea. `area` debe apuntar al área principal del proyecto. `proximo_paso` debe describir una acción visible, no algo general como «seguir avanzando».

```markdown
# Nombre del proyecto

## Resultado esperado
¿Qué debe existir o quedar resuelto para considerar terminado el proyecto?

## Situación actual
Estado breve y factual. Actualízalo cuando cambie algo importante.

## Decisiones
- DD/MM/AAAA: decisión y motivo, si es relevante.

## Enlaces y recursos
- [[Recurso relacionado]]
```

Valores permitidos de `estado`: `activo`, `pausado`, `terminado`. Un proyecto terminado permanece en su carpeta; no se mueve a una carpeta de archivados.

## Área

Guardar en `Areas/`. Una área representa una responsabilidad continua, no un resultado con fecha de término.

```yaml
---
tipo: area
estado: activa
actualizado: AAAA-MM-DD
---
```

```markdown
# Nombre del área

## Propósito
¿Qué responsabilidad continua representa?

## Qué significa mantenerla
¿Qué aspectos mínimos deben estar bajo control?

## Enlaces útiles
- [[Proyecto relacionado]]
- [[Hábito relacionado]]
```

No mantengas una lista manual de todos sus proyectos si los enlaces entrantes de Obsidian ya permiten encontrarlos.

## Hábito

Guardar en `Habitos/`, un archivo por hábito. Se puede crear, editar y eliminar desde la página Hábitos de la app o en Obsidian, y editar completa desde la página Notas en el computador.

```yaml
---
tipo: habito
frecuencia: diaria
area: "[[Nombre del área]]"
meta_dias: 100
---
```

Valores de `frecuencia`: `diaria` o `N/semana`, con N de 1 a 6 (por ejemplo `3/semana`). No uses otros formatos. `meta_dias` es opcional: un número entero mayor que 0 que convive con `frecuencia` y cuenta el total de días marcados, aunque no sean seguidos. Al cumplir la meta puedes seguir marcando. Si no hay meta, borra la línea. El hábito no lleva `registro` ni `actualizado` en el encabezado: la última fecha de `## Registro` muestra cuándo hubo movimiento.

```markdown
# Nombre del hábito

## Qué cuenta como cumplido
Define una condición concreta y fácil de verificar.

## Notas
Solo observaciones que ayuden a mantener o ajustar el hábito.

## Registro
- [x] DD/MM/AAAA
```

`## Registro` va siempre al final de la nota. Para registrar un cumplimiento, agrega una línea `- [x] DD/MM/AAAA` por cada día cumplido, sin duplicarla. No dejes casillas vacías por adelantado: una casilla `- [ ]` cuenta como no cumplida. Desde la app se marca hoy o ayer, y la app nunca desmarca. No necesitas crear una nota diaria.

## Lista

Guardar en `Listas/`, un archivo por lista. Úsala para colecciones y checklists; las tareas con recordatorio pertenecen a Google Tasks.

```yaml
---
tipo: lista
estado: activa
actualizado: AAAA-MM-DD
---
```

```markdown
# Nombre de la lista

- [ ] Elemento pendiente
	- [ ] Subcasilla del elemento
- [x] Elemento completado
- [ ] [[Proyecto relacionado]] — elemento vinculado a ese proyecto
```

Usa un solo nivel de subcasillas, con una sangría (tabulación) debajo de su elemento. Cada casilla se marca por separado: marcar un elemento no marca sus subcasillas. Lo nuevo se agrega al final de la lista, como elemento principal.

## Recurso

Guardar en `Recursos/`. Un recurso es información que podría ser útil después; no necesita tener un próximo paso activo.

```yaml
---
tipo: recurso
actualizado: AAAA-MM-DD
area: "[[Nombre del área]]"
fuente: "URL o referencia, si corresponde"
---
```

Deja `area` o `fuente` vacías, o borra la línea, cuando no correspondan.

```markdown
# Título del recurso

## Idea central
Resumen breve, escrito con tus palabras.

## Para qué podría servir
Uso posible o problema al que se relaciona.

## Relacionado
- [[Proyecto o área relacionada]]
```

## Manual de IA

Guardar en `ia/Manuales/`, una nota por función o procedimiento.

```yaml
---
tipo: manual_ia
actualizado: AAAA-MM-DD
---
```

Incluye: propósito, cuándo usarlo, información de entrada necesaria, pasos o criterios y formato esperado de salida. Las instrucciones deben ser revisables y no deben autorizar a la IA a editar archivos.

## Prompts

Al inicio, mantener una sola nota `ia/Prompts/Prompts.md`.

```yaml
---
tipo: prompts
actualizado: AAAA-MM-DD
---
```

Organiza cada prompt con: nombre, para qué sirve, contexto que necesita, prompt y cómo adaptar sus campos. Divide la nota solo cuando sea difícil encontrar o mantener los prompts.

## Contexto para IA

Guardar en `ia/Contexto/`. Usa notas breves para preferencias estables, criterios de trabajo y decisiones vigentes.

```yaml
---
tipo: contexto
actualizado: AAAA-MM-DD
---
```

Fecha las decisiones importantes e indica si siguen vigentes o fueron reemplazadas. No incluyas información privada ni credenciales.

## Privado

Guardar información personal que no debe leer la IA en `privado/`. No enlaces estas notas desde notas de carpetas compartidas con IA. Las contraseñas, tokens y claves deben permanecer fuera de la bóveda y del repositorio.

## Convenciones para enlaces y etiquetas

- Proyecto → enlaza su área principal en `area` y los recursos o listas que realmente utiliza.
- Hábito → enlaza su área principal en `area`.
- Lista o recurso → enlaza el proyecto o área al que aporta contexto, cuando exista.
- Área → puede enlazar proyectos y hábitos importantes; los enlaces entrantes de Obsidian completan la vista.
- No es obligatorio que cada recurso tenga enlaces: algunos son referencias generales y pueden encontrarse mediante búsqueda.
- Usa `#revisar` solo como marca temporal de procesamiento. No uses hashtags para repetir `tipo`, `estado`, carpeta o área.
