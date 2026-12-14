"""Applications, tools and reusable AI implementations with a concrete test."""

LICENSES = {
    "Gentleman-Programming/engram": "MIT",
    "Graphify-Labs/graphify": "Apache-2.0",
    "basicmachines-co/basic-memory": "AGPL-3.0",
    "getzep/graphiti": "Apache-2.0",
    "topoteretes/cognee": "Apache-2.0",
    "docling-project/docling": "MIT",
    "ollama/ollama": "MIT",
    "huggingface/transformers": "Apache-2.0",
    "ggml-org/llama.cpp": "MIT",
    "langchain-ai/langgraph": "MIT",
    "infiniflow/ragflow": "Apache-2.0",
}


def project(repo, title, specialty, kind, types, overview, requirements, sample, output, *, related=(), topics=(), reference=None):
    url = f"https://github.com/{repo}"
    return {
        "title": title, "url": url, "specialty": specialty, "kind": kind,
        "tool_types": types, "related_specialties": related, "topics": topics,
        "license": LICENSES.get(repo),
        "summary_es": overview, "requirements": requirements, "sample": sample, "output": output,
        "practical": sample,
        "resources": [{"label": "Documentación del proyecto", "url": reference or url + "#readme"}],
    }


def workflow_repositories():
    return [
        project(
            "Gentleman-Programming/engram", "Engram", "Memoria y contexto", "Memoria persistente para agentes", ["tools", "mcp"],
            "Guarda decisiones y notas de un proyecto en SQLite y permite recuperarlas desde otra sesión. Puedes usarlo por terminal o conectar su servidor MCP a un agente.",
            "El binario de Engram y un directorio local persistente. MCP es opcional para usarlo desde el asistente.",
            "Guarda una decisión sobre cómo nombras las ramas y búscala desde un proceso nuevo.",
            "Una nota de prueba recuperada después de cerrar la sesión, con su proyecto y tema.", related=("Desarrollo",), topics=("engraph", "sqlite"),
        ),
        project(
            "Graphify-Labs/graphify", "Graphify", "Memoria y contexto", "Mapeo de proyectos", ["tools", "skills"],
            "Analiza archivos de código y genera un grafo de símbolos y relaciones. Puedes seguir dependencias, consultar qué funciones llaman a otra y visualizar la estructura.",
            "Python y Graphify. La extracción local de código con --code-only funciona sin clave de un proveedor.",
            "Mapea una pequeña aplicación y localiza desde qué módulo se llama a la función que sirve el catálogo.",
            "Un grafo consultable y un informe con nodos y relaciones extraídos.", related=("Desarrollo",), reference="https://docs.graphify.com",
        ),
        project(
            "abhigyanpatwari/GitNexus", "GitNexus", "Memoria y contexto", "Índice de código para agentes", ["tools", "mcp"],
            "Indexa símbolos, llamadas y dependencias de un repositorio para ayudar al agente a localizar funciones y entender qué partes dependen de ellas.",
            "Un repositorio local y el entorno de ejecución indicado en el README.",
            "Indexa un proyecto propio y revisa qué módulos importan el código que formatea una fecha.",
            "Una lista de relaciones entre archivos y funciones para revisar antes de una refactorización.", related=("Desarrollo",),
        ),
        project(
            "basicmachines-co/basic-memory", "Basic Memory", "Memoria y contexto", "Notas y grafo de conocimiento", ["tools", "mcp"],
            "Guarda observaciones en archivos Markdown enlazados que puedes leer y editar. Su servidor MCP permite que un asistente recupere una nota y sus relaciones.",
            "Basic Memory instalado y una carpeta de notas de prueba. Para usarlo desde un agente, conecta su servidor MCP.",
            "Crea una nota con una decisión de interfaz y enlázala con una lista de pruebas.",
            "Dos archivos Markdown navegables y una relación que el asistente puede consultar.",
        ),
        project(
            "getzep/graphiti", "Graphiti", "Memoria y contexto", "Grafo temporal", ["libraries"],
            "Organiza hechos y relaciones con fechas de validez. Sirve para recuperar cómo era una situación antes de un cambio y qué información sigue vigente.",
            "Python, un backend de grafos compatible y un proveedor de modelos según su guía.",
            "Crea dos escenas ficticias en las que cambia la persona responsable de un proyecto. Consulta quién lo gestionaba en cada fecha.",
            "Dos hechos con periodos distintos, consultables por fecha.",
        ),
        project(
            "topoteretes/cognee", "Cognee", "Memoria y contexto", "Grafo de conocimiento para agentes", ["libraries", "mcp"],
            "Procesa documentos, código y conversaciones para relacionarlos y recuperarlos desde un agente. Permite construir una base consultable a partir de archivos de trabajo.",
            "Python y backends de almacenamiento y modelos compatibles con la modalidad elegida.",
            "Carga un manual ficticio y una FAQ. Pregunta qué procedimiento recomiendan y qué fragmentos lo respaldan.",
            "Una respuesta respaldada por fragmentos de los archivos y relaciones consultables.",
        ),
        project(
            "docling-project/docling", "Docling", "Documentos", "Extracción de documentos", ["libraries", "tools"],
            "Convierte documentos a representaciones estructuradas para análisis. Reconoce elementos como encabezados, orden de lectura y tablas, que puedes exportar a Markdown.",
            "Python y las dependencias del formato. Algunas opciones descargan modelos de análisis de documentos.",
            "Convierte a Markdown un PDF de ejemplo con una tabla de inventario y comprueba el orden y los valores.",
            "Texto y tablas que puedes indexar o entregar a un asistente.", reference="https://docling-project.github.io/docling/",
        ),
        project(
            "ollama/ollama", "Ollama", "IA local", "Ejecutor de modelos locales", ["tools"],
            "Descarga y ejecuta modelos de IA en tu equipo. Puedes conversar con ellos o llamar su API local desde una aplicación.",
            "Ollama, espacio para el modelo y memoria suficiente para la variante elegida.",
            "Prueba un modelo pequeño con tres consultas ficticias y mide el tiempo de respuesta.",
            "Una ejecución reproducible y una API local para hacer pruebas con tu aplicación.", related=("Desarrollo",), reference="https://docs.ollama.com",
        ),
        project(
            "huggingface/transformers", "Transformers", "Desarrollo", "Biblioteca de modelos", ["libraries"],
            "Permite cargar modelos para tareas como clasificación, generación y transcripción desde Python. Sirve para integrar un modelo existente y comparar su comportamiento con ejemplos propios.",
            "Python, un backend compatible con el modelo y memoria adecuada para ejecutarlo.",
            "Clasifica tres reseñas ficticias y comprueba si la etiqueta coincide con tu lectura.",
            "Un script de inferencia y salidas que puedes usar como punto de comparación.", related=("IA local",), reference="https://huggingface.co/docs/transformers/",
        ),
        project(
            "ggml-org/llama.cpp", "llama.cpp", "IA local", "Inferencia de modelos GGUF", ["tools", "libraries"],
            "Ejecuta modelos compatibles en formato GGUF y permite probar cómo cambia su consumo de recursos según la cuantización y el contexto.",
            "Un ejecutable compatible y un archivo de modelo GGUF con licencia adecuada.",
            "Ejecuta el mismo texto con dos variantes de un modelo y anota memoria, latencia y calidad.",
            "Una comparación para elegir qué variante cabe y responde bien en tu equipo.", related=("Desarrollo",),
        ),
        project(
            "open-webui/open-webui", "Open WebUI", "IA local", "Interfaz para modelos", ["tools"],
            "Añade una interfaz web para conversar con modelos conectados mediante Ollama o endpoints compatibles. Puedes organizar una prueba con varios modelos desde el mismo lugar.",
            "Una instancia local de Open WebUI y un modelo o endpoint compatible.",
            "Conecta un modelo de prueba y compara cómo responde a dos preguntas sobre un documento ficticio.",
            "Una interfaz web para probar el modelo y repetir consultas sin construir un frontend propio.",
        ),
        project(
            "langchain-ai/langgraph", "LangGraph", "Automatización", "Flujos de agentes con estado", ["libraries"],
            "Permite implementar flujos con pasos, estado y puntos de pausa. Es útil cuando una operación debe esperar la revisión de alguien antes de seguir.",
            "Python y LangGraph. La prueba de pausa y aprobación puede hacerse con estado en memoria y datos ficticios.",
            "Simula una solicitud de reembolso y comprueba que el flujo cambia de estado solo después de una decisión.",
            "Un flujo que puedes probar con aprobación y rechazo antes de conectarlo a un sistema real.", related=("Desarrollo",), reference="https://docs.langchain.com/oss/python/langgraph/interrupts",
        ),
        project(
            "infiniflow/ragflow", "RAGFlow", "Documentos", "Búsqueda sobre documentos", ["tools"],
            "Procesa documentos para crear una base de conocimiento que puede responder preguntas con referencias a los fragmentos consultados.",
            "El entorno de ejecución y los modelos descritos en el README. Prueba primero con archivos sintéticos.",
            "Indexa dos manuales ficticios y consulta una respuesta que solo aparece en uno de ellos.",
            "Una respuesta con referencias que puedes abrir para comprobar de qué documento procede.", related=("Automatización",),
        ),
    ]
