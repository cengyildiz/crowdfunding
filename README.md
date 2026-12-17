# FonDeep

FonDeep bir kitle fonlama sitesidir. Girişimciler projelerini yayınlar, destekçiler de
bu projelere bağış yapar. Python, Flask ve SQLite ile yazıldı.
CEN317 Mühendislik Tasarımı dersi projesidir.

## Kurulum

```
python -m pip install -r requirements.txt
python app.py
```

Site http://127.0.0.1:5000 adresinde açılır. Uygulama ilk kez çalıştığında
`fondeep.db` dosyası oluşturulur ve örnek veriler (6 kullanıcı, 8 proje, 17 bağış)
yüklenir.

## Örnek hesaplar

Bütün örnek hesapların şifresi `fondeep123`.

| Ad | E-posta |
|---|---|
| Elif Yılmaz | elif@fondeep.com |
| Can Demir | can@fondeep.com |
| Zeynep Kaya | zeynep@fondeep.com |
| Mert Aydın | mert@fondeep.com |
| Ayşe Şahin | ayse@fondeep.com |
| Burak Çelik | burak@fondeep.com |

Kayıt sayfasından yeni hesap da açılabilir. Aynı hesapla hem destekçi hem girişimci
panelinden giriş yapılır.

## Özellikler

- Proje listesi, arama ve kategori filtresi
- Proje oluşturma, düzenleme ve kapak fotoğrafı yükleme
- Bağış yapma; toplanan tutar ve yüzde bağışlardan hesaplanır
- İki fonlama modeli ve süre bitince bağışların sonuçlandırılması
- Gemini ile proje açıklamasının özeti ve kısa analizi
- Kayıt, giriş ve iki ayrı panel
- Bütün formlarda CSRF koruması (Flask-WTF)
- Oturum zaman aşımı: 30 dakika işlem yapılmazsa oturum kapanır
  (`FONDEEP_SESSION_MINUTES` ile değiştirilebilir); oturum çerezi HttpOnly ve SameSite=Lax
- Profil sayfası: ad, e-posta ve şifre güncelleme (mevcut şifre sorulur)
- E-posta doğrulama: kayıttan sonra gönderilen bağlantı açılmadan giriş yapılamaz;
  e-posta değişikliği de yeni adres doğrulanınca geçerli olur
- Fotoğrafı olmayan projelerde kategoriye göre çizim

## Fonlama modelleri

- **Hedef Bazlı Fonlama:** Süre sonunda hedefe ulaşılırsa fon proje sahibine
  aktarılır, ulaşılamazsa bağışlar iade edilir.
- **Esnek Fonlama:** Hedefe ulaşılmasa da toplanan fon proje sahibine aktarılır.

Süresi dolan projelerin bekleyen bağışları otomatik olarak "İade edildi" ya da
"Proje sahibine aktarıldı" durumuna geçer. Örnek verilerde bunu göstermek için süresi
dolmuş iki proje var.

## Gemini özeti

Proje sayfası ilk açıldığında açıklama Gemini API'ye gönderilir; dönen özet ve analiz
veritabanına yazılır, böylece her açılışta yeniden istenmez. Açıklama değiştirilirse
özet yenilenir.

1. https://aistudio.google.com adresinden ücretsiz bir API anahtarı alın.
2. `.env.example` dosyasını `.env` adıyla kopyalayıp anahtarı yazın.

Anahtar yoksa site yine çalışır, yalnızca özet bölümü boş kalır.

## E-posta doğrulama

Yeni kayıtlar, e-postalarına gelen bağlantıyı açana kadar giriş yapamaz. E-posta
göndermek için `.env` dosyasına SMTP ayarlarını yazın (`.env.example` içinde örneği var;
Gmail için Google hesabından bir "uygulama şifresi" alınmalıdır). Render'da aynı değerler
ortam değişkeni olarak girilir.

`MAIL_SERVER` boşsa e-posta gönderilmez, doğrulama bağlantısı `python app.py`'nin çalıştığı
terminale yazdırılır; site kendi bilgisayarınızda bu şekilde denenebilir. Örnek hesaplar
doğrulanmış olarak gelir.

## Testler

```
python -m pytest
```

Testler kendi geçici veritabanlarını kullanır, `fondeep.db` dosyasına dokunmaz.

## Veritabanını sıfırlama

```
python database.py
```

## Bilinen sınırlar

- Bağışlar simülasyondur, gerçek ödeme alınmaz.
- Render'ın ücretsiz planında dosya sistemi kalıcı değildir; yüklenen fotoğraflar ve
  yapılan bağışlar site yeniden başlayınca silinir.
