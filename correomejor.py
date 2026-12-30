import argparse  # Permite elegir el modo de ejecución desde la terminal.
import re  # Comprueba el formato básico de las direcciones.
import smtplib  # Se comunica con el servidor de correo de Gmail.
import ssl  # Verifica el certificado del servidor y cifra la conexión.
from email.message import EmailMessage  # Construye mensajes con texto y HTML.
from getpass import getpass  # Solicita la contraseña sin mostrarla en la terminal.
from html import escape  # Impide que los datos del Excel se interpreten como HTML.
from pathlib import Path  # Localiza los archivos junto al programa.
from zipfile import BadZipFile  # Detecta archivos Excel dañados o de otro formato.
from openpyxl import load_workbook  # Lee archivos .xlsx sin necesitar pandas.

# CONFIGURACIÓN
CARPETA = Path(__file__).resolve().parent  # Obtiene la carpeta de este programa.
EXCEL = CARPETA / "lista.xlsx"  # Define el archivo que contiene los contactos.
LOGO = ""  # Pega aquí la URL pública HTTPS de la imagen o déjalo vacío.
BOTON = "https://example.com"  # Sustituye este ejemplo por tu enlace web o de WhatsApp.
CAMPOS = ("Nombre", "Correo", "Empresa")  # Indica las columnas requeridas en la primera fila.


def valido(correo):  # Revisa el formato habitual sin comprobar si existe el buzón.
    patron = r"[a-zA-Z0-9_%+'-]+(?:\.[a-zA-Z0-9_%+'-]+)*@(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]*[a-zA-Z0-9])?\.)+[a-zA-Z]{2,63}"  # Exige un usuario y un dominio con extensión.
    return len(correo) <= 254 and len(correo.split("@")[0]) <= 64 and bool(re.fullmatch(patron, correo))  # Revisa longitud y formato.


def leer_contactos():  # Prepara la lista completa antes de abrir una conexión.
    libro = load_workbook(EXCEL, read_only=True, data_only=True)  # Lee los valores guardados sin modificar el Excel.
    try:  # Garantiza el cierre del libro aunque falten columnas.
        filas = libro.worksheets[0].values  # Recorre la primera hoja.
        titulos = [str(x).strip().lower() for x in next(filas, ())]  # Normaliza los encabezados.
        for campo in CAMPOS:  # Comprueba cada columna obligatoria.
            if titulos.count(campo.lower()) != 1:  # Detecta títulos ausentes o repetidos.
                raise ValueError(f'Debe existir una sola columna llamada "{campo}".')  # Indica qué corregir.
        indices = [titulos.index(c.lower()) for c in CAMPOS]  # Admite columnas en cualquier orden.
        contactos = {}  # Guarda una sola entrada por dirección.
        for numero, fila in enumerate(filas, 2):  # Empieza en la fila 2 porque la primera contiene títulos.
            nombre, correo, empresa = (str(fila[i] or "").strip() for i in indices)  # Limpia espacios exteriores.
            if not any((nombre, correo, empresa)):  # Detecta filas vacías.
                continue  # Pasa a la siguiente fila.
            if not nombre or not empresa or not valido(correo) or len(nombre.splitlines()) > 1:  # Evita datos incompletos o asuntos con saltos de línea.
                print(f"Fila {numero} omitida por datos incompletos o formato incorrecto.")  # Señala dónde revisar.
                continue  # Descarta el registro incorrecto.
            clave = correo.lower()  # Ignora diferencias entre mayúsculas y minúsculas al comparar.
            if clave in contactos:  # Busca una aparición anterior de la dirección.
                print(f"Fila {numero} repetida. Se conserva la primera válida.")  # Informa del duplicado.
                continue  # Evita enviar dos veces en esta ejecución.
            contactos[clave] = (numero, nombre, correo, empresa)  # Conserva los datos originales para personalizar.
        return list(contactos.values())  # Devuelve los contactos en el orden del Excel.
    finally:  # Se ejecuta incluso si ocurre un error.
        libro.close()  # Libera el archivo Excel.


def crear(remitente, nombre, correo, empresa):  # Crea un mensaje independiente por persona.
    mensaje = EmailMessage()  # Inicia el mensaje vacío.
    mensaje["From"] = remitente  # Indica quién envía el correo.
    mensaje["To"] = correo  # Muestra únicamente la dirección de esta persona.
    mensaje["Subject"] = f"Hola {nombre}, ¡tenemos algo para ti! 🎉"  # Personaliza el asunto.
    oferta = "Tenemos una oferta especial preparada para ti."  # Define el texto común a ambas versiones.
    baja = "Si no deseas recibir más correos, responde a este mensaje con la palabra BAJA."  # Explica cómo solicitar la baja manual.
    mensaje.set_content(f"¡Hola {nombre}!\n\nTe escribimos de parte de {empresa}. {oferta}\nMás información en {BOTON}\n\n{baja}")  # Añade la versión de texto simple.
    html = (  # Une las partes de la plantilla sin incluir los comentarios en el correo.
        '<html lang="es"><body style="background:#f4f4f4;padding:20px;font-family:Arial,sans-serif">'  # Define idioma, fondo y tipografía.
        '<div style="max-width:600px;margin:auto;background:white;padding:30px;text-align:center;border-radius:12px">'  # Centra la tarjeta blanca.
    )  # Termina de preparar el encabezado.
    if LOGO:  # Incluye la imagen solo si se configuró.
        html += f'<img src="{escape(LOGO)}" alt="{escape(empresa)}" width="150">'  # Muestra el logo o su texto alternativo.
    html += (  # Agrega el contenido personalizado.
        f'<h2 style="color:#333">¡Hola {escape(nombre)}! 👋</h2>'  # Saluda usando el nombre del Excel.
        f'<p style="color:#555;line-height:1.6">Te escribimos de parte de <b>{escape(empresa)}</b>.<br>{oferta}</p>'  # Destaca la empresa remitente.
        f'<a href="{escape(BOTON)}" style="display:inline-block;background:#087A44;color:white;padding:14px 28px;text-decoration:none;border-radius:8px;font-weight:bold">'  # Crea el botón verde.
        '¡QUIERO MÁS INFORMACIÓN! 🚀</a>'  # Define el texto visible del enlace.
        f'<p style="color:#666;font-size:12px;margin-top:30px">{baja}<br>© {escape(empresa)}</p>'  # Muestra el aviso de baja y la empresa.
        '</div></body></html>'  # Cierra la tarjeta y el documento.
    )  # Finaliza la plantilla.
    mensaje.add_alternative(html, subtype="html")  # Permite al lector de correo mostrar la versión con diseño.
    return mensaje  # Entrega el correo ya preparado.


def principal():  # Coordina la simulación y el envío.
    opciones = argparse.ArgumentParser(description="Correos personalizados desde Excel")  # Crea la ayuda de la terminal.
    opciones.add_argument("--enviar", action="store_true", help="Enviar por Gmail previa confirmación")  # Activa el envío real solo si se indica.
    enviar = opciones.parse_args().enviar  # Lee el modo elegido.
    contactos = leer_contactos()  # Valida el Excel antes de pedir credenciales.
    print(f"Destinatarios válidos y únicos: {len(contactos)}")  # Resume el resultado.
    if not contactos:  # Comprueba que haya al menos un registro válido.
        return  # Termina sin conectarse.
    if not enviar:  # Aplica el modo seguro predeterminado.
        ejemplo = crear("demo@example.com", *contactos[0][1:])  # Usa el primer contacto válido y omite el número de fila.
        ruta = CARPETA / "vista_previa.html"  # Define dónde guardar la muestra.
        ruta.write_text('<meta charset="utf-8">' + ejemplo.get_body(("html",)).get_content(), encoding="utf-8")  # Guarda el diseño con tildes y emojis.
        print(ejemplo["Subject"], ruta, "Simulación sin envío.", sep="\n")  # Muestra el asunto y la ubicación de la muestra.
        return  # Sale antes de abrir una conexión SMTP.
    if BOTON == "https://example.com" or not BOTON.startswith("https://") or (LOGO and not LOGO.startswith("https://")):  # Revisa la configuración básica.
        raise ValueError("Configura BOTON y, si usas LOGO, emplea enlaces HTTPS.")  # Evita usar el botón de ejemplo.
    if any(c[2].lower().endswith("@example.com") for c in contactos):  # Detecta las direcciones de la plantilla.
        raise ValueError("Elimina las filas de ejemplo antes de enviar.")  # Detiene el envío de datos ficticios.
    cuenta = input("Tu dirección de Gmail o Google Workspace: ").strip()  # Solicita el remitente.
    if not valido(cuenta):  # Comprueba el formato del remitente.
        raise ValueError("Revisa la dirección de tu cuenta.")  # Detiene el proceso si es incorrecta.
    if input(f"Escribe ENVIAR para mandar {len(contactos)} correos desde {cuenta}: ") != "ENVIAR":  # Pide confirmación explícita.
        return  # Cancela si la respuesta es diferente.
    clave = getpass("Contraseña de aplicación de Google: ").replace(" ", "")  # Quita los espacios de la clave sin guardarla en disco.
    aceptados = 0  # Inicia el contador de mensajes aceptados por Gmail.
    with smtplib.SMTP("smtp.gmail.com", 587, timeout=30) as servidor:  # Abre la conexión y la cierra al terminar.
        servidor.starttls(context=ssl.create_default_context())  # Cifra la sesión y verifica la identidad del servidor.
        servidor.login(cuenta, clave)  # Autentica la cuenta de Google.
        for numero, nombre, correo, empresa in contactos:  # Procesa los destinatarios uno por uno.
            mensaje = crear(cuenta, nombre, correo, empresa)  # Personaliza ambas versiones del mensaje.
            try:  # Controla los rechazos individuales.
                servidor.send_message(mensaje)  # Solicita a Gmail el envío.
            except smtplib.SMTPRecipientsRefused as error:  # Detecta un destinatario rechazado.
                print(f"Fila {numero} rechazada. Código SMTP {error.recipients[correo][0]}")  # Muestra el código sin publicar la dirección.
                continue  # Prosigue con el siguiente contacto.
            aceptados += 1  # Cuenta la aceptación por el servidor.
            print(f"Fila {numero} aceptada por Gmail.", flush=True)  # Deja constancia inmediata en la terminal.
    print(f"Gmail aceptó {aceptados} de {len(contactos)} mensajes.")  # Resume el envío sin garantizar la entrega.


if __name__ == "__main__":  # Ejecuta el programa solo al abrirlo como script.
    try:  # Gestiona los errores previsibles de archivo y conexión.
        principal()  # Inicia el proceso.
    except smtplib.SMTPAuthenticationError:  # Distingue un fallo de acceso a Google.
        raise SystemExit("Google rechazó el acceso. Revisa tu cuenta y contraseña de aplicación.")  # Evita mostrar la clave.
    except (OSError, ValueError, BadZipFile) as error:  # Captura también errores SMTP, derivados de OSError.
        raise SystemExit(f"Proceso detenido. {error}. Revisa las filas ya aceptadas antes de repetir.")  # Advierte sobre posibles reenvíos.
