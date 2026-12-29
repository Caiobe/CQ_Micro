"""
Notificador do sistema de CQ Microbiologia.
Canal principal: toast nativo do Windows (winotify).
Canal secundario: e-mail via SMTP (opcional, deixado pronto para uso futuro).
"""

from winotify import Notification


# =====================================================================
# CANAL PRINCIPAL: TOAST NATIVO DO WINDOWS
# =====================================================================

def enviar_toast(titulo, mensagem, duracao="long"):
    """Notificacao nativa do Windows (toast). Sem conta, sem internet."""
    toast = Notification(
        app_id="Lab Micro CQ",
        title=titulo,
        msg=mensagem,
        duration=duracao,
    )
    toast.show()
    return True


def enviar_alerta_f2(id_f2, validade, passagem, bloqueio=False):
    """Envia alerta padronizado de F2 via toast."""
    if bloqueio:
        titulo = f"BLOQUEIO: F2 #{id_f2} - passagem limite"
        mensagem = (
            f"Passagem {passagem}/3 atingida. NAO repicar.\n"
            f"Abrir nova F1 do Lote Semente e preparar nova F2."
        )
    else:
        titulo = f"Renovar F2 #{id_f2} - vence em {validade}"
        mensagem = (
            f"Passagem: {passagem}/3.\n"
            f"Preparar nova F2 a partir da F1 correspondente."
        )
    return enviar_toast(titulo, mensagem)


# =====================================================================
# CANAL SECUNDARIO: EMAIL (opcional, ainda nao configurado)
# =====================================================================
# Quando o laboratorio decidir usar email, preencha SMTP_USER,
# SMTP_PASS e DESTINATARIOS abaixo e chame enviar_email().

SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587
SMTP_USER = ""
SMTP_PASS = ""
REMETENTE_NOME = "Sistema CQ Microbiologia"
DESTINATARIOS = []


def enviar_email(assunto, corpo_texto, corpo_html=None):
    """Envia email via SMTP. Retorna False se nao configurado."""
    if not SMTP_USER or not SMTP_PASS or not DESTINATARIOS:
        print("Email nao configurado. Use enviar_toast() por enquanto.")
        return False

    import smtplib
    from email.mime.text import MIMEText
    from email.mime.multipart import MIMEMultipart
    from email.utils import formataddr

    msg = MIMEMultipart("alternative")
    msg["Subject"] = assunto
    msg["From"] = formataddr((REMETENTE_NOME, SMTP_USER))
    msg["To"] = ", ".join(DESTINATARIOS)
    msg.attach(MIMEText(corpo_texto, "plain", "utf-8"))
    if corpo_html:
        msg.attach(MIMEText(corpo_html, "html", "utf-8"))

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=15) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASS)
            server.sendmail(SMTP_USER, DESTINATARIOS, msg.as_string())
        return True
    except Exception as e:
        print(f"ERRO ao enviar email: {e}")
        return False