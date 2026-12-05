/* County details shared by the free snapshot and the county pages (/counties/<county>/), so both always say the same
   thing: the reviewing office and how to submit, the documents a plan needs and the common reasons plans are sent back.
   Every line cites its source from qa/regulations.json or the county's own page; anything else is a "Site recommendation".
   Needs window.SD_REGS (snapshot/counties.js). Runs in the browser and in node (qa/tools/county_pages.mjs). */
(function(){
const SDC=(typeof window!=="undefined"?window:globalThis).SDC={};
SDC.slug=n=>String(n).toLowerCase().replace(/\./g,"").replace(/[^a-z0-9]+/g,"-").replace(/^-|-$/g,"")+"-county";
const esc=v=>String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
SDC.countyHTML=function(CO){
 if(!CO)return `<p class="note warn">We couldn't tell which county this address is in. The builder asks you to choose it.</p>`;
 const cx=CO.cx,M={portal:"Online portal",email:"By email",form:"Online form",invite:"Portal, by invitation",mail:"In person or by mail",inperson:"In person (tabbed binder) or one emailed document",ask:"Ask the county"};
 const office=CO.n==="Palm Beach"?"Palm Beach County Office of Emergency Management":CO.n+" County Emergency Management";
 const reqs=[...(cx&&cx.uploads||CO.extras||[])];
 const form=!cx||cx.partial?"AHCA's standard criteria (Form 3180-5006). We haven't confirmed a county version yet; the builder writes an email asking the county for its current crosswalk.":cx.form==="own"?`${CO.n} County uses its own layout. The builder maps every answer to it.`:cx.form==="ahca+"?`AHCA's criteria plus ${CO.n} County's own additions.`:"AHCA's standard criteria (Form 3180-5006), with the crosswalk filled in.";
 return `<dl class="kv">
  <dt>Reviewing office</dt><dd><b>${esc(office)}</b>${CO.ph?`<br><a href="tel:${esc(CO.ph.replace(/\D/g,""))}">${esc(CO.ph)}</a>`:""}${CO.addr?`<br><span class="mut">${esc(CO.addr.join(", "))}</span>`:""}${CO.em?`<br><a href="${esc(CO.em)}" target="_blank" rel="noopener">County healthcare planning page</a>`:""}</dd>
  <dt>How to submit</dt><dd>${CO.m?`<b>${esc(M[CO.m]||"")}</b>${CO.what?`: ${CO.link?`<a href="${esc(CO.link)}" target="_blank" rel="noopener">${esc(CO.what)}</a>`:esc(CO.what)}`:""}${CO.email?`<br><a href="mailto:${esc(CO.email)}">${esc(CO.email)}</a>`:""}${(CO.steps||[]).length?`<ul>${CO.steps.map(s=>`<li>${esc(expand(s))}</li>`).join("")}</ul>`:""}`:`Ask ${esc(office)} how it accepts plans. The builder drafts that email for you.`}</dd>
  <dt>Review fee</dt><dd>${esc((cx&&cx.fee)||CO.fee||"Not published. Ask the county when you confirm how to submit.")}</dd>
  <dt>Plan format</dt><dd>${esc(form)}${cx&&cx.crit?`<br><a href="${esc(cx.crit)}" target="_blank" rel="noopener">${esc(CO.n)} County criteria</a>`:""}</dd>
  ${reqs.length||(cx&&cx.note)?`<dt>County-specific</dt><dd>${reqs.length?`<ul style="margin-top:0">${reqs.map(s=>`<li>${esc(expand(s))}</li>`).join("")}</ul>`:""}${cx&&cx.note?`<p class="mut" style="margin-top:8px">${esc(expand(cx.note))}</p>`:""}</dd>`:""}
  ${CO.ahca?`<dt>AHCA field office</dt><dd>Area ${CO.ahca.no}, ${esc(CO.ahca.city)}${CO.ahca.ph?` · ${esc(CO.ahca.ph)}`:""}<br><span class="mut">Send AHCA proof of the county's approval within 30 days.</span></dd>`:""}
 </dl>${cx&&cx.verified&&!cx.partial?`<p class="fine">Checked against ${esc(CO.n)} County's published pages, ${esc(cx.verified)}.</p>`:""}`;
}

/* every line cites its source from qa/regulations.json (or the county's own page); anything without a source is a
   "Site recommendation", never "required" */
const SRC=SDC.SRC=ids=>{const R=window.SD_REGS||{},L=[].concat(ids).map(i=>R[i]).filter(Boolean);if(!L.length)return "";const sp=L.every(x=>x[1]==="SITE POLICY");return sp?"Site recommendation":"Source: "+L.map(x=>x[0]).join("; ")};
const SITEREC="Site recommendation";
SDC.docs=function(CO){
 const cx=CO&&CO.cx,alert=(cx&&cx.alert)||(CO&&CO.alert)||"",pbc=CO&&CO.n==="Palm Beach",cn=CO?CO.n+" County":"County";
 const L=[["AHCA license","Keep a copy of the current license with the plan.","",SITEREC],
  ["Fire safety plan and its approval letter",pbc?"Approved by your fire department. The approval can't expire within 60 days of submitting (Appendix F).":"The current approved plan with the fire marshal's approval letter (Appendix F).","",SRC(pbc?["F-5.6","PBC-60"]:"F-5.6")],
  ["Emergency Environmental Control Plan (EECP) and approval letter","Generator power and cooling, approved by the county (Appendix G).","",SRC("F-5.7")],
  pbc?["Two receiving-facility agreements","Signed and current, with facilities of the same license type.","Palm Beach County",SRC(["F-3.5.2.1","PBC-mutual"])]
     :["Receiving-facility agreement(s)","Signed and current, with the facilities that take your residents, reviewed every year (Appendix D).","",SRC("F-3.5.2.1")],
  ["Transportation agreement","A signed agreement for contracted or staff-owned vehicles (facility-owned vehicles need none), with enough seats or trips to finish before tropical-storm-force winds.","",SRC(["F-3.5.3.1","F-3.5.4.1"])],
  ["Food, water, pharmacy and fuel supplier agreements","Signed and current (Appendix D).","",SRC("F-5.4.3")],
  [alert?`${alert} registration`:"County emergency alert registration","A screenshot of the confirmation.","",SRC("F-3.4.7")],
  ["Health Facility Reporting System (HFRS) registration","A screenshot of the facility's page (Appendix H).","",SRC("F-5.8.1")]];
 if(pbc)L.push(["Staff vehicle agreements","A signed agreement for each staff member whose car is used to evacuate, renewed every year.","Palm Beach County","Source: Palm Beach County reviewer practice (not published)"]);
 for(const e of (cx&&cx.uploads)||(CO&&CO.extras)||[])if(!/fire (safety )?plan|fire plan approv|approved fire plan|fire marshal|HFRS|alert|registration screenshot|AHCA license|power plan|EECP|Environmental Control/i.test(e))
   L.push([expand(e),"",cn,`Source: ${cn}'s published requirements`]);
 return L};
SDC.docsHTML=CO=>SDC.docs(CO).map(([t,w,c,s])=>`<li><span class="bx" aria-hidden="true"></span><div><b>${esc(t)}</b>${w?`<p>${esc(w)}</p>`:""}${s?`<small class="dsrc">${esc(s)}</small>`:""}</div>${c?`<span class="pill">${esc(c)}</span>`:"<span></span>"}</li>`).join("");

SDC.back=function(CO){
 const pbc=CO&&CO.n==="Palm Beach",cx=CO&&CO.cx;
 const P=[["An agreement expires within 60 days of submitting","Receiving-facility, transportation, vendor and staff vehicle agreements, and the fire plan approval, can't expire within 60 days of submission.",SRC("PBC-60")],
  ["Only one receiving facility, or the wrong license type","The county expects two mutual aid agreements with facilities of the same license type, renewed every year.",SRC("PBC-mutual")],
  ["Alternate routes that repeat the primary route","Each receiving facility needs a primary and an alternate route that don't overlap more than they must.",SRC("PBC-routes")],
  ["Lessons learned not updated","Past events and lessons learned are updated every year at renewal.",SRC("PBC-lessons")],
  ["Unclear chain of command","The plan shows a clear vertical succession of authority.",SRC("PBC-chain")],
  ["Fire plan approval missing or about to expire","Upload the approved fire safety plan; its approval can't expire within 60 days of submitting.",SRC(["PBC-fire","PBC-60"])],
  ["No agreements for staff vehicles","Staff cars used to evacuate need a signed agreement per driver, renewed every year.","Source: Palm Beach County reviewer practice (not published)"]];
 const G=[["An agreement hasn't been reviewed this year","Receiving-facility and transportation agreements are reviewed and updated every year.",SRC(["F-3.5.2.1","F-3.5.4.1"])],
  ["Missing attachments","The approved fire safety plan and letter, the EECP and its approval letter, and the agreements the plan refers to.",SRC(["F-5.4.2","F-5.6","F-5.7"])],
  ["Food and water below a 3-day supply","At least three days of food, water and supplies on site.",SRC("F-3.3.2")],
  ["Generator fuel short for your bed count","48 hours of fuel on site for 16 beds or fewer, 72 hours for 17 or more.",SRC("R025-1b")],
  ["Cooled area too small","At least 20 net square feet per resident; you may count 80% of licensed beds.",SRC("R025-1a")],
  ["An agreement names a different facility","Each agreement should name this facility and its address.",SITEREC],
  ["Numbers that don't match","Bed counts, cooled area and staffing should match across the CEMP, EECP and fire plan.",SITEREC]];
 const L=pbc?P:[...(cx&&cx.note&&/common plan errors/i.test(cx.note)?[[`${CO.n} County's published list`,cx.note,`Source: ${CO.n} County's healthcare plans page`]]:[]),...G];
 return {list:L,why:pbc?"From Palm Beach County's published expectations and its reviewers' practice. The builder checks each one before you submit.":"From AHCA's criteria and Florida's rule. Each one costs time, and in some counties another review fee. The builder checks for them before you submit."}};
SDC.backHTML=CO=>SDC.back(CO).list.map(([t,w,s])=>`<li><b>${esc(t)}</b><p>${esc(w)}</p><small>${esc(s)}</small></li>`).join("");
/* abbreviations spelled out the first time they appear */
const expand=SDC.expand=t=>String(t||"").replace(/\bEPP\b/,"Emergency Power Plan (EPP)").replace(/\bHFRS\b(?! \()/,"Health Facility Reporting System (HFRS)");

})();
