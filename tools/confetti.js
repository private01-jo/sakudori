/* 正解の紙吹雪（3アプリ共通。tools/confetti.js を tools/stamp_site.py が各アプリの CONFETTI マーカーの間に書き込む。アプリ側は直接編集しない）
   - 練習モードで正解したときだけ、見えている画面の中央（左右も上下も。スクロール位置や、どの選択肢を選んだかに関係なく同じ位置）から
     クラッカーのように左右均等に弾けて、約1秒で消える
   - 画面中央の小さな canvas（幅は最大420px・画面幅まで、高さ320px）に描く。position:fixed なので、正解後に解説へスクロールしても
     画面の中央に出たまま。画面全体は覆わず、pointer-events:none でタップも邪魔しない
   - 連続で正解したら前の演出を止めて描き直す（canvas は常に1枚・粒は36個まで）
   - prefers-reduced-motion がオンなら何もしない。音は出さない。外部ライブラリなし */
const Confetti=(()=>{
  const COLORS=['#e8554d','#1b2a4a','#d9a53c','#f4f2ec'];/* 朱・紺・金・生成り */
  const N=36,DUR=1000,H=320,OY=180;/* OY：canvas の上端から発射点までの高さ（上に弾けて重力で落ちる分の余白） */
  let cv=null,raf=0;
  const reduced=()=>window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches;
  function stop(){if(raf)cancelAnimationFrame(raf);raf=0;if(cv){cv.remove();cv=null}}
  function burst(){
    if(reduced())return;
    stop();
    const dpr=Math.min(window.devicePixelRatio||1,2);
    const vw=document.documentElement.clientWidth,vh=window.innerHeight,W=Math.min(420,vw);/* 横にはみ出して横スクロールを出さない */
    /* 発射点：見えている画面の真ん中 */
    const left=Math.round((vw-W)/2),top=Math.round(vh/2-OY);
    cv=document.createElement('canvas');
    cv.width=W*dpr;cv.height=H*dpr;cv.setAttribute('aria-hidden','true');
    cv.style.cssText=`position:fixed;left:${left}px;top:${top}px;width:${W}px;height:${H}px;pointer-events:none;z-index:50`;
    document.body.appendChild(cv);
    const ctx=cv.getContext('2d');ctx.scale(dpr,dpr);
    const sx=W/2,sy=OY,ps=[];
    for(let i=0;i<N;i++){
      /* 左右均等：上向き±75°の扇を左右交互に同じ数ずつ、少しだけ揺らして配る */
      const k=Math.floor(i/2)/(N/2-1),side=i%2?1:-1;
      const a=(-90+side*(8+k*67)+(Math.random()*8-4))*Math.PI/180,v=240+Math.random()*240;/* px/秒 */
      ps.push({x:sx,y:sy,vx:Math.cos(a)*v,vy:Math.sin(a)*v,w:5+Math.random()*4,h:3+Math.random()*3,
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
