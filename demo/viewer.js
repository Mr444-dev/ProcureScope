'use strict';
const $ = (id) => document.getElementById(id);

// Generic dates recorded in a separate TED response for these same 142 publication IDs.
const genericDates = {'674672-2026':'2026-11-25','684659-2026':'2026-10-14','686273-2026':'2026-07-10','687343-2026':'2026-10-14'};
const labels = {
  'cn-standard': 'Standard contract',
  'can-standard': 'Standard award',
  'pin-rtl': 'Prior information',
  veat: 'Voluntary transparency',
  'cn-social': 'Social services',
  'can-modif': 'Contract modification',
};
let day = 0,
  page = 0,
  rows = [];
const size = 8;
const date = (i) => '2026-10-0' + i;
const tidy = (t) =>
  t.toLocaleLowerCase('pl').normalize('NFD').replace(/\p{M}/gu, '').replaceAll('ł', 'l');
function node(tag, text) {
  const n = document.createElement(tag);
  n.textContent = text;
  return n;
}
for (const type of new Set(snapshot.rows.map((r) => r.kind)))
  $('type').add(new Option(labels[type] || type, type));
$('origin').textContent = snapshot.query + ' · SHA256 ' + snapshot.sha256;
function show() {
  $('results').replaceChildren();
  if (!rows.length)
    $('results').append(node('p', 'No matches. Try a different phrase or clear your filters.'));
  for (const r of rows.slice(page * size, (page + 1) * size)) {
    const article = node('article', '');
    const link = node('a', r.id + ' ↗');
    link.href = 'https://ted.europa.eu/en/notice/-/detail/' + encodeURIComponent(r.id);
    const left = node('div', '');
    left.append(link, node('small', r.date));
    const text = node('div', '');
    text.append(node('strong', r.buyer), node('p', r.title));
    const right = node('div', labels[r.kind] || r.kind);
    if (r.deadline) {
      const field = node('small', (r.deadline < r.date ? 'Review · ' : 'Candidate ') + r.deadline);
      if (r.deadline < r.date) field.className = 'warning';
      right.append(field);
    }
    if (r.comparison === 'changed') {
      const other = $('rule').value === 'generic' ? 'Lot ' + r.lotFirst : 'Generic ' + r.generic;
      const difference = node('small', other);
      difference.className = 'warning';
      right.append(difference);
    }
    article.append(left, text, right);
    $('results').append(article);
  }
  $('page').textContent = rows.length
    ? 1 + page * size + '–' + Math.min(rows.length, (page + 1) * size) + ' of ' + rows.length
    : '0 results';
  $('back').disabled = page === 0;
  $('next').disabled = (page + 1) * size >= rows.length;
  $('export').disabled = !rows.length;
}
function render() {
  const q = tidy($('search').value.trim());
  const candidates = snapshot.rows.map(r => {
    const generic = genericDates[r.id] || null;
    const lotFirst = r.deadline || generic;
    const comparison = !lotFirst ? 'missing' : !generic ? 'added' :
      generic !== lotFirst ? 'changed' : 'matched';
    const deadline = $('rule').value === 'generic' ? generic : lotFirst;
    return { ...r, generic, lotFirst, comparison, deadline,
      review: Boolean(deadline && deadline < r.date) };
  });
  const all = candidates.filter(
    (r) =>
      (!$('review').checked || r.review) &&
      (!$('comparison').value || $('comparison').value === r.comparison) &&
      (!$('type').value || r.kind === $('type').value) &&
      tidy([r.id, r.buyer, r.title].join(' ')).includes(q),
  );
  rows = all.filter((r) => !day || r.date === date(day));
  $('delta').textContent = 'Generic ' + rows.filter(r => r.generic).length +
    ' · Lot first ' + rows.filter(r => r.lotFirst).length +
    ' · Conflicts ' + rows.filter(r => r.comparison === 'changed').length;
  const buyers = new Map();
  for (const r of rows) buyers.set(r.buyer, (buyers.get(r.buyer) || 0) + 1);
  $('total').textContent = rows.length;
  $('buyers').textContent = buyers.size;
  $('dates').textContent = rows.filter((r) => r.deadline).length;
  $('contracts').textContent = rows.filter((r) => r.kind === 'cn-standard').length;
  const counts = Array.from(
    { length: 7 },
    (_, i) => all.filter((r) => r.date === date(i + 1)).length,
  );
  $('week').replaceChildren();
  counts.forEach((v, i) => {
    const b = node('button', '');
    b.setAttribute('aria-pressed', String(day === i + 1));
    b.setAttribute('aria-label', i + 1 + ' October, ' + v + ' notices');
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    const rect = document.createElementNS(svg.namespaceURI, 'rect');
    const h = (100 * v) / Math.max(...counts, 1);
    rect.setAttribute('x', '12%');
    rect.setAttribute('y', 100 - h + '%');
    rect.setAttribute('width', '76%');
    rect.setAttribute('height', h + '%');
    rect.setAttribute('rx', '4');
    svg.append(rect);
    b.append(
      node('b', v),
      svg,
      node('span', ['Thu', 'Fri', 'Sat', 'Sun', 'Mon', 'Tue', 'Wed'][i] + ' ' + (i + 1)),
    );
    b.onclick = () => {
      day = day === i + 1 ? 0 : i + 1;
      render();
      $('week').children[i].focus();
    };
    $('week').append(b);
  });
  $('top').replaceChildren();
  for (const [name, count] of [...buyers].sort((a, b) => b[1] - a[1]).slice(0, 4)) {
    const b = node('button', '');
    b.title = name;
    b.append(node('span', name), node('b', count));
    b.onclick = () => {
      $('search').value = name;
      render();
      $('search').focus();
    };
    $('top').append(b);
  }
  page = 0;
  show();
}
for (const id of ['rule', 'comparison', 'review', 'type']) $(id).onchange = render;
$('search').oninput = render;
$('reset').onclick = () => {
  $('search').value = $('type').value = '';
  $('review').checked = false;
  $('comparison').value = '';
  $('rule').value = 'lot';
  day = 0;
  render();
};
$('next').onclick = () => {
  page++;
  show();
};
$('back').onclick = () => {
  page--;
  show();
};
$('export').onclick = () => {
  const keys = ['id', 'buyer', 'title', 'kind', 'date', 'generic', 'lotFirst', 'deadline', 'comparison', 'review'];
  const quote = (x) =>
    '"' +
    String(x ?? '')
      .replace(/^(?=\s*[=+@-])/, "'")
      .replaceAll('"', '""') +
    '"';
  const csv = [keys.join(','), ...rows.map((r) => keys.map((k) => quote(r[k])).join(','))].join(
    '\r\n',
  );
  const a = node('a', '');
  a.href = URL.createObjectURL(new Blob(['\uFEFF', csv], { type: 'text/csv;charset=utf-8' }));
  a.download = 'procurescope-october.csv';
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
};
render();
