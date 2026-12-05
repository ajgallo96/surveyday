/* Surveyday site helpers: header and footer, the address search, the account API and prices. */
(function(){
const SD=window.SD={};
const esc=SD.esc=s=>String(s==null?"":s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
SD.money=c=>"$"+(c/100).toFixed(c%100?2:0);
const MARK='<svg viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="9" fill="#0b5a43"/><path d="M16 6.5l7.5 2.8v5.9c0 4.8-3.3 7.9-7.5 8.8-4.2-.9-7.5-4-7.5-8.8V9.3z" fill="none" stroke="#fff" stroke-width="2.2" stroke-linejoin="round"/><path d="M12.6 15.4l2.4 2.4 4.4-4.4" fill="none" stroke="#efb047" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>';
SD.MARK=MARK;

/* account API: same-site header, cookies */
SD.api=async(path,body)=>{const r=await fetch(path,{method:body?"POST":"GET",credentials:"same-origin",headers:body?{"content-type":"application/json","x-surveyday":"1"}:{},body:body?JSON.stringify(body):undefined});
  let j={};try{j=await r.json()}catch(e){}if(!r.ok){const e=new Error(j.error||"Something went wrong. Try again.");e.status=r.status;e.data=j;throw e}return j};
let MEP=null;SD.me=(fresh)=>{if(!MEP||fresh)MEP=SD.api("/api/billing/?view=me").catch(()=>({user:null,facilities:[]}));return MEP};
let QP=null;SD.quote=()=>{if(!QP)QP=SD.api("/api/billing/?view=quote").catch(()=>null);return QP};

/* header and footer */
const NAV=[["/how-it-works/","How it works"],["/pricing/","Pricing"],["/about/","About"]];
const IC={
  cemp:'<path d="M7 3h7l4 4v14H7z"/><path d="M14 3v4h4"/><path d="M12.5 10v6M9.5 13h6"/>',
  eecp:'<path d="M13 2L5 13h6l-1 9 8-11h-6z"/>',
  fire:'<path d="M12 21c-4 0-7-2.7-7-6.5 0-3 2-5 3.5-6.5.3 2 1.3 3 2.5 3.5C11 8 12 5 14.5 3c.5 3 4.5 5.5 4.5 11 0 3.8-3 7-7 7z"/>',
  gen:'<rect x="3" y="7" width="18" height="12" rx="2"/><path d="M7 7V5h4v2M9 11v4M7 13h4M15 12h3"/>',
  lic:'<rect x="3" y="5" width="18" height="14" rx="2"/><circle cx="9" cy="11" r="2.2"/><path d="M6 16c.6-1.6 1.7-2.4 3-2.4s2.4.8 3 2.4M14 10h4M14 13h3"/>'};
const ico=(k,s=20)=>`<svg width="${s}" height="${s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${IC[k]}</svg>`;
const SOL=[["/","cemp","Emergency plan (CEMP)","Your county-ready plan, every attachment and map, with a free facility snapshot to start",1],
  ["/eecp/","eecp","EECP","Generator power and cooling plan"],["/fire-plan/","fire","Fire safety plan","Ready for your fire authority's yearly approval"],
  ["/generator-checklists/","gen","Generator checklists","Weekly and monthly testing logs"],["/licensing/","lic","Licensing","Opening and renewing an assisted living license"]];
const here=h=>location.pathname===h?' aria-current="page"':"";
const CHEV='<svg class="chev" width="10" height="10" viewBox="0 0 10 10" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 3.5l3 3 3-3"/></svg>';
SD.chrome=()=>{
  const top=document.getElementById("top");
  if(top&&!top.dataset.done){top.dataset.done=1;top.className="top";
    const live=SOL.filter(x=>x[4]),soon=SOL.filter(x=>!x[4]);
    top.innerHTML=`<div class="util"><div class="wrap"><p><span class="dot" aria-hidden="true"></span>For Florida assisted living facilities, in all 67 counties</p>
        <p class="ur"><a href="#contact">Contact</a><a href="/account/" id="acctLink">Sign in</a></p></div></div>
      <div class="mainbar"><div class="wrap"><a class="mark" href="/" aria-label="Surveyday home">${MARK}<span>Surveyday</span></a>
      <nav class="main-nav" aria-label="Main"><div class="dd"><button type="button" class="ddb" aria-expanded="false" aria-controls="ddp">Solutions${CHEV}</button>
        <div class="ddp" id="ddp" hidden><div class="ddl">${live.map(([h,k,t,d])=>`<a href="${h}" class="feat"><span class="sic">${ico(k,24)}</span><b>${t}</b><span>${d}</span><em>Available now</em></a>`).join("")}</div>
          <div class="ddr"><p class="ddh">Coming soon, included in every plan</p>${soon.map(([h,k,t,d])=>`<a href="${h}"><span class="sic sm">${ico(k,18)}</span><span><b>${t}</b><span>${d}</span></span></a>`).join("")}</div></div></div>
        ${NAV.map(([h,t])=>`<a href="${h}"${here(h)}>${t}</a>`).join("")}</nav>
      <div class="acts"><a class="btn sm" href="/#start" data-start>Get a free snapshot</a>
      <button type="button" class="menu" aria-expanded="false" aria-controls="drawer" aria-label="Menu"><span></span><span></span></button></div></div></div>
      <nav class="drawer" id="drawer" aria-label="Menu" hidden><div class="wrap"><p class="dh">Solutions</p>${SOL.map(([h,k,t,d,l])=>`<a href="${h}" class="dsol"><span class="sic sm">${ico(k,18)}</span>${t}${l?"":' <span class="soon">Coming soon</span>'}</a>`).join("")}
        <p class="dh">Surveyday</p>${NAV.map(([h,t])=>`<a href="${h}">${t}</a>`).join("")}<a href="#contact">Contact</a><a href="/account/" id="acctLink2">Sign in</a>
        <a class="btn block" href="/#start" data-start>Get a free snapshot</a></div></nav>`;
    {const b=top.querySelector(".ddb"),pn=top.querySelector("#ddp"),dd=top.querySelector(".dd"),set=o=>{if(o&&pn.hidden)opened=Date.now();pn.hidden=!o;b.setAttribute("aria-expanded",String(o))};let t=0,opened=0;
     /* a click right after hover opened it keeps it open, instead of closing it again */
     b.addEventListener("click",e=>{e.stopPropagation();if(pn.hidden)set(true);else if(Date.now()-opened>450)set(false)});document.addEventListener("click",e=>{if(!e.target.closest(".dd"))set(false)});
     /* opens on hover with a mouse, closes when the pointer leaves for a moment */
     dd.addEventListener("pointerenter",e=>{if(e.pointerType==="mouse"){clearTimeout(t);set(true)}});dd.addEventListener("pointerleave",e=>{if(e.pointerType==="mouse")t=setTimeout(()=>set(false),180)});
     document.addEventListener("keydown",e=>{if(e.key==="Escape"&&!pn.hidden){set(false);b.focus()}})}
    const m=top.querySelector(".menu"),dr=top.querySelector("#drawer");
    m.addEventListener("click",()=>{const o=dr.hidden;dr.hidden=!o;m.setAttribute("aria-expanded",String(o));document.body.classList.toggle("noscroll",o)});
    dr.addEventListener("click",e=>{if(e.target.closest("a")){dr.hidden=true;m.setAttribute("aria-expanded","false");document.body.classList.remove("noscroll")}});
    /* floating header: after ~80px of scroll it gets a soft shadow and compacts (a sentinel, not a scroll listener) */
    {const sn=document.createElement("div");sn.className="hsent";sn.setAttribute("aria-hidden","true");document.body.prepend(sn);
     if("IntersectionObserver" in window)new IntersectionObserver(([e])=>{const past=!e.isIntersecting&&e.boundingClientRect.top<0;top.classList.toggle("s",past);top.classList.toggle("c",past&&SD.motion)}).observe(sn)}
    top.addEventListener("click",e=>{const a=e.target.closest("[data-start]");const inp=document.getElementById("addr");if(a&&inp&&document.getElementById("start")){e.preventDefault();document.getElementById("start").scrollIntoView({behavior:"smooth",block:"center"});setTimeout(()=>inp.focus({preventScroll:true}),350)}});
    SD.me().then(j=>{if(j&&j.user)for(const id of ["acctLink","acctLink2"]){const a=document.getElementById(id);if(a)a.textContent="My account"}});
  }
  const ft=document.getElementById("foot");
  if(ft&&!ft.dataset.done){ft.dataset.done=1;ft.className="foot";const y=new Date().getFullYear();
    ft.innerHTML=`<div class="wrap"><div class="fgrid">
      <div><a class="mark" href="/">${MARK}Surveyday</a><p>Emergency plans for Florida assisted living, written from your address and checked against your county's requirements.</p></div>
      <div><h2 class="fh">Product</h2><ul><li><a href="/">Emergency plan (CEMP)</a></li><li><a href="/#start">Free facility snapshot</a></li><li><a href="/counties/">Requirements by county</a></li><li><a href="/how-it-works/">How it works</a></li><li><a href="/pricing/">Pricing</a></li><li><a href="/account/">My account</a></li></ul></div>
      <div><h2 class="fh">Company</h2><ul><li><a href="/about/">About</a></li><li><a href="/pricing/#faq">FAQ</a></li><li><a href="#contact">Contact</a></li></ul></div>
      <div><h2 class="fh">Legal</h2><ul><li><a href="/privacy/">Privacy statement</a></li><li><a href="/terms/">Terms of use</a></li></ul></div></div>
      <form class="fcontact" id="contact" novalidate aria-labelledby="fcH"><div><h2 class="fh" id="fcH">Questions? Write to us</h2><p>The founder answers every message by email. Please leave out resident names and health information.</p></div>
        <div class="fcf"><label class="sr" for="fcName">Your name</label><input class="inp" id="fcName" name="name" autocomplete="name" placeholder="Your name">
        <label class="sr" for="fcEmail">Email</label><input class="inp" id="fcEmail" name="email" type="email" autocomplete="email" placeholder="Email">
        <label class="sr" for="fcMsg">Your question</label><textarea class="inp" id="fcMsg" name="message" rows="2" placeholder="Your question"></textarea>
        <input class="hp" type="text" name="_honey" tabindex="-1" autocomplete="off" aria-hidden="true"><button class="btn" type="submit">Send</button><p class="fcm" role="status" aria-live="polite"></p></div></form>
      <div class="legal"><p class="ind">Independent company, not affiliated with AHCA or any county emergency management office.</p>
      <p>Approval is decided by your county's reviewers. Surveyday helps you meet the published requirements; you review, adopt and carry out your plan. © ${y} Surveyday.</p></div></div>`;
    SD.contactForm(ft.querySelector("#contact"),ft.querySelector(".fcm"));
    /* the test copy says so, with the build it runs */
    SD.quote().then(q=>{if(q&&q.site&&q.site!=="live"){const b=document.createElement("p");b.className="buildline";b.textContent=`${q.site==="test"?"Test copy, not the live site":"Local build"} · build ${q.build} · checkout is in test mode, no charge`;ft.querySelector(".legal").appendChild(b)}})}
};

/* the address search: Esri suggestions limited to Florida; picking one opens the free snapshot */
SD.find=(form,{go}={})=>{
  const inp=form.querySelector("input"),box=form.parentNode.querySelector(".ac"),err=form.parentNode.querySelector(".err");let items=[],idx=-1,t=0;const cache={};
  go=go||((text,key)=>{location.href="/snapshot/?addr="+encodeURIComponent(text)+(key?"&mk="+encodeURIComponent(key):"")});
  const tidy=s=>s.replace(/,\s*USA$/,"").replace(/,\s*FL,\s*(\d{5})/,", FL $1");
  const close=()=>{box.hidden=true;inp.setAttribute("aria-expanded","false");idx=-1;inp.removeAttribute("aria-activedescendant")};
  const show=()=>{if(!items.length)return close();box.innerHTML=items.map((x,i)=>{const [a,...r]=tidy(x.text).split(", ");return `<li role="option" id="o${i}" data-i="${i}" aria-selected="${i===idx}"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M12 21s-7-6.3-7-11a7 7 0 0 1 14 0c0 4.7-7 11-7 11z"/><circle cx="12" cy="10" r="2.5"/></svg><span><b>${esc(a)}</b> ${esc(r.join(", "))}</span></li>`}).join("")+'<li class="foot" aria-hidden="true">Florida addresses</li>';
    box.hidden=false;inp.setAttribute("aria-expanded","true");idx>=0?inp.setAttribute("aria-activedescendant","o"+idx):inp.removeAttribute("aria-activedescendant")};
  const query=async()=>{const q=inp.value.trim();if(q.length<3){close();return}
    try{const j=cache[q]||(cache[q]=await fetch("https://geocode.arcgis.com/arcgis/rest/services/World/GeocodeServer/suggest?f=json&maxSuggestions=6&countryCode=USA&category=Address,Postal,Subaddress&searchExtent=-87.7,24.3,-79.8,31.1&text="+encodeURIComponent(q)).then(r=>r.json()));
      if(inp.value.trim()!==q)return;items=(j.suggestions||[]).filter(x=>!x.isCollection&&/,\s*(FL|Florida)\b/i.test(x.text));idx=-1;show()}catch(e){close()}};
  inp.addEventListener("input",()=>{if(err)err.textContent="";clearTimeout(t);t=setTimeout(query,160)});
  inp.addEventListener("keydown",e=>{if(box.hidden)return;if(e.key==="ArrowDown"||e.key==="ArrowUp"){e.preventDefault();idx=(idx+(e.key==="ArrowDown"?1:-1)+items.length)%items.length;show()}else if(e.key==="Escape")close()});
  inp.addEventListener("blur",()=>setTimeout(close,150));
  box.addEventListener("mousedown",e=>{const li=e.target.closest("li[data-i]");if(li){e.preventDefault();const x=items[+li.dataset.i];inp.value=tidy(x.text);close();go(tidy(x.text),x.magicKey)}});
  form.addEventListener("submit",e=>{e.preventDefault();const x=idx>=0?items[idx]:(!box.hidden&&items[0]);if(x)return go(tidy(x.text),x.magicKey);const v=inp.value.trim();
    if(v.length>5)go(v,"");else{if(err)err.textContent="Type your facility's street address, then pick it from the list.";inp.focus()}});
};

/* email sign-in: a 6-digit code (or the link in the same email) */
SD.signin=(el,{next="",lead="",onDone}={})=>{
  el.innerHTML=`<form class="si" novalidate><div class="field"><label for="siEmail">Work email</label><input class="inp" id="siEmail" type="email" autocomplete="email" placeholder="you@yourfacility.com"></div>
    <button class="btn block" type="submit">Email me a sign-in code</button><p class="err" role="alert" style="color:var(--red);font-size:14.5px;margin-top:10px"></p></form>
    <form class="si2" novalidate hidden><p class="note" style="margin-bottom:16px">We sent a 6-digit code to <b class="em"></b>. It works for 15 minutes. You can also use the link in the email.</p>
    <div class="field"><label for="siCode">Sign-in code</label><input class="inp num" id="siCode" inputmode="numeric" autocomplete="one-time-code" maxlength="7" placeholder="123456" style="letter-spacing:.2em;font-size:20px"></div>
    <button class="btn block" type="submit">Sign in</button><p class="err" role="alert" style="color:var(--red);font-size:14.5px;margin-top:10px"></p>
    <p style="margin-top:12px;font-size:14.5px"><button type="button" class="link" data-back>Use a different email</button></p></form>`;
  const f1=el.querySelector(".si"),f2=el.querySelector(".si2"),e1=f1.querySelector(".err"),e2=f2.querySelector(".err");let email="";
  f1.addEventListener("submit",async e=>{e.preventDefault();email=f1.querySelector("input").value.trim().toLowerCase();e1.textContent="";
    if(!/^\S+@\S+\.\S+$/.test(email)){e1.textContent="Enter a valid email address, like you@example.com.";return}
    const b=f1.querySelector("button");b.disabled=true;b.innerHTML='<span class="spin"></span> Sending';
    try{await SD.api("/api/auth/",{action:"start",email,next});f1.hidden=true;f2.hidden=false;f2.querySelector(".em").textContent=email;f2.querySelector("input").focus()}catch(x){e1.textContent=x.message}
    b.disabled=false;b.textContent="Email me a sign-in code"});
  f2.addEventListener("submit",async e=>{e.preventDefault();e2.textContent="";const code=f2.querySelector("input").value.replace(/\D/g,"");
    if(code.length!==6){e2.textContent="Enter the 6-digit code from the email.";return}
    const b=f2.querySelector("button[type=submit]");b.disabled=true;b.innerHTML='<span class="spin"></span> Signing in';
    try{await SD.api("/api/auth/",{action:"verify",email,code});SD.me(true);onDone&&onDone(email)}catch(x){e2.textContent=x.message;b.disabled=false;b.textContent="Sign in"}});
  f2.querySelector("[data-back]").addEventListener("click",()=>{f2.hidden=true;f1.hidden=false;f1.querySelector("input").focus()});
};
SD.signout=async()=>{try{await SD.api("/api/auth/",{action:"logout"})}catch(e){}location.href="/"};

/* contact: sent through our own server, so no personal address appears on the site */
SD.contactForm=(f,out)=>{if(!f)return;const btn=f.querySelector("button[type=submit]"),lbl=btn.textContent;
  f.addEventListener("submit",async e=>{e.preventDefault();out.className="fcm";const name=f.name.value.trim(),email=f.email.value.trim(),message=f.message.value.trim();
    const bad=(m,el)=>{out.className="fcm err";out.textContent=m;el.focus()};
    if(!name)return bad("Add your name so we know who to reply to.",f.name);if(!/^\S+@\S+\.\S+$/.test(email))return bad("Enter a valid email address, like you@example.com.",f.email);if(!message)return bad("Write your question.",f.message);
    if(f._honey.value)return;btn.disabled=true;btn.textContent="Sending…";
    try{await SD.api("/api/billing/",{action:"contact",name,email,message,page:location.pathname});f.reset();out.className="fcm ok";out.textContent="Sent. We'll reply by email."}
    catch(x){out.className="fcm err";out.textContent=x.status===429?x.message:"That didn't go through. Try again in a minute."}
    btn.disabled=false;btn.textContent=lbl})};

/* the price line shown wherever a plan is offered: "Limited to the first 100 facilities" until 20 founding spots
   are sold, then the live count */
SD.SHOW_COUNT_AFTER=20;
SD.priceCopy=q=>{if(!q)return null;const f=q.foundingLeft>0,sold=q.foundingLimit-q.foundingLeft,live=f&&sold>=SD.SHOW_COUNT_AFTER;return {f,live,price:f?q.founding:q.standard,left:q.foundingLeft,limit:q.foundingLimit,
  spots:!f?"Founding spots are all taken":live?`${q.foundingLeft} of ${q.foundingLimit} founding spots left`:`Limited to the first ${q.foundingLimit} facilities`,multi:`${q.multiPct}% off each facility when you have ${q.multiMin} or more`}};

/* ---- Reveal: the shared motion component for every marketing page ----
   Sections ease into view once as they scroll in; groups of cards, steps and list items follow 90 ms apart.
   Progressive enhancement: the HTML is fully visible. This script adds html.js-reveal, which turns on the hidden
   starting state; reduced motion, a missing IntersectionObserver or the excluded pages never get it.
   A page opts a block in with data-reveal (pages built by make_layouts tag every section); any later section in
   <main> is tagged automatically, so new pages get it without changes. Never on the builder, checkout, account or admin. */
(()=>{
  const d=document.documentElement;
  const off=/^\/(cemp|checkout|account|admin)(\/|$)/.test(location.pathname)||d.hasAttribute("data-no-reveal");
  const reduce=matchMedia("(prefers-reduced-motion: reduce)").matches;
  SD.motion=!off&&!reduce&&"IntersectionObserver" in window;
  if(!SD.motion){SD.reveal=()=>{};return}
  d.classList.add("js-reveal");
  /* groups whose children appear in turn; new components can add data-stagger */
  const GROUPS=".shows,.showl,.how,.checks,.plans,.incl ul,.fine,.soonlist,.soonpts,.beforel,.afterl,.stats,.vs ol,.voices,.story .facts,.faq details,.pstrip ul,.sp,[data-stagger]";
  let fired=false;
  const show=(el,now)=>{if(el.classList.contains("in"))return;if(now)el.classList.add("now");el.classList.add("in");el.dispatchEvent(new CustomEvent("sd:reveal"))};
  const io=new IntersectionObserver(es=>{fired=true;for(const e of es){const vh=e.rootBounds?e.rootBounds.height:innerHeight;
    /* 15% of the block, or a block taller than the screen filling 15% of it */
    if(e.isIntersecting&&(e.intersectionRatio>=.15||e.intersectionRect.height>=vh*.15)){io.unobserve(e.target);show(e.target)}}},{threshold:[0,.15,.3],rootMargin:"0px 0px -10% 0px"});
  /* fallback: if the observer never answers within 2 seconds, show everything */
  setTimeout(()=>{if(!fired)document.querySelectorAll("[data-reveal]").forEach(el=>show(el,1))},2000);
  const prep=el=>{if(el.dataset.rvp)return;el.dataset.rvp="1";el.setAttribute("data-reveal","");
    const gs=[...el.querySelectorAll(GROUPS)];if(el.matches(GROUPS))gs.push(el);
    gs.forEach(g=>{g.classList.add("rv-g");[...g.children].forEach((c,i)=>c.style.setProperty("--i",Math.min(i,5)))});
    io.observe(el)};
  /* the Reveal component: SD.reveal(root) prepares tagged blocks under root (pages that render later call it) */
  SD.reveal=(root=document,sel)=>{
    (sel?root.querySelectorAll(sel):root.querySelectorAll("[data-reveal]")).forEach(prep);
    /* images fade in once loaded */
    root.querySelectorAll("main img:not([data-rvi])").forEach(img=>{img.dataset.rvi="1";if(img.complete&&img.naturalWidth)return;img.classList.add("rv-img");const ok=()=>img.classList.add("ld");img.addEventListener("load",ok,{once:true});img.addEventListener("error",ok,{once:true})})};
  const boot=()=>{const m=document.querySelector("main");if(!m)return;
    /* untagged sections after the first: tag only those still below the fold, so nothing on screen blinks */
    [...m.children].slice(1).forEach(s=>{if(!s.hasAttribute("data-reveal")&&/^(SECTION|ARTICLE|ASIDE)$/.test(s.tagName)&&s.getBoundingClientRect().top>innerHeight)s.setAttribute("data-reveal","")});
    SD.reveal(m);
    /* safety net: once the footer is in view, anything already scrolled past is shown, even if its own observer
       didn't fire (a very fast scroll, or a browser that skipped a frame) */
    const ft=document.getElementById("foot");if(ft)new IntersectionObserver(es=>{if(es.some(e=>e.isIntersecting))document.querySelectorAll("[data-reveal]:not(.in)").forEach(el=>{if(el.getBoundingClientRect().top<innerHeight)show(el)})}).observe(ft)};
  if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",boot);else boot();
  /* keyboard focus, printing and in-page search never land on hidden content */
  document.addEventListener("focusin",e=>{const b=e.target.closest&&e.target.closest("[data-reveal]:not(.in)");if(b)show(b,1)});
  addEventListener("beforeprint",()=>document.querySelectorAll("[data-reveal]").forEach(el=>show(el,1)));
  /* numbers count up once, from 0 to the value already written in the page */
  document.addEventListener("sd:reveal",e=>{e.target.querySelectorAll("[data-count]").forEach(n=>{const to=+n.dataset.count,t0=performance.now(),D=1300;
    const f=now=>{const k=Math.min(1,(now-t0)/D),v=Math.round(to*(1-Math.pow(1-k,3)));n.textContent=v.toLocaleString("en-US");if(k<1)requestAnimationFrame(f)};n.textContent="0";requestAnimationFrame(f)})},true);
})();

/* ---- Sticky call to action: "Run a free snapshot" appears after the hero, hides near the footer and while
   anyone is typing in a form. Pages opt in with <main data-cta>. ---- */
SD.cta=()=>{const m=document.querySelector("main[data-cta]");if(!m||document.querySelector(".ctapill")||!("IntersectionObserver" in window))return;
  const home=!!document.getElementById("start")&&!!document.getElementById("addr"),f=SD.founder||{};
  const a=document.createElement("a");a.className="ctapill";a.href=home?"#start":"/#start";if(home)a.setAttribute("data-start-h","");
  a.innerHTML=(f.photo?`<img class="cav" src="${esc(f.photo)}" alt="">`:"")+`<span>Run a free snapshot</span><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>`;
  a.setAttribute("aria-hidden","true");a.tabIndex=-1;document.body.appendChild(a);
  let past=false,foot=false,typing=false;
  const set=()=>{const on=past&&!foot&&!typing;a.classList.toggle("on",on);a.setAttribute("aria-hidden",String(!on));a.tabIndex=on?0:-1};
  const hero=m.firstElementChild,ft=document.getElementById("foot");
  if(hero)new IntersectionObserver(([e])=>{past=!e.isIntersecting&&e.boundingClientRect.top<0;set()}).observe(hero);
  if(ft)new IntersectionObserver(([e])=>{foot=e.isIntersecting;set()},{rootMargin:"0px 0px 160px 0px"}).observe(ft);
  const FIELD="input,textarea,select,[contenteditable]";
  document.addEventListener("focusin",e=>{if(e.target.matches&&e.target.matches(FIELD)){typing=true;set()}});
  document.addEventListener("focusout",e=>{if(e.target.matches&&e.target.matches(FIELD)){typing=false;set()}})};
document.addEventListener("DOMContentLoaded",()=>SD.cta());if(document.readyState!=="loading")SD.cta();

document.addEventListener("DOMContentLoaded",SD.chrome);if(document.readyState!=="loading")SD.chrome();
})();
