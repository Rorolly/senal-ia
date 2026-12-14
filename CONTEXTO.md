# Contexto de Señal IA

Señal IA reúne novedades de inteligencia artificial y herramientas reutilizables en una página en español. Cada ficha busca responder qué cambió, a quién le sirve y qué podrías probar. Es un prototipo funcional con fuentes públicas reales y una vista privada en Codex. [ESTADO.md](ESTADO.md) contiene la última comprobación y [README.md](README.md) explica cómo ponerlo en marcha.

## Dos maneras de encontrar proyectos

**Proyectos emergentes** combina GitHub y Show HN para descubrir herramientas. La consulta de GitHub usa el tema artificial-intelligence, repositorios creados en los últimos 45 días, al menos 15 estrellas y excluye forks y repositorios archivados. La consulta admite hasta 28 resultados ordenados por estrellas. Show HN aporta enlaces de proyectos que encajan con los términos de IA del recolector. Estos criterios acotan la muestra automática.

**IA aplicada** es un catálogo editorial. Una ficha entra cuando tiene código público, una tarea concreta y documentación suficiente para preparar una prueba. Los repositorios pueden pertenecer a distintas especialidades y combinar tipos como skills, servidores MCP, librerías, herramientas o ejemplos. Engram entra como herramienta de memoria y Graphify como herramienta de mapeo de código. La antigüedad y las estrellas son contexto para decidir si usar un repositorio. Las fichas enumeran requisitos, un ejemplo y el resultado esperado, con enlaces a la documentación.

La lupa busca en el conjunto de fichas que entrega la aplicación. Puedes buscar por título, propietario/repositorio, enlace de GitHub o texto de la ficha. También puedes limitar la búsqueda a la vista actual. El enlace «Buscar en GitHub» abre una búsqueda externa sobre repositorios que pueden quedar fuera de ambas selecciones.

## Cómo viaja el contenido

1. El recolector lee RSS, APIs y documentación oficial según el intervalo de cada fuente. Registra cuándo consultó la fuente y cuándo detectó cada entrada.
2. Guarda las entradas en SQLite. Los procesos de enriquecimiento consultan README, webs públicas y tarjetas de modelos. Seleccionan pasajes útiles y pueden traducirlos localmente del inglés al español. Usan la descripción del feed si la página no ofrece texto aprovechable. Algunas fichas tienen redacción editorial revisada, como Mythra y Superglass.
3. La API /api/feed combina las entradas recientes, el catálogo editorial, los resúmenes almacenados y los metadatos. La lista de entradas de base se limita a 600 registros, sobre los que se consolida la vista.
4. HTML, CSS y JavaScript presentan el resultado, con filtros, enlaces a las fuentes y fichas guardadas. El tema y los guardados se almacenan en cada navegador.

### Fichas de GitHub y versiones

Las fichas de proyecto se consolidan por propietario y repositorio. La última versión estable se muestra dentro de la ficha, con un enlace a su etiqueta exacta y notas cuando están disponibles para esa etiqueta. Ollama y Transformers tienen consultas directas para el lanzamiento estable. El historial sigue disponible en la base de datos. Las fechas de creación, último push, publicación de la versión y detección de la ficha tienen significados distintos.

### Temas que ya cubre el prototipo

- Noticias, modelos, investigación, proyectos emergentes y avisos defensivos de IA.
- APIs y precios con referencias de OpenAI y Claude, calendarios de retiro, modelos afectados y reemplazos.
- Modelos abiertos e IA local con filtros por ejecución local documentada y licencia. Cuando hay datos, la ficha distingue tamaño de descarga y memoria de ejecución.
- Agentes y automatización con casos de uso, integraciones y requisitos. LangGraph incluye una prueba de aprobación o rechazo con tickets ficticios.
- Evaluaciones reproducibles con enlaces a código y datos. El ejemplo de HellaSwag calcula una línea base sobre diez filas públicas.

## Memoria y mapa del proyecto

Engram conserva decisiones de desarrollo en su propia base SQLite. Graphify genera un mapa local de símbolos y relaciones para seguir el código. Ambos son herramientas del entorno de trabajo. La persistencia de las noticias usa work/signal.sqlite3, y la memoria de Engram usa work/engram/memory/engram.db. El ZIP entrega el catálogo público, el mapa y el instalador de Engram. Las notas personales se respaldan aparte.
