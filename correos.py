import pandas as pd
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# --- CONFIGURA ESTO ---
TU_CORREO = "tu_correo@gmail.com"
TU_CONTRASEÑA_APP = "xxxx xxxx xxxx xxxx" # Contraseña de aplicación de Google
ARCHIVO_EXCEL = "lista.xlsx"
URL_DE_TU_LOGO = "https://tu-sitio.com/logo.png" # <-- PEGA AQUÍ EL LINK DE TU LOGO
LINK_DEL_BOTON = "https://wa.me/51999999999" # <-- A DÓNDE VA EL BOTÓN (tu WhatsApp, web, etc.)

# --- LEER EXCEL ---
df = pd.read_excel(ARCHIVO_EXCEL)

# --- CONECTAR A GMAIL ---
servidor = smtplib.SMTP("smtp.gmail.com", 587)
servidor.starttls()
servidor.login(TU_CORREO, TU_CONTRASEÑA_APP)

for index, fila in df.iterrows():
    nombre = fila['Nombre']
    destinatario = fila['Correo']
    empresa = fila['Empresa']

    asunto = f"Hola {nombre}, ¡Tenemos algo para ti! 🎉"

    # --- PLANTILLA HTML ---
    cuerpo_html = f"""
    <html>
    <body style="font-family: Arial, sans-serif; background-color: #f4f4f4; padding: 20px;">
        <div style="max-width: 600px; margin: auto; background-color: white; border-radius: 12px; overflow: hidden; padding: 30px; text-align: center;">

            <img src="{URL_DE_TU_LOGO}" alt="Logo" style="width: 150px; margin-bottom: 20px;">

            <h2 style="color: #333;">¡Hola {nombre}! 👋</h2>

            <p style="color: #555; font-size: 16px; line-height: 1.6;">
                Te escribimos de parte de <b>{empresa}</b>.<br>
                Tenemos una oferta especial preparada para ti y no queríamos que te la pierdas.
            </p>

            <p style="color: #555; font-size: 16px;">
                Haz clic abajo para conocer todos los detalles:
            </p>

            <a href="{LINK_DEL_BOTON}" style="display: inline-block; background-color: #25D366; color: white; padding: 14px 28px; text-decoration: none; border-radius: 8px; font-weight: bold; font-size: 16px; margin-top: 15px;">
                ¡QUIERO MÁS INFORMACIÓN! 🚀
            </a>

            <p style="color: #999; font-size: 12px; margin-top: 30px;">
                Si no deseas recibir más correos, responde a este mensaje.<br>
                © 2026 {empresa}
            </p>

        </div>
    </body>
    </html>
    """

    mensaje = MIMEMultipart("alternative")
    mensaje['From'] = TU_CORREO
    mensaje['To'] = destinatario
    mensaje['Subject'] = asunto
    mensaje.attach(MIMEText(cuerpo_html, 'html'))

    try:
        servidor.sendmail(TU_CORREO, destinatario, mensaje.as_string())
        print(f"✅ Enviado a {nombre} - {destinatario}")
    except Exception as e:
        print(f"❌ Error con {destinatario}: {e}")

servidor.quit()
print("¡Listo!")