"""E-posta gönderimi (SMTP).

Ayarlar .env dosyasından ya da ortam değişkenlerinden okunur:

    MAIL_SERVER    örn. smtp.gmail.com
    MAIL_PORT      587 (STARTTLS) ya da 465 (SSL); varsayılan 587
    MAIL_USERNAME  SMTP kullanıcı adı (çoğunlukla e-posta adresi)
    MAIL_PASSWORD  SMTP şifresi (Gmail için "uygulama şifresi")
    MAIL_FROM      Gönderen adresi; boşsa MAIL_USERNAME kullanılır

MAIL_SERVER tanımlı değilse e-posta gönderilmez, içeriği terminale yazdırılır.
Böylece site kendi bilgisayarında e-posta ayarı olmadan da denenebilir.
"""
import os
import smtplib
import ssl
from email.message import EmailMessage


def is_configured():
    return bool(os.environ.get("MAIL_SERVER", "").strip())


def send_email(to, subject, body):
    """E-postayı gönderir. Başarılıysa True, gönderilemezse False döndürür."""
    if not is_configured():
        print(
            "\n--- E-posta (MAIL_SERVER ayarlı olmadığı için gönderilmedi) ---\n"
            f"Kime: {to}\nKonu: {subject}\n\n{body}\n"
            "----------------------------------------------------------------\n",
            flush=True,
        )
        return True

    server = os.environ["MAIL_SERVER"].strip()
    port = int(os.environ.get("MAIL_PORT", "587"))
    username = os.environ.get("MAIL_USERNAME", "").strip()
    password = os.environ.get("MAIL_PASSWORD", "")
    sender = os.environ.get("MAIL_FROM", "").strip() or username

    message = EmailMessage()
    message["From"] = sender
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)

    context = ssl.create_default_context()
    try:
        if port == 465:
            with smtplib.SMTP_SSL(server, port, context=context, timeout=15) as smtp:
                if username:
                    smtp.login(username, password)
                smtp.send_message(message)
        else:
            with smtplib.SMTP(server, port, timeout=15) as smtp:
                smtp.starttls(context=context)
                if username:
                    smtp.login(username, password)
                smtp.send_message(message)
    except (smtplib.SMTPException, OSError) as error:
        print(f"E-posta gönderilemedi ({to}): {error}", flush=True)
        return False
    return True
