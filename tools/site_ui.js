/* 全ページ共通の部品（原本。stamp_site.py が各ページの <!--UI_JS--> に書き込む。ページ側は直接編集しない）
   - <details> の開閉を、高さがなめらかに伸び縮みし中身がふわっと現れる動きにする（約0.28秒）。
     JavaScriptが動かなければ、ブラウザ標準の開閉のまま。prefers-reduced-motion なら動きなしで開閉する
   - SiteUI.slide(el, open, done)：hidden 属性で隠す部品を、同じ動きで開閉する（トップの「資格を知る」で使う）。
     done は開閉の動きが終わったら呼ぶ（動きなし・すでにその状態のときはすぐ呼ぶ。途中で別の開閉に切り替わったら呼ばない）
   - 画面上部へ戻るボタン：1画面分スクロールしたら右下に出し、上のほうに戻ると消す。
     アプリの問題画面（選択肢 #opts があるとき）は、回答ボタンと重ならないよう出さない
   - 共有ボタン（.share-btn。あとから innerHTML で入れたボタンにも効くよう document で受ける）：
     スマホ（タッチ端末）で navigator.share があれば OS の共有画面。それ以外（主にPC）は「リンクをコピー」「LINEで送る」「Xでポスト」のメニュー。
     SNSの公式ボタンやスクリプトは読み込まず、共有用のURLへのリンクだけ（押すまで外部には何も送らない）。
     共有するURLは data-share-url、なければ canonical。文は data-share-text、なければ document.title */
const SiteUI = (() => {
  const DUR = 280, EASE = 'cubic-bezier(.2,.7,.2,1)';
  const reduced = () => window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  const fadeIn = (els) => els.forEach(c => c.animate && c.animate(
    [{ opacity: 0, transform: 'translateY(-4px)' }, { opacity: 1, transform: 'none' }],
    { duration: DUR, easing: EASE, delay: 40, fill: 'backwards' }));

  function animateHeight(el, from, to, done) {
    if (el._anim) el._anim.cancel();
    el.style.overflow = 'hidden';
    const a = el.animate({ height: [from + 'px', to + 'px'] }, { duration: DUR, easing: EASE });
    el._anim = a;
    a.onfinish = () => { el._anim = null; el.style.overflow = ''; done && done(); };
    a.oncancel = () => { el._anim = null; el.style.overflow = ''; };
  }

  function initDetails(d) {
    const sum = d.querySelector(':scope > summary');
    if (!sum || d._ui) return;
    d._ui = true;
    sum.addEventListener('click', (e) => {
      if (reduced() || !d.animate) return; // 標準の開閉
      e.preventDefault();
      const closing = d.open && !d.classList.contains('is-closing');
      const from = d.getBoundingClientRect().height;
      // 開いた後・閉じた後の高さを、描画せずに測る
      const wasOpen = d.open;
      d.open = !closing;
      d.classList.remove('is-closing');
      const to = d.getBoundingClientRect().height;
      d.open = wasOpen || !closing;
      if (closing) {
        d.classList.add('is-closing');
        animateHeight(d, from, to, () => { d.open = false; d.classList.remove('is-closing'); });
      } else {
        d.open = true;
        fadeIn([...d.children].filter(c => c !== sum));
        animateHeight(d, from, to);
      }
    });
  }

  // hidden（または hidden="until-found"）で隠す部品の開閉
  function slide(el, open, done) {
    const isOpen = !el.hasAttribute('hidden') && !el.classList.contains('is-closing');
    if (open === isOpen) { done && done(); return; }
    if (reduced() || !el.animate) {
      if (open) el.removeAttribute('hidden'); else el.setAttribute('hidden', 'until-found');
      done && done();
      return;
    }
    const from = el.hasAttribute('hidden') ? 0 : el.getBoundingClientRect().height;
    if (open) {
      el.classList.remove('is-closing');
      el.removeAttribute('hidden');
      el.style.height = '';
      const to = el.getBoundingClientRect().height;
      fadeIn([...el.children]);
      animateHeight(el, from, to, done);
    } else {
      el.classList.add('is-closing');
      animateHeight(el, from, 0, () => { el.classList.remove('is-closing'); el.setAttribute('hidden', 'until-found'); done && done(); });
    }
  }

  function initToTop() {
    const btn = document.querySelector('.to-top');
    if (!btn) return;
    let shown = false, ticking = false;
    const update = () => {
      ticking = false;
      const y = window.scrollY, h = window.innerHeight;
      const quiz = document.getElementById('opts');
      // 1画面分で出し、半画面より上で消す（境目でちらつかないように差をつける）
      const want = !quiz && (shown ? y > h * 0.5 : y > h);
      if (want !== shown) { shown = want; btn.classList.toggle('show', shown); }
    };
    window.addEventListener('scroll', () => { if (!ticking) { ticking = true; requestAnimationFrame(update); } }, { passive: true });
    window.addEventListener('resize', update);
    btn.addEventListener('click', () => {
      window.scrollTo({ top: 0, behavior: reduced() ? 'auto' : 'smooth' });
      const h1 = document.querySelector('h1');
      if (h1) { if (!h1.hasAttribute('tabindex')) h1.setAttribute('tabindex', '-1'); h1.focus({ preventScroll: true }); }
    });
    update();
  }

  function shareData(btn) {
    const canon = document.querySelector('link[rel="canonical"]');
    const url = btn.dataset.shareUrl || (canon && canon.href) || location.href.split('#')[0];
    return { url, text: btn.dataset.shareText || document.title };
  }
  function copyText(t) {
    if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(t);
    return new Promise((res, rej) => {
      const ta = document.createElement('textarea');
      ta.value = t; ta.setAttribute('readonly', ''); ta.style.cssText = 'position:fixed;top:-1000px;opacity:0';
      document.body.appendChild(ta); ta.select();
      try { document.execCommand('copy') ? res() : rej(); } catch (e) { rej(e); } finally { ta.remove(); }
    });
  }
  function closeMenus(except) {
    document.querySelectorAll('.share-menu:not([hidden])').forEach(m => {
      if (m === except) return;
      m.hidden = true;
      const b = m.parentNode.querySelector('.share-btn');
      if (b) b.setAttribute('aria-expanded', 'false');
    });
  }
  function openMenu(btn) {
    const box = btn.closest('.share') || btn.parentNode;
    let m = box.querySelector('.share-menu');
    if (!m) {
      m = document.createElement('div');
      m.className = 'share-menu'; m.hidden = true;
      m.id = 'share-menu-' + Math.random().toString(36).slice(2, 8);
      box.appendChild(m);
      btn.setAttribute('aria-controls', m.id);
    }
    if (!m.hidden) { closeMenus(); return; }
    const d = shareData(btn), enc = encodeURIComponent;
    // 文（点数など）は押したときに読み、リンクはそのとき作る
    m.innerHTML =
      '<button type="button" class="sm-copy"><span class="sm-ic" aria-hidden="true"></span><span class="sm-t">リンクをコピー</span></button>' +
      '<a class="sm-a" href="https://social-plugins.line.me/lineit/share?url=' + enc(d.url) + '&text=' + enc(d.text) + '" target="_blank" rel="noopener noreferrer"><span class="sm-line" aria-hidden="true">L</span>LINEで送る</a>' +
      '<a class="sm-a" href="https://x.com/intent/tweet?text=' + enc(d.text) + '&url=' + enc(d.url) + '" target="_blank" rel="noopener noreferrer"><span class="sm-x" aria-hidden="true">X</span>Xでポスト</a>' +
      '<span class="sm-live" role="status" aria-live="polite" style="position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)"></span>';
    m.querySelector('.sm-copy').addEventListener('click', () => {
      const t = m.querySelector('.sm-t'), live = m.querySelector('.sm-live');
      copyText(d.url).then(() => {
        t.textContent = 'コピーしました'; t.parentNode.classList.add('sm-done'); live.textContent = 'リンクをコピーしました';
        setTimeout(() => { t.textContent = 'リンクをコピー'; t.parentNode.classList.remove('sm-done'); live.textContent = ''; }, 1600);
      }, () => { t.textContent = 'コピーできませんでした'; setTimeout(() => { t.textContent = 'リンクをコピー'; }, 1600); });
    });
    m.querySelectorAll('.sm-a').forEach(a => a.addEventListener('click', () => setTimeout(() => closeMenus(), 0)));
    closeMenus(m);
    m.hidden = false;
    btn.setAttribute('aria-expanded', 'true');
  }
  function initShare() {
    const touch = window.matchMedia && matchMedia('(hover: none) and (pointer: coarse)').matches;
    document.addEventListener('click', (e) => {
      const btn = e.target.closest && e.target.closest('.share-btn');
      if (!btn) {
        if (!(e.target.closest && e.target.closest('.share-menu'))) closeMenus();
        return;
      }
      e.preventDefault();
      if (touch && navigator.share) {
        const d = shareData(btn);
        navigator.share({ title: document.title, text: d.text, url: d.url }).catch((err) => { if (!err || err.name !== 'AbortError') openMenu(btn); });
      } else {
        openMenu(btn);
      }
    });
    document.addEventListener('keydown', (e) => {
      if (e.key !== 'Escape') return;
      const open = document.querySelector('.share-menu:not([hidden])');
      if (!open) return;
      const b = open.parentNode.querySelector('.share-btn');
      closeMenus(); if (b) b.focus();
    });
  }

  document.querySelectorAll('details').forEach(initDetails);
  initToTop();
  initShare();
  return { slide, reduced, initDetails };
})();
