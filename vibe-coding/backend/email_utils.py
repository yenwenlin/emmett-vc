import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import List


def _get_smtp_connection():
    host = os.getenv('SMTP_HOST', '')
    port = int(os.getenv('SMTP_PORT', '587'))
    username = os.getenv('SMTP_USERNAME', '')
    password = os.getenv('SMTP_PASSWORD', '')
    use_tls = os.getenv('SMTP_USE_TLS', 'true').lower() == 'true'

    if not host or not username or not password:
        return None

    server = smtplib.SMTP(host, port, timeout=10)
    if use_tls:
        server.starttls()
    server.login(username, password)
    return server


def send_email(to_addresses: List[str], subject: str, body: str) -> bool:
    """Send an email. Returns True if attempted successfully.
    If SMTP is not configured, this function is a no-op and returns False.
    """
    server = _get_smtp_connection()
    if server is None:
        # SMTP not configured, skip silently
        return False

    from_address = os.getenv('SMTP_FROM', os.getenv('SMTP_USERNAME', 'no-reply@example.com'))

    message = MIMEMultipart()
    message['From'] = from_address
    message['To'] = ', '.join(to_addresses)
    message['Subject'] = subject
    message.attach(MIMEText(body, 'plain', 'utf-8'))

    try:
        server.sendmail(from_address, to_addresses, message.as_string())
        return True
    finally:
        try:
            server.quit()
        except Exception:
            pass


