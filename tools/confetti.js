/* 正解の紙吹雪（3アプリ共通。tools/confetti.js を tools/stamp_site.py が各アプリの CONFETTI マーカーの間に書き込む。アプリ側は直接編集しない）
   - 練習モードで正解したときだけ、選んだ選択肢のあたりからクラッカーのように弾けて、約1秒で消える
   - 選択肢のまわりだけの小さな canvas に描く（画面全体は覆わない。pointer-events:none でタップも邪魔しない）
   - canvas はページ上の位置に置く（正解後に解説へスクロールしても、紙吹雪は選択肢のところに残り、解説の上には重ならない）
   - 連続で正解したら前の演出を止めて描き直す（canvas は常に1枚・粒は36個まで）
   - prefers-reduced-motion がオンなら何もしない。音は出さない。外部ライブラリなし */
const Confetti=(()=>{
  const COLORS=['#e8554d','#1b2a4a','#d9a53c','#f4f2ec'];/* 朱・紺・金・生成り */
  const N=36,DUR=1000,H=260;
  let cv=null,raf=0;
  const reduced=()=>window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches;
  function stop(){if(raf)cancelAnimationFrame(raf);raf=0;if(cv){cv.remove();cv=null}}
  function burst(el){
    if(!el||reduced())return;
    stop();
    const r=el.getBoundingClientRect(),dpr=Math.min(window.devicePixelRatio||1,2);
    const vw=document.documentElement.clientWidth,W=Math.min(320,vw);/* 横にはみ出して横スクロールを出さない */
    /* 発射点：選択肢の右寄り・上端のあたり（選択肢の文字に重ねすぎない） */
    const ox=Math.min(r.right-40,r.left+r.width*0.75),oy=r.top+8;
    const left=Math.round(Math.max(0,Math.min(ox-W/2,vw-W))),top=Math.round(oy-H+40);
    cv=document.createElement('canvas');
    cv.width=W*dpr;cv.height=H*dpr;cv.setAttribute('aria-hidden','true');
    cv.style.cssText=`position:absolute;left:${left+scrollX}px;top:${top+scrollY}px;width:${W}px;height:${H}px;pointer-events:none;z-index:50`;
    document.body.appendChild(cv);
    const ctx=cv.getContext('2d');ctx.scale(dpr,dpr);
    const sx=ox-left,sy=oy-top,ps=[];
    for(let i=0;i<N;i++){
      const a=(-90+(Math.random()*120-60))*Math.PI/180,v=260+Math.random()*260;/* 上向き±60°、px/秒 */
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
