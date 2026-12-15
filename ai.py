"""Proje açıklamasının Gemini ile özetlenmesi ve analizi.

API anahtarı GEMINI_API_KEY ortam değişkeninden (.env dosyasından) okunur.
Anahtar yoksa ya da istek başarısız olursa fonksiyon None döndürür ve
site özetsiz çalışmaya devam eder.
"""
import json
import os
import urllib.error
import urllib.request

API_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
DEFAULT_MODEL = "gemini-flash-latest"
# Model önce "düşündüğü" için yanıt 20 saniyeyi geçebiliyor; sonuç veritabanına
# kaydedildiğinden bu bekleme her proje için yalnızca bir kez yaşanır.
TIMEOUT_SECONDS = 60

PROMPT = """Aşağıda bir kitle fonlama projesinin açıklaması var.
Yanıtı yalnızca şu JSON biçiminde, Türkçe ver:
{{
  "ozet": "en fazla 3 cümlelik özet",
  "amac": "acik" ya da "eksik",
  "butce": "acik" ya da "eksik",
  "takvim": "acik" ya da "eksik",
  "yorum": "açıklamayı iyileştirmek için tek cümlelik öneri"
}}
"amac", "butce" ve "takvim" alanları; projenin amacının, toplanan paranın nereye
harcanacağının ve işin ne zaman yapılacağının açıklamada anlatılıp anlatılmadığını gösterir.

Proje adı: {title}
Hedef tutar: {goal} TL
Açıklama: {description}
"""


def analyze_project(title, goal, description):
    """Gemini'den özet ve analiz ister. Sonuç bir sözlük ya da None olur."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        print("Gemini: GEMINI_API_KEY bulunamadı (.env dosyasını kontrol edin).", flush=True)
        return None

    model = os.environ.get("GEMINI_MODEL", DEFAULT_MODEL)
    body = {
        "contents": [
            {"parts": [{"text": PROMPT.format(title=title, goal=goal, description=description)}]}
        ],
        "generationConfig": {"responseMimeType": "application/json"},
    }
    request = urllib.request.Request(
        API_URL.format(model=model),
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            data = json.load(response)
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        result = json.loads(text)
    except urllib.error.HTTPError as error:
        # Hatanın nedeni terminalde görünsün (ör. 400 geçersiz anahtar, 429 kota doldu)
        detail = error.read().decode("utf-8", "replace")[:300]
        print(f"Gemini: HTTP {error.code} hatası: {detail}", flush=True)
        return None
    except (urllib.error.URLError, TimeoutError) as error:
        print(f"Gemini: bağlantı kurulamadı: {error}", flush=True)
        return None
    except (KeyError, IndexError, ValueError) as error:
        print(f"Gemini: yanıt okunamadı: {error!r}", flush=True)
        return None

    if not isinstance(result, dict) or not result.get("ozet"):
        print("Gemini: yanıtta özet alanı yok.", flush=True)
        return None
    return result
