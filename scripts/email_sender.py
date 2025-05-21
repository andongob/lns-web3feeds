# Aquí irá la lógica para enviar resúmenes por correo

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.utils import formataddr

# Enviar resumen por email
def enviar_email(df, destinatarios, remitente, contraseña, asunto="Resumen actualizado"):
    cuerpo = ""
    for _, fila in df.iterrows():
        cuerpo += f"[{fila['clasificacion'].upper()}] {fila['url']}\n"

    msg = MIMEMultipart()
    msg['From'] = formataddr(("AutoContent", remitente))
    msg['To'] = ", ".join(destinatarios)
    msg['Subject'] = asunto

    msg.attach(MIMEText(cuerpo, 'plain'))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(remitente, contraseña)
        server.sendmail(remitente, destinatarios, msg.as_string())