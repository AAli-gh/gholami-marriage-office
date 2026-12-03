(() => {
  const api = window.GholamiAPI;
  if (!api?.configured) return;

  const element = (tag, className, text) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text != null) node.textContent = text;
    return node;
  };

  const renderServices = async () => {
    const grid = document.querySelector('[data-api-services]');
    if (!grid) return;
    try {
      const records = await api.request('services/');
      if (!Array.isArray(records) || !records.length) return;
      grid.replaceChildren(...records.map((service, index) => {
        const card = element('article', 'service-card reveal');
        card.append(element('span', 'service-number', new Intl.NumberFormat('fa-IR', { minimumIntegerDigits: 2 }).format(index + 1)));
        card.append(element('span', 'service-icon', service.icon || '✧'));
        card.append(element('h2', '', service.title));
        card.append(element('p', '', service.summary));
        const description = service.description || 'برای اطلاع از مدارک مرتبط با این خدمت، با دفترخانه هماهنگ کنید.';
        const meta = element('div', 'service-meta'); meta.append(element('b', '', 'توضیحات'), element('span', '', description)); card.append(meta);
        const link = element('a', '', 'درخواست نوبت ←'); link.href = 'index.html#appointment'; card.append(link);
        return card;
      }));
      grid.querySelectorAll('.reveal').forEach(card => card.classList.add('visible'));
    } catch (_) { /* Static copy remains available if the API is offline. */ }
  };

  const renderDocuments = async () => {
    const list = document.querySelector('.checklist-items');
    if (!list) return;
    try {
      const records = await api.request('documents/');
      if (!Array.isArray(records) || !records.length) return;
      const categories = new Map();
      const items = records.map((document, index) => {
        const category = document.category || 'other';
        categories.set(category, category);
        const label = element('label', 'check-item'); label.dataset.category = category;
        const input = documentElement('input'); input.type = 'checkbox';
        const check = element('span', 'custom-check');
        const copy = element('span'); copy.append(element('b', '', document.title), element('small', '', document.description || 'جزئیات را با دفترخانه بررسی کنید.'));
        if (document.source_name && document.source_url) {
          const source = documentElement('a'); source.href = document.source_url; source.textContent = `منبع: ${document.source_name}`; source.target = '_blank'; source.rel = 'noopener noreferrer'; copy.append(source);
        }
        const badge = element('em', '', category); label.append(input, check, copy, badge);
        return label;
      });
      list.replaceChildren(...items);
      const filters = document.querySelector('[aria-label="دسته‌بندی مدارک"]');
      if (filters) {
        filters.replaceChildren();
        const all = element('button', 'filter-pill active', 'همه موارد'); all.type = 'button'; all.dataset.docFilter = 'all'; filters.append(all);
        categories.forEach((name, value) => { const button = element('button', 'filter-pill', name); button.type = 'button'; button.dataset.docFilter = value; filters.append(button); });
      }
      document.dispatchEvent(new CustomEvent('gholami:documents-updated'));
    } catch (_) { /* The reviewed placeholder list stays visible. */ }
  };

  const documentElement = tag => window.document.createElement(tag);

  const renderFaqs = async () => {
    const list = document.querySelector('#faq-list');
    if (!list) return;
    try {
      const records = await api.request('faqs/');
      if (!Array.isArray(records) || !records.length) return;
      const empty = document.querySelector('#faq-empty');
      list.replaceChildren(...records.map(record => {
        const details = documentElement('details'); details.dataset.category = record.category || 'general'; details.dataset.search = `${record.question} ${record.answer}`;
        const summary = element('summary', '', record.question); summary.append(element('span', '', '＋'));
        details.append(summary, element('p', '', record.answer)); return details;
      }));
      if (empty) { empty.textContent = 'پرسشی با این عبارت پیدا نشد.'; list.append(empty); }
      const filters = document.querySelector('[aria-label="دسته‌بندی سوالات"]');
      const categories = [...new Set(records.map(record => record.category).filter(Boolean))];
      if (filters && categories.length) {
        filters.replaceChildren();
        const all = element('button', 'filter-pill active', 'همه سوالات'); all.type = 'button'; all.dataset.faqFilter = 'all'; filters.append(all);
        categories.forEach(category => { const button = element('button', 'filter-pill', category); button.type = 'button'; button.dataset.faqFilter = category; filters.append(button); });
      }
      document.dispatchEvent(new CustomEvent('gholami:faqs-updated'));
    } catch (_) { /* Static FAQ copy remains available if the API is offline. */ }
  };

  const renderOffice = async () => {
    try {
      const office = await api.request('office/');
      document.querySelectorAll('[data-office-value]').forEach(node => {
        const value = office[node.dataset.officeValue];
        if (value) {
          node.textContent = value;
          if (node.dataset.officeValue === 'phone_number') {
            const phoneLink = String(value).replace(/[۰-۹٠-٩]/g, digit => {
              const persian = '۰۱۲۳۴۵۶۷۸۹'.indexOf(digit);
              return String(persian >= 0 ? persian : '٠١٢٣٤٥٦٧٨٩'.indexOf(digit));
            }).replace(/[\s()\-]/g, '');
            if (/^\+?\d{8,15}$/.test(phoneLink)) {
              const link = element('a', 'office-call', 'تماس مستقیم'); link.href = `tel:${phoneLink}`; node.after(link);
            }
          }
        }
      });
      document.querySelectorAll('[data-office-map]').forEach(node => {
        if (office.latitude == null || office.longitude == null) return;
        const link = element('a', 'map-directions', 'مسیریابی در نقشه ←');
        link.href = `https://www.google.com/maps/dir/?api=1&destination=${encodeURIComponent(`${office.latitude},${office.longitude}`)}`;
        link.target = '_blank'; link.rel = 'noopener noreferrer'; node.append(link);
      });
    } catch (_) { /* Contact placeholders remain until verified office data is available. */ }
  };

  renderServices(); renderDocuments(); renderFaqs(); renderOffice();
})();
