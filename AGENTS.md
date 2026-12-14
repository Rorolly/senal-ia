# Guía de trabajo de Señal IA

Señal IA es un panel en español de noticias, repositorios y casos de uso de inteligencia artificial. La pregunta que responde una ficha es qué pasó o qué hace la herramienta, qué se puede comprobar y dónde está la fuente.

## Para retomar el proyecto

1. Lee [ESTADO.md](ESTADO.md) para ubicar el estado actual y las tareas abiertas. [CONTEXTO.md](CONTEXTO.md) explica las decisiones de producto y el flujo de datos.
2. Consulta en Engram el tema que vas a tocar. Con MCP, confirma que el proyecto sea senal-ia. Desde la terminal puedes usar estos comandos.

       python scripts/engram.py context
       python scripts/engram.py search "tema de la tarea"

3. Usa [README.md](README.md) para instalar, arrancar y verificar la aplicación. Si el cambio atraviesa varios módulos, el grafo de Graphify permite seguir llamadas concretas desde work/graphify/graphify-out/graph.json.

## Dónde tocar el código

| Área | Archivos |
| --- | --- |
| Fuentes, programación de consultas, SQLite y API | [server.py](server.py) |
| Tarifas, retiros, modelos y guías de investigación | [research.py](research.py) |
| Texto de sitios y notas de GitHub | [source_pages.py](source_pages.py), [summaries.py](summaries.py), [releases.py](releases.py) |
| Catálogo editorial y ejemplos prácticos | [applied.py](applied.py), [applied_development.py](applied_development.py), [applied_workflows.py](applied_workflows.py) |
| Navegación, filtros y búsqueda global | [static/index.html](static/index.html), [static/app.js](static/app.js), [static/styles.css](static/styles.css) |
| Tema y memoria de desarrollo | [static/theme.js](static/theme.js), [scripts/engram.py](scripts/engram.py) |

## Decisiones que conviene conservar

- Un proyecto de GitHub se identifica por propietario y repositorio. Su ficha apunta a la raíz del repo y deja la última versión estable como información de la misma ficha, con enlace a la etiqueta exacta. Las notas de una etiqueta pertenecen a esa etiqueta.
- Separa la creación del repositorio, su último push, la publicación de una versión y el momento en que Señal IA detectó una entrada. Las estrellas reflejan la última consulta de GitHub.
- El resumen debe describir la función y su uso con respaldo de la fuente. Los nombres técnicos y enlaces deben conservarse. Si falta información, la ficha puede indicarlo y mostrar la última evidencia válida.
- IA aplicada es editorial. Añade una ficha cuando haya un repositorio público, una tarea concreta y documentación con la que se pueda preparar un ejemplo. Usa datos ficticios para las pruebas y distingue una prueba ejecutada de un ejemplo propuesto.
- La lupa empieza en todo el catálogo. La vista actual es una opción explícita. Los filtros de IA aplicada organizan el catálogo por tipo y especialidad. Proyectos emergentes tiene sus propios criterios de búsqueda automática.

## Cómo cerrar un cambio

- Comprueba la ruta habitual de uso. Para una ficha de GitHub, revisa la salida de /api/feed y la tarjeta. Para filtros, búsqueda o guardados, prueba la interacción en escritorio y móvil.
- Actualiza [ESTADO.md](ESTADO.md) si cambia algo que otra persona necesitará saber. Guarda las decisiones duraderas en Engram, con el mismo tema si estás actualizando la decisión anterior.

       python scripts/engram.py save "Título" "Decisión, motivo e impacto" --type decision --topic senal-ia/tema

- Regenera Graphify cuando cambie la estructura del código. Para cambios de documentación, conserva la fecha de la última extracción del mapa. Mantén la memoria, el modelo y los entornos en work/. Los detalles de respaldo y entrega están en el README.
