/* 全ページ共通の部品（原本。stamp_site.py が各ページの <!--UI_JS--> に書き込む。ページ側は直接編集しない）
   - <details> の開閉を、高さがなめらかに伸び縮みし中身がふわっと現れる動きにする（約0.28秒）。
     JavaScriptが動かなければ、ブラウザ標準の開閉のまま。prefers-reduced-motion なら動きなしで開閉する
   - SiteUI.slide(el, open, done)：hidden 属性で隠す部品を、同じ動きで開閉する（トップの「資格を知る」で使う）。
     done は開閉の動きが終わったら呼ぶ（動きなし・すでにその状態のときはすぐ呼ぶ。途中で別の開閉に切り替わったら呼ばない）
   - 画面上部へ戻るボタン：1画面分スクロールしたら右下に出し、上のほうに戻ると消す。
     アプリの問題画面（選択肢 #opts があるとき）は、回答ボタンと重ならないよう出さない */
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

  document.querySelectorAll('details').forEach(initDetails);
  initToTop();
  return { slide, reduced, initDetails };
})();
