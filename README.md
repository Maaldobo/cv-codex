# Busca trabajo con Codex

Convierte tu experiencia en criterios de búsqueda, compara vacantes y prepara un CV específico para cada puesto. Puedes empezar con un CV anterior, una descripción de lo que sabes hacer o una oferta que te interese.

## Empieza con una frase

1. Descarga el ZIP y descomprímelo o clona el repositorio. Conserva las carpetas ocultas `.agents/` y `.codex/`.
2. Abre en Codex la carpeta que contiene `AGENTS.md` y este README. Inicia una conversación desde esa carpeta.
3. Escribe **Hola**. Si el perfil está vacío, Codex inicia la entrevista y pregunta por el tipo de trabajo, la ubicación y la modalidad. También puedes empezar con cualquiera de estas peticiones.

**Ya tengo un CV**

> Adjunto mi CV. Identifica qué puestos encajan con mi experiencia. Antes de buscar, pregúntame solo lo que te falte para definir mis filtros.

**Busco mi primer empleo**

> Quiero encontrar mi primer trabajo. Ayúdame a identificar habilidades a partir de mis estudios, prácticas, proyectos o voluntariado.

**Tengo una vacante en mente**

> Analiza esta oferta y dime cuáles son los requisitos indispensables. Después compárala con mi perfil y prepara un borrador. Aquí está el anuncio…

El saludo inicia la conversación. No se buscan vacantes ni se crea un perfil hasta que aportes información para continuar. Si solo quieres entender una oferta, puedes hacerlo sin crear un perfil. Si el sitio exige iniciar sesión o el documento resulta ilegible, puedes pegar el texto relevante.

Al adjuntar un CV en PDF, Codex intenta leerlo antes de hacer preguntas. Si una página está escaneada, ejecuta OCR local sin que tengas que pedirlo. Necesita Python 3.10+, `pypdf` y `pdftoppm` (Poppler) para el escaneo. En Windows intenta el OCR de Windows con el idioma instalado. En macOS y Linux, o como alternativa en Windows, usa Tesseract con el modelo del idioma. El lector distingue español e inglés automáticamente y conserva el PDF original. Para OCR en inglés necesitas el idioma de Windows o el modelo `eng` de Tesseract. Si el modelo adecuado falta, Codex señala la lectura provisional y aprovecha lo que pueda verificar. La [guía de OCR](GUIA_CV.md#leer-un-cv-escaneado) explica cómo usar un Tesseract portátil.

### Resultado de la prueba bilingüe

En una prueba manual en Codex de escritorio para Windows se revisó un CV ficticio de dos páginas escaneadas sin capa de texto. Se usó OCR de Windows en español para la primera página y Tesseract con el modelo de inglés para la segunda. El lector eligió el idioma de cada página automáticamente. Codex recuperó información de ambas y preguntó únicamente por la modalidad de trabajo, el único filtro pendiente.

Después de confirmar ese filtro, Codex comparó dos vacantes y preparó un expediente local. Se verificó el CV en PDF de una página, su texto seleccionable y el enlace de correo. Las dos preguntas de entrevista fueron satisfactorias y la prueba práctica de control documental obtuvo 100/100. La entrega simulada coincidió con la versión revisada y el escaneo original quedó intacto.

La prueba utilizó motores de OCR locales ya disponibles. Para repetirla, consulta la [configuración del lector](GUIA_CV.md#leer-un-cv-escaneado).

## Diagnóstico al inicio

El [hook de inicio](.codex/hooks.json) funciona con el ZIP y con un clon. Necesita Python 3.10 o posterior y no invoca Git. Si tu instalación permite hooks locales, revisa el proyecto y el comando antes de confiar en ellos. En Codex CLI puedes hacerlo con `/hooks`. Si se omite el hook, las instrucciones del proyecto piden comprobar el perfil al primer mensaje. [Cómo funcionan los hooks de Codex](https://learn.chatgpt.com/docs/hooks).

Si tu sesión no puede ejecutar comandos, desde la raíz puedes obtener una primera orientación con una sola orden. Requiere Codex CLI con sesión iniciada.

```sh
python -B scripts/cv.py iniciar --tarea buscar --codex
```

La orden calcula el diagnóstico localmente y pasa a una consulta de solo lectura las etiquetas de estado y los campos que faltan. Para continuar, responde en tu conversación de trabajo. Sin `--codex` solo imprime el resumen local para compartirlo si quieres. Si hay un problema de lectura se detiene con `revisar` sin iniciar Codex. Consulta la [guía](GUIA_CV.md) para más opciones.

## Qué te preguntará Codex

Si aún no hay información, Codex te ofrecerá aportar un CV o contar tu experiencia. Leerá primero lo que ya compartiste. Según tu objetivo, podrá preguntarte lo siguiente en tandas de hasta cuatro preguntas.

- ¿Qué tipo de trabajo buscas? Si aún no lo sabes, ¿qué actividades te gustaría realizar?
- ¿Desde qué lugares puedes trabajar y qué modalidades aceptarías?
- ¿Qué hiciste personalmente en un empleo, proyecto o actividad y qué resultado observaste?
- ¿Qué condiciones son indispensables y qué prefieres omitir del CV?

Puedes responder «no lo sé», «no lo medí» o «prefiero omitirlo». Puedes volver otro día y pedir «continúa con mi perfil». El nombre y el contacto pueden esperar hasta que quieras una versión para compartir.

## De la búsqueda a la entrevista

| Para qué | Qué puedes pedir | Qué recibirás |
|---|---|---|
| Explorar opciones | «Sugiere tres puestos y explica qué parte de mi experiencia encaja». | Posibles puestos y preguntas para afinar la búsqueda. |
| Buscar ofertas | «Busca vacantes con mis filtros. Separa las coincidencias directas de las opciones donde puedo aprovechar otras habilidades». | Enlaces, fecha de consulta, condiciones conocidas, coincidencias y brechas. |
| Elegir | «Compara estas dos ofertas. Dime qué requisitos no puedo acreditar todavía». | Una comparación sustentada en tus antecedentes y los anuncios. |
| Adaptar el CV | «Prepara mi CV para la segunda oferta en el idioma del anuncio». | Borrador, fuentes de cada afirmación y observaciones de revisión. |
| Practicar | «Hazme una entrevista para este puesto, una pregunta por turno». | Entrevista de selección, preguntas del puesto y prueba práctica con rúbrica. |
| Dar seguimiento | «Ya me postulé a esta oferta. Registra el envío». | Una entrada privada de seguimiento vinculada a la oferta. |

La búsqueda en vivo depende del acceso web disponible. Si una oferta no se puede verificar, se indica qué falta. Preparar o aprobar el CV no envía una solicitud ni registra una postulación.

## Prepara una entrevista y una prueba

> Prepara mi candidatura para esta oferta. Después hazme una entrevista y dame una prueba de 30 minutos. Reserva la solución hasta que entregue mi intento.

Cada candidatura tiene una guía de entrevista y una prueba del puesto. Para atención al cliente podrías practicar una respuesta a una reclamación. Para análisis de datos podrías detectar discrepancias en una tabla ficticia. Consulta `pruebas.md` después del simulacro si prefieres evitar la solución. Son ejercicios de práctica, no exámenes oficiales de la empresa. En ejercicios de SQLite, Codex conserva tu respuesta original y restaura los comparadores que el chat haya convertido en entidades HTML en una copia antes de evaluarla.

## Qué personaliza el proyecto

[`AGENTS.md`](https://learn.chatgpt.com/docs/agent-configuration/agents-md) reúne las reglas que Codex debe seguir en el proyecto. Las [skills](https://learn.chatgpt.com/docs/build-skills) de `.agents/skills/` contienen los procedimientos para cada tarea. Puedes pedirlos en lenguaje cotidiano.

| Personalización | Función |
|---|---|
| `cv-intake-evidence` | Detecta un perfil en blanco, incorpora tu CV o tus respuestas y registra la fuente de cada dato. |
| `cv-job-research` | Aplica tus filtros, busca ofertas, evita duplicados y extrae los requisitos de cada anuncio. |
| `cv-gap-interview` | Recupera respuestas previas y pregunta por los datos que pueden cambiar una decisión. |
| `cv-targeted-md` | Redacta una versión en Markdown con hechos que permitiste incluir. |
| `cv-ats-human-audit` | Contrasta las afirmaciones con sus fuentes y revisa claridad, lectura y pertinencia. |
| `cv-latex-release` | Genera una vista previa, comprueba el PDF y prepara la entrega local tras tu aprobación de esa versión. |
| `cv-interview-prep` | Prepara entrevistas de selección y ejercicios del puesto. Identifica los ejemplos hipotéticos. |

**Para cambiar tus preferencias**, díselo a Codex. Por ejemplo, «prioriza trabajos presenciales en mi ciudad y deja de usar mi teléfono en los CV». Pídele que identifique qué versiones anteriores necesitan revisión. Guarda estas decisiones en tu perfil privado. Las reglas compartidas en `AGENTS.md` y las skills deben seguir sirviendo a cualquier persona.

## De dónde sale tu perfil

El asistente debe saludar sin nombre. Usa lo que compartas para este proyecto y los datos confirmados en su carpeta privada. No debe deducir tu identidad, profesión ni ubicación de la cuenta, de rutas locales o de conversaciones anteriores. La [configuración local](.codex/config.toml) desactiva el uso y la generación de [memorias](https://learn.chatgpt.com/docs/customization/memories) cuando Codex aplica esa capa. Esto no elimina el historial ni cambia los ajustes de otros proyectos. Usa una carpeta y una conversación nuevas para cada persona.

## Dónde quedan tus datos

La carpeta `privado/` se crea al empezar a guardar información y queda excluida de Git. Usa una copia del proyecto por persona. Guarda ahí cualquier archivo que decidas copiar al proyecto.

| Ruta local | Contenido |
|---|---|
| `privado/entradas/` | CV y fuentes que decidas conservar. |
| `privado/perfil/` | Preferencias, respuestas y hechos con su fuente y permiso de uso. |
| `privado/busquedas/` | Resultados y comparaciones. |
| `privado/candidaturas/` | Por oferta, ficha, CV, revisión, `entrevistas.md`, `pruebas.md` y versiones. |
| `privado/POSTULACIONES.md` | Envíos confirmados y cambios de estado. |

Un dato marcado como `interno` queda fuera del CV. La exclusión de Git no cifra archivos ni impide que se compartan por otros canales. Revisa qué documentos compartes con Codex y qué carpetas sincronizas. Para buscar en la web usa el puesto, habilidades generales y zona de búsqueda. Evita incluir tu identidad, datos de contacto, documentos privados o contraseñas en consultas públicas.

## Herramientas y revisión

- Para conversar y preparar borradores en Markdown basta con Codex y acceso al proyecto. Puedes pegar el anuncio si no hay navegación disponible.
- Para ejecutar el verificador de perfil y el generador se requiere Python 3.10 o posterior. Puedes pedir a Codex que compruebe qué herramientas tienes disponibles.
- Para compilar y comprobar el PDF se necesitan Tectonic o pdfLaTeX y el paquete de Python `pypdf`. Sin compilador puedes conservar el Markdown y generar solo el archivo LaTeX.

Antes de compilar, Codex comprueba si Tectonic tiene los recursos necesarios usando una plantilla de prueba sin datos personales. Si falla una descarga de Tectonic, el generador puede reintentarla dos veces en la misma versión. El comando `revisar` muestra por versión si hay aprobación registrada, si es simulada y si se verificó la entrega. Consulta los [comandos y límites](GUIA_CV.md).

Antes de compartir un PDF, revisa el contacto, las fechas, los enlaces y todas las páginas. Las pruebas de lectura comprueban el documento generado. Cada sistema de selección puede interpretarlo de forma distinta.

**Si algo falla**, pide «revisa el estado de mi perfil sin modificarlo». Si hay datos incompletos, continúa desde lo guardado. Si hay un archivo dañado o dos perfiles mezclados, conserva los originales y aclara cuál usar antes de seguir.

Consulta la [guía de uso y comandos](GUIA_CV.md) para configurar herramientas, verificar el perfil o contribuir. [Licencia MIT](LICENSE).
