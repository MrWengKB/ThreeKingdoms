// 檢索：原文（三國志正文與裴注）／年表（各年頁條目）。
// 索引存原文；簡繁與異體由查詢字擴展成字集（window.EXP）比對：輸入繁體只找該字及異體，輸入簡體連對應各繁體一併找。
(function () {
  var EXP = window.EXP || {};
  var PAGE = 100, CTX = 28;
  var $ = function (id) { return document.getElementById(id); };
  var inp = $('sq'), stat = $('sstat'), list = $('sres'), more = $('smore'), form = $('sform');
  var vols = [], loaded = false, loading = false, shown = 0, hits = [], terms = [], rx = null, scope = 'text', timer = 0, composing = false;

  // 查詢字 → 字集：繁體字只配自身與異體；簡體字另配各對應繁體（EXP 由 make_fold_map.py 生成）。索引不動，直接比對原文。
  function toRx(term) {
    var src = '';
    for (var ch of term) {
      var alts = EXP[ch];
      src += alts ? '[' + alts.replace(/[\\\]^-]/g, '\\$&') + ']' : ch.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    }
    return new RegExp(src, 'giu');
  }
  function has(re, s) { re.lastIndex = 0; return re.test(s); }
  function esc(s) { return s.replace(/[&<>]/g, function (c) { return {'&': '&amp;', '<': '&lt;', '>': '&gt;'}[c]; }); }

  function load() {
    if (loaded || loading) return;
    loading = true;
    stat.textContent = '載入索引中…';
    fetch('js/idx/manifest.json').then(function (r) { return r.json(); }).then(function (m) {
      var done = 0;
      return Promise.all(m.map(function (v, i) {
        return fetch('js/idx/' + v + '.json').then(function (r) { return r.json(); }).then(function (d) {
          d.e.forEach(function (e) { e.f2 = e[4]; });
          vols[i] = d; done++; stat.textContent = '載入索引中… ' + done + '/' + m.length;
        });
      }));
    }).then(function () { loaded = true; loading = false; run(); })
      .catch(function () { loading = false; stat.textContent = '索引載入失敗，請重新整理頁面。'; });
  }

  function yearLabel(y) { return y === 'q' ? '前史' : y === 'h' ? '後記' : y ? y + ' 年' : ''; }
  function yearHref(y) { return y === 'q' ? 'years/qianshi.html' : y === 'h' ? 'years/houji.html' : 'years/' + y + '.html'; }

  function search() {
    var out = [];
    var byYear = scope === 'year';
    vols.forEach(function (v, vi) {
      v.e.forEach(function (e, ei) {
        if (byYear && !e[1]) return;
        var hay = byYear ? [e[2], e.f2] : [e[2], e[3]];
        var ok = rx.every(function (t) { return has(t, hay[0]) || has(t, hay[1]); });
        if (ok) out.push([vi, ei]);
      });
    });
    if (byYear) {
      var key = function (y) { return y === 'q' ? 0 : y === 'h' ? 999 : y; };
      out = out.map(function (h, i) { return [h, i]; })
        .sort(function (a, b) { return key(vols[a[0][0]].e[a[0][1]][1]) - key(vols[b[0][0]].e[b[0][1]][1]) || a[1] - b[1]; })
        .map(function (x) { return x[0]; });
    }
    return out;
  }

  // 在 raw 中找首個命中，截取上下文並高亮所有詞
  function snippet(raw) {
    var pos = -1;
    rx.forEach(function (t) { t.lastIndex = 0; var m = t.exec(raw); if (m && (pos < 0 || m.index < pos)) pos = m.index; });
    if (pos < 0) return null;
    var a = Math.max(0, pos - CTX), b = Math.min(raw.length, pos + 80);
    if (a > 0 && /[\uDC00-\uDFFF]/.test(raw.charAt(a))) a--;
    var marks = [];
    rx.forEach(function (t) {
      t.lastIndex = a; var m;
      while ((m = t.exec(raw)) && m.index < b) { marks.push([m.index, m.index + m[0].length]); if (!m[0].length) t.lastIndex++; }
    });
    marks.sort(function (x, y) { return x[0] - y[0]; });
    var html = '', cur = a;
    marks.forEach(function (m) {
      if (m[0] < cur) { if (m[1] > cur) { html += '<mark>' + esc(raw.slice(cur, m[1])) + '</mark>'; cur = m[1]; } return; }
      html += esc(raw.slice(cur, m[0])) + '<mark>' + esc(raw.slice(m[0], m[1])) + '</mark>'; cur = m[1];
    });
    html += esc(raw.slice(cur, b));
    return (a > 0 ? '…' : '') + html + (b < raw.length ? '…' : '');
  }

  // 整段高亮（用於短字串，如傳主名）
  function hl(raw) {
    var marks = [];
    rx.forEach(function (t) {
      t.lastIndex = 0; var m;
      while ((m = t.exec(raw))) { marks.push([m.index, m.index + m[0].length]); if (!m[0].length) t.lastIndex++; }
    });
    marks.sort(function (x, y) { return x[0] - y[0]; });
    var html = '', cur = 0;
    marks.forEach(function (m) {
      if (m[1] <= cur) return;
      var a = Math.max(m[0], cur);
      html += esc(raw.slice(cur, a)) + '<mark>' + esc(raw.slice(a, m[1])) + '</mark>'; cur = m[1];
    });
    return html + esc(raw.slice(cur));
  }

  function render(from) {
    var frag = document.createDocumentFragment();
    var end = Math.min(hits.length, from + PAGE);
    for (var k = from; k < end; k++) {
      var vi = hits[k][0], v = vols[vi], e = v.e[hits[k][1]], li = document.createElement('li');
      var inText = rx.some(function (t) { return has(t, e[2]); });
      var s, zhu = '';
      if (scope === 'year') {
        s = (inText ? snippet(e[2]) : null);
        if (!s) { s = esc(e[2].slice(0, 70)) + (e[2].length > 70 ? '…' : ''); }
      } else {
        s = inText ? snippet(e[2]) : null;
        if (!s) { s = snippet(e[3]); zhu = '<span class="zhu">注</span>'; }
      }
      var href, meta;
      if (scope === 'year') {
        href = yearHref(e[1]) + '#' + e[0];
        meta = '<span>' + yearLabel(e[1]) + '</span>' + (e[4] ? '<span class="who">' + hl(e[4]) + '</span>' : '') + '<span class="pz">' + esc(v.label + '・' + v.pians[e[5]]) + '</span>';
      } else {
        href = 'juan/' + v.vol + '.html#' + e[0];
        meta = '<span>' + esc(v.label + '・' + v.pians[e[5]]) + '</span>' + (e[1] ? '<span class="pz">' + yearLabel(e[1]) + '</span>' : '');
      }
      li.innerHTML = '<a href="' + href + '"><div class="rm">' + meta + '</div><div class="rs">' + zhu + (s || '') + '</div></a>';
      frag.appendChild(li);
    }
    list.appendChild(frag);
    shown = end;
    more.hidden = shown >= hits.length;
    more.textContent = '顯示更多（尚餘 ' + (hits.length - shown) + ' 條）';
  }

  function run() {
    var q = inp.value.trim();
    scope = form.elements.scope.value;
    try { history.replaceState(null, '', q ? '?q=' + encodeURIComponent(q) + '&m=' + scope : location.pathname); } catch (e) {}
    list.innerHTML = ''; more.hidden = true; shown = 0; hits = [];
    terms = q.split(/\s+/).filter(Boolean); rx = terms.map(toRx);
    if (!terms.length) { stat.textContent = loaded ? '' : ''; return; }
    if (!loaded) { load(); return; }
    var t0 = performance.now();
    hits = search();
    stat.textContent = hits.length ? '共 ' + hits.length + ' 條' + (hits.length > PAGE ? '，先顯示前 ' + PAGE + ' 條' : '') : '沒有找到相符的內容。';
    render(0);
  }

  function schedule() { clearTimeout(timer); timer = setTimeout(function () { if (!composing) run(); }, 150); }
  inp.addEventListener('input', schedule);
  inp.addEventListener('focus', load);
  inp.addEventListener('compositionstart', function () { composing = true; });
  inp.addEventListener('compositionend', function () { composing = false; schedule(); });
  form.addEventListener('change', run);
  more.addEventListener('click', function () { render(shown); });

  var qs = new URLSearchParams(location.search);
  if (qs.get('m') === 'year') form.elements.scope.value = 'year';
  if (qs.get('q')) { inp.value = qs.get('q'); }
  load();
  if (!qs.get('q')) inp.focus();
})();
