import smtplib
import ssl
from email.message import EmailMessage

from . import settings


class MailError(Exception):
    pass


def ready() -> bool:
    found = settings.mail_settings()
    return bool(found and found["server"])


def deliver(config: dict, to: str, subject: str, body: str):
    message = EmailMessage()
    message["From"], message["To"], message["Subject"] = config["address"], to, subject
    message.set_content(body)
    context = ssl.create_default_context()
    try:
        if int(config["port"]) == 465:
            with smtplib.SMTP_SSL(config["server"], 465, context=context, timeout=20) as server:
                server.login(config["address"], config["password"])
                server.send_message(message)
        else:
            with smtplib.SMTP(config["server"], int(config["port"]), timeout=20) as server:
                server.starttls(context=context)
                server.login(config["address"], config["password"])
                server.send_message(message)
    except smtplib.SMTPAuthenticationError:
        raise MailError("The email server refused the address or app password.") from None
    except (smtplib.SMTPException, OSError, ValueError):
        raise MailError("Could not reach the email server. Check the server and port.") from None


def send(to: str, subject: str, body: str) -> str:
    config = settings.mail_settings()
    if not config or not config["server"]:
        return "off"
    try:
        deliver(config, to, subject, body)
    except MailError:
        return "failed"
    return "sent"
