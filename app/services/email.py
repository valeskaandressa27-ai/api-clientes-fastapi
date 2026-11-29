import smtplib
from email.message import EmailMessage
from app.core.config import get_settings
def enviar_email(destinatario: str, assunto: str, corpo: str) -> None:
    cfg = get_settings()
    if not all((cfg.smtp_host, cfg.smtp_user, cfg.smtp_password, cfg.smtp_from)):
        raise RuntimeError("Serviço de e-mail não configurado.")
    mensagem = EmailMessage()
    mensagem["Subject"] = assunto; mensagem["From"] = cfg.smtp_from; mensagem["To"] = destinatario
    mensagem.set_content(corpo)
    with smtplib.SMTP(cfg.smtp_host, cfg.smtp_port, timeout=15) as servidor:
        if cfg.smtp_starttls: servidor.starttls()
        servidor.login(cfg.smtp_user, cfg.smtp_password)
        servidor.send_message(mensagem)
