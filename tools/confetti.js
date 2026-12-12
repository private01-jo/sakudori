/* 正解の紙吹雪（3アプリ共通。tools/confetti.js を tools/stamp_site.py が各アプリの CONFETTI マーカーの間に書き込む。アプリ側は直接編集しない）
   - 練習モードで正解したときだけ、解説欄の「○ 正解！」（判定の見出し .verdict）の中央からクラッカーのように左右均等に弾けて、約1秒で消える
   - 「○ 正解！」が画面に全部見えてから弾ける（回答後に解説へスクロールしている途中、画面の外で弾けて見えない、ということがないように）。
     3秒たっても見えなければ出さない
   - canvas はページ上の位置（position:absolute）に置くので、スクロール中も「○ 正解！」の文字と一緒に動く
   - 発射点が画面の端に近い（スマホでは「○ 正解！」が左寄り）ときは、左右とも同じだけ横の広がりを縮め、片側だけ画面の外へ消えないようにする
   - 小さな canvas（幅は最大420px・画面幅まで、高さ320px）だけに描く。画面全体は覆わず、pointer-events:none でタップも邪魔しない
   - 連続で正解したら前の演出を止めて描き直す（canvas は常に1枚・粒は36個まで）。画面を切り替えると止まる（render・home が stop を呼ぶ）
   - prefers-reduced-motion がオンなら何もしない。音は出さない。外部ライブラリなし */
const Confetti=(()=>{
  const COLORS=['#e8554d','#1b2a4a','#d9a53c','#f4f2ec'];/* 朱・紺・金・生成り */
  const N=36,DUR=1000,H=320,OY=180;/* OY：canvas の上端から発射点までの高さ（上に弾けて重力で落ちる分の余白） */
  let cv=null,raf=0,io=null,wait=0;
  const reduced=()=>window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches;
  function stop(){if(io){io.disconnect();io=null}clearTimeout(wait);if(raf)cancelAnimationFrame(raf);raf=0;if(cv){cv.remove();cv=null}}
  function burst(anchor){
    stop();
    if(!anchor||reduced())return;
    /* 「○ 正解！」が画面に全部見えたら弾ける */
    if('IntersectionObserver' in window){
      io=new IntersectionObserver(es=>{if(es.some(e=>e.intersectionRatio>=0.99)){io.disconnect();io=null;clearTimeout(wait);start(anchor)}},{threshold:[0.99]});
      io.observe(anchor);
      wait=setTimeout(()=>{if(io){io.disconnect();io=null}},3000);
    }else start(anchor);
  }
  function start(anchor){
    if(!anchor.isConnected)return;
    const dpr=Math.min(window.devicePixelRatio||1,2);
    /* 要素の箱ではなく、文字そのものの範囲を測る（.verdict は横幅いっぱいのブロックなので、箱の中央は文字の中央ではない） */
    const rg=document.createRange();rg.selectNodeContents(anchor);const r=rg.getBoundingClientRect();
    const vw=document.documentElement.clientWidth,W=Math.min(420,vw);/* 横にはみ出して横スクロールを出さない */
    /* 発射点：「○ 正解！」の文字の中央 */
    const cx=r.left+r.width/2,cy=r.top+r.height/2;
    const left=Math.round(Math.max(0,Math.min(cx-W/2,vw-W))),top=Math.round(cy-OY);
    cv=document.createElement('canvas');
    cv.width=W*dpr;cv.height=H*dpr;cv.setAttribute('aria-hidden','true');
    /* ページ上の位置に置く（スクロールしても文字と一緒に動く） */
    cv.style.cssText=`position:absolute;left:${left+scrollX}px;top:${top+scrollY}px;width:${W}px;height:${H}px;pointer-events:none;z-index:50`;
    document.body.appendChild(cv);
    const ctx=cv.getContext('2d');ctx.scale(dpr,dpr);
    const sx=cx-left,sy=OY,ps=[];
    /* 左右均等に見せる：発射点から画面の端までが近い側に合わせて、左右とも同じだけ横の広がりを縮める（横に最大約220px飛ぶ） */
    const room=Math.min(cx,vw-cx)-6,fx=Math.max(0.25,Math.min(1,room/220));
    for(let i=0;i<N;i++){
      /* 左右均等：上向き±75°の扇を左右交互に同じ数ずつ、少しだけ揺らして配る */
      const k=Math.floor(i/2)/(N/2-1),side=i%2?1:-1;
      const a=(-90+side*(8+k*67)+(Math.random()*8-4))*Math.PI/180,v=240+Math.random()*240;/* px/秒 */
      ps.push({x:sx,y:sy,vx:Math.cos(a)*v*fx,vy:Math.sin(a)*v,w:5+Math.random()*4,h:3+Math.random()*3,
        rot:Math.random()*Math.PI,vr:(Math.random()-.5)*14,c:COLORS[i%COLORS.length],ph:Math.random()*6});
    }
    let t0=0,prev=0;
    const step=ts=>{
      if(!cv)return;
      if(!t0){t0=ts;prev=ts}
      const t=ts-t0,dt=Math.min((ts-prev)/1000,0.05);prev=ts;
      if(t>=DUR){stop();return}
      ctx.clearRect(0,0,W,H);
      const fade=t>DUR*0.6?1-(t-DUR*0.6)/(DUR*0.4):1;
      for(const p of ps){
        p.vy+=900*dt;p.vx*=1-1.8*dt;p.vy*=1-1.2*dt;/* 重力と空気抵抗 */
        p.x+=p.vx*dt;p.y+=p.vy*dt;p.rot+=p.vr*dt;
        ctx.save();ctx.globalAlpha=fade;ctx.translate(p.x,p.y);ctx.rotate(p.rot);
        ctx.scale(1,Math.abs(Math.cos(p.ph+t/90)));/* ひらひら */
        ctx.fillStyle=p.c;ctx.fillRect(-p.w/2,-p.h/2,p.w,p.h);
        if(p.c==='#f4f2ec'){ctx.strokeStyle='rgba(27,42,74,.35)';ctx.lineWidth=.6;ctx.strokeRect(-p.w/2,-p.h/2,p.w,p.h)}/* 生成りは白地で見えるよう細い縁 */
        ctx.restore();
      }
      raf=requestAnimationFrame(step);
    };
    raf=requestAnimationFrame(step);
  }
  return {burst,stop};
})();
