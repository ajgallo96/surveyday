/* Founder details: fill in to show a photo and first name. Never name, picture or link a facility here. */
const FOUNDER={name:"",photo:"",since:"2014"}; /* since: the year the founder started filing CEMPs (confirmed: 2014). Name and photo stay empty by the founder's choice. */
SD.founder=FOUNDER; /* the floating "Run a free snapshot" shows the photo too, once there is one */
/* Administrator quotes: the section stays hidden until at least one is added, e.g. {q:"…",who:"Administrator, 6-bed ALF, Broward County"} */
const QUOTES=[];

const $id=x=>document.getElementById(x);
/* years of filing CEMPs, counted from the year they started, so it stays right every year */
if(/^\d{4}$/.test(FOUNDER.since)&&$id("sinceStat")){const y=new Date().getFullYear()-+FOUNDER.since;$id("sinceYr").textContent=y;$id("sinceYr").dataset.count=y;$id("sinceStat").hidden=false}
if($id("find"))SD.find($id("find"));
if(FOUNDER.photo&&$id("portrait"))document.getElementById("portrait").innerHTML=`<img src="${SD.esc(FOUNDER.photo)}" alt="${SD.esc(FOUNDER.name||"Founder of Surveyday")}">`;
if(FOUNDER.name&&$id("who"))document.getElementById("who").innerHTML=`<b>${SD.esc(FOUNDER.name)}, founder of Surveyday</b>, assisted living owner and administrator in Florida`;
if(QUOTES.length&&$id("voices")){document.getElementById("voiceList").innerHTML=QUOTES.map(x=>`<figure><blockquote>“${SD.esc(x.q)}”</blockquote><figcaption>${SD.esc(x.who)}</figcaption></figure>`).join("");document.getElementById("voices").hidden=false}
document.addEventListener("click",e=>{if(e.target.closest("[data-start-h]")&&$id("start")){e.preventDefault();document.getElementById("start").scrollIntoView({behavior:"smooth"});setTimeout(()=>document.getElementById("addr").focus({preventScroll:true}),400)}});

/* someone with a plan in progress can go straight back to it */
SD.me().then(j=>{if(!j||!j.user||!$id("resume"))return;const r=document.getElementById("resume"),fs=(j.facilities||[]).filter(f=>f.active);
  if(j.entitled){r.innerHTML=fs.length===1?`Welcome back. <a href="/cemp/?fac=${encodeURIComponent(fs[0].license)}">Continue the plan for ${SD.esc(fs[0].name)}</a>`:`Welcome back. <a href="/account/">Open your facilities</a>`;r.hidden=false}});

/* live founding spots */
SD.quote().then(q=>{const p=SD.priceCopy(q);if(!p)return;document.querySelectorAll("[data-spots]").forEach(x=>x.textContent=p.spots);document.querySelectorAll("[data-price-tag]").forEach(x=>x.textContent=SD.money(p.price)+"/year per facility");const m=$id("meter");if(!m)return;m.hidden=false;$id("meterTxt").textContent=p.spots;if(!p.live){m.querySelector(".bar").hidden=true;return}
  requestAnimationFrame(()=>requestAnimationFrame(()=>{$id("meterBar").style.width=Math.max(4,100*p.left/p.limit)+"%"}))});

/* the example walkthrough: address → snapshot → documents, looping like a short video with a progress bar.
   Pause stops it; a step button jumps there. Reduced motion: still on the snapshot. */
(()=>{if(!document.querySelector(".scene"))return;const S=[...document.querySelectorAll(".scene")],B=[...document.querySelectorAll(".steps3 button")],L=[...document.querySelectorAll(".s-list li")],P=document.querySelector(".wplay"),bar=document.getElementById("wprog");
  const reduce=matchMedia("(prefers-reduced-motion: reduce)").matches,DUR=S.map(s=>+s.dataset.dur||4500);let i=-1,t=0,lt=[],paused=reduce;
  const prog=n=>{if(!bar)return;const done=DUR.slice(0,n).reduce((a,b)=>a+b,0),all=DUR.reduce((a,b)=>a+b,0);bar.style.transition="none";bar.style.width=(100*done/all)+"%";
    if(!paused){bar.offsetWidth;bar.style.transition=`width ${DUR[n]}ms linear`;bar.style.width=(100*(done+DUR[n])/all)+"%"}};
  const show=n=>{i=n;S.forEach((s,k)=>s.classList.toggle("on",k===n));B.forEach((b,k)=>b.setAttribute("aria-current",String(k===n)));lt.forEach(clearTimeout);lt=[];L.forEach(l=>l.classList.remove("ok"));
    if(n===2)L.forEach((l,k)=>lt.push(setTimeout(()=>l.classList.add("ok"),paused?0:350+k*420)));prog(n);chrome(n)};
  /* the builder chrome follows the scene: active step, and plan progress counting up */
  const pctEl=document.getElementById("bpct"),ring=document.querySelector(".bpct .ring"),pills=[...document.querySelectorAll(".bsteps span")];let cur=0;
  const chrome=n=>{const sc=S[n];if(!pctEl||!sc.dataset.pct)return;const to=+sc.dataset.pct,from=n===0?0:cur,st=+sc.dataset.st;
    pills.forEach((p,k)=>{p.classList.toggle("on",k===st);p.classList.toggle("done",k<st)});
    const t0=performance.now(),dur=paused?0:1400;const step=now=>{const f=dur?Math.min(1,(now-t0)/dur):1,v=Math.round(from+(to-from)*f);pctEl.textContent=v+"%";ring.style.setProperty("--p",v);if(f<1)requestAnimationFrame(step);else cur=to};requestAnimationFrame(step)};
  const loop=()=>{show((i+1)%S.length);t=setTimeout(loop,DUR[i])};
  const setPause=v=>{paused=v;if(P){P.setAttribute("aria-pressed",String(v));P.setAttribute("aria-label",v?"Play the walkthrough":"Pause the walkthrough")}clearTimeout(t);if(v){show(i<0?0:i)}else{t=setTimeout(loop,0);i=i<0?-1:i-1}};
  P&&P.addEventListener("click",()=>setPause(!paused));
  B.forEach((b,k)=>b.addEventListener("click",()=>{clearTimeout(t);show(k);if(!paused)t=setTimeout(loop,DUR[k])}));
  if(reduce){setPause(true);show(0);L.forEach(l=>l.classList.add("ok"))}else loop();
  document.addEventListener("visibilitychange",()=>{if(paused)return;clearTimeout(t);if(!document.hidden){i=i-1;t=setTimeout(loop,400)}})})();
/* tabs (layout option C): arrow keys move between them */
(()=>{const T=[...document.querySelectorAll('.tabs [role=tab]')];if(!T.length)return;
  const sel=t=>{T.forEach(x=>{const on=x===t;x.setAttribute("aria-selected",String(on));x.tabIndex=on?0:-1;document.getElementById(x.getAttribute("aria-controls")).hidden=!on})};
  T.forEach((t,i)=>{t.addEventListener("click",()=>sel(t));t.addEventListener("keydown",e=>{const d=e.key==="ArrowRight"?1:e.key==="ArrowLeft"?-1:0;if(d){e.preventDefault();const n=T[(i+d+T.length)%T.length];sel(n);n.focus()}})})})();
/* "Email me when it's ready" on the coming-soon tool pages */
document.querySelectorAll("form.notify").forEach(f=>{const inp=f.querySelector("input"),out=f.querySelector(".nmsg"),btn=f.querySelector("button");
  f.addEventListener("submit",async e=>{e.preventDefault();const em=inp.value.trim();out.className="nmsg";
    if(!/^\S+@\S+\.\S+$/.test(em)){out.className="nmsg err";out.textContent="Enter a valid email address, like you@example.com.";inp.focus();return}
    btn.disabled=true;try{await SD.api("/api/billing/",{action:"notify",email:em,tool:f.dataset.tool});out.className="nmsg ok";out.textContent="Thanks. We'll email you when it's ready.";f.reset()}
    catch(x){out.className="nmsg err";out.textContent=x.message}btn.disabled=false})});
/* county list: type to filter */
(()=>{const f=document.querySelector("[data-cfilter]");if(!f)return;const L=[...document.querySelectorAll("#clist li")];
  f.addEventListener("input",()=>{const q=f.value.trim().toLowerCase().replace(/\s*county$/,"");L.forEach(li=>li.hidden=!!q&&!li.dataset.n.includes(q))})})();
