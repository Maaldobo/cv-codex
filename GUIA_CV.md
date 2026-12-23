# Guía de uso y comandos

Abre la raíz en Codex y escribe qué quieres lograr. Por ejemplo, «Quiero buscar empleo en atención al cliente. Tengo experiencia organizando eventos y quiero trabajar a distancia». Codex puede empezar con esa información. Las instrucciones siguientes describen el formato que usan las skills y cómo comprobarlo por tu cuenta.

## Estado del perfil

Desde la raíz usa Python 3.10 o posterior. En algunos equipos el comando se llama python3 o py.

```sh
python -B scripts/cv.py estado --json
python -B scripts/cv.py estado --json --tarea buscar
```

El diagnóstico es de solo lectura. Sin Python, revisa las mismas rutas y criterios. Elige una copia de la carpeta por persona. Antes de guardar datos compartidos en el chat confirma lo que se conservará. No busques documentos personales fuera del material aportado.

| Resultado | Acción |
|---|---|
| en_blanco | Sin datos útiles, incluso con objetos vacíos. Ofrecer un CV o una conversación breve. |
| pendiente_de_leer | Hay un documento nuevo en privado/entradas/. Procesarlo antes de preguntar. Las fuentes ya incorporadas van en la subcarpeta procesadas/. |
| parcial | Continuar sin repetir respuestas. Respetar omisiones. |
| listo | El perfil contiene mínimos para la tarea. Validar el significado y los permisos antes de usarlo. |
| revisar | El comando devuelve código 2. Preservar los archivos y aclarar el problema indicado. Varias entradas requieren seleccionar la correcta. |

La tarea perfil permite orientar con intereses, habilidades o antecedentes. El diagnóstico del perfil comprueba puestos y zona como mínimos para la tarea buscar. Antes de consultar ofertas, Codex confirma también la modalidad de trabajo. Una respuesta explícita como «cualquiera» cuenta como modalidad confirmada. Si solo falta ese dato, pregunta únicamente por él. Para comparar se necesitan antecedentes pertinentes. Para cv se necesitan hechos profesionales autorizados. El diagnóstico evalúa el perfil, no comprueba si ya hay una vacante o una versión lista para compartir. El contenido y las posibles identidades distintas requieren revisión humana.

### Inicio automático y sesiones restringidas

En una copia de confianza, [SessionStart](https://learn.chatgpt.com/docs/hooks) produce el mismo resumen que `python -B scripts/cv.py estado --sesion`. El comando funciona sin Git. Parte de la carpeta de la sesión y localiza el primer directorio que contiene `.codex/hooks.json`. Comprueba la huella de `scripts/perfil.py` y carga solo ese módulo en Python aislado. En Windows usa python y en otros sistemas python3. Abre la raíz del proyecto para que Codex descubra las instrucciones, incluso si usas un ZIP.

Revisa el hook y los scripts antes de autorizarlos en tu instalación. Una nueva definición requiere volver a confiar en ella. Si no se carga, el primer saludo también activa el diagnóstico de respaldo de AGENTS.md. Si cambian los datos durante la conversación, repite el diagnóstico. No deduzcas la identidad a partir de la sesión. La [configuración de memorias](https://learn.chatgpt.com/docs/customization/memories) se limita a esta copia y requiere que Codex aplique la configuración del proyecto.

El resumen inicial cubre las cuatro tareas en una sola lectura. El estado con_datos se interpreta como listo para las acciones en disponible y parcial para las demás. Una entrada pendiente se procesa primero. Los valores personales y nombres de archivo no forman parte del resumen. Un error de lectura da revisar. Una sesión que no puede comprobar nada debe decir «estado sin verificar».

Para una sesión sin ejecución de comandos, ejecuta desde una terminal en la raíz una de estas dos variantes.

```sh
python -B scripts/cv.py iniciar --tarea buscar
python -B scripts/cv.py iniciar --tarea buscar --codex
```

La primera opción solo muestra el estado. La segunda usa [Codex CLI en modo no interactivo](https://learn.chatgpt.com/docs/non-interactive-mode) y requiere acceso al servicio. La consulta recibe por entrada estándar instrucciones fijas y el diagnóstico sin valores privados. Esta orientación es de un solo turno, no guarda el perfil ni realiza la búsqueda. Continúa en el proyecto con la respuesta y tus criterios. Usa la misma opción para perfil, comparar o cv. Si falla Codex, el diagnóstico impreso sigue disponible. Si el perfil requiere revisión, el comando devuelve 2 antes de contactar a Codex.

### Archivos privados

Crea archivos UTF-8 solo cuando tengas datos para ellos. No copies los ejemplos como perfil real.

- `privado/perfil/preferencias.json` es un objeto con version numérica 1 y campos opcionales de texto o listas de textos. Se admiten puestos, zona, modalidad, idiomas, indispensables, deseables, omitir, intereses, habilidades, alternativas e idioma_cv. Ejemplo ficticio de formato breve, `{"version":1,"puestos":["ventas"],"zona":"remoto"}`.
- `privado/perfil/respuestas.md` recoge aclaraciones y correcciones fechadas. Mantén las decisiones previas y sustituye su efecto al actualizar el hecho correspondiente. No guardes datos que la persona haya pedido descartar.
- `privado/perfil/evidencia.json` es un objeto indexado por F001, F002 y sucesivos. Cada hecho tiene texto, fuente exacta, procedencia, fecha de referencia, confirmacion (descripción de lo confirmado), estado, uso y tipo. Marca datos personales con tipo identidad o contacto. Distingue cargo, formación, habilidad, proyecto y logro según corresponda.

Ejemplo ficticio de estructura, excluido del perfil activo

```json
{
  "F001": {
    "texto": "Organicé un taller de lectura",
    "fuente": "Respuesta sobre voluntariado",
    "procedencia": "declaración personal",
    "fecha": "2026-01-01",
    "confirmacion": "La persona confirmó la actividad",
    "estado": "confirmado",
    "uso": "interno",
    "tipo": "proyecto"
  }
}
```

Usa interno por defecto. Solo los hechos autorizados con uso cv y estado confirmado, documentado o derivado son aptos para generar el documento. Un derivado requiere bases (lista de F válidos) y calculo (fórmula, periodo y alcance). Los estados pendiente, conflicto y descartado quedan fuera. La fecha de la fuente no establece antigüedad. No uses datos de contacto como prueba de experiencia.

## Una carpeta por candidatura

```sh
python -B scripts/cv.py expediente empresa-puesto-portal-id
python -B scripts/cv.py revisar empresa-puesto-portal-id
```

Sustituye el identificador por uno en minúsculas con guiones. Incluye el portal y el ID del anuncio. Si falta ID, usa una referencia estable y conserva la URL en la ficha. El primer comando crea cuatro archivos de trabajo sin sobrescribir los existentes en `privado/candidaturas/empresa-puesto-portal-id/`. El segundo fallará hasta que se completen. Conserva los títulos de segundo nivel y relaciona cada archivo con al menos un requisito R01, R02… de la sección Requisitos. El control detecta secciones vacías y referencias desconocidas. Revisa manualmente la precisión de las relaciones.

| Archivo | Contenido |
|---|---|
| vacante.md | Origen, fecha, condiciones, requisitos R y cobertura según evidencia F. |
| revision.md | Brechas, fuentes, decisiones editoriales y problemas detectados. |
| entrevistas.md | Presentación, selección, historias STAR, preguntas del puesto y preguntas propias. |
| pruebas.md | Caso original, variante difícil, tiempo, entregable, rúbrica sobre 100, solución y práctica de mejora. |
| cv.md | Lo redacta Codex para esa oferta cuando hay material suficiente. No se crea vacío. |

Tras validar la estructura, `revisar` enumera las versiones. Distingue la falta de aprobación, una aprobación simulada y una aprobación registrada. Comprueba las huellas contra las fuentes actuales, la extracción y la entrega local si existe. Una versión antigua puede haber quedado desactualizada. El código de salida correcto indica estructura completa. Lee el estado de cada versión antes de usarla.

## Intentos de SQLite recibidos por chat

Guarda el bloque SQL recibido sin las cercas de Markdown en un archivo nuevo del expediente. Para recuperar operadores de comparación que llegaron como entidades HTML, ejecuta el comando siguiente con los nombres de entrada y salida de ese intento.

```sh
python -B scripts/cv.py normalizar-sql empresa-puesto-portal-id recibido.sql intento.sql
```

El comando crea una copia sin sobrescribir archivos. Restaura los signos de menor y mayor que, incluidas referencias numéricas, fuera de literales, identificadores citados y comentarios de SQLite. No ejecuta SQL. Revisa la diferencia y usa el archivo de salida directamente sobre datos sintéticos en modo de lectura. Ante otra codificación o una ambigüedad que cambie el sentido, pide aclaración.

## Generación y aprobación local

El generador acepta un único título de nivel 1 al inicio, secciones de nivel 2, subtítulos de nivel 3, párrafos, listas con guion y enlaces Markdown http, https, mailto o tel. Cada línea visible termina con sus fuentes, por ejemplo `- Organicé un taller de lectura. <!-- facts:F001 -->`. Los encabezados convencionales como `## Experiencia` pueden ir solos. Los comentarios no aparecen en el PDF. En este ejemplo, el hecho interno se rechazaría hasta recibir autorización.

```sh
python -B scripts/cv.py preparar privado/candidaturas/empresa-puesto-portal-id/cv.md --solo-tex
```

Para crear y verificar un PDF instala Tectonic o pdfLaTeX y usa un entorno de Python con pypdf. El motor puede descargar recursos tipográficos. Elige herramientas de confianza y revisa los archivos antes de compilar.

```sh
python -m pip install pypdf
python -B scripts/cv.py recursos
python -B scripts/cv.py preparar privado/candidaturas/empresa-puesto-portal-id/cv.md
```

`recursos` prueba la plantilla en una carpeta temporal con texto genérico y la opción `--only-cached` de Tectonic. Si Codex indica que la red está bloqueada, `preparar` comprueba esa caché antes de crear una versión. Si faltan recursos, autoriza la ejecución con acceso a descargas en un entorno de confianza o usa `--solo-tex`.

Puedes elegir `--motor tectonic` o `--motor pdflatex` y ajustar `--max-paginas 2`. Cada ejecución genera una carpeta bajo versiones/. Si Tectonic detecta un fallo de descarga, el generador hace hasta dos reintentos en esa misma versión. Cada ejecución del motor tiene un límite de 180 segundos. Consulta `intentos` en revision.json y el registro acumulado en compilacion.log. Si persiste el error, comprueba la red y los permisos de descarga o selecciona pdfLaTeX si está instalado. Consulta revision.json para comprobar la compilación, extracción, enlaces y número de páginas. Revisa visualmente todas las páginas y las fuentes. Si algo cambia, genera otra versión.

Tras mostrarle el PDF a la persona y recibir su aprobación explícita, registra en aprobacion.json de esa versión las huellas completas de revision.json, version (nombre de la carpeta), decision, visual y editorial con el valor aprobado si corresponde, respuesta literal, referencia del mensaje y fecha. Es una constancia de revisión, no una firma de identidad. Sustituye rev-ejemplo por la versión aprobada.

```sh
python -B scripts/cv.py entregar privado/candidaturas/empresa-puesto-portal-id/versiones/rev-ejemplo
```

La entrega local contiene solo el PDF y el archivo TeX. No publiques esta carpeta ni los informes. El registro de postulaciones requiere confirmación separada.

## Pruebas y publicación del código

```sh
python -B -m unittest discover -s tests -v
python -B scripts/privacidad.py
```

Las pruebas utilizan carpetas temporales y datos ficticios. La prueba de PDF requiere Tectonic y pypdf. El verificador de publicación opera sobre un clon Git. Compara el índice con el manifiesto, comprueba contenido y detecta archivos adicionales en el índice. Para preparar una actualización revisa cada cambio manualmente, actualiza las huellas con `python -B scripts/privacidad.py --actualizar` en una copia limpia y agrega solo las rutas revisadas al índice. Repite el control antes de publicar. Los detectores automáticos no reconocen todos los datos personales. Revisa también historial, mensajes, autor y correo. Nunca uses una carpeta con perfiles reales para publicar distribuciones.

Si modificas `scripts/perfil.py`, revisa su código y calcula la huella de sus bytes con `python -B -c "import hashlib,pathlib; print(hashlib.sha256(pathlib.Path('scripts/perfil.py').read_bytes()).hexdigest())"`. Actualiza el valor de SHA-256 en ambas variantes del comando de `.codex/hooks.json` antes de regenerar el manifiesto. Las pruebas verifican que el hook rechaza un script distinto y que funciona sin Git desde la raíz y desde subcarpetas.

## Leer un CV escaneado

Puedes diagnosticar el lector sobre un archivo propio con este comando desde la raíz.

```sh
python -B scripts/leer_cv_pdf.py "ruta/al/CV.pdf"
```

El comando devuelve texto y método por página como JSON. Su salida puede contener información personal. El PDF original queda intacto. El lector requiere `pypdf`. Cuando una página no tiene capa legible, la renderiza con `pdftoppm` en un directorio temporal y ejecuta OCR local. La presencia de una imagen y un encabezado de menos de cinco palabras también activa OCR. Si el PDF incluye una capa de texto más extensa pero incompleta, contrasta la extracción con la página y aclara cualquier duda antes de guardar hechos.

En cada página escaneada el lector busca indicios de español o inglés y selecciona un resultado obtenido con el modelo correspondiente. En Windows intenta primero el reconocimiento nativo del idioma solicitado y después Tesseract. En otras plataformas usa Tesseract. El idioma del chat no participa en la decisión. Los documentos muy breves, borrosos o bilingües pueden quedar indeterminados. `idioma` informa el modelo que se usó, `idioma_detectado` indica el idioma sugerido por el texto y `completo: false` señala que alguna página no se pudo confirmar con el modelo adecuado. Puedes usar `--idioma es` o `--idioma en` para diagnosticar una lectura específica.

En Windows instala el reconocimiento OCR del idioma desde Configuración, o usa Tesseract. Para Tesseract, `tesseract --list-langs` debe mostrar `eng` para inglés y `spa` para español. Si usas un Tesseract portátil que tú verificaste, puedes registrar sus rutas locales absolutas en `privado/ocr.json`. Usa las claves `tesseract` para el ejecutable y `directorio_datos` para la carpeta que contiene los modelos `.traineddata`. Este archivo es privado. El lector no descarga ni instala herramientas.
