(function () {
  var data = {};
  var el = document.getElementById('pei-data');
  if (el) { try { data = JSON.parse(el.textContent); } catch (e) {} }
  var pop = document.getElementById('pei-pop');
  var current = null;

  function hide() {
    pop.hidden = true;
    if (current) current.classList.remove('on');
    current = null;
  }

  function show(btn) {
    var id = btn.getAttribute('data-pei');
    if (current === btn) { hide(); return; }
    if (current) current.classList.remove('on');
    current = btn;
    btn.classList.add('on');
    pop.querySelector('.pei-src').textContent = '裴松之注　' + id;
    pop.querySelector('.pei-body').textContent = data[id] || '（找不到此注）';
    pop.hidden = false;
    var r = btn.getBoundingClientRect();
    var w = pop.offsetWidth;
    var left = Math.min(window.scrollX + r.left, window.scrollX + document.documentElement.clientWidth - w - 8);
    pop.style.left = Math.max(8, left) + 'px';
    pop.style.top = (window.scrollY + r.bottom + 6) + 'px';
  }

  document.addEventListener('click', function (e) {
    var btn = e.target.closest('button.pei');
    if (btn) { e.preventDefault(); show(btn); return; }
    if (e.target.closest('.close') || !e.target.closest('#pei-pop')) hide();
  });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') hide(); });

  var t = document.getElementById('show-basis');
  if (t) {
    var saved = localStorage.getItem('showBasis');
    if (saved === '0') t.checked = false;
    var apply = function () {
      document.body.classList.toggle('hide-basis', !t.checked);
      localStorage.setItem('showBasis', t.checked ? '1' : '0');
    };
    t.addEventListener('change', apply);
    apply();
  }
})();
(function () {
  var btn = document.getElementById('juan-btn');
  var pop = document.getElementById('juan-pop');
  if (!btn || !pop) return;
  function set(open) { pop.hidden = !open; btn.setAttribute('aria-expanded', open ? 'true' : 'false'); }
  btn.addEventListener('click', function (e) { e.stopPropagation(); set(pop.hidden); });
  document.addEventListener('click', function (e) { if (!pop.hidden && !e.target.closest('#juan-pop')) set(false); });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') set(false); });
})();

// 首頁年份索引：整行可點
(function () {
  document.addEventListener('click', function (e) {
    var tr = e.target.closest('table.years tr[data-href]');
    if (!tr || e.target.closest('a')) return;
    if (e.metaKey || e.ctrlKey) { window.open(tr.dataset.href, '_blank'); return; }
    location.href = tr.dataset.href;
  });
  document.addEventListener('keydown', function (e) {
    var tr = e.target.closest && e.target.closest('table.years tr[data-href]');
    if (tr && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); location.href = tr.dataset.href; }
  });
})();
