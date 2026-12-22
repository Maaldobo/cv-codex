---
name: cv-latex-release
description: Genera y comprueba LaTeX y PDF, prepara una entrega local tras aprobar esa versión.
---

Usa los comandos de GUIA_CV.md. Antes de compilar con Tectonic ejecuta `python -B scripts/cv.py recursos`. Si la plantilla no está disponible en la caché y el entorno restringe la red, solicita el permiso necesario para ejecutar preparar con acceso a recursos antes de intentarlo. Ejecuta preparar para el cv.md del expediente. Comprueba revision.json, extracción, enlaces y límites. Renderiza cada página y revisa recortes, legibilidad, caracteres y solapamientos. Si falta una herramienta explica qué prueba quedó pendiente. Si cambia el contenido prepara una versión nueva.

Muestra el PDF, los límites y el identificador de versión. Pide aprobación explícita. Solo con revisión editorial y visual aprobadas y respuesta real, registra aprobacion.json dentro de esa versión según la guía. Ejecuta entregar y comparte las rutas locales. Mantén respuestas, pruebas y evidencias en privado. Esta aprobación no autoriza envíos.

Ante fallos de descarga de Tectonic, consulta intentos y compilacion.log. El generador ya reintenta los errores de red reconocidos. Si el entorno bloquea la descarga, explica qué permiso falta antes de repetirla. Tras entregar, usa revisar para comprobar la versión exacta. En un simulacro expresamente solicitado, marca la aprobación del personaje con `"simulada": true` y mantenla separada de cualquier aprobación real.
