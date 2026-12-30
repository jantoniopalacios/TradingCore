import os
import smtplib
import ssl
import logging
from pathlib import Path
from dotenv import load_dotenv
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders

logger = logging.getLogger(__name__)
SMTP_TIMEOUT_SECONDS = 20


def send_email(subject, body, to_email, attachment_path=None, config_path=None, *, html_body=None):
    """True solo si SMTP acepta el mensaje para todos los destinatarios."""
    server = None
    try:
        if config_path:
            config_file = Path(config_path)
            if config_file.exists():
                load_dotenv(config_file, override=True)
            else:
                logger.warning("Archivo de configuracion de mail no encontrado")

        from_email = os.environ.get("GMAIL_USER")
        from_password = os.environ.get("GMAIL_PASS")
        if not from_email or not from_password:
            logger.error("Credenciales GMAIL_USER o GMAIL_PASS no encontradas")
            return False

        if isinstance(to_email, str):
            recipients = to_email.split(',')
        elif isinstance(to_email, list) and all(isinstance(item, str) for item in to_email):
            recipients = to_email
        else:
            logger.error("Formato de destinatarios no valido")
            return False
        recipient_list = [item.strip() for item in recipients if item.strip()]
        if not recipient_list:
            logger.error("No hay destinatarios de correo")
            return False

        msg = MIMEMultipart()
        msg['From'] = from_email
        msg['To'] = ", ".join(recipient_list)
        msg['Subject'] = subject
        if html_body is None:
            msg.attach(MIMEText(body, 'plain'))
        else:
            alternative = MIMEMultipart('alternative')
            alternative.attach(MIMEText(body, 'plain', 'utf-8'))
            alternative.attach(MIMEText(html_body, 'html', 'utf-8'))
            msg.attach(alternative)

        if attachment_path and os.path.isfile(attachment_path):
            try:
                with open(attachment_path, "rb") as attachment:
                    part = MIMEBase('application', 'octet-stream')
                    part.set_payload(attachment.read())
                encoders.encode_base64(part)
                part.add_header('Content-Disposition', f'attachment; filename= {os.path.basename(attachment_path)}')
                msg.attach(part)
            except Exception:
                logger.error("No se pudo adjuntar el archivo")

        server = smtplib.SMTP("smtp.gmail.com", 587, timeout=SMTP_TIMEOUT_SECONDS)
        server.starttls(context=ssl.create_default_context())
        server.login(from_email, from_password)
        refused = server.sendmail(from_email, recipient_list, msg.as_string())
        if refused:
            logger.error("SMTP rechazo %d de %d destinatarios; no reintentar automaticamente",
                         len(refused), len(recipient_list))
            return False
        logger.info("SMTP acepto el mensaje para %d destinatarios", len(recipient_list))
        return True

    except Exception as exc:
        # No publicar credenciales, direcciones ni el texto de errores SMTP.
        logger.error("Envio SMTP no confirmado (%s); revisar configuracion y log",
                     type(exc).__name__)
        return False

    finally:
        if server is not None:
            try:
                server.quit()
            except Exception:
                # Un fallo de QUIT no invalida una aceptacion SMTP previa.
                logger.warning("No se pudo cerrar normalmente la sesion SMTP")
                try:
                    server.close()
                except Exception:
                    pass
