# GitHub y Render

El despliegue usa el repositorio senal-ia, un servicio Python de Render y un disco persistente de 1 GB. El archivo render.yaml configura una sola instancia 0.5c-512mb, el directorio /var/data/senal-ia y el chequeo /healthz. Las tarifas consultadas indican 7 USD al mes para la instancia y 0,25 USD al mes para 1 GB de disco, antes de impuestos y posibles consumos adicionales. Revisa el presupuesto que indique Render antes de aprobar el plan.

## Arranque de producción

    pip install -r requirements.txt
    python summaries.py
    python production.py

El build instala Waitress y el traductor local y descarga el modelo verificado. El modelo se incluye en el directorio de la aplicación generado durante el build. La variable SENAL_DATA_DIR se utiliza para ubicar la base de datos SQLite en el disco de runtime. El puerto lo suministra Render mediante PORT.

Waitress ejecuta la interfaz y /api/feed con un proceso y cuatro hilos HTTP. El proceso inicia también los recolectores de fuentes y metadatos. Para un ensayo local puedes instalar las dependencias de requirements.txt y usar una ruta local para SENAL_DATA_DIR. La API /healthz devuelve 200 cuando puede leer la tabla de fuentes de la base.

## Publicar desde el repositorio

1. Abre el archivo render.yaml de la rama main y revisa los comandos, plan y disco.
2. Conecta GitHub con Render en Git Deployment Credentials y concede acceso al repositorio privado senal-ia.
3. Crea un Blueprint desde ese repositorio y revisa el primer plan. Comprueba el servicio 0.5c-512mb y el disco de 1 GB.
4. Aprueba el plan cuando hayas revisado sus cargos y la creación del servicio. El primer build descarga el modelo de traducción.
5. Revisa /healthz y /api/feed en la URL que Render asigne. Al primer arranque aparecen las fichas editoriales y se incorporan noticias a medida que respondan las fuentes.
6. Guarda GITHUB_TOKEN como secreto de Render si necesitas cuotas autenticadas. Las consultas públicas funcionan con sus cuotas públicas cuando falta este token.

## Qué se publica

El servicio sirve rutas explícitas para la interfaz, la API y los dos ejemplos públicos. La página privada de transferencias del workspace se usa para entregar el proyecto durante el desarrollo. La memoria de Engram se conserva aparte del catálogo y se lleva a otro equipo mediante exportación explícita.

La base del catálogo se crea en el disco de Render durante el primer arranque. Para migrar un catálogo existente, realiza un respaldo de SQLite, deten la escritura de la instancia de destino y restaura ese respaldo en su disco usando el acceso de administración de Render. Las fichas guardadas y el tema son preferencias del navegador y dominio.

## Después del primer despliegue

Los pushes posteriores a main pueden activar builds automáticos. Mantén una sola instancia porque el recolector y SQLite están en el mismo servicio. Comprueba la salud HTTP y el estado individual de las fuentes al revisar la operación. Si una actualización falla, Render permite volver a desplegar un commit anterior, y el volumen conserva la base. Guarda respaldos independientes antes de cambios que modifiquen el esquema.

## Pendiente de completar

El último resultado de publicación y los identificadores de repositorio y Blueprint se registran en ESTADO.md al confirmar la creación. La conexión a cuentas y la aprobación del plan de Render forman parte de la puesta en marcha.
