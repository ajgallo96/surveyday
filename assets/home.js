/* Founder details: fill in to show a photo and first name. Never name, picture or link a facility here. */
const FOUNDER={name:"",photo:""};
/* Administrator quotes: the section stays hidden until at least one is added, e.g. {q:"…",who:"Administrator, 6-bed ALF, Broward County"} */
const QUOTES=[];

const $id=x=>document.getElementById(x);
if($id("find"))SD.find($id("find"));
if(FOUNDER.photo&&$id("portrait"))document.getElementById("portrait").innerHTML=`<img src="${SD.esc(FOUNDER.photo)}" alt="${SD.esc(FOUNDER.name||"Founder of Surveyday")}">`;
if(FOUNDER.name&&$id("who"))document.getElementById("who").innerHTML=`<b>${SD.esc(FOUNDER.name)}, founder of Surveyday</b>, assisted living owner and administrator in Palm Beach County`;
if(QUOTES.length&&$id("voices")){document.getElementById("voiceList").innerHTML=QUOTES.map(x=>`<figure><blockquote>“${SD.esc(x.q)}”</blockquote><figcaption>${SD.esc(x.who)}</figcaption></figure>`).join("");document.getElementById("voices").hidden=false}
document.addEventListener("click",e=>{if(e.target.closest("[data-start-h]")&&$id("start")){e.preventDefault();document.getElementById("start").scrollIntoView({behavior:"smooth"});setTimeout(()=>document.getElementById("addr").focus({preventScroll:true}),400)}});

/* someone with a plan in progress can go straight back to it */
SD.me().then(j=>{if(!j||!j.user||!$id("resume"))return;const r=document.getElementById("resume"),fs=(j.facilities||[]).filter(f=>f.active);
  if(j.entitled){r.innerHTML=fs.length===1?`Welcome back. <a href="/cemp/?fac=${encodeURIComponent(fs[0].license)}">Continue the plan for ${SD.esc(fs[0].name)}</a>`:`Welcome back. <a href="/account/">Open your facilities</a>`;r.hidden=false}});

/* live founding spots */
SD.quote().then(q=>{const p=SD.priceCopy(q);if(!p)return;document.querySelectorAll("[data-spots]").forEach(x=>x.textContent=p.spots);const m=$id("meter");if(!m)return;m.hidden=false;$id("meterTxt").textContent=p.spots;
  requestAnimationFrame(()=>requestAnimationFrame(()=>{$id("meterBar").style.width=Math.max(4,100*p.left/p.limit)+"%"}))});

/* the sample: address → snapshot → documents, looping; still on the snapshot when motion is reduced */
(()=>{if(!document.querySelector(".scene"))return;const S=[...document.querySelectorAll(".scene")],B=[...document.querySelectorAll(".steps3 button")],L=[...document.querySelectorAll(".s-list li")];
  const reduce=matchMedia("(prefers-reduced-motion: reduce)").matches;let i=-1,t=0,lt=[];
  const show=n=>{i=n;S.forEach((s,k)=>s.classList.toggle("on",k===n));B.forEach((b,k)=>b.setAttribute("aria-current",String(k===n)));lt.forEach(clearTimeout);lt=[];L.forEach(l=>l.classList.remove("ok"));
    if(n===2)L.forEach((l,k)=>lt.push(setTimeout(()=>l.classList.add("ok"),reduce?0:350+k*380)))};
  const loop=()=>{show((i+1)%3);t=setTimeout(loop,[3900,4200,4200][i])};
  B.forEach((b,k)=>b.addEventListener("click",()=>{clearTimeout(t);show(k);if(!reduce)t=setTimeout(loop,7000)}));
  if(reduce){show(1);L.forEach(l=>l.classList.add("ok"))}else loop();
  document.addEventListener("visibilitychange",()=>{if(reduce)return;clearTimeout(t);if(!document.hidden)t=setTimeout(loop,1200)})})();

/* contact form: same address as before */
(()=>{const f=document.getElementById("ask");if(!f)return;const out=document.getElementById("askMsgOut"),btn=f.querySelector("button");
  f.addEventListener("submit",async e=>{e.preventDefault();out.className="msg";const name=f.name.value.trim(),email=f.email.value.trim(),message=f.message.value.trim();
    if(!name){out.className="msg err";out.textContent="Add your name so we know who to reply to.";f.name.focus();return}
    if(!/^\S+@\S+\.\S+$/.test(email)){out.className="msg err";out.textContent="Enter a valid email address, like you@example.com.";f.email.focus();return}
    if(!message){out.className="msg err";out.textContent="Write your question.";f.message.focus();return}
    if(f._honey.value)return;btn.disabled=true;btn.textContent="Sending…";
    try{const r=await fetch("https://formsubmit.co/ajax/andrewjgallo96@gmail.com",{method:"POST",headers:{"Content-Type":"application/json",Accept:"application/json"},body:JSON.stringify({_subject:"Surveyday question",_template:"table",name,email,message})});
      const j=await r.json().catch(()=>({}));if(!r.ok||String(j.success)==="false")throw 0;f.reset();out.className="msg ok";out.textContent="Sent. We'll reply by email."}
    catch(x){out.className="msg err";out.innerHTML='That didn’t go through. Email <a href="mailto:andrewjgallo96@gmail.com">andrewjgallo96@gmail.com</a> instead.'}
    btn.disabled=false;btn.textContent="Send message"})})();
/* tabs (layout option C): arrow keys move between them */
(()=>{const T=[...document.querySelectorAll('.tabs [role=tab]')];if(!T.length)return;
  const sel=t=>{T.forEach(x=>{const on=x===t;x.setAttribute("aria-selected",String(on));x.tabIndex=on?0:-1;document.getElementById(x.getAttribute("aria-controls")).hidden=!on})};
  T.forEach((t,i)=>{t.addEventListener("click",()=>sel(t));t.addEventListener("keydown",e=>{const d=e.key==="ArrowRight"?1:e.key==="ArrowLeft"?-1:0;if(d){e.preventDefault();const n=T[(i+d+T.length)%T.length];sel(n);n.focus()}})})})();
