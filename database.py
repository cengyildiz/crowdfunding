"""FonDeep veritabanı: tablolar ve örnek veriler.

`python database.py` komutu veritabanını siler ve örnek verilerle yeniden kurar.
"""
import os
import sqlite3
from datetime import date, timedelta

from werkzeug.security import generate_password_hash

# Testler kendi geçici veritabanlarını FONDEEP_DB ile verir.
DB_PATH = os.environ.get(
    "FONDEEP_DB", os.path.join(os.path.dirname(os.path.abspath(__file__)), "fondeep.db")
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT    NOT NULL,
    email         TEXT    NOT NULL UNIQUE,
    password_hash TEXT    NOT NULL,
    created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS projects (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_id      INTEGER NOT NULL REFERENCES users(id),
    title         TEXT    NOT NULL,
    short_desc    TEXT    NOT NULL,
    description   TEXT    NOT NULL,
    category      TEXT    NOT NULL,
    goal_amount   REAL    NOT NULL CHECK (goal_amount > 0),
    funding_type  TEXT    NOT NULL CHECK (funding_type IN ('fixed', 'flexible')),
    deadline      TEXT    NOT NULL,
    cover_image   TEXT,
    ai_summary    TEXT,
    ai_analysis   TEXT,
    created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS donations (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id  INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    user_id     INTEGER REFERENCES users(id),
    donor_name  TEXT    NOT NULL,
    amount      REAL    NOT NULL CHECK (amount > 0),
    message     TEXT,
    status      TEXT    NOT NULL DEFAULT 'pending'
                CHECK (status IN ('pending', 'refunded', 'transferred')),
    created_at  TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- Kaba kuvvet koruması: e-posta adresine göre hatalı giriş denemeleri.
-- Zamanlar Unix zamanı (saniye) olarak tutulur.
CREATE TABLE IF NOT EXISTS login_attempts (
    email          TEXT    PRIMARY KEY,
    failures       INTEGER NOT NULL DEFAULT 0,
    first_failure  REAL    NOT NULL,
    locked_until   REAL
);
"""

# Bütün örnek kullanıcılar aynı şifreyi kullanır.
SAMPLE_PASSWORD = "fondeep123"

SAMPLE_USERS = [
    ("Elif Yılmaz", "elif@fondeep.com"),
    ("Can Demir", "can@fondeep.com"),
    ("Zeynep Kaya", "zeynep@fondeep.com"),
    ("Mert Aydın", "mert@fondeep.com"),
    ("Ayşe Şahin", "ayse@fondeep.com"),
    ("Burak Çelik", "burak@fondeep.com"),
]

# Örnek hesapların e-posta ve şifresi README'de herkese açık yazıyor. Bu hesaplar
# ortak demo hesabı olduğundan profil bilgileri ve şifreleri değiştirilemez,
# hatalı giriş denemeleriyle de kilitlenmez (bkz. app.py).
DEMO_EMAILS = frozenset(email for _, email in SAMPLE_USERS)

# (sahip, başlık, kısa açıklama, açıklama, kategori, hedef, fonlama modeli, kalan gün)
SAMPLE_PROJECTS = [
    (
        "Elif Yılmaz",
        "Akıllı Sulama Sistemi",
        "Toprak nemini ölçüp bitkileri kendi kendine sulayan düşük maliyetli cihaz.",
        "Cihaz, toprağa yerleştirilen nem sensöründen aldığı veriye göre küçük bir su "
        "pompasını çalıştırır. Hedefimiz ilk 200 cihazın üretimini yapmak ve mobil "
        "uygulama üzerinden sulama geçmişini göstermektir.",
        "Teknoloji",
        50000,
        "fixed",
        24,
    ),
    (
        "Can Demir",
        "Köy Okuluna Kütüphane",
        "Kars'taki bir köy okuluna 1.000 kitaplık bir kütüphane kuruyoruz.",
        "Okulun boş duran bir sınıfını kütüphaneye çeviriyoruz. Toplanan tutar raf, "
        "masa ve kitap alımı için kullanılacaktır. Kitap listesi öğretmenlerle "
        "birlikte hazırlanmıştır.",
        "Eğitim",
        30000,
        "flexible",
        12,
    ),
    (
        "Zeynep Kaya",
        "Bağımsız Kısa Film: Sessiz Liman",
        "İzmir'de geçen, balıkçı bir ailenin hikâyesini anlatan kısa film.",
        "Yirmi dakikalık filmin çekimleri Foça'da yapılacaktır. Bütçe; ekipman "
        "kiralama, oyuncu ve ekip giderleri ile kurgu ve ses tasarımı için "
        "planlanmıştır.",
        "Sanat",
        80000,
        "fixed",
        40,
    ),
    (
        "Elif Yılmaz",
        "Geri Dönüştürülmüş Plastikten Sırt Çantası",
        "Okyanustan toplanan plastik şişelerden üretilen dayanıklı sırt çantaları.",
        "Her çanta yaklaşık 25 plastik şişeden elde edilen kumaşla üretilir. İlk "
        "üretim partisi 500 çanta olacak ve destekçilere kampanya bitiminden sonra "
        "gönderilecektir.",
        "Çevre",
        40000,
        "fixed",
        6,
    ),
    (
        "Can Demir",
        "Sokak Hayvanları İçin Kış Barınakları",
        "Mahallelere yalıtımlı, taşınabilir 50 kış barınağı yerleştiriyoruz.",
        "Gönüllülerle birlikte üreteceğimiz barınaklar geri dönüştürülmüş malzemeden "
        "yapılacaktır. Toplanan tutar kadar barınak üretilecektir.",
        "Sosyal Sorumluluk",
        15000,
        "flexible",
        18,
    ),
    (
        "Mert Aydın",
        "Kampüs Ders Notu Paylaşım Uygulaması",
        "Üniversite öğrencilerinin ders notlarını paylaşabildiği mobil uygulama.",
        "Öğrenciler ders ve dönem bilgisine göre not yükleyip arayabilecek. Bütçe; "
        "sunucu giderleri ve uygulamanın mağazalarda yayınlanması için kullanılacaktır.",
        "Teknoloji",
        60000,
        "fixed",
        30,
    ),
    # Süresi dolmuş iki proje: iade ve aktarım durumlarını göstermek için.
    (
        "Zeynep Kaya",
        "Mahalle Bostanı",
        "Apartmanlar arasındaki boş arsaya ortak bir sebze bahçesi kuruyoruz.",
        "Toprak iyileştirme, sulama hattı ve tohum alımı için destek topladık. "
        "Bahçede her daireye bir parsel ayrılacaktı.",
        "Çevre",
        25000,
        "fixed",
        -10,
    ),
    (
        "Burak Çelik",
        "Gençler İçin Kodlama Atölyesi",
        "Lise öğrencilerine hafta sonları ücretsiz Python atölyesi düzenledik.",
        "Toplanan tutar salon kirası ve öğrencilerin ulaşım masrafları için kullanıldı. "
        "Atölye sekiz hafta sürdü.",
        "Eğitim",
        20000,
        "flexible",
        -20,
    ),
    # Filistin için eklenen örnek proje (ID'si 9 olur; testlerdeki 7 ve 8 değişmez).
    (
        "Ayşe Şahin",
        "Gazze'ye Kışlık Yardım",
        "Gazze'de çadırlarda yaşayan ailelere battaniye, mont ve ısıtıcı ulaştırıyoruz.",
        "Kış aylarında Gazze'de binlerce aile çadırlarda yaşıyor. Toplanan tutarla "
        "battaniye, çocuklar için kışlık mont ve güvenli çadır ısıtıcısı alınacak ve "
        "bölgede çalışan yardım kuruluşları aracılığıyla ailelere ulaştırılacaktır. "
        "Her 1.500 TL bir aileye bir kış paketi sağlar.",
        "Sosyal Sorumluluk",
        100000,
        "flexible",
        20,
    ),
]

# Örnek projelerin fotoğrafları (static/img/projeler klasöründe). Dosya yoksa
# proje kategorisinin çizimiyle gösterilir.
SAMPLE_IMAGES = {
    "Akıllı Sulama Sistemi": "akilli-sulama.jpg",
    "Köy Okuluna Kütüphane": "koy-kutuphane.jpg",
    "Bağımsız Kısa Film: Sessiz Liman": "kisa-film.jpg",
    "Geri Dönüştürülmüş Plastikten Sırt Çantası": "sirt-cantasi.jpg",
    "Sokak Hayvanları İçin Kış Barınakları": "hayvan-barinak.jpg",
    "Kampüs Ders Notu Paylaşım Uygulaması": "ders-notu.jpg",
    "Gazze'ye Kışlık Yardım": "gazze-kislik.jpg",
    "Mahalle Bostanı": "mahalle-bostani.jpg",
    "Gençler İçin Kodlama Atölyesi": "kodlama-atolyesi.jpg",
}
IMAGE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "img", "projeler")

# (proje başlığı, bağışçı adı, hesabı var mı, tutar, mesaj)
SAMPLE_DONATIONS = [
    ("Akıllı Sulama Sistemi", "Can Demir", True, 15000, "Kolay gelsin!"),
    ("Akıllı Sulama Sistemi", "Zeynep Kaya", True, 10000, None),
    ("Akıllı Sulama Sistemi", "Ayşe Şahin", True, 7500, "Balkonum için bekliyorum."),
    ("Köy Okuluna Kütüphane", "Mert Aydın", True, 12000, "Çocuklar için."),
    ("Köy Okuluna Kütüphane", "Anonim", False, 7500, None),
    ("Köy Okuluna Kütüphane", "Elif Yılmaz", True, 8000, None),
    ("Bağımsız Kısa Film: Sessiz Liman", "Ayşe Şahin", True, 12000, None),
    ("Geri Dönüştürülmüş Plastikten Sırt Çantası", "Mert Aydın", True, 20000, None),
    ("Geri Dönüştürülmüş Plastikten Sırt Çantası", "Burak Çelik", True, 12000, "Harika bir fikir."),
    ("Geri Dönüştürülmüş Plastikten Sırt Çantası", "Can Demir", True, 10000, None),
    ("Sokak Hayvanları İçin Kış Barınakları", "Mert Aydın", True, 4000, None),
    ("Sokak Hayvanları İçin Kış Barınakları", "Zeynep Kaya", True, 2500, None),
    ("Kampüs Ders Notu Paylaşım Uygulaması", "Burak Çelik", True, 3000, None),
    ("Gazze'ye Kışlık Yardım", "Elif Yılmaz", True, 15000, "Kalbimiz sizinle."),
    ("Gazze'ye Kışlık Yardım", "Anonim", False, 20000, None),
    ("Gazze'ye Kışlık Yardım", "Burak Çelik", True, 7500, None),
    ("Gazze'ye Kışlık Yardım", "Zeynep Kaya", True, 5000, "Çocuklar üşümesin."),
    ("Mahalle Bostanı", "Elif Yılmaz", True, 6000, None),
    ("Mahalle Bostanı", "Ayşe Şahin", True, 4000, "Komşu olarak destekliyorum."),
    ("Gençler İçin Kodlama Atölyesi", "Can Demir", True, 9000, None),
    ("Gençler İçin Kodlama Atölyesi", "Zeynep Kaya", True, 5000, None),
]


def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def seed(conn):
    """Örnek kullanıcıları, projeleri ve bağışları ekler."""
    password_hash = generate_password_hash(SAMPLE_PASSWORD)
    user_ids = {}
    for name, email in SAMPLE_USERS:
        cur = conn.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            (name, email, password_hash),
        )
        user_ids[name] = cur.lastrowid

    project_ids = {}
    today = date.today()
    for owner, title, short_desc, description, category, goal, funding_type, days in SAMPLE_PROJECTS:
        cur = conn.execute(
            "INSERT INTO projects (owner_id, title, short_desc, description, category,"
            " goal_amount, funding_type, deadline) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                user_ids[owner],
                title,
                short_desc,
                description,
                category,
                goal,
                funding_type,
                (today + timedelta(days=days)).isoformat(),
            ),
        )
        project_ids[title] = cur.lastrowid

    for title, donor, has_account, amount, message in SAMPLE_DONATIONS:
        conn.execute(
            "INSERT INTO donations (project_id, user_id, donor_name, amount, message)"
            " VALUES (?, ?, ?, ?, ?)",
            (project_ids[title], user_ids[donor] if has_account else None, donor, amount, message),
        )
    conn.commit()


# Ara rapordan sonra eklenen sütunlar. Eski bir fondeep.db dosyasında
# yoksalar init_db() bunları ekler; böylece veritabanını silmek gerekmez.
NEW_COLUMNS = [
    ("projects", "cover_image", "TEXT"),
    ("projects", "ai_summary", "TEXT"),
    ("projects", "ai_analysis", "TEXT"),
    ("donations", "status", "TEXT NOT NULL DEFAULT 'pending'"),
]


def add_missing_columns(conn):
    for table, column, column_type in NEW_COLUMNS:
        existing = [row["name"] for row in conn.execute(f"PRAGMA table_info({table})")]
        if column not in existing:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {column_type}")
    conn.commit()


def add_sample_images(conn):
    """Fotoğrafı olmayan örnek projelere klasördeki fotoğraflarını bağlar."""
    for title, filename in SAMPLE_IMAGES.items():
        if os.path.exists(os.path.join(IMAGE_DIR, filename)):
            conn.execute(
                "UPDATE projects SET cover_image = ? WHERE title = ? AND cover_image IS NULL",
                ("img/projeler/" + filename, title),
            )
    conn.commit()


def add_demo_projects(conn):
    """Extra sample campaigns: safe on fresh and existing databases.

    Keep the original sample project IDs stable by appending these projects
    only after seed(conn). Called on startup; repeat calls add no duplicates.
    """
    from ekle_6_proje import PROJECTS

    user_ids = {
        row["email"]: row["id"]
        for row in conn.execute("SELECT id, email FROM users")
    }
    donor_ids = [row["id"] for row in conn.execute("SELECT id FROM users ORDER BY id")]
    if not donor_ids:
        return

    today = date.today()
    for title, category, goal, method, days, email, short, desc, amounts, filename in PROJECTS:
        # This also works when upgrading an existing local or Render database.
        exists = conn.execute("SELECT 1 FROM projects WHERE title = ?", (title,)).fetchone()
        if exists:
            continue
        if email not in user_ids:
            raise ValueError(f"Demo project owner is missing: {email}")

        deadline = (today + timedelta(days=days)).isoformat()
        cover_path = "img/projeler/" + filename
        cur = conn.execute(
            """INSERT INTO projects
            (owner_id, title, short_desc, description, category, goal_amount,
             funding_type, deadline, cover_image)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (user_ids[email], title, short, desc, category, goal,
             method, deadline, cover_path),
        )
        status = (
            "pending" if days >= 0 else
            "refunded" if method == "fixed" and sum(amounts) < goal else "transferred"
        )
        for i, amount in enumerate(amounts):
            donor_id = donor_ids[(i + 1) % len(donor_ids)]
            donor = conn.execute("SELECT name FROM users WHERE id = ?", (donor_id,)).fetchone()["name"]
            conn.execute(
                """INSERT INTO donations
                (project_id, user_id, donor_name, amount, message, status)
                VALUES (?, ?, ?, ?, ?, ?)""",
                (cur.lastrowid, donor_id, donor, amount, "Demo bağış kaydı", status),
            )
    conn.commit()


def init_db(reset=False):
    """Tabloları oluşturur. Veritabanı boşsa örnek verileri yükler."""
    if reset and os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    conn = connect()
    conn.executescript(SCHEMA)
    add_missing_columns(conn)
    if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        seed(conn)
    add_sample_images(conn)
    add_demo_projects(conn)
    conn.close()


if __name__ == "__main__":
    init_db(reset=True)
    print("Veritabanı sıfırlandı ve örnek veriler yüklendi:", DB_PATH)
