"""El cerebro de Luis Martínez, escrito a mano para la demo.

Luis es un personaje inventado: 22 años, noveno ciclo de Ingeniería de Sistemas,
practicante de backend en una fintech que no existe (Kallpa Pagos). Vive en Los
Olivos con sus padres y su hermana Camila. Cualquier parecido con una persona
real es coincidencia.

Cada nota: (fecha, título, texto, tags) y, si no es una nota común, su tipo.
"""

PERSONA = {
    "nombre": "Luis Martínez",
    "perfil": "ambos",
    "sobre": (
        "Luis Martínez, 22 años. Noveno ciclo de Ingeniería de Sistemas. Practicante de backend "
        "en Kallpa Pagos desde agosto de 2026. Está sacando la tesis, quiere certificarse en AWS, "
        "ahorra para una laptop y se olvida de todo lo que no anota."
    ),
}

DATOS = {
    "Estudio": {
        "Tesis": {
            "Asesorías": [
                ("2026-09-03", "Primera asesoría con el doctor Quispe", "Primera asesoría con el doctor Quispe. Le gustó el tema de predecir deserción estudiantil pero dice que el título está muy amplio. Me pidió traer tres antecedentes de Latinoamérica para la próxima.", "tesis asesoria", "reunion"),
                ("2026-10-08", "Quispe pide acotar a una sola facultad", "El doctor Quispe dice que no voy a conseguir datos de toda la universidad, que acote a una sola facultad y a los ingresantes de 2021 a 2024. También que deje de decir inteligencia artificial y diga aprendizaje automático supervisado.", "tesis alcance", "reunion"),
                ("2026-11-12", "Fecha de entrega del capítulo dos", "Asesoría de hoy: el capítulo dos, el marco teórico, lo entrego el viernes 4 de diciembre. La siguiente asesoría es el jueves 10 de diciembre a las 4 de la tarde en su oficina del pabellón de posgrado.", "tesis fechas entrega", "reunion"),
                ("2026-11-26", "Quispe quiere ver la matriz de consistencia", "Me escribió Quispe por correo: antes del capítulo dos quiere ver la matriz de consistencia corregida. Tengo que mandársela el lunes 30 de noviembre a más tardar.", "tesis pendiente", "tarea"),
            ],
            "Avances": [
                ("2026-09-20", "Ya tengo el título tentativo", "Título tentativo de la tesis: Modelo de alerta temprana de deserción estudiantil con aprendizaje automático supervisado en una facultad de ingeniería. Largo, pero Quispe dijo que así lo aceptan.", "tesis titulo"),
                ("2026-10-25", "Me dieron los datos de matrícula", "La oficina de registros me dio el Excel con las matrículas de 2021 a 2024, anonimizado. Son 3,840 estudiantes. Faltan las notas del primer ciclo, tengo que pedirlas aparte con una carta firmada por el asesor.", "tesis datos"),
                ("2026-11-15", "Primer modelo: 78 por ciento", "Probé un random forest con los datos que tengo y saca 78 por ciento de exactitud, pero casi no detecta a los que sí desertan. La clase está desbalanceada, solo 14 por ciento deserta. Tengo que mirar recall, no exactitud.", "tesis modelo resultados"),
                ("2026-11-22", "Avance del marco teórico", "Llevo 11 páginas del marco teórico de las 25 que pide el formato. Me falta la parte de métricas de evaluación y la de trabajos previos en Perú.", "tesis capitulo2"),
            ],
            "Bibliografía": [
                ("2026-09-10", "Paper de Tinto sobre deserción", "Todos citan a Vincent Tinto, el modelo de integración del estudiante de 1975. Lo tengo que poner sí o sí en el marco teórico como base teórica.", "tesis lectura", "referencia"),
                ("2026-10-02", "Tesis parecida de la Católica", "Encontré una tesis de maestría de la Católica de 2022 que predice deserción con regresión logística y árboles. Usan promedio del primer ciclo, créditos aprobados y si trabaja. Me sirve como antecedente nacional.", "tesis antecedente", "referencia"),
                ("2026-11-05", "Usar Zotero y no el Word", "Andrea me dijo que no ponga las referencias a mano, que use Zotero con el formato APA 7. Ya lo instalé, me falta pasar las 14 referencias que tengo sueltas.", "tesis herramientas"),
            ],
        },
        "Sistemas Distribuidos": {
            "Clases": [
                ("2026-09-07", "Teorema CAP explicado con cajeros", "El profe Salazar explicó el teorema CAP con cajeros automáticos: si se cae la red entre dos cajeros o dejas sacar plata, disponibilidad, o bloqueas hasta que vuelva, consistencia. No puedes tener las dos cosas cuando hay partición.", "distribuidos cap"),
                ("2026-10-05", "Consenso: Raft es más fácil que Paxos", "Clase de consenso. Paxos nadie lo entiende, Raft sí: un líder, los demás siguen, y si el líder se cae hay elección con tiempos aleatorios. Salazar dijo que Raft entra en el examen final con un ejercicio de elección de líder.", "distribuidos raft examen"),
                ("2026-11-09", "Colas de mensajes y entrega al menos una vez", "Hoy vimos colas. Entrega al menos una vez significa que el mensaje puede llegar repetido, por eso el consumidor tiene que ser idempotente. Es lo mismo que me pasó en las prácticas con los webhooks duplicados.", "distribuidos colas idempotencia"),
            ],
            "Laboratorios": [
                ("2026-09-21", "Laboratorio 1: sockets en Python", "Laboratorio uno entregado: chat con sockets en Python, un servidor y tres clientes. Nos pusieron 17. Nos bajaron puntos porque el servidor se colgaba si un cliente se desconectaba mal.", "distribuidos laboratorio nota"),
                ("2026-10-19", "Laboratorio 2: reloj de Lamport", "El laboratorio dos es implementar relojes de Lamport con tres procesos. Lo hago con Diego. Se entrega el 2 de noviembre por el aula virtual.", "distribuidos laboratorio"),
                ("2026-11-16", "Laboratorio 3 es con Docker", "El laboratorio tres es levantar tres nodos con Docker Compose y un balanceador. Se entrega el lunes 7 de diciembre. Diego hace el balanceador y yo los nodos.", "distribuidos laboratorio docker", "tarea"),
            ],
            "Exámenes": [
                ("2026-10-12", "Parcial: me fue regular", "Salió la nota del parcial de Distribuidos: 12. Fallé la pregunta de relojes vectoriales completa. Para el final necesito 14 como mínimo para aprobar tranquilo.", "distribuidos parcial nota"),
                ("2026-11-23", "Fecha y temas del examen final", "El examen final de Sistemas Distribuidos es el miércoles 16 de diciembre a las 8 de la mañana en el aula S4-201. Entra consenso con Raft, colas de mensajes, replicación y el teorema CAP. No entra sockets.", "distribuidos examen fechas"),
                ("2026-11-24", "Se puede llevar una hoja de fórmulas", "Salazar confirmó que al final se puede llevar una hoja A4 escrita a mano por una sola cara. Nada impreso.", "distribuidos examen"),
            ],
        },
        "Gestión de Proyectos TI": {
            "Clases": [
                ("2026-09-09", "La ruta crítica", "La ruta crítica es la cadena de tareas más larga, la que define cuánto dura el proyecto. Si una tarea de la ruta crítica se atrasa un día, todo el proyecto se atrasa un día.", "gestion cronograma"),
                ("2026-10-14", "Diferencia entre riesgo y problema", "La profesora Huamán: un riesgo es algo que puede pasar, un problema es algo que ya pasó. Los riesgos se gestionan antes, con probabilidad e impacto. Pide matriz de riesgos en el trabajo final.", "gestion riesgos"),
                ("2026-11-11", "Scrum no es no documentar", "Huamán se molestó porque un grupo dijo que como usan Scrum no documentan. Dijo que ágil es documentar lo justo, no nada. El tablero Kanban es para ver el flujo, no reemplaza el alcance.", "gestion scrum kanban"),
            ],
            "Trabajo grupal": [
                ("2026-09-23", "Grupo y tema del trabajo final", "El grupo de Gestión somos Andrea, Marco, Diego y yo. Tema: plan de proyecto para digitalizar la mesa de partes de una municipalidad. Andrea es la coordinadora.", "gestion grupo"),
                ("2026-10-28", "Me toca el cronograma y los costos", "Reparto del trabajo: Andrea el alcance, Marco los riesgos, Diego los interesados y a mí me toca el cronograma en Gantt y la estimación de costos. Lo tengo que subir al Drive antes del 20 de noviembre.", "gestion pendiente", "tarea"),
                ("2026-11-20", "Exposición final el 11 de diciembre", "La exposición del trabajo de Gestión es el viernes 11 de diciembre, 15 minutos por grupo y preguntas. Hay que ir formales. Ensayo el miércoles 9 en la biblioteca a las 5.", "gestion exposicion fechas"),
            ],
        },
    },
    "Prácticas": {
        "Tareas del sprint": {
            "Dailies": [
                ("2026-11-17", "Daily: webhook duplicado", "Daily de hoy. Ayer cerré el endpoint de consulta de pagos. Hoy sigo con el bug del webhook que llega duplicado del banco. Bloqueo: no tengo acceso al ambiente de pruebas del banco, Rocío lo va a pedir.", "practicas daily"),
                ("2026-11-19", "Daily: ya tengo acceso al sandbox", "Ya me dieron el acceso al sandbox del banco. El duplicado pasa cuando nuestro servidor demora más de 5 segundos en responder y ellos reintentan. Hoy pongo la llave de idempotencia.", "practicas daily idempotencia"),
                ("2026-11-25", "Daily: pruebas y revisión", "Subí el pull request de la idempotencia con sus pruebas. Me lo revisa Javier. Hoy empiezo el reporte de conciliación diaria, que es la tarea grande que me queda del sprint.", "practicas daily"),
            ],
            "Pendientes": [
                ("2026-11-10", "Tareas que me asignaron en el sprint 14", "Sprint 14, del 10 al 24 de noviembre. Mis tareas: endpoint de consulta de pagos, arreglar el webhook duplicado y empezar el reporte de conciliación diaria en CSV.", "practicas sprint", "tarea"),
                ("2026-11-24", "Lo que quedó para el sprint 15", "El reporte de conciliación no entró, pasa al sprint 15 que termina el 8 de diciembre. Además me asignaron documentar el endpoint de pagos en el wiki interno.", "practicas sprint", "tarea"),
                ("2026-11-26", "Corregir lo que observó Javier", "Javier observó el pull request: que la llave de idempotencia no la guarde en memoria sino en Redis con vencimiento de 24 horas, y que agregue una prueba con dos pedidos a la vez.", "practicas revision", "tarea"),
            ],
        },
        "Reuniones": {
            "Con mi jefa": [
                ("2026-08-17", "Primer día: lo que espera Rocío", "Primer día en Kallpa Pagos. Rocío Paredes, mi jefa, me dijo que los primeros dos meses espera que pregunte mucho y rompa poco. Horario de 9 a 3 por el convenio, seis horas. Me pagan 1,300 soles.", "practicas inicio", "reunion"),
                ("2026-10-16", "Feedback de los dos meses", "Reunión uno a uno con Rocío. Lo bueno: que pruebo antes de subir. Lo que mejorar: que aviso tarde cuando estoy trabado, que no espere más de una hora para preguntar.", "practicas feedback", "reunion"),
                ("2026-11-18", "El convenio se renueva en febrero", "Rocío me dijo que el convenio de prácticas vence el 16 de febrero y que su intención es renovarlo seis meses más, y que si sigo así me suben a 1,600. Necesita que la universidad firme la renovación en enero.", "practicas convenio sueldo", "reunion"),
            ],
            "Retros": [
                ("2026-10-27", "Retro del sprint 12", "Retro: lo que salió mal fue que desplegamos un viernes y hubo que revertir. Acuerdo: no se despliega viernes después del mediodía.", "practicas retro"),
                ("2026-11-10", "Retro del sprint 13", "Retro del 13. Javier propuso que cada pull request tenga máximo 400 líneas porque nadie revisa bien los grandes. Se aprobó. Yo propuse una plantilla para describir los pull requests.", "practicas retro"),
                ("2026-11-24", "Retro del sprint 14", "En la retro salió que las tareas se estiman muy optimistas. La mía del reporte de conciliación estaba en 3 puntos y era de 8. Acuerdo: partir las tareas de más de 5 puntos.", "practicas retro estimacion"),
            ],
        },
        "Aprendizajes": {
            "AWS": [
                ("2026-09-15", "Las colas de SQS que usa el equipo", "En Kallpa los pagos entran a una cola SQS y un worker los procesa. Si el worker falla tres veces el mensaje va a una cola de mensajes muertos y suena una alarma. Así no se pierde ningún pago.", "aws sqs"),
                ("2026-10-21", "S3 no es una carpeta", "Javier me corrigió: S3 no tiene carpetas, tiene claves con barras. Y un bucket privado se comparte con enlaces firmados que vencen, nunca haciéndolo público.", "aws s3"),
                ("2026-11-13", "Los roles en vez de claves", "Aprendí por qué en el servidor no hay claves de AWS guardadas: la máquina tiene un rol de IAM y pide credenciales temporales sola. Si alguien entra al servidor no hay ninguna clave que robar en un archivo.", "aws iam seguridad"),
            ],
            "Django": [
                ("2026-09-01", "select_related para no hacer mil consultas", "El listado de pagos hacía 200 consultas por página. Javier me enseñó select_related y bajó a 2. Hay que mirar siempre cuántas consultas hace una vista.", "django rendimiento"),
                ("2026-10-07", "Las migraciones se revisan", "Regla del equipo: una migración que agrega una columna no nula a una tabla grande bloquea la tabla. Primero se agrega con nulo, se llena por partes y después se pone la restricción.", "django migraciones"),
                ("2026-11-19", "Idempotencia con una llave única", "Para el webhook duplicado: guardar el identificador del evento del banco con una restricción de único. Si llega otra vez, la base lo rechaza y respondemos 200 igual. Eso es ser idempotente.", "django idempotencia"),
            ],
        },
    },
    "Proyectos": {
        "Asistencia con QR": {
            "Ideas": [
                ("2026-09-12", "La idea: asistencia con QR que cambia", "Idea para proyecto propio: que el profe proyecte un QR que cambia cada 15 segundos y los alumnos lo escaneen para marcar asistencia. Así nadie le pasa la foto al amigo que se quedó en su casa.", "qr idea", "idea"),
                ("2026-10-03", "Validar también la ubicación", "Marco dice que igual se puede hacer trampa por videollamada. Idea: pedir además la ubicación del celular y aceptar solo dentro de 100 metros del aula.", "qr idea", "idea"),
                ("2026-11-08", "Presentarlo al concurso de la facultad", "El centro de estudiantes abre un concurso de proyectos en marzo, el premio son 2,000 soles. Podríamos presentar la asistencia con QR con Marco.", "qr concurso", "idea"),
            ],
            "Backend": [
                ("2026-09-28", "Stack elegido para la asistencia", "Para la asistencia con QR voy con Django y PostgreSQL porque es lo que uso en las prácticas. El QR lleva un token firmado con la hora, sin guardar nada en base.", "qr django"),
                ("2026-10-18", "Modelos listos", "Terminé los modelos: Curso, Sesión, Estudiante y Asistencia. Una asistencia es única por estudiante y sesión. Falta el endpoint que valida el token.", "qr avance"),
                ("2026-11-14", "El token vence a los 20 segundos", "Ya valida: el token dura 20 segundos, 15 de pantalla más 5 de gracia. Lo probé con mi celular y funciona. Falta desplegarlo en algún lado gratis.", "qr avance"),
            ],
            "Pruebas": [
                ("2026-11-15", "Prueba con Marco y Diego", "Probamos en la biblioteca con Marco y Diego. Funcionó, pero con la luz del proyector el QR chico no se lee desde atrás. Tiene que ocupar media pantalla.", "qr prueba"),
                ("2026-11-21", "Falla sin internet en el aula", "En el aula S4 no hay señal y no cargó la página. Opción: que el alumno escanee, se guarde en el celular y se envíe cuando tenga red, con la hora del escaneo firmada.", "qr prueba problema"),
            ],
        },
        "Portafolio web": {
            "Diseño": [
                ("2026-10-10", "Portafolio simple, una sola página", "Mi portafolio va a ser una sola página: quién soy, tres proyectos y contacto. Sin animaciones raras. Vi el de Javier y es así, y se entiende en diez segundos.", "portafolio"),
                ("2026-11-02", "Colores y tipografía", "Para el portafolio: fondo claro, un solo color de acento azul oscuro y la tipografía Inter. Nada de plantillas con mi foto gigante.", "portafolio diseno"),
            ],
            "Contenido": [
                ("2026-10-30", "Los tres proyectos que voy a mostrar", "Los tres proyectos del portafolio: la asistencia con QR, el modelo de deserción de la tesis y el laboratorio de Raft de Distribuidos. De cada uno: el problema, qué hice yo y qué aprendí.", "portafolio proyectos"),
                ("2026-11-16", "Hospedarlo en S3", "Javier me dijo que un portafolio estático se puede poner en un bucket de S3 y cuesta centavos al mes. Dominio luismartinez punto dev está libre, sale como 15 dólares al año.", "portafolio s3 aws"),
                ("2026-11-27", "Falta mi descripción", "Me falta escribir el párrafo de quién soy. Andrea dice que no ponga apasionado por la tecnología, que ponga qué hago y qué busco: practicante de backend, busco quedarme como junior en 2027.", "portafolio pendiente", "tarea"),
            ],
        },
    },
    "Comunidades": {
        "AWS Student Community": {
            "Charlas": [
                ("2026-09-26", "Charla de serverless en la facultad", "Charla de la comunidad sobre serverless: una función Lambda solo cobra cuando se ejecuta, el primer millón de pedidos al mes es gratis. Para proyectos de estudiante casi siempre sale cero.", "aws lambda charla"),
                ("2026-10-24", "Charla de costos: poner alarma de gasto", "Lo más útil de la charla de hoy: lo primero que haces en una cuenta nueva de AWS es crear un presupuesto con alerta al correo. Contaron de un chico al que le llegó una cuenta de 300 dólares por dejar una base prendida.", "aws costos charla"),
                ("2026-11-27", "Mañana es el Student Community Day", "Mañana sábado 28 es el AWS Student Community Day en el auditorio de la FIIS. Quiero entrar a la charla de las 10 sobre armar tu propio agente de IA privado, y a la de certificaciones de la tarde.", "aws evento"),
            ],
            "Organización": [
                ("2026-10-31", "Me anoté de voluntario para el Community Day", "Me anoté de voluntario para el Student Community Day. Me tocó acreditación: estar en la puerta desde las 8 con la lista y los fotochecks.", "aws voluntario"),
                ("2026-11-21", "Reunión de voluntarios", "Reunión de voluntarios: llegar a las 7 y media el sábado 28, polo negro. Yo llevo dos extensiones y la laptop para la lista de inscritos. Hay 310 inscritos.", "aws voluntario evento", "reunion"),
            ],
        },
        "Python Perú": {
            "Meetups": [
                ("2026-09-17", "Meetup de septiembre: FastAPI", "Meetup de Python Perú, charla de FastAPI contra Django. Conclusión del ponente: para una API chica FastAPI, para un producto con panel de administración Django. No hay un ganador.", "python meetup"),
                ("2026-11-19", "Meetup de noviembre: tipos en Python", "Meetup de noviembre sobre tipado en Python. Me quedé con que mypy en modo estricto desde el día uno es más fácil que agregarlo después. El próximo meetup es el jueves 17 de diciembre.", "python meetup"),
            ],
            "Voluntariado": [
                ("2026-10-22", "Quiero dar una charla relámpago", "Hablé con los organizadores: en el meetup de diciembre hay charlas relámpago de 5 minutos. Me anoté con el tema de idempotencia en webhooks, lo que me pasó en las prácticas.", "python charla"),
                ("2026-11-23", "Tengo que mandar el título de mi charla", "Me piden el título y dos líneas de mi charla relámpago hasta el viernes 4 de diciembre. Título tentativo: El banco me mandó el mismo pago dos veces.", "python charla pendiente", "tarea"),
            ],
        },
    },
    "Carrera": {
        "Postulaciones": {
            "Empresas": [
                ("2026-10-04", "Lista de empresas donde quisiera trabajar", "Lista de empresas para cuando acabe: quedarme en Kallpa es la primera opción. Después un banco grande por el programa de trainees, y una consultora que contrata remoto para afuera.", "carrera empresas"),
                ("2026-11-06", "Programa trainee del banco abre en enero", "El programa de trainees de tecnología del banco abre postulaciones el 12 de enero. Piden estar en último año, inglés intermedio y una prueba de lógica. Pagan 2,500.", "carrera trainee fechas"),
            ],
            "Entrevistas": [
                ("2026-08-05", "Cómo fue la entrevista de Kallpa", "La entrevista de Kallpa fue con Rocío y Javier. Me pidieron explicar un proyecto mío y después resolver un ejercicio de SQL con dos joins en vivo. Me trabé con el group by pero lo saqué.", "carrera entrevista"),
                ("2026-11-03", "Preguntas que debo practicar", "Preguntas que siempre hacen y debo practicar: cuéntame de un error que cometiste, cómo priorizas cuando todo es urgente, y explícame qué pasa cuando escribes una dirección en el navegador.", "carrera entrevista"),
            ],
        },
        "Certificaciones": {
            "AWS Cloud Practitioner": [
                ("2026-10-11", "Me decidí por la Cloud Practitioner", "Voy a dar la AWS Cloud Practitioner. Cuesta 100 dólares pero en la comunidad dijeron que reparten cupones de 50 por ciento en los eventos. Meta: darla en enero, antes de que empiece el ciclo.", "certificacion aws"),
                ("2026-11-07", "Plan de estudio", "Plan para la certificación: una hora diaria de lunes a jueves con el curso gratuito de Skill Builder, y los sábados un simulacro. Voy en el módulo 4 de 11.", "certificacion aws plan"),
                ("2026-11-22", "Simulacro: 68 por ciento", "Primer simulacro: 68 por ciento. Se aprueba con 70. Fallo sobre todo en facturación y en el modelo de responsabilidad compartida.", "certificacion aws simulacro"),
            ],
            "Inglés": [
                ("2026-09-05", "Me falta el certificado de inglés", "Para egresar piden inglés intermedio certificado. Tengo hasta el básico 12 del centro de idiomas. Me faltan cuatro meses de intermedio si no doy examen de clasificación.", "ingles requisito"),
                ("2026-11-09", "Examen de clasificación en diciembre", "El examen de clasificación del centro de idiomas es el sábado 19 de diciembre, cuesta 80 soles. Si saco intermedio 6 o más me ahorro medio año de clases.", "ingles examen fechas"),
            ],
        },
    },
    "Finanzas": {
        "Gastos del mes": {
            "Fijos": [
                ("2026-11-01", "Mis gastos fijos de noviembre", "Gastos fijos de noviembre: 200 soles que le doy a mi mamá para la casa, 120 de pasajes, 49 del plan del celular, 90 del gimnasio y 35 de Spotify con YouTube compartido. Total 494.", "gastos fijos"),
                ("2026-11-05", "Pagué el internet, Camila me debe", "Pagué los 85 soles del internet de la casa. Camila me debe la mitad, 42.50. Dice que me paga cuando le depositen su propina.", "gastos deuda"),
                ("2026-11-16", "Matrícula del próximo ciclo", "La matrícula del ciclo 2027-1 es del 1 al 5 de marzo. Son 180 soles entre matrícula y carné. Guardarlo desde enero.", "gastos universidad fechas"),
            ],
            "Variables": [
                ("2026-11-08", "Me pasé en comida", "Esta semana gasté 96 soles en almuerzos cerca de la oficina. Si llevo táper tres días bajo a 40. El menú de la esquina está 14.", "gastos comida"),
                ("2026-11-14", "Cumpleaños de Diego", "Para el cumpleaños de Diego puse 30 soles para la torta y la chancha, más 25 del taxi de regreso. 55 en una noche.", "gastos salidas"),
                ("2026-11-25", "Le presté 100 soles a Marco", "Le presté 100 soles a Marco el martes 24 para su pasaje a Huancayo. Me los devuelve el 15 de diciembre cuando le paguen.", "gastos prestamo deuda"),
            ],
        },
        "Ahorro para la laptop": {
            "Metas": [
                ("2026-09-02", "Meta: laptop en febrero", "Mi laptop tiene 8 gigas de RAM y con Docker se muere. Meta: juntar 3,600 soles para febrero. Con 1,300 de sueldo puedo guardar 500 al mes si no hago tonterías.", "ahorro laptop meta"),
                ("2026-10-31", "Llevo 1,100 ahorrados", "Fin de octubre: llevo 1,100 soles para la laptop. Voy 400 atrasado respecto al plan porque en septiembre no guardé nada.", "ahorro laptop avance"),
                ("2026-11-27", "Llevo 1,650 ahorrados", "Guardé 550 este mes. Llevo 1,650 soles de los 3,600 para la laptop. Me faltan 1,950. Con la gratificación de diciembre, que es medio sueldo, llego a 2,300 antes de año nuevo.", "ahorro laptop avance"),
            ],
            "Cotizaciones": [
                ("2026-10-15", "Opción 1: la de 16 gigas", "Cotización en Wilson: una con Ryzen 7, 16 gigas de RAM y 512 de disco a 3,450 soles. Se puede subir a 32 gigas después.", "laptop cotizacion"),
                ("2026-11-12", "Opción 2: reacondicionada", "Javier me recomendó una ThinkPad reacondicionada con 32 gigas a 2,600 soles con un año de garantía. Fea pero aguanta todo. Me hace dudar.", "laptop cotizacion"),
                ("2026-11-26", "Esperar ofertas de fin de mes", "No comprar todavía. A fin de noviembre hay ofertas y la de 16 gigas podría bajar a 3,100. Revisar precios el lunes 30.", "laptop decision"),
            ],
        },
    },
    "Salud": {
        "Gimnasio": {
            "Rutina": [
                ("2026-09-14", "Rutina de tres días", "Rutina nueva de tres días: lunes pierna, miércoles empuje, viernes jalón. Voy a las 6 y media de la mañana antes de la oficina porque en la noche ya no voy nunca.", "gimnasio rutina"),
                ("2026-10-26", "Cambiar el orden por la rodilla", "Me molesta la rodilla derecha después de la sentadilla. El instructor dice que baje el peso, haga prensa y caliente diez minutos en bicicleta antes.", "gimnasio rodilla"),
                ("2026-11-23", "Semana de exámenes: dos días nomás", "En semanas de exámenes voy solo lunes y viernes, cuerpo completo. Mejor dos días fijos que planear tres y no ir a ninguno.", "gimnasio rutina"),
            ],
            "Progreso": [
                ("2026-09-30", "Marcas de septiembre", "Marcas a fin de septiembre: sentadilla 60 kilos, press de banca 45, peso muerto 80. Peso corporal 71 kilos.", "gimnasio marcas"),
                ("2026-10-30", "Marcas de octubre", "Fin de octubre: sentadilla 65, banca 50, peso muerto 90. Peso corporal 72.", "gimnasio marcas"),
                ("2026-11-27", "Marcas de noviembre", "Hoy: sentadilla 70 kilos por cinco repeticiones, banca 52 y medio, peso muerto 95. Peso 72 y medio. La rodilla ya no molesta con el calentamiento.", "gimnasio marcas"),
            ],
        },
        "Sueño y ánimo": {
            "Registro": [
                ("2026-10-13", "Dormí cuatro horas por el parcial", "Dormí cuatro horas estudiando para el parcial de Distribuidos y en el examen estaba en blanco. No vuelvo a amanecerme antes de un examen, no sirve.", "sueno examen"),
                ("2026-11-10", "Me siento saturado", "Entre la tesis, las prácticas y el trabajo de Gestión siento que no avanzo nada. Lo que ayuda: escribir en la noche las tres cosas de mañana y no más.", "animo estres"),
                ("2026-11-20", "Dormir antes de la una", "Esta semana me acosté antes de la una cuatro días de siete y se nota en la mañana. El celular fuera del cuarto funciona.", "sueno habito"),
            ],
            "Citas": [
                ("2026-10-20", "Cita con el oculista", "Me duele la cabeza en las tardes. Saqué cita con el oculista para el sábado 7 de noviembre a las 10 en la clínica de la universidad.", "salud cita"),
                ("2026-11-07", "Me cambiaron la medida de los lentes", "El oculista dice que me subió medio punto el astigmatismo del ojo izquierdo. Lentes nuevos con filtro: 260 soles. Control en un año.", "salud lentes"),
                ("2026-11-24", "Dentista pendiente", "Mi mamá me sacó cita con el dentista para el martes 15 de diciembre a las 6 de la tarde, limpieza. Es al frente del mercado.", "salud cita fechas"),
            ],
        },
    },
    "Personal": {
        "Familia": {
            "Fechas": [
                ("2026-09-18", "Cumpleaños de mi mamá", "El cumpleaños de mi mamá es el 9 de diciembre, cumple 50. Camila quiere que le hagamos un almuerzo sorpresa el domingo 13 con los tíos.", "familia cumpleanos"),
                ("2026-11-02", "Aniversario de mis papás", "El aniversario de mis papás es el 20 de enero, 25 años. Con Camila pensamos regalarles una noche en Lunahuaná.", "familia aniversario"),
                ("2026-11-22", "Qué regalarle a mi mamá", "Mi mamá dijo sin querer que su licuadora ya no muele. Regalo de cumpleaños: licuadora, 220 soles entre Camila y yo.", "familia regalo"),
            ],
            "Pendientes de casa": [
                ("2026-10-17", "Arreglar la terma", "Mi papá me pidió que busque un técnico para la terma, bota agua por abajo. El vecino recomendó a uno, don Fermín.", "casa pendiente", "tarea"),
                ("2026-11-15", "Renovar mi DNI", "Mi DNI vence en febrero. Hay que pagar la tasa en el banco y sacar cita. Hacerlo en enero, antes de la matrícula.", "tramite dni", "tarea"),
                ("2026-11-26", "Llevar a Camila a su examen", "El domingo 6 de diciembre Camila da su examen de admisión a las 8. Me toca acompañarla, salir a las 6 de la casa.", "familia camila fechas", "tarea"),
            ],
        },
        "Viaje a Cusco": {
            "Plan": [
                ("2026-10-09", "Nos vamos a Cusco en enero", "Quedamos con Diego, Andrea y Marco: Cusco del 11 al 16 de enero, después de los finales. Andrea ve el alojamiento y yo los pasajes.", "viaje cusco"),
                ("2026-11-04", "Entradas a Machu Picchu", "Las entradas a Machu Picchu hay que comprarlas con anticipación en la página oficial. Fecha elegida: miércoles 13 de enero, turno de las 7 de la mañana. Somos cuatro.", "viaje cusco machupicchu", "tarea"),
                ("2026-11-18", "Ya compré los pasajes", "Compré los cuatro pasajes de avión Lima Cusco: ida el lunes 11 de enero a las 6 y 10 de la mañana, vuelta el sábado 16 a las 3 de la tarde. 380 soles cada uno ida y vuelta. Me tienen que pagar los tres.", "viaje cusco pasajes"),
            ],
            "Presupuesto": [
                ("2026-10-23", "Presupuesto por persona", "Presupuesto del viaje por persona: 380 de pasaje, 250 de alojamiento, 320 entre tren y entrada a Machu Picchu y 350 para comida y lo demás. Total 1,300 soles cada uno.", "viaje cusco presupuesto"),
                ("2026-11-25", "Quién me ha pagado el pasaje", "Pasajes: Andrea ya me pagó sus 380. Diego me dio 200, me debe 180. Marco no me ha pagado nada, me debe 380 más los 100 que le presté.", "viaje cusco deuda"),
            ],
        },
    },
}
