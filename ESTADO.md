# Estado y continuidad de Señal IA

**Verificación del 14 de diciembre de 2026, 01:26 UTC.**  
**Etapa actual.** Prototipo funcional en vista previa privada de Codex, con paquete verificable para ejecutar en local.

Las cifras de esta página describen el corte indicado. El panel y /api/feed muestran el estado actual del recolector.

## Ya funciona

| Área | Estado del corte |
| --- | --- |
| Ingesta de noticias y repositorios | 14 de 14 fuentes con la última consulta exitosa. La API mostraba 253 fichas. |
| IA aplicada | 40 fichas editoriales, incluidas herramientas, skills, librerías, servidores MCP y ejemplos. |
| Proyectos de GitHub | 70 repositorios únicos en IA aplicada y Proyectos emergentes. Se conocía la última versión estable de 42. |
| Búsqueda y guardados | Búsqueda global por nombre o enlace, opción de vista actual, filtros combinables y migración de guardados que apuntaban a una etiqueta antigua. |
| Memoria del proyecto | Engram 3.7.2 instalado en el workspace, con búsqueda y recuperación verificadas por CLI y MCP. También se probó exportar e importar notas. |
| Mapa del código | Graphify 0.9.130, con 14 archivos de código, 193 nodos y 450 relaciones en la última extracción. |

Los 253 resultados del feed incluyen noticias, modelos, investigación, seguridad y proyectos. Los 40 de IA aplicada forman parte de ese total. Las cifras de GitHub cuentan repositorios, incluidos los proyectos editoriales que también aparecen en Proyectos emergentes.

## Qué se comprobó

- La base del catálogo devolvió ok en la comprobación de SQLite.
- Se abrió el flujo de búsqueda en escritorio y móvil, tanto desde un filtro como pegando una URL de GitHub. Engram se puede encontrar desde la lupa y en IA aplicada.
- Transformers muestra una ficha de repositorio y enlaza su última versión estable conocida. Una búsqueda desde una etiqueta antigua devuelve la ficha de proyecto. También se comprobó la consolidación de guardados de versiones antiguas.
- El mapa de Graphify se generó en modo local de solo código. La consulta sobre collapse_projects ubica el símbolo, su archivo y sus relaciones. Se verificó que los archivos de memoria y dependencias quedaran fuera de la extracción.
- El código del ZIP se probó al extraerlo y arrancarlo en un directorio limpio. Los pasos reproducibles están en [README.md](README.md).

## Qué queda por decidir o preparar

| Prioridad | Pendiente | Criterio para darlo por hecho |
| --- | --- | --- |
| Siguiente entrega pública, si se decide publicarla | Elegir alojamiento y preparar el despliegue. | La web pública usa HTTPS, conserva el catálogo entre reinicios y ejecuta las consultas programadas. La versión actual sirve como prototipo privado. |
| Operación del recolector | Definir cómo supervisar fuentes fallidas, retrasos y consumo de cuotas. | Se puede detectar una fuente atrasada y recuperar el flujo conservando el catálogo anterior. |
| Calidad de resúmenes | Revisar casos con descripciones escuetas, terminología técnica y traducciones automáticas poco naturales. | Cada ficha priorizada comunica la función o el cambio con un enlace verificable y un caso suficientemente concreto. |
| Crecimiento de IA aplicada | Ampliar la cobertura editorial por tareas y revisar periódicamente los proyectos enlazados. | Las incorporaciones cubren casos de uso diferentes y tienen documentación y ejemplos concretos. |

Al retomar una tarea, usa las comprobaciones de arriba como línea de base. Actualiza este documento con una nueva fecha y evidencia cuando cambie el estado.

## Preparación para GitHub y Render

Se agregó render.yaml para una instancia 0.5c-512mb con disco persistente de 1 GB, production.py con Waitress y /healthz, y SENAL_DATA_DIR para separar SQLite del directorio del código. Se verificaron las rutas públicas y la creación del catálogo editorial en una base vacía. El procedimiento está en DESPLIEGUE.md. La creación en cuentas y la aprobación de costes se registrarán al completar el primer despliegue.

La conexión a GitHub confirmó la cuenta Rorolly y Render confirmó el workspace My Workspace. GitHub rechazó createRepository con Resource not accessible by integration. Se preparó el commit en work/deployment-repo, pendiente de un repositorio remoto vacío Rorolly/senal-ia. Render está conectado y se podrá planificar el Blueprint cuando el repositorio tenga el código. La aprobación del plan de pago queda pendiente de revisión por el usuario.
