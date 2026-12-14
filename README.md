# Señal IA

Panel en español de novedades de inteligencia artificial, herramientas y proyectos que puedes probar. Consulta [AGENTS.md](AGENTS.md) para retomar el trabajo, [CONTEXTO.md](CONTEXTO.md) para entender el producto y el flujo de datos, y [ESTADO.md](ESTADO.md) para conocer el último corte verificado y los pendientes.

Para publicar en GitHub y Render consulta [DESPLIEGUE.md](DESPLIEGUE.md). El servicio de producción usa Waitress, /healthz y un directorio persistente configurado con SENAL_DATA_DIR.

## Arranque local

1. Extrae el ZIP y abre la carpeta senal-ia en VS Code.
2. Desde la raíz, inicia el servidor con Python 3.11 o posterior.

       python server.py

3. Abre http://localhost:3000/. En Windows puedes usar py -3 server.py si tu comando para Python es py.

El servidor y la interfaz se ejecutan con la biblioteca estándar de Python. PORT y el argumento --port permiten cambiar el puerto. La primera consulta de fuentes empieza al arrancar. El ZIP trae una copia del catálogo público en work/signal.sqlite3 para ver contenido desde el primer arranque. Una carpeta de trabajo vacía crea la base al iniciar y la llena según responden las fuentes.

| Recurso | Ubicación |
| --- | --- |
| Interfaz | / |
| Datos y estado de fuentes | /api/feed |
| IA aplicada | /?seccion=ia-aplicada |
| Ejemplo de búsqueda directa | /?q=Engram |
| Catálogo en SQLite | work/signal.sqlite3 |
| Tema y fichas guardadas | Almacenamiento del navegador que abre la página |

## Operar el recolector

| Intervalo nominal | Fuentes configuradas |
| --- | --- |
| 5 min | OpenAI, Google DeepMind y blog de Hugging Face |
| 15 min | GitHub, Show HN, los lanzamientos estables de Ollama y Transformers, calendarios y cambios de OpenAI y Claude |
| 30 min | CISA KEV y Hugging Face Hub |
| 60 min | arXiv |

La interfaz consulta /api/feed cada 30 segundos mientras está abierta. Las fichas pueden tardar más que el intervalo por el tiempo que le tome a la fuente publicar y por la traducción. Si una consulta falla, el recolector conserva lo almacenado y deja el estado de la fuente en la API. En una prueba a demanda, primero revisa la hora de la última consulta exitosa y el intervalo antes de concluir que falta una actualización.

GITHUB_TOKEN es opcional y permite usar las cuotas autenticadas para las consultas de la API de GitHub. Configúralo como variable de entorno del proceso. La API de GitHub entrega la fecha de creación, el último push y las estrellas. Los metadatos y la consulta de la última versión estable se refrescan aproximadamente cada hora. La búsqueda periódica de repositorios emergentes puede actualizar antes sus metadatos.

### Preparar el traductor local

El traductor es opcional para arrancar y usa el modelo inglés a español de Argos Translate. La base incluida ya contiene resúmenes en español. Para traducir nuevas entradas, instala las dependencias y prepara el modelo antes de iniciar el servidor.

    python -m pip install --target work/vendor -r requirements-translation.txt
    python summaries.py
    python server.py

Cuando falte el traductor, las traducciones ya almacenadas siguen disponibles. El recolector selecciona contenido de la web del proyecto, el README, la noticia, la tarjeta del modelo o el estudio. Cuando solo dispone de una descripción breve, la ficha refleja esa limitación. Las fichas indican la fuente del resumen o enlazan al original.

### Mantener el catálogo

- Las frecuencias, los extractores y el almacenamiento del recolector viven en [server.py](server.py). Para su propósito y criterios, consulta [CONTEXTO.md](CONTEXTO.md).
- Para añadir a IA aplicada una herramienta documentada, usa [applied.py](applied.py), [applied_development.py](applied_development.py) o [applied_workflows.py](applied_workflows.py). Incluye la URL raíz del repositorio, un caso de uso, los requisitos, el resultado esperado, los tipos y las especialidades. Usa el campo de prueba verificada cuando hayas ejecutado el ejemplo.
- Las fichas de proyecto enlazan al repositorio y muestran la última versión estable cuando se conoce. Para las fuentes directas de releases, el resumen de la versión proviene de las notas de esa etiqueta.
- La lupa busca por título, propietario/repositorio, enlace GitHub y contenido de la ficha. En «La vista actual» aplica los filtros seleccionados. El filtro de uso comercial toma la licencia declarada en el alcance indicado y el de ejecución local usa la evidencia disponible sobre cómo correr la herramienta.

## Comprobaciones

Puedes recorrer la interfaz en escritorio y móvil y repetir estos casos:

1. Abre IA aplicada. Comprueba que los filtros de tipo y especialidad se puedan combinar.
2. Desde una especialidad distinta, busca Engram con la lupa. Pasa a «La vista actual» y vuelve a «Todo el catálogo».
3. Busca Transformers. Comprueba que aparece una ficha de proyecto y que el enlace de la última versión abre la etiqueta indicada.
4. Abre una ficha, guárdala y revisa Guardados. Cambia el tema y recarga para verificar la persistencia del navegador.

Para un control rápido de la API y de los módulos:

    python -m py_compile server.py applied.py applied_development.py applied_workflows.py research.py releases.py source_pages.py summaries.py scripts/engram.py
    node --check static/app.js
    curl -f http://localhost:3000/api/feed

Node se usa para la comprobación de sintaxis y puede omitirse durante la ejecución. En static/examples/ hay dos ejemplos independientes. langgraph_tickets.py usa LangGraph 1.0.8 y tickets ficticios. hellaswag_sample.py descarga diez filas públicas de validación y comprueba una línea base.

## Memoria persistente con Engram

El instalador fija Engram 3.7.2 y verifica el SHA-256 del paquete. Usa el proyecto senal-ia, instala el binario en work/engram/bin y guarda las notas en work/engram/memory/engram.db.

    python scripts/engram.py install
    python scripts/engram.py context
    python scripts/engram.py search "metadatos de GitHub"

Para abrir una sesión de Codex CLI con el servidor MCP de Engram:

    python scripts/engram.py codex

El lanzador registra MCP por stdio para esa ejecución. Desde una sesión existente puedes usar la CLI para consultar o guardar notas:

    python scripts/engram.py save "Título" "Decisión, motivo e impacto" --type decision --topic senal-ia/tema

Para trasladar notas a otro equipo, exporta un respaldo del proyecto y transfiérelo por un canal privado. Instala Engram en el equipo de destino antes de importarlo.

    python scripts/engram.py export work/senal-ia-engram.json --project senal-ia
    python scripts/engram.py import work/senal-ia-engram.json

## Mapa de código con Graphify

El mapa muestra archivos, símbolos y relaciones del código con extracción AST local. Para instalar y regenerar en Linux o macOS:

    python -m venv work/graphify/venv
    work/graphify/venv/bin/python -m pip install -r requirements-graphify.txt
    work/graphify/venv/bin/graphify extract . --code-only --max-workers 2 --out work/graphify
    work/graphify/venv/bin/graphify cluster-only work/graphify --no-label

En Windows usa los ejecutables de work/graphify/venv/Scripts. La extracción en este modo funciona sin claves de API. Las exclusiones se definen en .graphifyignore. Los resultados quedan en work/graphify/graphify-out/ como graph.json, graph.html y GRAPH_REPORT.md.

Para seguir un símbolo concreto:

    work/graphify/venv/bin/graphify explain collapse_projects --graph work/graphify/graphify-out/graph.json

## Respaldo, entrega y despliegue

El ZIP incluye código, documentación, un catálogo inicial de datos públicos, el mapa de Graphify y el instalador de Engram. Los binarios, las dependencias instaladas, los pesos de traducción y la memoria de Engram se manejan por separado. La página de transferencia del entorno de Codex es privada. El directorio work/ está excluido de Git para separar los datos y las herramientas locales del código.

- **Catálogo.** Para un respaldo mientras el servidor está activo, usa la API de copia de SQLite. Por ejemplo, desde una terminal con sqlite3 instalado, ejecuta el siguiente comando. Conserva por separado los respaldos que quieras trasladar.

      sqlite3 work/signal.sqlite3 ".backup work/respaldo-signal.sqlite3"

- **Memoria.** Usa export e import de Engram según los pasos anteriores. El respaldo se mantiene privado.
- **Git.** Desde la carpeta extraída puedes iniciar un repositorio con git init, revisar los archivos con git status y confirmar los cambios antes de conectar un remoto.
- **Despliegue.** El servicio de producción se inicia con python production.py y acepta PORT y SENAL_DATA_DIR. render.yaml describe su configuración en Render. Elige un servicio con un proceso Python continuo y un volumen persistente para work/. Ejecuta una sola instancia del recolector si comparte SQLite. Gestiona HTTPS, secretos y logs desde la plataforma. Waitress atiende las peticiones HTTP y los recolectores se ejecutan en el mismo proceso continuo.
