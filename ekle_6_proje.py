# -*- coding: utf-8 -*-
# FonDeep: mevcut verileri silmeden 6 ornek proje ve bagis simulasyonu ekler.
from __future__ import annotations
import os
import sqlite3
from datetime import date, timedelta, datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent
DB = Path(os.environ.get('FONDEEP_DB', str(BASE / 'fondeep.db')))
IMAGE_DIR = BASE / 'static' / 'img' / 'projeler'

# Proje basligi, kategori, hedef, model, bitise kalan gun, sahip emaili,
# kisa aciklama, uzun aciklama, bagis tutarlari, kapak dosyasi.
PROJECTS = [
    (
        'Güneş Enerjili Akıllı Sırt Çantası', 'Teknoloji', 80000, 'fixed', 35,
        'elif@fondeep.com',
        'Güneş paneliyle telefon şarj edebilen, günlük kullanıma uygun akıllı sırt çantası.',
        'Bu proje, yürüyüş ve günlük ulaşım sırasında taşınabilir cihazları güneş enerjisiyle şarj edebilen bir sırt çantası geliştirmeyi hedefliyor. İlk üretim 100 adet olacak. Bütçenin 48.000 TL\'si güneş paneli ve güç devrelerine, 20.000 TL\'si kumaş ve üretime, 12.000 TL\'si test ve paketlemeye ayrılacak. Prototipler ilk ay, üretim sonraki iki ay içinde tamamlanacak.',
        [12500, 9500, 8000], 'gunes-canta.svg',
    ),
    (
        'Yeniden Kullanılabilir Kahve Kupası', 'Çevre', 60000, 'flexible', 42,
        'zeynep@fondeep.com',
        'Tek kullanımlık bardak tüketimini azaltmayı hedefleyen dayanıklı kahve kupası.',
        'İçecekleri uzun süre sıcak tutan, tekrar kullanılabilir yerli üretim bir kahve kupası tasarlıyoruz. İlk etapta 500 ürün üretmeyi ve pilot kafelerde denemeyi planlıyoruz. Malzeme ve kalıp giderleri 36.000 TL, üretim ve kalite kontrol 16.000 TL, dağıtım 8.000 TL olarak planlandı. İlk örnekler dört haftada, üretim ise sonraki sekiz haftada hazırlanacak.',
        [6500, 5000, 6500], 'kahve-kupasi.svg',
    ),
    (
        'Anadolu Efsaneleri - Bağımsız Oyun', 'Sanat', 120000, 'fixed', 55,
        'mert@fondeep.com',
        'Anadolu mitolojisinden esinlenen iki boyutlu macera ve bulmaca oyunu.',
        'Anadolu masallarını ve mitolojik karakterlerini araştırmaya dayalı, hikâye odaklı bir 2D oyun geliştiriyoruz. Oyunda farklı bölgeler, bulmacalar ve özgün çizimler olacak. Bütçenin 65.000 TL\'si yazılım ve oyun tasarımına, 35.000 TL\'si çizim ve sese, 20.000 TL\'si test ve dağıtıma ayrılacak. Oynanabilir demo üç ay içinde, ilk sürüm altı ay içinde tamamlanacak.',
        [12000, 9000, 6000], 'anadolu-oyun.svg',
    ),
    (
        'Engelsiz Yaşam Alanları', 'Sosyal Sorumluluk', 45000, 'flexible', -8,
        'can@fondeep.com',
        'Kamusal alanlarda erişilebilirliği artıran küçük ölçekli düzenlemeler.',
        'Yerel paydaşlarla birlikte erişilebilir rampa, yönlendirme tabelası ve dinlenme alanları kurmayı hedefleyen örnek bir sosyal sorumluluk kampanyasıdır. Toplanan tutarın 30.000 TL\'si malzeme ve uygulamaya, 10.000 TL\'si erişilebilir yönlendirmelere, 5.000 TL\'si denetim ve bakıma ayrıldı. Proje tamamlanma senaryosu gösterim amaçlıdır.',
        [18000, 15000, 12000, 4000], 'engelsiz-yasam.svg',
    ),
    (
        'Balkonda Dikey Tarım Sistemi', 'Teknoloji', 95000, 'fixed', -12,
        'elif@fondeep.com',
        'Küçük alanlarda sebze yetiştirmeyi sağlayan modüler dikey tarım ünitesi.',
        'Dar balkonlarda bitki yetiştirmeyi kolaylaştıran modüler raf ve damla sulama sistemi geliştiriyoruz. Bütçede prototipleme için 30.000 TL, üretim için 50.000 TL, kullanıcı testleri için 15.000 TL planlandı. Kampanya hedefe ulaşamadığı için hedef bazlı fonlama kuralı gereği örnek bağışlar iade edilmiş olarak işaretlenecektir.',
        [10000, 7000, 4000], 'dikey-tarim.svg',
    ),
    (
        'Gençler İçin Robotik Atölyesi', 'Eğitim', 70000, 'flexible', 30,
        'burak@fondeep.com',
        'Öğrencilere temel elektronik, kodlama ve robotik eğitimi veren atölyeler.',
        'Ortaokul ve lise öğrencilerinin robotik alanında proje üretebileceği uygulamalı bir eğitim alanı kurmayı hedefliyoruz. 35.000 TL robotik kit ve sensörlere, 20.000 TL bilgisayar ve ekipmana, 15.000 TL atölye malzemelerine ayrılacak. İlk atölye sekiz hafta içinde başlayacak; her dönem öğrenci projeleri sergilenecek.',
        [8000, 7000, 5000], 'robotik-atolye.svg',
    ),
]

# Ozgun SVG kapaklar: internete baglanmadan calisir, eksik foto gostermez.
THEMES = {
    'gunes-canta.svg': ('#0D6555','#E5AC55','#F1D885','GÜNEŞ ENERJİSİ','AKILLI ÇANTA', 'sun'),
    'kahve-kupasi.svg': ('#4C6043','#DA956A','#EBD3AA','YENİDEN KULLAN','KAHVE KUPASI', 'cup'),
    'anadolu-oyun.svg': ('#253D68','#B77848','#E7CC88','ANADOLU EFSANELERİ','BAĞIMSIZ OYUN', 'game'),
    'engelsiz-yasam.svg': ('#27677B','#F2BB78','#E8E7DC','HERKES İÇİN','ENGELSİZ YAŞAM', 'access'),
    'dikey-tarim.svg': ('#23684D','#7DAE6E','#DFE8A1','KÜÇÜK ALANDA','DİKEY TARIM', 'plant'),
    'robotik-atolye.svg': ('#304F77','#EC9D51','#D7ECF2','GELECEĞİ TASARLA','ROBOTİK ATÖLYE', 'robot'),
}

def illustration(kind, accent, pale):
    if kind == 'sun':
        return f'<circle cx="900" cy="205" r="100" fill="{accent}"/><g stroke="{accent}" stroke-width="12">' + ''.join(f'<line x1="900" y1="60" x2="900" y2="18" transform="rotate({a} 900 205)"/>' for a in range(0,360,45)) + f'</g><rect x="668" y="287" width="350" height="380" rx="60" fill="{pale}"/><rect x="720" y="340" width="250" height="210" rx="18" fill="#183D45"/><path d="M744 369H951M744 410H951M744 452H951M744 493H951M785 340V550M840 340V550M897 340V550" stroke="{accent}" stroke-width="6"/><path d="M760 290Q842 197 928 290" fill="none" stroke="{pale}" stroke-width="34"/>'
    if kind == 'cup':
        return f'<path d="M660 240H1000L962 620Q830 680 700 620Z" fill="{pale}"/><path d="M1000 300Q1150 300 1110 450Q1080 515 980 500" fill="none" stroke="{pale}" stroke-width="34"/><rect x="698" y="325" width="270" height="42" rx="16" fill="{accent}"/><path d="M750 190Q710 115 760 65M850 190Q810 115 860 65" stroke="{accent}" stroke-width="15" fill="none" stroke-linecap="round"/>'
    if kind == 'game':
        return f'<path d="M630 565L790 225L895 420L990 255L1180 565Z" fill="{pale}" opacity=".9"/><path d="M780 570L850 440L910 570" fill="{accent}"/><rect x="770" y="165" width="220" height="60" rx="15" fill="{accent}"/><rect x="830" y="105" width="110" height="60" rx="15" fill="{pale}"/><circle cx="1020" cy="145" r="18" fill="{accent}"/>'
    if kind == 'access':
        return f'<circle cx="854" cy="185" r="56" fill="{accent}"/><path d="M854 265V465L975 510" fill="none" stroke="{pale}" stroke-width="35" stroke-linecap="round"/><circle cx="837" cy="536" r="132" fill="none" stroke="{pale}" stroke-width="28"/><path d="M740 270H1000M850 397L995 397L1085 576" fill="none" stroke="{accent}" stroke-width="32" stroke-linecap="round"/>'
    if kind == 'plant':
        return f'<rect x="720" y="250" width="330" height="370" rx="35" fill="{pale}" opacity=".25"/><g stroke="{pale}" stroke-width="15">' + ''.join(f'<line x1="720" y1="{y}" x2="1050" y2="{y}"/>' for y in [350,470,590]) + '</g>' + ''.join(f'<path d="M{780+i*95} {y}q-72 -86 -42 -126q75 12 42 126q48 -100 96 -108q-6 94 -96 108" fill="{accent}"/>' for y in [345,465,585] for i in range(3))
    return f'<rect x="680" y="245" width="380" height="320" rx="50" fill="{pale}"/><rect x="715" y="290" width="310" height="130" rx="35" fill="{accent}"/><circle cx="790" cy="355" r="25" fill="#243A50"/><circle cx="950" cy="355" r="25" fill="#243A50"/><rect x="780" y="455" width="180" height="30" rx="15" fill="#243A50"/><path d="M870 245V178" stroke="{pale}" stroke-width="22"/><circle cx="870" cy="153" r="27" fill="{accent}"/>'

def render_svg(config):
    bg, accent, pale, heading, subtitle, kind = config
    # Text is placed in visual and spacious title area, separate from main illustration.
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="750" viewBox="0 0 1200 750" role="img" aria-label="{subtitle}">
<defs><linearGradient id="grad" x1="0" y1="0" x2="1" y2="1"><stop stop-color="{bg}"/><stop offset="1" stop-color="#152935"/></linearGradient></defs>
<rect width="1200" height="750" fill="url(#grad)"/><circle cx="1140" cy="35" r="340" fill="{accent}" opacity=".13"/><circle cx="-80" cy="750" r="310" fill="{pale}" opacity=".08"/>
<path d="M0 655Q370 595 625 700T1200 655V750H0" fill="{accent}" opacity=".13"/>
{illustration(kind, accent, pale)}
<rect x="65" y="102" width="65" height="9" rx="4" fill="{accent}"/>
<text x="65" y="180" fill="{pale}" font-family="Arial,sans-serif" font-size="33" font-weight="bold" letter-spacing="2">{heading}</text>
<text x="65" y="239" fill="#ffffff" font-family="Arial,sans-serif" font-size="38" font-weight="bold">{subtitle}</text>
<text x="65" y="665" fill="{pale}" font-family="Arial,sans-serif" font-size="22" opacity=".82">FonDeep · Örnek kampanya</text>
</svg>'''

def main():
    if not (BASE / 'app.py').exists() or not (BASE / 'database.py').exists():
        raise SystemExit('HATA: ekle_6_proje.py dosyasini app.py ve database.py yanina koymalisin.')
    if not DB.is_file():
        raise SystemExit('HATA: fondeep.db bulunamadi. Once py app.py ile siteyi bir kez ac.')
    DB.parent.mkdir(parents=True, exist_ok=True)
    # SQLite backup API is safe even when WAL mode is active.
    backup_path = DB.with_name(DB.name + '.yedek_' + datetime.now().strftime('%Y%m%d_%H%M%S'))
    src = sqlite3.connect(str(DB))
    try:
        with sqlite3.connect(str(backup_path)) as backup:
            src.backup(backup)
    finally:
        src.close()
    print('Veritabani yedegi:', backup_path.name)
    conn = sqlite3.connect(str(DB))
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    added = skipped = 0
    try:
        necessary = {'owner_id','title','short_desc','description','category','goal_amount','funding_type','deadline','cover_image'}
        existing = {r['name'] for r in conn.execute('PRAGMA table_info(projects)')}
        if not necessary <= existing:
            raise RuntimeError('projects tablosu beklenen yapida degil. Veriler degistirilmedi.')
        people = {r['email']: (r['id'], r['name']) for r in conn.execute('SELECT id, name, email FROM users')}
        donor_ids = [r['id'] for r in conn.execute('SELECT id FROM users ORDER BY id')]
        if not donor_ids:
            raise RuntimeError('Ornek bagisci icin kullanici bulunamadi. Veriler degistirilmedi.')
        IMAGE_DIR.mkdir(parents=True, exist_ok=True)
        for title, category, goal, method, days, email, short, desc, amounts, filename in PROJECTS:
            if conn.execute('SELECT 1 FROM projects WHERE title = ?', (title,)).fetchone():
                print('Zaten var, atlandi:',title)
                skipped += 1
                continue
            owner_id = people.get(email, (donor_ids[0], ''))[0]
            image_path = IMAGE_DIR / filename
            if not image_path.exists():
                image_path.write_text(render_svg(THEMES[filename]), encoding='utf-8')
            deadline = (date.today() + timedelta(days=days)).isoformat()
            cur = conn.execute('''INSERT INTO projects
                (owner_id, title, short_desc, description, category, goal_amount, funding_type, deadline, cover_image)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                (owner_id,title,short,desc,category,goal,method,deadline,'img/projeler/' + filename))
            status = 'pending' if days >= 0 else ('refunded' if method == 'fixed' and sum(amounts) < goal else 'transferred')
            for i, amount in enumerate(amounts):
                user_id = donor_ids[(i + 1) % len(donor_ids)]
                donor = conn.execute('SELECT name FROM users WHERE id = ?', (user_id,)).fetchone()['name']
                conn.execute('''INSERT INTO donations (project_id, user_id, donor_name, amount, message, status)
                    VALUES (?, ?, ?, ?, ?, ?)''',
                    (cur.lastrowid,user_id,donor,amount,'Demo bağış kaydı',status))
            print('Eklendi:',title, '|', sum(amounts), 'TL |', status)
            added += 1
        conn.commit()
        print(f'\nTAMAM: {added} proje eklendi, {skipped} mevcut proje atlandi.')
        print('Mevcut projeler, bagislar, kullanicilar ve favoriler korunur.')
        print('Site aciksa durdurup py app.py ile yeniden baslat, Ctrl+F5 ile yenile.')
    except Exception as exc:
        conn.rollback()
        print('HATA:', exc)
        print('Islem geri alindi. Yedek dosyasi:',backup_path)
        raise
    finally:
        conn.close()

if __name__ == '__main__':
    main()
