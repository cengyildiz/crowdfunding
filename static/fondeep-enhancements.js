/* FonDeep UI V2: sadece gorunum ve tarayici kolayliklari, backend degismez. */
document.addEventListener('DOMContentLoaded', () => {
  // Mobil menuyu ekran okuyucular ve klavye erisimiyle birlikte duzenle.
  const nav = document.querySelector('.header .menu');
  const header = document.querySelector('.header-inner');
  if (nav && header && !document.querySelector('.fd-mobile-toggle')) {
    if (!nav.id) nav.id = 'fd-site-navigation';
    const toggle = document.createElement('button');
    toggle.type = 'button';
    toggle.className = 'fd-mobile-toggle';
    toggle.setAttribute('aria-controls', nav.id);
    toggle.setAttribute('aria-expanded', 'false');
    toggle.textContent = '☰ Menü';
    toggle.addEventListener('click', () => {
      const open = nav.classList.toggle('fd-menu-open');
      toggle.setAttribute('aria-expanded', String(open));
      toggle.textContent = open ? '✕ Kapat' : '☰ Menü';
    });
    header.insertBefore(toggle, nav);
    nav.addEventListener('click', (event) => {
      if (event.target.closest('a')) {
        nav.classList.remove('fd-menu-open');
        toggle.setAttribute('aria-expanded', 'false');
        toggle.textContent = '☰ Menü';
      }
    });
  }

  // Bagisci / proje tablolarini telefonda yatay kaydirilabilir yap.
  document.querySelectorAll('table.table').forEach((table) => {
    if (table.parentElement?.classList.contains('fd-table-scroll')) return;
    const wrapper = document.createElement('div');
    wrapper.className = 'fd-table-scroll';
    wrapper.tabIndex = 0;
    wrapper.setAttribute('role','region');
    wrapper.setAttribute('aria-label','Yatay kaydirilabilir veri tablosu');
    table.parentNode.insertBefore(wrapper, table);
    wrapper.appendChild(table);
  });

  // Kapak resmi secildiginde yerel onizleme; resim sunucuya yuklenmez.
  document.querySelectorAll('input[type="file"][name="cover_image"]').forEach((input) => {
    if (input.dataset.fdEnhanced) return;
    input.dataset.fdEnhanced = 'true';
    const preview = document.createElement('div');
    preview.className = 'fd-image-preview';
    preview.hidden = true;
    preview.setAttribute('aria-live', 'polite');
    const message = document.createElement('p');
    const image = document.createElement('img');
    image.alt = 'Secilen kapak fotografi onizlemesi';
    preview.append(message, image);
    // Aciklama metninden hemen sonra yerlestir.
    const anchor = input.nextElementSibling?.classList.contains('hint') ? input.nextElementSibling : input;
    anchor.insertAdjacentElement('afterend', preview);
    let currentUrl = null;
    input.addEventListener('change', () => {
      if (currentUrl) URL.revokeObjectURL(currentUrl);
      currentUrl = null;
      const file = input.files?.[0];
      if (!file) { preview.hidden = true; return; }
      const allowed = ['image/jpeg','image/png','image/webp'];
      if (!allowed.includes(file.type) || file.size > 3 * 1024 * 1024) {
        preview.hidden = false;
        image.hidden = true;
        message.classList.add('fd-file-error');
        message.textContent = 'JPG, PNG veya WEBP dosyasi secin (en fazla 3 MB).';
        input.value = '';
        return;
      }
      message.classList.remove('fd-file-error');
      message.textContent = 'Secilen gorsel: ' + file.name;
      currentUrl = URL.createObjectURL(file);
      image.src = currentUrl;
      image.hidden = false;
      preview.hidden = false;
    });
    window.addEventListener('pagehide', () => { if (currentUrl) URL.revokeObjectURL(currentUrl); }, { once:true });
  });
});
