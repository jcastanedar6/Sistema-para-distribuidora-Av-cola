import aiosmtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from app.config import settings


async def _send(to: str, subject: str, html: str):
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = settings.SMTP_USER
    msg["To"] = to
    msg.attach(MIMEText(html, "html"))
    await aiosmtplib.send(
        msg,
        hostname=settings.SMTP_HOST,
        port=settings.SMTP_PORT,
        username=settings.SMTP_USER,
        password=settings.SMTP_PASSWORD,
        start_tls=True,
    )


async def send_otp_email(correo: str, otp: str, nombre: str):
    html = f"""
    <div style="font-family:sans-serif;max-width:480px;margin:auto">
      <h2 style="color:#CC0000">Pollo al Mayoreo Tampiqueño</h2>
      <p>Hola <strong>{nombre}</strong>,</p>
      <p>Tu código de verificación es:</p>
      <div style="font-size:36px;font-weight:bold;letter-spacing:8px;
                  text-align:center;padding:20px;background:#F5F5F5;
                  border-radius:8px;color:#1A1A1A">{otp}</div>
      <p style="color:#6B7280;font-size:13px">
        Válido por 5 minutos. No compartas este código con nadie.
      </p>
    </div>
    """
    await _send(correo, "Tu código de acceso — Pollo al Mayoreo Tampiqueño", html)


async def send_password_reset_email(correo: str, nombre: str, temp_pwd: str):
    html = f"""
    <div style="font-family:sans-serif;max-width:480px;margin:auto">
      <h2 style="color:#CC0000">Pollo al Mayoreo Tampiqueño</h2>
      <p>Hola <strong>{nombre}</strong>,</p>
      <p>Tu contraseña fue restablecida. Tu contraseña temporal es:</p>
      <div style="font-size:20px;font-weight:bold;text-align:center;
                  padding:16px;background:#F5F5F5;border-radius:8px">{temp_pwd}</div>
      <p style="color:#6B7280;font-size:13px">
        Deberás cambiarla en tu próximo inicio de sesión.
      </p>
    </div>
    """
    await _send(correo, "Contraseña restablecida — Pollo al Mayoreo Tampiqueño", html)
