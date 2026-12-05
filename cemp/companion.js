/* ================= COMPANION PLANS: the fire safety plan (Appendix F) and the EECP (Appendix G) =================
   Written with the same tools as the CEMP: one set of facility answers (anything the CEMP already knows is reused,
   never asked twice), last year's approved plan read in for the person to confirm, checks that cite their rule, and
   the same document engine for preview, print, PDF and Word. Source: cemp/companion.js, copied into cemp/index.html
   by qa/tools/inline_companion.py. Nothing here names a real facility; the wording is generic and editable. */
(()=>{
const X=()=>window.ATTX,B=window.CPB;if(!X()||!B)return;
const {val,has,num,arr,byRole,ROLES,save,REGS,planPath,PLANF}=B,refresh=()=>B.refresh(),go=(k,n)=>B.go(k,n),planExtract=(f,k)=>B.planExtract(f,k),CTY=()=>{try{return window.APP&&window.APP.CTY?window.APP.CTY():null}catch(e){return null}};
{const st=document.createElement("style");st.textContent=`
.cp{max-width:880px;margin:0 auto;padding:8px 0 80px}.cp h1{margin:2px 0 8px}.cp .eyebrow{font-size:13px;font-weight:600;color:var(--g);margin:0}
.cplead{max-width:64ch;margin:0 0 18px}.cpbar{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:0 0 18px}
.cpprog{flex:1;min-width:220px;display:grid;grid-template-columns:auto 1fr;gap:2px 10px;align-items:baseline}.cpprog b{font-size:22px}.cpprog span{color:var(--mut);font-size:14px}
.cpprog i{grid-column:1/-1;height:6px;border-radius:9px;background:var(--fill);position:relative;overflow:hidden}.cpprog i::after{content:"";position:absolute;inset:0;width:var(--p);background:var(--g);border-radius:9px}
.cpchk{border:1px solid var(--line);border-radius:16px;padding:16px 18px;margin:0 0 18px;background:var(--bg)}.cpchk h2{font-size:17px;margin:0 0 8px}
.cpchk ul{list-style:none;margin:0;padding:0;display:grid;gap:8px}.cpchk li{padding-left:26px;position:relative;font-size:15px;color:var(--ink);font-weight:400}.cpchk li small{display:block;color:var(--mut);font-size:12.5px}
.cpchk li::before{content:"";position:absolute;left:0;top:3px;width:16px;height:16px;border-radius:50%;background:var(--fill)}
.cpchk li.ok::before{background:var(--g);box-shadow:inset 0 0 0 4px var(--bg)}.cpchk li.stop::before{background:var(--coral)}.cpchk li.warn::before{background:var(--amber)}.cpchk li.tip::before{background:var(--fill)}
.cpjur{border:1px solid var(--line);border-radius:16px;padding:16px 18px;margin:0 0 18px;background:var(--bg)}.cpjur h2{font-size:17px;margin:0 0 8px}.cpjur ul{margin:0 0 10px;padding-left:18px;display:grid;gap:8px}.cpjur li small{display:block;color:var(--mut);font-size:12.5px}.cpjur .btn{margin-left:6px}
.cpsec{border:1px solid var(--line);border-radius:16px;padding:18px;margin:0 0 14px;background:var(--bg)}.cpsh{display:flex;justify-content:space-between;align-items:center;gap:10px}.cpsh h2{font-size:18px;margin:0}
.cpsec .pill{font-size:12px;font-weight:600;border-radius:99px;padding:3px 10px;background:var(--fill)}.cpsec .pill.ok{color:var(--g)}
.cpf{display:grid;grid-template-columns:1fr 1fr;gap:12px 16px;margin-top:12px}.cpfi{display:grid;gap:5px;align-content:start}.cpfi.w{grid-column:1/-1}.cpfi label{font-weight:600;font-size:14.5px}
.cpfi input,.cpfi select,.cpfi textarea{font:inherit;padding:10px 12px;border:1px solid var(--line);border-radius:10px;background:var(--bg);color:var(--ink);width:100%}
.cpfi textarea{resize:vertical;line-height:1.5}.cpm{display:grid;gap:8px}.cpm label{font-weight:400;display:flex;gap:10px;align-items:center;font-size:15px}.cpfi .cpm input{width:18px;height:18px;padding:0;flex:none}.cpfoot{margin-top:18px}
@media(max-width:700px){.cpf{grid-template-columns:1fr}}`;document.head.appendChild(st)}
/* a document read in fills these too, and the AI is told about them */
try{PLANF.fire.keys.push("fp_spr","fp_monitored","fp_monitorCo","fp_monitorPh","fp_exit1","fp_exit2","fp_meet","fp_sipRooms","fp_elev","fp_shifts","fp_alarm","fp_pull","fp_extDesc","fp_alarmCo","fp_sprCo","fp_extCo","fp_report","fp_evac","fp_drills","fp_watch");
 PLANF.eecp.keys.push("ee_bldg","ee_details","ee_cool","ee_areas","ee_people","ee_beds","ee_store","ee_refuel","ee_limit","ee_monitor","ee_train","ee_maint","ee_coLoc","ee_coMaint","ee_switch","ee_zone","ee_serial","ee_kw","ee_volts","ee_nfpa110","ee_genLoc","ee_lastInsp","ee_meter","ee_burn","ee_licensee")}catch(e){}
const E=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const V=k=>has(B.d[k])?String(B.d[k]).trim():"";
const N=k=>Number(String(B.d[k]??"").replace(/,/g,""))||0;
const ADMIN=()=>{try{return byRole(ROLES[0])||{}}catch(e){return {}}},ALTA=()=>{try{return byRole(ROLES[1])||{}}catch(e){return {}}};
const CO=()=>{try{return CTY()||{}}catch(e){return {}}};const PBC=()=>V("county")==="Palm Beach";
const FAC=()=>V("name")||"the facility";
/* what this county publishes for the fire plan and EECP (qa/county_rules.json, copied in by inline_companion.py) */
const CRA=()=>{try{return window.SD_CRULES||{}}catch(e){return {}}},CR=()=>(CRA().counties||{})[V("county")]||null;
const CRF=k=>{const c=CR();return c?(c[k]||[]):[]},FLAG=f=>CRF("fire_flags").includes(f);
const CDOCS=()=>CRF("eecp_docs").map(k=>(CRA().docs||{})[k]).filter(Boolean),CFLD=k=>CRF("eecp_fields").includes(k);
/* which line of the county's published EECP requirements asks for each document */
const DOCRE={electrical:/electric|power source is sufficient|certif/i,hvac:/HVAC|mechanical|licensed professional/i,floor:/floor plan/i,floorCO:/carbon monoxide/i,site:/property map|site plan/i,fuel:/fuel (agreement|distributor)|fuel agreement|contract/i,maint:/maintenance (agreement|schedule)/i,photos:/photo|load test/i,inspRpt:/inspection report/i,thirdParty:/third party/i,attesting:/Attesting/i,specs:/specification/i};
const AHCAF={src:"AHCA sample format for ALF EECP submission",u:"https://ahca.myflorida.com/health-quality-assurance/emergency-preparedness-resources.html"};
const SRC1=(k,re)=>{const r=CRF(k).find(x=>re.test(x[0]))||CRF(k)[0];return r?{src:r[1],u:r[2]}:{}};
const VEN=r=>{try{return arr("vend").find(v=>v.role===r)||{}}catch(e){return {}}};
const cite=id=>{const r=(typeof REGS!=="undefined"&&REGS[id])||null;return !r?"":r[1]==="S"?"Surveyday recommendation":"Source: "+r[0]};
/* how many drills, by the State Fire Marshal's rules */
const DRILL=()=>{const legacy=V("fp_legacy")==="Yes",spr=V("fp_spr")&&V("fp_spr")!=="Not sprinklered";
 return legacy&&!spr?{n:12,night:4,id:"FS-legacy",txt:"every month (twelve a year, four on each shift)"}:{n:6,night:2,id:legacy?"FS-legacy":"FS-drills",txt:"at least six times a year, one every two months, with at least two at night while residents are sleeping"}};
const minCool=()=>Math.ceil(N("beds")*.8)*20;
const fuelNeed=()=>N("beds")>=17?72:48;

/* ---------------- what each plan asks, in the order its reviewers read ---------------- */
const EDOC=["Generator policies and procedures (written for you)","Floor plan with the cooled area outlined","Fuel agreement","Maintenance agreement","Electrical sufficiency letter (engineer or licensed electrician)","HVAC sufficiency letter (mechanical engineer or licensed contractor)","Fuel storage ordinance (if limited)"];
const SPR=["NFPA 13D residential sprinklers","NFPA 13R sprinklers","NFPA 13 sprinklers","Not sprinklered"];
const DEF={
 fp_report:()=>`When anyone discovers a fire or smoke, they shout "FIRE" so others hear, activate the nearest fire alarm pull station${V("fp_monitored")==="Yes"?" (the alarm is monitored, so the monitoring company alerts the fire department)":""}, and call 911. The caller gives the facility name, ${V("addr")||"the street address"}, the exact location of the fire and stays on the line. A staff member goes to the front entrance to meet the fire department. The person in charge notifies the administrator and the alternate administrator.`,
 fp_panel:()=>`On any alarm, the administrator or person in charge goes to the fire alarm panel to find the affected area, confirms 911 received the alarm, directs the evacuation, keeps the head count and acts as the facility's contact for the fire department. The alarm is reset or silenced only by the fire department, except during drills.`,
 fp_race:()=>`Staff follow R.A.C.E.: Rescue anyone in immediate danger; Alarm (pull station and 911); Confine the fire by closing doors without locking them; Evacuate residents, starting with those closest to the fire and those who need the most help.`,
 fp_ext:()=>`Staff use a fire extinguisher (P.A.S.S.: Pull the pin, Aim at the base of the fire, Squeeze the handle, Sweep side to side) only on a small fire and only when they can do so with minimal risk, ideally with another staff member present. Staff never put themselves in danger to fight a fire.`,
 fp_evac:()=>`Residents leave through the nearest safe exit: the primary exit is ${V("fp_exit1")||"[primary exit]"}; the secondary exit is ${V("fp_exit2")||"[secondary exit]"}. Staff assist residents who need help first. Everyone goes directly to the meeting place: ${V("fp_meet")||"[meeting place]"}, away from arriving fire apparatus.`,
 fp_account:()=>`The administrator or person in charge counts every resident, staff member and visitor at the meeting place, using the day's census and sign-in sheet, and tells the fire department right away about anyone missing. No one re-enters until the fire department says it's safe.`,
 fp_reloc:()=>`If the building can't be reoccupied, residents are relocated under the receiving-facility agreements in the facility's CEMP, with transportation arranged by the administrator or designee.`,
 fp_sip:()=>`When conditions inside or outside the building make moving people more dangerous than staying (for example a nearby hazardous materials release, an active threat or severe weather), staff move residents, staff and visitors to ${V("fp_sipRooms")||"[safest interior rooms]"}, away from windows and exterior doors; close doors and windows and shut off outside air if directed; account for everyone using the census; keep a phone with them and stay in contact with 911 and the administrator; and stay in place until the fire department or emergency officials say it's safe.`,
 fp_drills:()=>{const D=DRILL();return `Emergency egress and relocation drills are held ${D.txt}, rotating across ${V("fp_shifts")||"all shifts"}. Drills are held at unexpected times, include practice with the extinguisher procedure and moving residents who need help, and are recorded on the Fire Drill Log (date, time, shift, staff, residents, time to evacuate and problems found). The administrator reviews each drill with staff.${V("fp_monitored")==="Yes"?` The monitoring company${V("fp_monitorCo")?" ("+V("fp_monitorCo")+(V("fp_monitorPh")?", "+V("fp_monitorPh"):"")+")":""} is called before and after each drill.`:""}`},
 fp_train:()=>`New staff are trained on this plan before working alone, and the plan is reviewed with all staff at least every two months: their duties, exits, the meeting place, R.A.C.E., P.A.S.S. and the shelter-in-place procedure. Training is signed off on the Staff Training Record.`,
 fp_watch:()=>`If a required fire alarm or sprinkler system is out of service (in trouble or supervisory mode, impaired or under repair), the administrator notifies ${V("fireAHJ")||"the fire authority"} and either evacuates or starts an approved fire watch. A fire watch person with no other duties patrols the whole building ${PBC()?"every 15 minutes, 24 hours a day,":"as often as the fire authority directs,"} keeps the Fire Watch Log, has a phone to call 911 and knows how to use the extinguishers, until the fire authority ends the fire watch. The facility arranges repairs by a licensed contractor.`,
 ee_monitor:()=>`During a power outage, staff check the temperature in the cooled area every 2 hours with wall-mounted and portable thermometers and log it. If it rises toward 81°F, staff adjust the cooling equipment, add fans and move residents into the coolest space. Residents stay in the cooled area during the day and are checked at least hourly at night for signs of heat stress (flushed skin, confusion, weakness, dizziness); anyone affected is cooled and 911 is called if needed.`,
 ee_train:()=>`On hire and every year, staff learn the emergency power procedure: who starts the generator and moves the transfer switch, which equipment runs on it (cooling, refrigeration for medications and food, lights and life safety), refueling, and the temperature checks. The administrator or designee starts emergency power immediately when the power fails.`,
 ee_maint:()=>`Weekly: look the generator over (fuel level, leaks, battery, no alarms). Monthly: run it through the transfer switch under load for at least 30 minutes, confirm the cooling equipment, refrigerator and lights run, and log it. Yearly: service by a qualified technician${VEN("Generator service").org?" ("+VEN("Generator service").org+")":""} following the manufacturer's schedule (oil, filters, plugs, battery). Cooling equipment is checked during the monthly test and replaced promptly if it isn't keeping the area at 81°F or cooler.`,
 ee_refuel:()=>`At least ${fuelNeed()} hours of fuel are kept on site at all times. Before a storm the fuel is topped off${V("fuelDist")?" through "+V("fuelDist"):""}; during and after an outage the administrator or designee arranges deliveries or refills so the supply never drops below the required hours, and 96 hours are kept on hand during a declared emergency.`,
 ee_coMaint:()=>`Carbon monoxide alarms are tested monthly with the smoke alarm checks, batteries are replaced yearly, and alarms are replaced at the end of their service life.`
};
const S={fire:[
 {t:"Facility and fire authority",note:"FS-ahj",f:[{id:"fireAHJ",l:"Fire authority that reviews this plan",h:"The fire department or district that does your annual fire inspection.",req:1},{id:"fp_ahjPh",l:"Fire authority phone"},{id:"fp_ahjEm",l:"Fire authority email (if it reviews plans by email)"},
  {id:"fp_spr",l:"Sprinkler system",type:"select",o:SPR,req:1},{id:"fp_legacy",l:"Was the building permitted before July 1, 2016, and is it staying under the 1994 fire code?",type:"select",o:["No","Yes","Not sure"],h:"Ask your fire inspector if you're not sure. It changes how many drills are required.",req:1},
  {id:"stories",l:"Floors (stories)",type:"number",shared:1},{id:"beds",l:"Licensed beds",type:"number",shared:1,req:1},{id:"fp_shifts",l:"Staff shifts",ph:"e.g., 7 a.m.–3 p.m., 3–11 p.m., 11 p.m.–7 a.m.",req:1}]},
 {t:"1. Reporting emergencies",note:"FS-plan48",f:[{id:"fp_monitored",l:"Is the fire alarm monitored by a central station?",type:"select",o:["Yes","No"],req:1},{id:"fp_monitorCo",l:"Monitoring company",show:()=>V("fp_monitored")==="Yes"},{id:"fp_monitorPh",l:"Monitoring company phone",show:()=>V("fp_monitored")==="Yes"},
  {id:"fp_report",l:"How a fire is reported",type:"area",def:1,req:1},{id:"fp_panel",l:"The person in charge",type:"area",def:1}]},
 {t:"2. Occupant and staff response",note:"FS-plan48",f:[{id:"fp_race",l:"Staff response (R.A.C.E.)",type:"area",def:1,req:1},{id:"fp_ext",l:"Using fire extinguishers",type:"area",def:1,req:1}]},
 {t:"3. Evacuation, relocation and shelter-in-place",note:"FS-plan48",f:[{id:"fp_exit1",l:"Primary exit",ph:"e.g., front door",req:1},{id:"fp_exit2",l:"Secondary exit",ph:"e.g., rear sliding door",req:1},{id:"fp_meet",l:"Outside meeting place",ph:"e.g., across the street at the corner, away from fire trucks",req:1},
  {id:"fp_evac",l:"Evacuation procedure",type:"area",def:1,req:1},{id:"fp_account",l:"Head count and re-entry",type:"area",def:1,req:1},{id:"fp_reloc",l:"If the building can't be reoccupied",type:"area",def:1},
  {id:"fp_sipRooms",l:"Safest interior rooms for sheltering in place",ph:"e.g., the interior hallway and the dining room",req:1,cite:"SP-sip"},{id:"fp_sip",l:"Shelter-in-place procedure",type:"area",def:1,req:1,cite:"SP-sip"}]},
 {t:"4. Elevators",note:"FS-plan48",f:[{id:"fp_elev",l:"Elevators",type:"select",o:["No elevators","Elevator, not used during a fire","Elevator with firefighter recall"],req:1}]},
 {t:"5. Fire drills and training",note:"FS-drills",f:[{id:"fp_drills",l:"Drills",type:"area",def:1,req:1},{id:"fp_train",l:"Staff training",type:"area",def:1,req:1,cite:"FS-plan33"}]},
 {t:"6. Fire protection systems",note:"FS-plan48",f:[{id:"fp_alarm",l:"Fire alarm and smoke detection",ph:"e.g., monitored fire alarm, smoke detectors in every bedroom, hall and the living areas",req:1},{id:"fp_pull",l:"Pull stations and alarm panel locations",ph:"e.g., pull station by the front door; panel in the hall closet",req:1},
  {id:"fp_sprDesc",l:"Sprinkler coverage",ph:"e.g., quick-response heads throughout",show:()=>V("fp_spr")&&V("fp_spr")!=="Not sprinklered"},{id:"fp_extDesc",l:"Fire extinguishers",ph:"e.g., 5 lb ABC by the front door and in the kitchen",req:1},{id:"ee_coLoc",l:"Carbon monoxide alarms",ph:"e.g., every bedroom hall and the living room",cite:"R025-1d"},
  {id:"fp_alarmCo",l:"Fire alarm service company and phone",req:1},{id:"fp_sprCo",l:"Sprinkler service company and phone",show:()=>V("fp_spr")&&V("fp_spr")!=="Not sprinklered"},{id:"fp_extCo",l:"Extinguisher service company and phone"}]},
 {t:"7. Other items your fire authority requires",note:"FS-watch",f:[{id:"fp_watch",l:"Fire watch",type:"area",def:1,req:1},{id:"fp_other",l:"Anything else your fire authority asked for",type:"area",h:"Copy any comment from last year's review here so it's answered this year."}]},
 {t:"Approval",f:[{id:"fireStatus",l:"Status",type:"select",o:["Pending approval","Approved"],shared:1},{id:"fireDate",l:"Approval letter date",type:"date",shared:1,show:()=>V("fireStatus")==="Approved"},{id:"fp_date",l:"Plan date",type:"date"}]}],
eecp:[
 {t:"1. Facility information",get note(){return PBC()?"PBC-eecp":"R025-1a2"},f:[{id:"beds",l:"Licensed beds",type:"number",shared:1,req:1},{id:"ee_bldg",l:"The facility is",type:"select",o:["Stand-alone single-story building","Stand-alone multi-story building","Part of a larger building","Campus with more than one building"],req:1},{id:"ee_zone",l:"Is the facility in a mandatory evacuation zone?",type:"select",o:["No","Yes"],req:1,cite:"R025-1a2",h:"Your CEMP's hazard section has the evacuation zone."},{id:"ee_details",l:"Building details",type:"area",ph:"e.g., single-family home, 2,800 sq ft, concrete block, built 1988",req:1}]},
 {t:"2. Alternate power",note:"R025-1a",f:[{id:"gen",l:"Generator",type:"select",o:["Permanent standby","Portable","None yet"],shared:1,req:1},{id:"genMake",l:"Generator make, model and size",shared:1,req:1},{id:"ee_gen2",l:"Second generator (optional)"},{id:"ee_serial",l:"Generator serial number",show:()=>CFLD("serial"),req:1},{id:"ee_kw",l:"Rated output (kW or kVA)",ph:"e.g., 22 kW",show:()=>CFLD("kw"),req:1},{id:"ee_volts",l:"Voltage and phase",ph:"e.g., 120/240 V, single phase",show:()=>CFLD("volts"),req:1},{id:"ee_nfpa110",l:"Is it an NFPA 110 Level 1 system?",type:"select",o:["Yes","No","Not sure"],show:()=>CFLD("nfpa110"),req:1},{id:"ee_genLoc",l:"Where the generator sits, and how it's protected from debris",ph:"e.g., concrete pad behind the kitchen, inside a steel enclosure",show:()=>CFLD("genLoc"),req:1},{id:"ee_lastInsp",l:"Date of the last generator maintenance inspection",type:"date",show:()=>CFLD("lastInsp"),req:1},{id:"ee_meter",l:"Electric utility customer and meter number",show:()=>CFLD("meter"),req:1},
  {id:"ee_powers",l:"It powers",type:"multi",o:["Air conditioning or spot coolers","Refrigeration","Life safety systems","Lights","Heating","Residents' medical equipment"],req:1},{id:"ee_switch",l:"Transfer switch",type:"select",o:["Automatic transfer switch","Manual transfer switch","None"],req:1},{id:"ee_done",l:"Is the alternate power in place?",type:"select",o:["Yes, complete","Not yet"],req:1},{id:"ee_doneBy",l:"Date it will be complete",type:"date",show:()=>V("ee_done")==="Not yet"}]},
 {t:"3. Fuel",note:"R025-1b",f:[{id:"fuel",l:"Fuel",type:"select",o:["Piped natural gas","Propane","Diesel","Gasoline"],shared:1,req:1},{id:"fuelHrs",l:"Hours of runtime from fuel on site",type:"number",shared:1,show:()=>!V("fuel").startsWith("Piped"),req:1},{id:"fuelDist",l:"Fuel distributor",shared:1},
  {id:"ee_burn",l:"Fuel burn rate at full load",ph:"e.g., 3.6 gallons an hour",show:()=>CFLD("burn"),req:1},{id:"ee_limit",l:"Do local rules limit how much fuel you can store?",type:"select",o:["No","Yes"],req:1},{id:"ee_limitRule",l:"Which rule, and the limit",show:()=>V("ee_limit")==="Yes"},{id:"ee_store",l:"How fuel is stored",type:"area",ph:"e.g., two 100 lb propane cylinders strapped to the exterior wall",req:1},{id:"ee_refuel",l:"Refueling before, during and after an emergency",type:"area",def:1,req:1}]},
 {t:"4. Cooling",note:"R025-1a",f:[{id:"ee_cool",l:"Cooling equipment on emergency power",type:"select",o:["Central air conditioning","Portable spot coolers","Window or wall units","Mini-split units","Chiller"],req:1}]},
 {t:"5. Cooled area",note:"R025-1a",f:[{id:"ee_areas",l:"Rooms kept at 81°F or cooler",ph:"e.g., living room and dining room, or Entire facility",req:1},{id:"cooled",l:"Net square feet of the cooled area",shared:1,req:1},{id:"ee_people",l:"People in the cooled area (residents and staff)",type:"number",req:1},
  {id:"ee_beds",l:"Beds available in the cooled area?",type:"select",o:["Yes","No"],req:1},{id:"ee_monitor",l:"Temperature and resident monitoring",type:"area",def:1,req:1,cite:"R025-5"}]},
 {t:"6. Policies and procedures",note:"R025-5",f:[{id:"ee_train",l:"Staff training on emergency power",type:"area",def:1,req:1},{id:"ee_maint",l:"Maintenance and testing schedule",type:"area",def:1,req:1,cite:"R025-1c"}]},
 {t:"7. Carbon monoxide alarm",note:"R025-1d",f:[{id:"ee_coLoc",l:"Where the alarms are",req:1},{id:"ee_coMaint",l:"How they're maintained",type:"area",def:1,req:1}]},
 {t:"8. Supporting documents",get note(){return PBC()?"PBC-eecp":""},get src(){return PBC()?"":AHCAF.src},f:[{id:"ee_docs",l:"Documents you'll attach",type:"multi",get o(){return [...new Set([...EDOC,...CDOCS()])]},h:"Surveyday writes the generator policy, temperature log, maintenance checklist and resident notice. The letters come from your contractors."}]},
 {t:"Approval",f:[{id:"eecpStatus",l:"Status",type:"select",o:["Pending approval","Approved"],shared:1},{id:"eecp",l:"County approval date",type:"date",shared:1,show:()=>V("eecpStatus")!=="Pending approval"},{id:"ee_date",l:"Plan date",type:"date"},{id:"ee_first",l:"Is this the first submission, or a significant change?",type:"select",o:["No, an annual renewal","Yes"],cite:"R025-8"},{id:"ee_3p",l:"Third-party attestation contact and cell phone",show:()=>CFLD("thirdPartyContact"),req:1},{id:"ee_licensee",l:"Licensee or authorized representative who signs the attestation",h:"AHCA's sample format ends with the licensee's attestation that the plan meets Rule 59A-36.025.",req:1},{id:"ee_licTitle",l:"Their title",ph:"e.g., Owner, or Managing member"}]}]};
const ALLF=k=>S[k].flatMap(s=>s.f);
/* turn what a document says into this form's choices; anything that doesn't fit is left blank, never guessed */
const pick=(o,res)=>t=>{for(const [re,v] of res)if(re.test(t))return v;return o.find(x=>x.toLowerCase()===t.toLowerCase())||""};
const YN=t=>/^(yes|y|true|monitored)/i.test(t)?"Yes":/^(no|n|false|not)/i.test(t)?"No":"";
window.CPN={fp_spr:pick(SPR,[[/13d/i,SPR[0]],[/13r/i,SPR[1]],[/\b13\b/i,SPR[2]],[/no sprink|unsprink|not sprink/i,SPR[3]]]),fp_monitored:YN,ee_beds:YN,ee_limit:YN,ee_zone:YN,ee_nfpa110:YN,
 fp_elev:t=>/no elevators?|not applicable|n\/a|(?:do|does) not (?:contain|have)|without (?:an )?elevator/i.test(t)?"No elevators":/recall/i.test(t)?"Elevator with firefighter recall":/elevator/i.test(t)?"Elevator, not used during a fire":"",
 ee_bldg:t=>/multi|two.story|2.story/i.test(t)?"Stand-alone multi-story building":/part of|larger/i.test(t)?"Part of a larger building":/campus|more than one building|multiple buildings/i.test(t)?"Campus with more than one building":/single|one.story|1.story|stand.alone/i.test(t)?"Stand-alone single-story building":"",
 ee_cool:t=>/spot/i.test(t)?"Portable spot coolers":/split/i.test(t)?"Mini-split units":/window|wall/i.test(t)?"Window or wall units":/chiller/i.test(t)?"Chiller":/central|hvac/i.test(t)?"Central air conditioning":"",
 ee_switch:t=>/auto/i.test(t)?"Automatic transfer switch":/manual/i.test(t)?"Manual transfer switch":"",ee_people:t=>(t.replace(/,/g,"").match(/\d+/)||[""])[0]};
window.CPF=Object.fromEntries(["fire","eecp"].flatMap(k=>ALLF(k).filter(f=>!f.shared).map(f=>[f.id,f])));
const fv=f=>{if(has(B.d[f.id]))return String(B.d[f.id]);if(f.def&&DEF[f.id])return DEF[f.id]();return ""};
const shown=f=>!f.show||f.show();
try{if(B.d.ee_docs)B.d.ee_docs=String(B.d.ee_docs).replace("HVAC sufficiency letter (if residents move to an area of refuge)",EDOC[5])}catch(e){}
const missing=k=>ALLF(k).filter(f=>f.req&&shown(f)&&!has(fv(f)));

/* ---------------- your fire authority: what its county publishes, or an email to ask ---------------- */
const RSUM=id=>{try{return (window.SD_REGSUM||{})[id]||""}catch(e){return ""}};
const CRLI=rows=>rows.map(([t,src,u])=>`<li>${E(t)}<small>Source: <a href="${E(u)}" target="_blank" rel="noopener">${E(src)}</a></small></li>`).join("");
function jurHTML(){const cn=V("county"),rows=CRF("fire"),ex=rows.length?[]:(CO().extras||[]).filter(e=>/fire/i.test(e)),ahj=V("fireAHJ");
 const mail=`mailto:${encodeURIComponent(V("fp_ahjEm"))}?subject=${encodeURIComponent(`Fire safety plan review for an assisted living facility (${FAC()})`)}&body=${encodeURIComponent(`Hello,\n\nWe're preparing the fire safety plan (emergency action plan) for ${FAC()}, an assisted living facility at ${[V("addr"),V("city")].filter(Boolean).join(", ")}, for this year's review.\n\nCould you tell us:\n1. How you review ALF fire safety plans (portal, email or at the annual inspection), and any fee\n2. Any outline or items you require beyond NFPA 101's emergency plan contents\n3. Your fire watch requirements\n4. What the approval letter states and how long it's valid\n\nThank you,\n${ADMIN().name||""}\n${V("ph")||""}`)}`;
 return `<section class="cpjur"><h2>${E(ahj||"Your fire authority")}${cn?` · ${E(cn)} County`:""}</h2>
  ${rows.length||ex.length?`<ul>${CRLI(rows)}${ex.map(e=>`<li>${E(e)}<small>Source: ${E(cn)} County's published requirements</small></li>`).join("")}</ul>`
   :`<p>We haven't found anything ${cn?E(cn)+" County's":"your county's"} fire authorities publish beyond the statewide code. This plan follows the Florida Fire Prevention Code (NFPA 101) and the State Fire Marshal's rules for assisted living.</p>`}
  <p class="small muted">Every fire department and district can add its own items. Ask before your first submission.${ahj?"":" Add your fire authority below."} <a class="btn ghost sm" href="${mail}">Email ${E(ahj||"your fire marshal")} for their requirements</a></p></section>`}

function eecpJurHTML(){const cn=V("county"),rows=CRF("eecp"),oth=CRF("other"),docs=CDOCS();
 return `<section class="cpjur"><h2>${cn?E(cn)+" County":"Your county"}: what its EECP review asks</h2>
  ${rows.length?`<ul>${CRLI(rows)}</ul>`:`<p>We haven't found anything ${cn?E(cn)+" County publishes":"your county publishes"} for the EECP beyond Rule 59A-36.025 and AHCA's sample format, which this plan follows section by section.</p>`}
  ${docs.length?`<p class="small"><b>Documents ${E(cn)} County asks for:</b> ${docs.map(E).join("; ")}. Tick them under Supporting documents as you collect them.</p>`:""}
  ${oth.length?`<details><summary class="small">How ${E(cn)} County takes submissions</summary><ul>${CRLI(oth)}</ul></details>`:""}
  <p class="small muted">Checked against the county's published documents, ${E(CRA().checked||"")}. Counties update their forms; confirm with your county before you submit.</p></section>`}
/* ---------------- checks, each with its source ---------------- */
function checksOf(k){const C=[],add=(ok,t,id,f,lvl)=>C.push({ok:!!ok,t,id,f,lvl:lvl||"stop"});
 if(k==="fire"){const D=DRILL();
  add(has(V("fireAHJ")),"Name the fire authority that reviews and inspects this facility","FS-ahj","fireAHJ");
  add(has(V("fp_exit1"))&&has(V("fp_exit2")),"A primary and a secondary exit","FS-plan48","fp_exit1");
  add(has(V("fp_meet")),"An outside meeting place away from fire apparatus","FS-plan48","fp_meet");
  add(has(V("fp_sipRooms")),"A shelter-in-place procedure with the safest interior rooms","SP-sip","fp_sipRooms","warn");
  add(has(V("fp_elev")),"Say whether elevators are used (single-story homes: none)","FS-plan48","fp_elev");
  add(/two|four|twelve|six/i.test(fv({id:"fp_drills",def:1})),`Drills: ${D.n} a year, ${D.night} at night`,D.id,"fp_drills");
  add(has(V("fp_shifts")),"List your shifts so drills rotate across all of them",D.id,"fp_shifts");
  add(/every two months|every 2 months/i.test(fv({id:"fp_train",def:1})),"Review the plan with staff at least every two months","FS-plan33","fp_train");
  add(has(V("fp_alarm"))&&has(V("fp_extDesc")),"Describe the alarm, detection and extinguishers","FS-plan48","fp_alarm");
  add(/fire watch/i.test(fv({id:"fp_watch",def:1})),"A fire watch procedure for when the alarm or sprinklers are out of service",PBC()?"PBC-firewatch":"FS-watch","fp_watch");
  if(V("fireStatus")==="Approved"){const exp=has(V("fireDate"))?Date.parse(V("fireDate"))+365*864e5:0,sub=Date.parse(V("submit")||new Date().toISOString().slice(0,10));
   add(has(V("fireDate")),"The date on the approval letter","FS-ahj","fireDate");
   const w60=FLAG("within60")||PBC();
   if(exp)C.push({ok:exp-sub>60*864e5,t:"The approval doesn't expire within 60 days of submitting the CEMP",f:"fireDate",lvl:w60?"stop":"warn",...(PBC()?{id:"PBC-60"}:w60?SRC1("fire",/60 days/i):{id:"SP-expiring"})});
   if(exp&&FLAG("months12"))C.push({ok:exp>=sub,t:"The approval letter is dated within the last 12 months",f:"fireDate",lvl:"stop",...SRC1("fire",/12 months|within one year|every year|annual/i)})}
  if(FLAG("noInspection"))C.push({ok:true,t:"Send the fire authority's approval letter (or signed stamp) for the plan; the inspection report isn't accepted in its place",lvl:"tip",...SRC1("fire",/inspection/i)});
  if(FLAG("routes"))C.push({ok:true,t:"Attach maps of the fire evacuation routes (Building & maps makes them)",lvl:"tip",...SRC1("fire",/route/i)});
  if(FLAG("inspection")||FLAG("annualInsp"))C.push({ok:true,t:FLAG("annualInsp")?"Attach this year's passing fire inspection":"Attach the latest fire inspection report with the plan",lvl:"tip",...SRC1("fire",/inspection/i)});
  add(true,"Floor plan with exits, extinguishers, pull stations, the alarm panel and the meeting place: use the Fire Evacuation map from Building & maps","SP-firelog",null,"tip");
 }else{const need=minCool(),sq=num("cooled"),ppl=N("ee_people");
  C.push({ok:N("beds")>0,t:"Licensed beds",f:"beds",lvl:"stop",...(PBC()?{id:"PBC-eecp"}:AHCAF)});
  add(V("gen")&&V("gen")!=="None yet","Alternate power: a generator","R025-1a","gen");
  add(/air conditioning|spot coolers/i.test(V("ee_powers")),"The generator runs the cooling equipment","R025-1a","ee_powers");
  add(V("cooled")==="Entire facility"||sq>=need,`Cooled area at least ${need.toLocaleString("en-US")} sq ft (20 sq ft for each of ${Math.ceil(N("beds")*.8)} residents, 80% of ${N("beds")} beds)`,"R025-1a","cooled");
  if(ppl&&sq)add(sq/ppl>=20,`About ${Math.floor(sq/ppl)} sq ft per person in the cooled area (20 needed)`,"R025-1a","ee_people");
  add(V("fuel").startsWith("Piped")||N("fuelHrs")>=fuelNeed(),`At least ${fuelNeed()} hours of fuel on site for ${N("beds")} beds`,"R025-1b","fuelHrs");
  add(has(V("ee_coLoc")),"Where the carbon monoxide alarms are","R025-1d","ee_coLoc");
  add(true,"Maintenance and testing schedule","R025-1c","ee_maint");
  if(!CRF("eecp_docs").includes("electrical"))C.push({ok:/electrical/i.test(V("ee_docs")),t:"An electrical sufficiency letter from an engineer or licensed electrician",f:"ee_docs",lvl:"warn",...(PBC()?{id:"PBC-eecp"}:AHCAF)});
  for(const k of CRF("eecp_docs")){const d=(CRA().docs||{})[k];if(d)C.push({ok:V("ee_docs").split("|").includes(d),t:`${V("county")} County asks for: ${d}`,f:"ee_docs",lvl:"warn",...SRC1("eecp",DOCRE[k]||/./)})}
  C.push({ok:has(V("ee_licensee")),t:"The licensee's attestation, signed (AHCA's sample format ends with it)",f:"ee_licensee",lvl:"warn",src:"AHCA sample format for ALF EECP submission",u:"https://ahca.myflorida.com/health-quality-assurance/emergency-preparedness-resources.html"});
  if(V("ee_first")==="Yes")add(true,"Tell residents and their representatives in writing within 5 business days (the notice letter is written for you)","R025-8",null,"tip");
  add(true,"After approval, send AHCA proof within 30 days","R025-3b",null,"tip");
  add(true,"Send AHCA the consumer-friendly summary (written for you with the logs)","R025-3c",null,"tip");
  add(true,"Attach the approved EECP to every future CEMP submission, and keep a copy at the facility","R025-7b",null,"tip")}
 /* what this county adds, from its own published requirements */
 const kw=k==="fire"?/fire/i:/EECP|EPP|power plan|Environmental Control/i;
 for(const e of (CO().extras||[]))if(kw.test(e))C.push({ok:true,t:e,id:null,co:1,lvl:"tip"});
 return C.map(c=>({...c,miss:!!c.f&&missing(k).some(m=>m.id===c.f)}))}

/* ---------------- the documents (same engine as every CEMP attachment) ---------------- */
/* the document header names the plan itself, not the CEMP */
const HD=(a,t,lab)=>X().head(a,t).replace("Comprehensive Emergency Management Plan",lab);
const P=s=>`<p>${E(s).replace(/\n+/g,"</p><p>")}</p>`;
function renderFire(){const {page,head,foot,kv,sig,fd}=X();const D=DRILL(),A=ADMIN(),dt=V("fp_date")||new Date().toISOString().slice(0,10);
 const h2=t=>`<h3 style="margin:18px 0 6px">${E(t)}</h3>`;
 const rows=drillMonths().map(x=>[x.m,x.shift,x.night?"Night (residents sleeping)":""]);
 return page(`${HD("Appendix F","Fire safety plan","Fire Safety Plan (Emergency Action Plan)")}
 <p class="small">Prepared for ${E(V("fireAHJ")||"[fire authority]")} · Plan date ${E(fd(dt))}</p>
 ${kv([["Facility",E(FAC())],["Address",E([V("addr"),V("city"),"FL "+V("zip")].filter(Boolean).join(", "))],["Phone",E(V("ph")||V("ph24"))],["Administrator",E([A.name,A.phone].filter(Boolean).join(", "))],["Licensed beds",E(V("beds"))],["Building",E([V("stories")?V("stories")+" story":"",V("constr"),V("built")?"built "+V("built"):""].filter(Boolean).join(", "))],["Fire protection",E([V("fp_spr"),V("fp_monitored")==="Yes"?"monitored fire alarm":"fire alarm"].filter(Boolean).join("; "))]])}
 ${h2("Purpose")}<p>This plan sets out how staff protect residents, staff and visitors in a fire or similar emergency: reporting it, responding, evacuating or sheltering in place, drills and the building's fire protection systems. New staff are trained on it before working alone and all staff review it at least every two months. A copy is kept at the facility where all staff can reach it.</p>
 ${h2("Section 1 · Reporting emergencies")}${P(fv({id:"fp_report",def:1}))}${P(fv({id:"fp_panel",def:1}))}
 ${h2("Section 2 · Occupant and staff response")}${P(fv({id:"fp_race",def:1}))}${P(fv({id:"fp_ext",def:1}))}
 ${h2("Section 3 · Evacuation, relocation and shelter-in-place")}${P(fv({id:"fp_evac",def:1}))}${P(fv({id:"fp_account",def:1}))}${P(fv({id:"fp_reloc",def:1}))}<p><b>Shelter-in-place.</b> ${E(fv({id:"fp_sip",def:1}))}</p>
 ${h2("Section 4 · Elevators")}<p>${E(V("fp_elev")==="No elevators"||!V("fp_elev")?"The facility has no elevators, so this section doesn't apply.":V("fp_elev")==="Elevator with firefighter recall"?"Elevators are not used by residents or staff during a fire; they are recalled for fire department use.":"Elevators are not used during a fire.")}</p>
 ${h2("Section 5 · Fire drills and training")}${P(fv({id:"fp_drills",def:1}))}<table class="kv"><tr><th>Month</th><td><b>Shift</b></td><td><b>Night drill</b></td></tr>${rows.map(r=>`<tr><th>${E(r[0])}</th><td>${E(r[1])}</td><td>${E(r[2])}</td></tr>`).join("")}</table>${P(fv({id:"fp_train",def:1}))}
 ${h2("Section 6 · Fire protection systems")}${kv([["Fire alarm and detection",E(V("fp_alarm"))],["Pull stations and panel",E(V("fp_pull"))],...(V("fp_spr")!=="Not sprinklered"?[["Sprinklers",E([V("fp_spr"),V("fp_sprDesc")].filter(Boolean).join(", "))]]:[]),["Fire extinguishers",E(V("fp_extDesc"))],...(V("ee_coLoc")?[["Carbon monoxide alarms",E(V("ee_coLoc"))]]:[]),["Fire alarm service",E(V("fp_alarmCo"))],...(V("fp_sprCo")?[["Sprinkler service",E(V("fp_sprCo"))]]:[]),...(V("fp_extCo")?[["Extinguisher service",E(V("fp_extCo"))]]:[]),...(V("fp_monitored")==="Yes"?[["Monitoring company",E([V("fp_monitorCo"),V("fp_monitorPh")].filter(Boolean).join(", "))]]:[])])}
 ${h2("Section 7 · Other items required by the fire authority")}<p><b>Fire watch.</b> ${E(fv({id:"fp_watch",def:1}))}</p>${V("fp_other")?P(V("fp_other")):""}
 <p><b>Attachments:</b> evacuation floor plan with exits, the meeting place, extinguishers, pull stations, alarm panel and smoke detectors marked; Fire Drill Log; Fire Watch Log; Staff Training Record.</p>
 <p>Approved by the administrator:</p>${sig([[A.name||"","Administrator",""]])}${foot("Appendix F","Fire safety plan")}`)}
const logTable=(cols,n)=>`<table class="kv" style="width:100%"><tr>${cols.map(c=>`<td><b>${E(c)}</b></td>`).join("")}</tr>${Array.from({length:n},()=>`<tr>${cols.map(()=>"<td style=\"height:26px\"></td>").join("")}</tr>`).join("")}</table>`;
function renderFireLogs(){const {page,head,foot}=X();
 return page(`${HD("Appendix F","Fire drill log","Fire Safety Plan")}<h2>Fire Drill Log</h2><p class="small">Emergency egress and relocation drills: ${E(DRILL().txt)}.</p>${logTable(["Date","Time","Shift","Staff on duty","Residents","Time to evacuate","Problems and fixes","Conducted by"],14)}${foot("Appendix F","Fire drill log")}`)
  +page(`${HD("Appendix F","Fire watch log","Fire Safety Plan")}<h2>Fire Watch Log</h2><p class="small">Patrol the whole building ${PBC()?"every 15 minutes":"as often as the fire authority directs"}; record every round. ${PBC()?"Send the log to the Fire Marshal as directed.":""}</p>${logTable(["Date","Time","Areas checked","Findings","Action taken","Fire watch person"],22)}${foot("Appendix F","Fire watch log")}`)
  +page(`${HD("Appendix F","Staff training record","Fire Safety Plan")}<h2>Staff Training Record: Fire Safety Plan</h2><p class="small">Reviewed with staff at least every two months; new staff before working alone.</p>${logTable(["Date","Staff member","Topics (exits, R.A.C.E., P.A.S.S., shelter-in-place)","Trainer","Staff signature"],18)}${foot("Appendix F","Staff training record")}`)}
function renderEecp(){const {page,head,foot,kv,sig,fd}=X();const A=ADMIN(),dt=V("ee_date")||new Date().toISOString().slice(0,10),sq=num("cooled");
 const h2=t=>`<h3 style="margin:18px 0 6px">${E(t)}</h3>`;
 return page(`${HD("Appendix G","Emergency Environmental Control Plan","Emergency Environmental Control Plan")}
 <p class="small">Rule 59A-36.025, F.A.C. · Plan date ${E(fd(dt))}</p>
 ${h2("1. Facility information")}${kv([["Facility",E(FAC())],["Address",E([V("addr"),V("city"),"FL "+V("zip")].filter(Boolean).join(", "))],["Administrator",E([A.name,A.phone].filter(Boolean).join(", "))],["AHCA license",E(V("lic")||"Pending")],["Licensed beds",E(V("beds"))],["The facility is",E(V("ee_bldg"))],["In a mandatory evacuation zone",E(V("ee_zone"))],["Details",E(V("ee_details"))]])}
 ${h2("2. Alternate power source")}${kv([["Generator",E(V("gen"))],["Make, model and size",E(V("genMake"))],...(V("ee_gen2")?[["Second generator",E(V("ee_gen2"))]]:[]),...[["Serial number","ee_serial"],["Rated output","ee_kw"],["Voltage and phase","ee_volts"],["NFPA 110 Level 1","ee_nfpa110"],["Location and debris protection","ee_genLoc"],["Last maintenance inspection","ee_lastInsp"],["Utility customer and meter number","ee_meter"]].filter(([,k])=>V(k)).map(([l,k])=>[l,E(k==="ee_lastInsp"?fd(V(k)):V(k))]),["It powers",E(V("ee_powers"))],["Transfer switch",E(V("ee_switch"))],["In place",E(V("ee_done")==="Not yet"?"Will be complete by "+fd(V("ee_doneBy")):"Complete")]])}
 ${h2("3. Fuel")}${kv([["Fuel",E(V("fuel"))],...(V("fuel").startsWith("Piped")?[]:[["Runtime from fuel on site",E(V("fuelHrs")+" hours")]]),["Distributor",E(V("fuelDist")||"Self-supplied")],...(V("ee_burn")?[["Burn rate at full load",E(V("ee_burn"))]]:[]),["Local storage limits",E(V("ee_limit")==="Yes"?V("ee_limitRule"):"None")],["Storage",E(V("ee_store"))]])}<p><b>Refueling.</b> ${E(fv({id:"ee_refuel",def:1}))}</p>
 ${h2("4. Cooling method")}<p>${E(V("ee_cool"))}, powered by the alternate power source.</p>
 ${h2("5. Cooled area")}${kv([["Rooms kept at 81°F or cooler",E(V("ee_areas"))],["Net square feet",E(V("cooled")==="Entire facility"?"Entire facility":sq.toLocaleString("en-US"))],["Required minimum",E(minCool().toLocaleString("en-US")+" sq ft (20 sq ft × 80% of licensed beds)")],["People in the cooled area",E(V("ee_people"))],["Beds in the cooled area",E(V("ee_beds"))]])}<p><b>Monitoring.</b> ${E(fv({id:"ee_monitor",def:1}))}</p>
 ${h2("6. Policies and procedures")}<p><b>Training.</b> ${E(fv({id:"ee_train",def:1}))}</p><p><b>Maintenance and testing.</b> ${E(fv({id:"ee_maint",def:1}))}</p><p>The facility also keeps written policies for running cooling devices, keeping medications and ice cold, checking residents for heat injury and getting emergency medical help (attached).</p>
 ${h2("7. Carbon monoxide alarm")}${kv([["Location",E(V("ee_coLoc"))],["Maintenance",E(fv({id:"ee_coMaint",def:1}))]])}
 ${h2("8. Supporting documentation")}<ul>${(V("ee_docs")||"").split("|").filter(Boolean).map(x=>`<li>${E(x)}</li>`).join("")||"<li>Generator policies and procedures</li><li>Floor plan with the cooled area outlined</li>"}</ul>
 <p>A copy of this plan, and of the written notice to residents and their representatives, is kept at the facility.${V("ee_3p")?` Third-party attestation contact: ${E(V("ee_3p"))}.`:""}</p>
 ${h2("Licensee attestation")}<p>I attest that this Emergency Environmental Control Plan for ${E(FAC())} meets the requirements of Rule 59A-36.025, F.A.C., that the information in it is true and correct, and that the facility will keep the alternate power source, fuel and cooling equipment described here in working order.</p>
 ${sig([[V("ee_licensee")||"",V("ee_licTitle")||"Licensee or authorized representative",""],[A.name||"","Administrator",""]])}${foot("Appendix G","EECP")}`)}
function renderEecpAtt(){const {page,head,foot,sig,fd,kv}=X();const A=ADMIN();
 return page(`${HD("Appendix G","Generator policy","Emergency Environmental Control Plan")}<h2>Emergency Power: Policies and Procedures</h2>
  <h3>Starting emergency power</h3><p>${E(fv({id:"ee_train",def:1}))}</p>
  <h3>Cooling devices</h3><p>The ${E((V("ee_cool")||"cooling equipment").toLowerCase())} run on emergency power to keep ${E(V("ee_areas")||"the cooled area")} at 81°F or cooler for at least 96 hours.</p>
  <h3>Medications, food and ice</h3><p>The refrigerator stays on emergency power. Medications that need refrigeration are checked during temperature rounds; ice and coolers are used if the refrigerator fails.</p>
  <h3>Wellness checks for heat injury</h3><p>${E(fv({id:"ee_monitor",def:1}))}</p>
  <h3>Emergency medical help</h3><p>Staff call 911 for any resident with signs of heat stroke or a medical emergency, and notify the resident's representative and physician.</p>
  <h3>Maintenance and testing</h3><p>${E(fv({id:"ee_maint",def:1}))}</p>${sig([[A.name||"","Administrator",""]])}${foot("Appendix G","Policies")}`)
 +page(`${HD("Appendix G","Temperature log","Emergency Environmental Control Plan")}<h2>Cooled Area Temperature Log</h2><p class="small">Every 2 hours during a power outage. Keep the cooled area at 81°F or cooler.</p>${logTable(["Date","Time","Temperature (°F)","Residents checked","Action taken","Staff initials"],24)}${foot("Appendix G","Temperature log")}`)
 +page(`${HD("Appendix G","Generator maintenance checklist","Emergency Environmental Control Plan")}<h2>Generator Maintenance and Testing Log</h2><p class="small">${E(V("genMake")||"Generator")} · ${E(V("fuel"))}</p>${logTable(["Date","Weekly / monthly / yearly","Run time and load","Fuel level","Cooling and refrigerator running?","Problems and fixes","Initials"],20)}${foot("Appendix G","Maintenance checklist")}`)
 +page(`${HD("Appendix G","Resident notice","Emergency Environmental Control Plan")}<p>${E(fd(new Date().toISOString().slice(0,10)))}</p><p>Dear Resident and Representative,</p>
  <p>${E(FAC())} has an Emergency Environmental Control Plan, as Florida law requires (Rule 59A-36.025, F.A.C.). If the power goes out, our ${E(V("gen")==="Portable"?"portable":"standby")} generator runs ${E((V("ee_cool")||"cooling equipment").toLowerCase())} to keep ${E(V("ee_areas")||"a cooled area")} at 81°F or cooler for at least 96 hours, with ${E(V("fuel").startsWith("Piped")?"piped natural gas":fuelNeed()+" hours of fuel")} on site. Staff check temperatures and residents regularly until power is restored.</p>
  <p>A copy of the plan is available at the facility. Please call ${E(A.name||"the administrator")}${A.phone?" at "+E(A.phone):""} with any questions.</p><p>Sincerely,</p>${sig([[A.name||"","Administrator",""]])}${foot("Appendix G","Resident notice")}`)
 +page(`${HD("Appendix G","Consumer-friendly summary","Emergency Environmental Control Plan")}<h2>Emergency Power Plan: Summary for Residents and Families</h2><p class="small">For AHCA, which posts each facility's summary (Rule 59A-36.025(3)(c), F.A.C.). Send it the way AHCA asks after the county approves the plan.</p>
  ${kv([["Facility",E(FAC())],["Address",E([V("addr"),V("city"),"FL "+V("zip")].filter(Boolean).join(", "))],["Licensed beds",E(V("beds"))]])}
  <p><b>If the power goes out:</b> a ${E(V("gen")==="Portable"?"portable":"permanently installed standby")} generator${V("genMake")?` (${E(V("genMake"))})`:""} runs ${E((V("ee_cool")||"the cooling equipment").toLowerCase())} to keep ${E(V("ee_areas")||"a cooled area")} at 81°F or cooler for at least 96 hours.</p>
  <p><b>Fuel:</b> ${E(V("fuel").startsWith("Piped")?"piped natural gas from the utility":`${V("fuel")||"fuel"} stored on site for about ${V("fuelHrs")||fuelNeed()} hours, topped off before storms, with deliveries arranged during an outage`)}.</p>
  <p><b>Cooled space:</b> ${E(V("cooled")==="Entire facility"?"the entire facility":(num("cooled")?num("cooled").toLocaleString("en-US")+" square feet":"the cooled area"))}, with at least 20 square feet for each resident.</p>
  <p><b>Staff:</b> trained every year to start the generator, check temperatures every two hours during an outage, and watch residents for heat-related illness.</p>
  <p>Questions: ${E(A.name||"the administrator")}${A.phone?", "+E(A.phone):""}.</p>${foot("Appendix G","Consumer-friendly summary")}`)}

const DOCS={fireplan:{kind:"fire",app:"Appendix F",title:"Fire safety plan",why:"Your fire authority reviews it in the Life Safety Code's order; the CEMP attaches its approval letter.",r:renderFire,file:"F - Fire Safety Plan"},
 firelogs:{kind:"fire",app:"Appendix F",title:"Fire drill, fire watch and training logs",why:"Reviewers and inspectors ask to see the logs the plan refers to.",r:renderFireLogs,file:"F - Fire Logs",logs:1},
 eecpplan:{kind:"eecp",app:"Appendix G",title:"Emergency Environmental Control Plan",why:"The county reviews it with the same sections as its worksheet.",r:renderEecp,file:"G - EECP"},
 eecpatt:{kind:"eecp",app:"Appendix G",title:"Generator policy, logs, resident notice and consumer-friendly summary",why:"Counties ask for the generator policies and procedures with the plan.",r:renderEecpAtt,file:"G - EECP Policies and Logs",logs:1}};
const writing=k=>{try{return planPath(k)==="write"}catch(e){return false}};
{const x=X();window.CP_FN={};
 for(const [id,o] of Object.entries(DOCS)){window.CP_FN[id]=o.file;
  const gaps=()=>o.logs?[]:missing(o.kind).map(f=>f.l);
  x.G[id]={app:o.app,title:o.title,why:o.why,cp:o.kind,need:()=>writing(o.kind),spec:()=>[],ruleOK:()=>true,gaps,ready:()=>!gaps().length,render:()=>o.r(),__w:1,needWhat:""}}
 x.ORDER.push(["Appendix F · Fire safety plan",["fireplan","firelogs"]],["Appendix G · EECP",["eecpplan","eecpatt"]])}

/* ---------------- the writer screens ---------------- */
const VK={fireplan:"fire",eecpplan:"eecp"},TITLE={fire:"Fire safety plan",eecp:"Emergency Environmental Control Plan (EECP)"},APPX={fire:"Appendix F",eecp:"Appendix G"};
const ctl=f=>{const id="cp-"+f.id,v=fv(f);
 if(f.type==="select")return `<select id="${id}" data-cp="${f.id}">${["",...f.o].map(o=>`<option value="${E(o)}"${o===v?" selected":""}>${E(o||"Choose…")}</option>`).join("")}</select>`;
 if(f.type==="area")return `<textarea id="${id}" data-cp="${f.id}" rows="${f.def?5:3}"${f.ph?` placeholder="${E(f.ph)}"`:""}>${E(v)}</textarea>`;
 if(f.type==="multi"){const on=v.split("|");return `<div class="cpm" role="group" aria-labelledby="${id}-l">${f.o.map((o,i)=>`<label><input type="checkbox" data-cpm="${f.id}" value="${E(o)}"${on.includes(o)?" checked":""}> ${E(o)}</label>`).join("")}</div>`}
 return `<input id="${id}" data-cp="${f.id}" type="${f.type==="number"?"number":f.type==="date"?"date":"text"}" value="${E(v)}"${f.ph?` placeholder="${E(f.ph)}"`:""}>`};
function render(view){const k=VK[view],el=document.getElementById("v-"+view);if(!el)return;
 const C=checksOf(k),open=C.filter(c=>!c.ok&&c.lvl!=="tip"),miss=missing(k),tot=ALLF(k).filter(f=>f.req&&shown(f)).length,pct=tot?Math.round(100*(tot-miss.length)/tot):100;
 const st=(B.d._plan||{})[k]||{},docs=Object.entries(DOCS).filter(([,o])=>o.kind===k);
 el.innerHTML=`<div class="cp">
  <p class="eyebrow">${APPX[k]} · written with Surveyday</p><h1>${TITLE[k]}</h1>
  <p class="muted cplead">${k==="fire"?`Written in the order fire reviewers read it (Life Safety Code 4.8.2.1). Anything the CEMP already knows is filled in; change any wording to match how your facility works.`:`Written in AHCA's eight-section EECP format, the order county worksheets follow (Rule 59A-36.025). Your CEMP's generator, fuel and cooled-area answers are reused here.`}</p>
  <div class="cpbar"><div class="cpprog"><b>${pct}%</b><span>${miss.length?`${miss.length} answer${miss.length>1?"s":""} to go`:"Every section is answered"}</span><i style="--p:${pct}%"></i></div>
   <label class="btn ghost sm">Read last year's approved plan<input type="file" accept=".pdf,image/*" data-cpimp="${k}" hidden></label>
   ${docs.map(([id,o])=>`<button type="button" class="btn ${o.logs?"ghost ":""}sm" data-cpdoc="${id}">${o.logs?"Logs and forms":"Preview and download"}</button>`).join("")}</div>
  ${k==="fire"?jurHTML():eecpJurHTML()}
  ${st.busy?`<p class="small"><span class="spin" aria-hidden="true"></span> Reading ${E(st.doc)}…</p>`:st.at?`<p class="small">Read ${(st.all||[]).length} details from ${E((st.docs||[st.doc]).join(" and "))}. Check each one below.</p>`:""}
  <section class="cpchk" aria-labelledby="cpck"><h2 id="cpck">${open.length?`Before you send it: ${open.length} to fix`:"Ready for review"}</h2><ul>${C.map(c=>`<li class="${c.ok?(c.lvl==="tip"?"tip":"ok"):c.lvl}">${c.f&&!c.ok?`<a href="#cp-${c.f}" data-cpfocus="${c.f}">${E(c.t)}</a>`:E(c.t)}<small>${c.src?`Source: ${E(c.src)}`:c.co?`Source: ${E(V("county"))} County's published requirements`:E(cite(c.id))}</small></li>`).join("")}</ul></section>
  ${S[k].map((s,si)=>{const fs=s.f.filter(shown),m=fs.filter(f=>f.req&&!has(fv(f))).length;return `<section class="cpsec" aria-labelledby="cps${si}"><div class="cpsh"><h2 id="cps${si}">${E(s.t)}</h2>${m?`<span class="pill">${m} to answer</span>`:`<span class="pill ok">Done</span>`}</div>${s.note?`<p class="small muted">${E(cite(s.note))}</p>`:s.src?`<p class="small muted">Source: ${E(s.src)}</p>`:""}
   <div class="cpf">${fs.map(f=>`<div class="cpfi${f.type==="area"||f.type==="multi"?" w":""}"><label for="cp-${f.id}" id="cp-${f.id}-l">${E(f.l)}${f.shared?` <span class="muted small">· shared with your CEMP</span>`:""}</label>${ctl(f)}${f.h?`<small class="muted">${E(f.h)}</small>`:""}${(B.d._src||{})[f.id]&&(B.d._src[f.id]||{}).doc?`<small class="srcb">From ${E(B.d._src[f.id].doc)}, page ${B.d._src[f.id].page||1}</small>`:""}${f.def&&has(B.d[f.id])?`<button type="button" class="link small" data-cpreset="${f.id}">Use the suggested wording</button>`:""}</div>`).join("")}</div></section>`}).join("")}
  <p class="small muted cpfoot">${k==="fire"?"Your fire authority decides what it approves; some add their own items. Ask them before your first submission.":"Your county reviews and approves the EECP. After approval, send AHCA proof within 30 days (Rule 59A-36.025(3)(b), F.A.C.)."}</p></div>`}
const repaint=()=>{if(B.VIEW&&VK[B.VIEW])render(B.VIEW)};
document.addEventListener("change",e=>{const t=e.target;if(t.dataset&&t.dataset.cp){B.d[t.dataset.cp]=t.value;save();try{refresh()}catch(x){}repaint();const n=document.getElementById(t.id);n&&t.tagName!=="SELECT"&&0}
 else if(t.dataset&&t.dataset.cpm){const k=t.dataset.cpm;B.d[k]=[...document.querySelectorAll(`[data-cpm="${k}"]:checked`)].map(x=>x.value).join("|");save();repaint()}
 else if(t.dataset&&t.dataset.cpimp&&t.files&&t.files.length){const k=t.dataset.cpimp;(async()=>{for(const f of t.files){try{await planExtract(f,k)}catch(x){console.warn(x)}}repaint()})();repaint()}});
document.addEventListener("click",e=>{const t=e.target.closest("[data-cpdoc],[data-cpreset],[data-cpfocus],[data-ppath]");if(!t)return;
 if(t.dataset.cpdoc){X().WS.open(t.dataset.cpdoc);return}
 if(t.dataset.cpreset){delete B.d[t.dataset.cpreset];save();repaint();return}
 if(t.dataset.cpfocus){e.preventDefault();const n=document.getElementById("cp-"+t.dataset.cpfocus);if(n){n.scrollIntoView({block:"center"});n.focus({preventScroll:true})}return}
 if(t.dataset.ppath&&/\|write$/.test(t.dataset.ppath)){const k=t.dataset.ppath.split("|")[0];setTimeout(()=>go(k==="fire"?"fireplan":"eecpplan"),0)}});
const drillMonths=()=>{const D=DRILL(),shifts=V("fp_shifts").split(/[,;]|\band\b/).map(x=>x.trim()).filter(Boolean),sh=i=>shifts.length?shifts[i%shifts.length]:"";
 return D.n===12?Array.from({length:12},(_,i)=>({m:new Date(2000,i,1).toLocaleString("en-US",{month:"long"}),shift:sh(i),night:i%3===2})):["January","March","May","July","September","November"].map((m,i)=>({m,shift:sh(i),night:i===1||i===4}))};
window.CP={drillMonths,render,checksOf,missing:k=>missing(k).map(f=>f.id),DRILL,minCool,fuelNeed,DOCS:Object.keys(DOCS)};
if(B.VIEW&&VK[B.VIEW])render(B.VIEW);
})();
