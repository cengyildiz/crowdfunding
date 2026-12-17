"""FonDeep: Flask ile yazılmış kitle fonlama platformu."""
import json
import os
import re
import time
import uuid
from datetime import date, timedelta
from functools import wraps

from dotenv import load_dotenv

from flask import (
    Flask,
    abort,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask_wtf.csrf import CSRFError, CSRFProtect
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from werkzeug.security import check_password_hash, generate_password_hash

# .env dosyasındaki GEMINI_API_KEY gibi değerler ortam değişkenine yüklenir.
load_dotenv()

from ai import analyze_project  # noqa: E402  (load_dotenv'den sonra gelmeli)
from database import connect, init_db  # noqa: E402
import mailer  # noqa: E402

app = Flask(__name__)
app.secret_key = os.environ.get("FONDEEP_SECRET_KEY", "gelistirme-anahtari")

# Her POST formunda gizli bir csrf_token alanı olmalı; yoksa istek reddedilir.
csrf = CSRFProtect(app)

# Oturum güvenliği: belirli bir süre işlem yapılmazsa oturum kapanır.
SESSION_IDLE_MINUTES = int(os.environ.get("FONDEEP_SESSION_MINUTES", "30"))
app.config.update(
    PERMANENT_SESSION_LIFETIME=timedelta(minutes=SESSION_IDLE_MINUTES),
    SESSION_COOKIE_HTTPONLY=True,  # çerez JavaScript ile okunamaz
    SESSION_COOKIE_SAMESITE="Lax",  # başka sitelerden gelen POST isteklerinde çerez gönderilmez
    # Render HTTPS ile yayın yapar; orada çerez yalnızca HTTPS üzerinden gönderilir.
    SESSION_COOKIE_SECURE=bool(os.environ.get("RENDER")),
)

MIN_PASSWORD_LENGTH = 6

# E-posta doğrulama bağlantıları imzalıdır ve 24 saat geçerlidir.
VERIFY_MAX_AGE = 24 * 60 * 60
verify_serializer = URLSafeTimedSerializer(app.secret_key, salt="eposta-dogrulama")

# Kapak fotoğrafları static/uploads klasörüne kaydedilir (en fazla 3 MB).
UPLOAD_FOLDER = os.path.join(app.root_path, "static", "uploads")
IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}
app.config["MAX_CONTENT_LENGTH"] = 3 * 1024 * 1024

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

CATEGORIES = ["Teknoloji", "Eğitim", "Sanat", "Çevre", "Sosyal Sorumluluk"]

# Kapak fotoğrafı olmayan projelerde kategoriye göre çizim gösterilir.
CATEGORY_IMAGES = {
    "Teknoloji": "teknoloji.svg",
    "Eğitim": "egitim.svg",
    "Sanat": "sanat.svg",
    "Çevre": "cevre.svg",
    "Sosyal Sorumluluk": "sosyal.svg",
}

DONATION_STATUSES = {
    "pending": "Beklemede",
    "refunded": "İade edildi",
    "transferred": "Proje sahibine aktarıldı",
}

FUNDING_TYPES = {
    "fixed": {
        "label": "Hedef Bazlı Fonlama",
        "desc": "Kampanya süresi sonunda hedef tutara ulaşılırsa fon proje sahibine "
        "aktarılır, ulaşılamazsa bağışlar destekçilere iade edilir.",
    },
    "flexible": {
        "label": "Esnek Fonlama",
        "desc": "Hedef tutara ulaşılıp ulaşılmadığından bağımsız olarak toplanan fon "
        "proje sahibine aktarılır.",
    },
}

PANELS = {
    "destekci": {
        "label": "Destekçi",
        "title": "Destekçi Girişi",
        "desc": "Projeleri keşfedin ve beğendiğiniz projelere destek olun.",
    },
    "girisimci": {
        "label": "Girişimci",
        "title": "Girişimci Girişi",
        "desc": "Projelerinizi yayınlayın ve fonlama sürecini yönetin.",
    },
}

PROJECT_QUERY = """
    SELECT p.*, u.name AS owner_name,
           COALESCE(SUM(d.amount), 0) AS raised,
           COUNT(d.id)                AS backer_count
    FROM projects p
    JOIN users u ON u.id = p.owner_id
    LEFT JOIN donations d ON d.project_id = p.id
"""


# --------------------------------------------------------------------------
# Yardımcı fonksiyonlar
# --------------------------------------------------------------------------
def get_db():
    if "db" not in g:
        g.db = connect()
    return g.db


@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def format_tl(amount):
    """12500 -> '12.500 ₺', 99.5 -> '99,50 ₺'"""
    amount = float(amount)
    if amount.is_integer():
        text = f"{int(amount):,}".replace(",", ".")
    else:
        text = f"{amount:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{text} ₺"


app.jinja_env.filters["tl"] = format_tl


def enrich(row):
    p = dict(row)
    p["percent"] = round(p["raised"] / p["goal_amount"] * 100)
    p["bar_percent"] = min(p["percent"], 100)
    p["days_left"] = (date.fromisoformat(p["deadline"]) - date.today()).days
    p["funding_label"] = FUNDING_TYPES[p["funding_type"]]["label"]
    p["funding_desc"] = FUNDING_TYPES[p["funding_type"]]["desc"]
    p["is_open"] = p["days_left"] >= 0
    reached = p["raised"] >= p["goal_amount"]

    if p["is_open"]:
        p["status"] = "Hedefe Ulaştı" if reached else "Aktif"
    elif reached:
        p["status"] = "Başarıyla Tamamlandı"
    elif p["funding_type"] == "fixed":
        p["status"] = "Hedefe Ulaşılamadı - İade Sürecinde"
    else:
        p["status"] = "Tamamlandı"
    return p


def load_projects(where="", params=()):
    """Projeleri toplanan tutar ve bağış sayısıyla birlikte getirir."""
    rows = get_db().execute(
        PROJECT_QUERY + where + " GROUP BY p.id ORDER BY p.id", params
    ).fetchall()
    return [enrich(row) for row in rows]


def get_project(project_id):
    projects = load_projects(" WHERE p.id = ?", (project_id,))
    if not projects:
        abort(404)
    return projects[0]


def settle_finished_projects():
    """Süresi dolan projelerin bekleyen bağışlarını sonuçlandırır.

    Hedef bazlı projede hedefe ulaşılamadıysa bağışlar iade edilir.
    Diğer bütün bitmiş projelerde bağışlar proje sahibine aktarılır.
    """
    today = date.today().isoformat()
    db = get_db()
    db.execute(
        """
        UPDATE donations SET status = 'refunded'
        WHERE status = 'pending' AND project_id IN (
            SELECT p.id FROM projects p
            WHERE p.funding_type = 'fixed' AND p.deadline < ?
              AND (SELECT SUM(d.amount) FROM donations d WHERE d.project_id = p.id) < p.goal_amount
        )
        """,
        (today,),
    )
    db.execute(
        """
        UPDATE donations SET status = 'transferred'
        WHERE status = 'pending'
          AND project_id IN (SELECT id FROM projects WHERE deadline < ?)
        """,
        (today,),
    )
    db.commit()


def save_cover_image(file):
    """Yüklenen fotoğrafı kaydeder, dosya adını döndürür. Uygun değilse None."""
    extension = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if extension not in IMAGE_EXTENSIONS:
        return None
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    filename = f"{uuid.uuid4().hex}.{extension}"
    file.save(os.path.join(UPLOAD_FOLDER, filename))
    return filename


def cover_url(project):
    """Projenin görselinin adresi: yüklenen fotoğraf, örnek fotoğraf ya da kategori çizimi."""
    cover = project["cover_image"]
    if cover and cover.startswith("img/"):
        return url_for("static", filename=cover)  # örnek projelerin fotoğrafları
    if cover:
        return url_for("static", filename="uploads/" + cover)
    return url_for("static", filename="img/kategori/" + CATEGORY_IMAGES.get(project["category"], "teknoloji.svg"))


@app.before_request
def load_user():
    settle_finished_projects()
    g.user = None
    user_id = session.get("user_id")
    if user_id is None:
        return

    # Son işlemden bu yana SESSION_IDLE_MINUTES dakika geçtiyse oturum kapatılır.
    now = time.time()
    last_active = session.get("last_active")
    if last_active is not None and now - last_active > SESSION_IDLE_MINUTES * 60:
        session.clear()
        flash("Uzun süre işlem yapmadığınız için oturumunuz kapatıldı. Lütfen tekrar giriş yapın.", "error")
        return

    g.user = get_db().execute(
        "SELECT id, name, email FROM users WHERE id = ?", (user_id,)
    ).fetchone()
    if g.user is None:
        session.clear()
        return
    if request.endpoint != "static":
        session.permanent = True
        session["last_active"] = now


def start_session(user_id, panel):
    """Girişten sonra eski oturumu temizleyip yenisini başlatır."""
    session.clear()
    session.permanent = True
    session["user_id"] = user_id
    session["panel"] = panel
    session["last_active"] = time.time()


@app.context_processor
def inject_user():
    return {
        "current_user": g.get("user"),
        "active_panel": session.get("panel", "destekci"),
        "donation_statuses": DONATION_STATUSES,
        "category_images": CATEGORY_IMAGES,
        "cover_url": cover_url,
    }


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            flash("Bu sayfayı görmek için giriş yapmalısınız.", "error")
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped


def validate_account(name, email, user_id=None):
    """Ad ve e-posta alanlarını denetler; hata sözlüğü döndürür."""
    errors = {}
    if not name:
        errors["name"] = "Ad soyad alanı boş bırakılamaz."
    elif len(name) > 80:
        errors["name"] = "Ad soyad en fazla 80 karakter olabilir."
    if not email:
        errors["email"] = "E-posta alanı boş bırakılamaz."
    elif len(email) > 120 or not EMAIL_PATTERN.match(email):
        errors["email"] = "Geçerli bir e-posta adresi girin."
    else:
        other = get_db().execute(
            "SELECT id FROM users WHERE email = ? AND id != ?", (email, user_id or -1)
        ).fetchone()
        if other:
            errors["email"] = "Bu e-posta adresiyle kayıtlı bir hesap var."
    return errors


def validate_password(password, confirm=None):
    """Şifre kurallarını denetler; hata mesajı ya da None döndürür."""
    if not password:
        return "Şifre alanı boş bırakılamaz."
    if len(password) < MIN_PASSWORD_LENGTH:
        return f"Şifre en az {MIN_PASSWORD_LENGTH} karakter olmalıdır."
    if len(password) > 128:
        return "Şifre en fazla 128 karakter olabilir."
    if confirm is not None and password != confirm:
        return "Şifreler birbiriyle aynı değil."
    return None


def send_verification_email(user_id, name, new_email, current_email):
    """new_email adresine doğrulama bağlantısı gönderir.

    Bağlantı, kullanıcının o anki adresini de taşır; adres sonradan değişirse
    eski bağlantılar geçersiz olur.
    """
    token = verify_serializer.dumps({"uid": user_id, "email": new_email, "old": current_email})
    link = url_for("verify_email", token=token, _external=True)
    body = (
        f"Merhaba {name},\n\n"
        "FonDeep hesabınızın e-posta adresini doğrulamak için aşağıdaki bağlantıyı açın:\n\n"
        f"{link}\n\n"
        "Bağlantı 24 saat geçerlidir. Bu isteği siz yapmadıysanız bu e-postayı yok sayabilirsiniz.\n\n"
        "FonDeep"
    )
    return mailer.send_email(new_email, "FonDeep e-posta doğrulama", body)


# --------------------------------------------------------------------------
# Ana sayfa ve proje sayfaları
# --------------------------------------------------------------------------
@app.route("/")
def index():
    projects = load_projects()
    # FONDEEP-HOME-FILTER-V2: kategori secimini yalnizca ana sayfa icin uygula.
    selected_category = request.args.get("kategori", "").strip()
    if selected_category not in CATEGORIES:
        selected_category = ""
    if selected_category:
        projects = [project for project in projects if project["category"] == selected_category]
    # Süresi devam edenler, bitişi en yakın olandan başlayarak sıralanır.
    active = sorted((p for p in projects if p["is_open"]), key=lambda p: p["days_left"])
    finished = [p for p in projects if not p["is_open"]]
    return render_template(
        "index.html",
        selected_category=selected_category,
        active=active,
        finished=finished,
        categories=CATEGORIES,
        funding_types=FUNDING_TYPES,
    )


@app.route("/projeler")
def projects():
    q = request.args.get("q", "").strip()
    category = request.args.get("kategori", "").strip()

    conditions, params = [], []
    if q:
        conditions.append("(p.title LIKE ? OR p.short_desc LIKE ?)")
        params += [f"%{q}%", f"%{q}%"]
    if category in CATEGORIES:
        conditions.append("p.category = ?")
        params.append(category)
    where = " WHERE " + " AND ".join(conditions) if conditions else ""

    return render_template(
        "projects.html",
        projects=load_projects(where, params),
        categories=CATEGORIES,
        q=q,
        selected=category,
    )


@app.route("/projeler/<int:project_id>")
def project_detail(project_id):
    project = get_project(project_id)
    db = get_db()

    # Özet daha önce alınmadıysa Gemini'ye bir kez sorulur ve veritabanına yazılır.
    if not project["ai_summary"]:
        result = analyze_project(project["title"], project["goal_amount"], project["description"])
        if result:
            db.execute(
                "UPDATE projects SET ai_summary = ?, ai_analysis = ? WHERE id = ?",
                (result["ozet"], json.dumps(result, ensure_ascii=False), project_id),
            )
            db.commit()
            project["ai_summary"] = result["ozet"]
            project["ai_analysis"] = json.dumps(result, ensure_ascii=False)
    analysis = json.loads(project["ai_analysis"]) if project["ai_analysis"] else None

    donations = db.execute(
        "SELECT donor_name, amount, message, status, created_at FROM donations"
        " WHERE project_id = ? ORDER BY id DESC",
        (project_id,),
    ).fetchall()
    is_owner = g.user is not None and g.user["id"] == project["owner_id"]
    return render_template(
        "project_detail.html",
        project=project,
        donations=donations,
        analysis=analysis,
        is_owner=is_owner,
    )


@app.route("/projeler/<int:project_id>/bagis", methods=["POST"])
def donate(project_id):
    project = get_project(project_id)
    if not project["is_open"]:
        flash("Bu projenin kampanya süresi sona ermiştir.", "error")
        return redirect(url_for("project_detail", project_id=project_id))

    try:
        amount = float(request.form.get("amount", "0").replace(",", "."))
    except ValueError:
        amount = 0
    if amount <= 0:
        flash("Lütfen geçerli bir bağış tutarı girin.", "error")
        return redirect(url_for("project_detail", project_id=project_id))

    name = request.form.get("donor_name", "").strip() or "Anonim"
    message = request.form.get("message", "").strip() or None
    db = get_db()
    db.execute(
        "INSERT INTO donations (project_id, user_id, donor_name, amount, message) VALUES (?, ?, ?, ?, ?)",
        (project_id, session.get("user_id"), name, amount, message),
    )
    db.commit()
    flash(f"{format_tl(amount)} tutarındaki bağışınız için teşekkür ederiz.", "success")
    return redirect(url_for("project_detail", project_id=project_id))


# --------------------------------------------------------------------------
# Giriş, kayıt ve paneller
# --------------------------------------------------------------------------
@app.route("/giris", methods=["GET", "POST"])
def login():
    panel = request.values.get("panel", "destekci")
    if panel not in PANELS:
        panel = "destekci"
    email = ""
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = get_db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if user is None or not check_password_hash(user["password_hash"], password):
            flash("E-posta adresi veya şifre hatalı.", "error")
        elif not user["email_verified"]:
            return render_template("verify_pending.html", email=user["email"], unverified_login=True)
        else:
            start_session(user["id"], panel)
            return redirect(url_for("dashboard"))
    return render_template("login.html", panels=PANELS, active=panel, email=email)


@app.route("/kayit", methods=["GET", "POST"])
def register():
    form = {"name": "", "email": ""}
    errors = {}
    if request.method == "POST":
        form["name"] = request.form.get("name", "").strip()
        form["email"] = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        form["email"] = form["email"].lower()
        db = get_db()

        errors = validate_account(form["name"], form["email"])
        password_error = validate_password(password)
        if password_error:
            errors["password"] = password_error

        if not errors:
            cur = db.execute(
                "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                (form["name"], form["email"], generate_password_hash(password)),
            )
            db.commit()
            # Hesap, e-postadaki bağlantı açılana kadar giriş yapamaz.
            sent = send_verification_email(cur.lastrowid, form["name"], form["email"], form["email"])
            return render_template("verify_pending.html", email=form["email"], sent=sent)
    return render_template("register.html", form=form, errors=errors)


@app.route("/panel")
@login_required
def dashboard():
    panel = session.get("panel", "destekci")
    db = get_db()
    if panel == "girisimci":
        projects = load_projects(" WHERE p.owner_id = ?", (g.user["id"],))
        return render_template("dashboard_creator.html", projects=projects)

    donations = db.execute(
        "SELECT d.amount, d.message, d.status, d.created_at, p.id AS project_id, p.title"
        " FROM donations d JOIN projects p ON p.id = d.project_id"
        " WHERE d.user_id = ? ORDER BY d.id DESC",
        (g.user["id"],),
    ).fetchall()
    total = sum(d["amount"] for d in donations)
    return render_template("dashboard_backer.html", donations=donations, total=total)


@app.route("/panel/<panel>")
@login_required
def switch_panel(panel):
    if panel not in PANELS:
        abort(404)
    session["panel"] = panel
    return redirect(url_for("dashboard"))


@app.route("/proje-olustur", methods=["GET", "POST"])
@login_required
def create_project():
    form = {
        "title": "",
        "short_desc": "",
        "description": "",
        "category": CATEGORIES[0],
        "goal_amount": "",
        "deadline": "",
        "funding_type": "fixed",
    }
    if request.method == "POST":
        for key in form:
            form[key] = request.form.get(key, "").strip()

        errors = []
        if not all(form.values()):
            errors.append("Lütfen bütün alanları doldurun.")
        try:
            goal = float(form["goal_amount"].replace(",", "."))
        except ValueError:
            goal = 0
        if form["goal_amount"] and goal <= 0:
            errors.append("Hedef tutar sıfırdan büyük olmalıdır.")
        if form["deadline"]:
            try:
                if date.fromisoformat(form["deadline"]) <= date.today():
                    errors.append("Bitiş tarihi ileri bir tarih olmalıdır.")
            except ValueError:
                errors.append("Bitiş tarihi geçerli değil.")
        if form["category"] not in CATEGORIES:
            errors.append("Geçerli bir kategori seçin.")
        if form["funding_type"] not in FUNDING_TYPES:
            errors.append("Geçerli bir fonlama modeli seçin.")

        cover = None
        file = request.files.get("cover_image")
        if file and file.filename:
            cover = save_cover_image(file)
            if cover is None:
                errors.append("Kapak fotoğrafı JPG, PNG ya da WEBP olmalıdır.")

        if errors:
            for error in errors:
                flash(error, "error")
        else:
            db = get_db()
            cur = db.execute(
                "INSERT INTO projects (owner_id, title, short_desc, description, category,"
                " goal_amount, funding_type, deadline, cover_image)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    g.user["id"],
                    form["title"],
                    form["short_desc"],
                    form["description"],
                    form["category"],
                    goal,
                    form["funding_type"],
                    form["deadline"],
                    cover,
                ),
            )
            db.commit()
            session["panel"] = "girisimci"
            flash("Projeniz yayınlandı.", "success")
            return redirect(url_for("project_detail", project_id=cur.lastrowid))

    return render_template(
        "create_project.html", form=form, categories=CATEGORIES, funding_types=FUNDING_TYPES
    )


@app.route("/projeler/<int:project_id>/duzenle", methods=["GET", "POST"])
@login_required
def edit_project(project_id):
    project = get_project(project_id)
    if project["owner_id"] != g.user["id"]:
        abort(403)

    form = {key: project[key] for key in ("title", "short_desc", "description", "category")}
    if request.method == "POST":
        for key in form:
            form[key] = request.form.get(key, "").strip()

        errors = []
        if not all(form.values()):
            errors.append("Lütfen bütün alanları doldurun.")
        if form["category"] not in CATEGORIES:
            errors.append("Geçerli bir kategori seçin.")

        cover = project["cover_image"]
        file = request.files.get("cover_image")
        if file and file.filename:
            cover = save_cover_image(file)
            if cover is None:
                errors.append("Kapak fotoğrafı JPG, PNG ya da WEBP olmalıdır.")

        if errors:
            for error in errors:
                flash(error, "error")
        else:
            db = get_db()
            db.execute(
                "UPDATE projects SET title = ?, short_desc = ?, description = ?, category = ?,"
                " cover_image = ? WHERE id = ?",
                (form["title"], form["short_desc"], form["description"], form["category"],
                 cover, project_id),
            )
            # Açıklama değiştiyse eski yapay zekâ özeti silinir, sayfa açılınca yenisi alınır.
            if form["description"] != project["description"]:
                db.execute(
                    "UPDATE projects SET ai_summary = NULL, ai_analysis = NULL WHERE id = ?",
                    (project_id,),
                )
            db.commit()
            flash("Proje güncellendi.", "success")
            return redirect(url_for("project_detail", project_id=project_id))

    return render_template("edit_project.html", project=project, form=form, categories=CATEGORIES)


# --------------------------------------------------------------------------
# Profil
# --------------------------------------------------------------------------
@app.route("/profil", methods=["GET", "POST"])
@login_required
def profile():
    db = get_db()
    form = {"name": g.user["name"], "email": g.user["email"]}
    errors = {}
    password_errors = {}

    if request.method == "POST":
        action = request.form.get("action")
        if action == "profile":
            form["name"] = request.form.get("name", "").strip()
            form["email"] = request.form.get("email", "").strip().lower()
            errors = validate_account(form["name"], form["email"], g.user["id"])
            if not errors:
                db.execute("UPDATE users SET name = ? WHERE id = ?", (form["name"], g.user["id"]))
                db.commit()
                if form["email"] != g.user["email"]:
                    # Yeni adres, gelen bağlantı açılınca geçerli olur.
                    if send_verification_email(g.user["id"], form["name"], form["email"], g.user["email"]):
                        flash(
                            f"{form['email']} adresine bir doğrulama bağlantısı gönderdik. "
                            "Bağlantıyı açtığınızda e-posta adresiniz değişecek.",
                            "success",
                        )
                    else:
                        flash("Doğrulama e-postası gönderilemedi. Lütfen daha sonra tekrar deneyin.", "error")
                else:
                    flash("Profil bilgileriniz güncellendi.", "success")
                return redirect(url_for("profile"))

        elif action == "password":
            current = request.form.get("current_password", "")
            new = request.form.get("new_password", "")
            confirm = request.form.get("confirm_password", "")
            row = db.execute("SELECT password_hash FROM users WHERE id = ?", (g.user["id"],)).fetchone()
            if not check_password_hash(row["password_hash"], current):
                password_errors["current_password"] = "Mevcut şifreniz hatalı."
            error = validate_password(new, confirm)
            if error:
                password_errors["new_password"] = error
            elif new == current:
                password_errors["new_password"] = "Yeni şifre mevcut şifreden farklı olmalıdır."
            if not password_errors:
                db.execute(
                    "UPDATE users SET password_hash = ? WHERE id = ?",
                    (generate_password_hash(new), g.user["id"]),
                )
                db.commit()
                # Şifre değişince oturum yenilenir.
                start_session(g.user["id"], session.get("panel", "destekci"))
                flash("Şifreniz değiştirildi.", "success")
                return redirect(url_for("profile"))
        else:
            abort(400)

    return render_template(
        "profile.html",
        form=form,
        errors=errors,
        password_errors=password_errors,
        min_password=MIN_PASSWORD_LENGTH,
    )


# --------------------------------------------------------------------------
# E-posta doğrulama
# --------------------------------------------------------------------------
@app.route("/eposta-dogrula/<token>")
def verify_email(token):
    try:
        data = verify_serializer.loads(token, max_age=VERIFY_MAX_AGE)
    except SignatureExpired:
        flash("Doğrulama bağlantısının süresi dolmuş. Yeni bir bağlantı isteyin.", "error")
        return redirect(url_for("resend_verification"))
    except BadSignature:
        flash("Doğrulama bağlantısı geçersiz.", "error")
        return redirect(url_for("index"))

    db = get_db()
    user = db.execute("SELECT id, email FROM users WHERE id = ?", (data["uid"],)).fetchone()
    if user is None or user["email"] != data["old"]:
        flash("Bu doğrulama bağlantısı artık geçerli değil.", "error")
        return redirect(url_for("index"))
    taken = db.execute(
        "SELECT 1 FROM users WHERE email = ? AND id != ?", (data["email"], user["id"])
    ).fetchone()
    if taken:
        flash("Bu e-posta adresi başka bir hesapta kullanılıyor.", "error")
        return redirect(url_for("index"))

    db.execute(
        "UPDATE users SET email = ?, email_verified = 1 WHERE id = ?", (data["email"], user["id"])
    )
    db.commit()
    flash("E-posta adresiniz doğrulandı.", "success")
    if g.user is not None and g.user["id"] == user["id"]:
        return redirect(url_for("profile"))
    return redirect(url_for("login"))


@app.route("/dogrulama-tekrar", methods=["GET", "POST"])
def resend_verification():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        user = get_db().execute(
            "SELECT id, name, email, email_verified FROM users WHERE email = ?", (email,)
        ).fetchone()
        if user is not None and not user["email_verified"]:
            send_verification_email(user["id"], user["name"], user["email"], user["email"])
        # Hangi adreslerin kayıtlı olduğu belli olmasın diye cevap her zaman aynıdır.
        flash(
            "Bu adresle doğrulanmamış bir hesap varsa yeni bir doğrulama bağlantısı gönderdik.",
            "success",
        )
        return redirect(url_for("login"))
    return render_template("resend_verification.html")


@app.route("/cikis")
def logout():
    session.clear()
    return redirect(url_for("index"))


@app.errorhandler(403)
@app.errorhandler(404)
def not_found(error):
    return render_template("404.html"), error.code


@app.errorhandler(CSRFError)
def csrf_failed(error):
    flash("Formun süresi doldu. Lütfen sayfayı yenileyip tekrar deneyin.", "error")
    return redirect(request.referrer or url_for("index"))


@app.errorhandler(413)
def too_large(error):
    flash("Kapak fotoğrafı en fazla 3 MB olabilir.", "error")
    return redirect(request.referrer or url_for("index"))


# Uygulama ilk kez çalıştığında tablolar oluşturulur ve örnek veriler yüklenir.
init_db()

# FONDEEP-FAV-V3 — routes use the existing login, database and CSRF protection.
from fondeep_favorites import install_favorites
install_favorites(app, get_db, login_required, load_projects)

if __name__ == "__main__":
    app.run(debug=True)
