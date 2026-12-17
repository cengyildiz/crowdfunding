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
`fondeep.db` dosyası oluşturulur ve örnek veriler (6 kullanıcı, 15 proje, 40 bağış)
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

Bu hesaplar herkesin ortak kullandığı demo hesaplarıdır. Diğer kullanıcılar giriş
yapabilsin diye bu hesaplarda ad, e-posta ve şifre değiştirilemez ve hatalı giriş
denemeleri hesabı kilitlemez. Profil özelliklerini denemek için kayıt sayfasından
kendi hesabınızı açın.

## Özellikler

- Proje listesi, arama ve kategori filtresi
- Proje oluşturma, düzenleme ve kapak fotoğrafı yükleme
- Bağış yapma; toplanan tutar ve yüzde bağışlardan hesaplanır
- İki fonlama modeli ve süre bitince bağışların sonuçlandırılması
- Gemini ile proje açıklamasının özeti ve kısa analizi
- Kayıt, giriş ve iki ayrı panel
- Bütün formlarda CSRF koruması (Flask-WTF)
- Sunucu tarafı girdi denetimi: tutarlar yalnızca rakam ve en fazla iki ondalık hane
  olabilir (bağış 1 ₺ – 1.000.000 ₺, hedef 100 ₺ – 100.000.000 ₺); "inf", "nan", "1e300"
  gibi değerler reddedilir. Proje adı, açıklama, bağışçı adı ve mesajın uzunluğu sınırlıdır
- Oturum zaman aşımı: 30 dakika işlem yapılmazsa oturum kapanır
  (`FONDEEP_SESSION_MINUTES` ile değiştirilebilir); oturum çerezi HttpOnly ve SameSite=Lax
- Oturum kapanmadan 2 dakika önce uyarı penceresi: "Oturuma devam et" ya da "Çıkış yap";
  başka sekmede işlem yapıldıysa uyarı çıkmaz
- "Beni hatırla": işaretlenirse oturum 30 gün açık kalır ve zaman aşımı uygulanmaz;
  işaretlenmezse oturum çerezi tarayıcı kapanınca silinir
- Profil sayfası: ad, e-posta ve şifre güncelleme (mevcut şifre sorulur)
- Kaba kuvvet koruması: 15 dakika içinde 5 hatalı giriş yapılan e-posta adresi
  15 dakika boyunca girişe kapanır; son iki denemede kalan hak gösterilir
- Demo hesap koruması: README'deki ortak hesapların profil bilgileri ve şifresi
  değiştirilemez, bu hesaplar hatalı denemelerle kilitlenmez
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
