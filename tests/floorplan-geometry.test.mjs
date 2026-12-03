// Floor plan geometry regression: walls a few inches apart line up, and an overlapping room is trimmed. Run: node --test tests/*.test.mjs
import fs from "fs";
const src=fs.readFileSync(new URL("../cemp/index.html", import.meta.url),"utf8");
const grab=name=>{const i=src.indexOf("\n"+name+"=");if(i<0)throw name;let j=src.indexOf("\n",i+1);while(/^ /.test(src.slice(j+1,j+2)))j=src.indexOf("\n",j+1);return src.slice(i,j)};
const g2s=grab("const G2").replace(/^\s*const G2/,"globalThis.G2");
let code=g2s+"\nglobalThis.BLD={};\n";
for(const n of ["BLD.contour","BLD.dp","BLD.ortho","BLD.minus","BLD.square","BLD.iou"])code+=grab(n)+"\n";
(0,eval)(code);
const R=(x0,y0,x1,y1)=>[[x0,y0],[x1,y0],[x1,y1],[x0,y1]];
// gap of 0.5 ft and a 0.4 ft overlap between three rooms in a row
let rooms=[R(0,0,10,10),R(10.5,0,20,10),R(19.6,0,30,10.3)];
let Q=BLD.square(rooms.map(r=>r.map(p=>[...p])),1.25);
console.log("squared:",JSON.stringify(Q));
const ok1=Q[0][1][0]===Q[1][0][0]&&Q[1][1][0]===Q[2][0][0];
console.log("shared walls:",ok1, "iou01",BLD.iou(Q[0],Q[1]).toFixed(3),"iou12",BLD.iou(Q[1],Q[2]).toFixed(3));
// big overlap: smaller room trimmed by larger
const big=R(0,0,20,20),sm=R(15,5,30,15);const m=BLD.minus(sm,big,.5);console.log("minus:",JSON.stringify(m&&m.pts),"area",m&&m.area,"(expect 100)");
if(!(ok1&&m&&Math.abs(m.area-100)<8))process.exit(1);
// sketch import: names come only from sub-area codes, and the drawing adds up to the square footage on record
{
  for (const n of ["BLD.fromSketch","BLD.weld","BLD.SUB","BLD.title","BLD.living"]) (0,eval)(grab(n).replace(/^\s*/,""));
  const rect=(x0,y0,x1,y1)=>[[x0,y0],[x1,y0],[x1,y1],[x0,y1]];
  const regs=[{area:40000,pts:rect(0,0,200,200),col:[255,255,200]},{area:10000,pts:rect(200,0,300,100),col:[200,255,255]}];
  const subs=[{code:"BAS",desc:"Base Area",sqft:2500},{code:"FOP",desc:"Finished Open Porch",sqft:625}];
  const sk=BLD.fromSketch(regs,subs);const names=sk.rooms.map(r=>r.name).sort().join(",");
  const tot=sk.rooms.reduce((t,r)=>t+G2.area(r.pts),0);
  console.log("sketch names:",names,"total",tot);
  if(names!=="Living area,Porch"||Math.abs(tot-3125)/3125>.05)process.exit(1);
}
