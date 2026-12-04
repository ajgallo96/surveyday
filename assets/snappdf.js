/* A small PDF writer for the facility snapshot: letter pages, Helvetica, wrapped text, no libraries.
   SDPDF(model) -> base64 string of the PDF. model = {title, sub, sections:[{h, items:[{b, t, s, r}]}], foot} */
(function(){
const W=[278,278,355,556,556,889,667,191,333,333,389,584,278,333,278,278,556,556,556,556,556,556,556,556,556,556,278,278,584,584,584,556,1015,667,667,722,722,667,611,778,722,278,500,667,556,833,722,778,667,778,722,667,611,722,667,944,667,667,611,278,278,278,469,556,333,556,556,500,556,556,278,556,556,222,222,500,222,833,556,556,556,556,333,500,278,556,500,722,500,500,500,334,260,334,584];
const WIN={"’":146,"‘":145,"“":147,"”":148,"–":150,"—":151,"•":149,"·":183,"…":133};
const code=ch=>{const c=ch.charCodeAt(0);if(c>=32&&c<127)return c;if(WIN[ch])return WIN[ch];if(c>=160&&c<256)return c;return 63};
const width=(s,size,bold)=>{let w=0;for(const ch of s){const c=code(ch);w+=(c>=32&&c<127?W[c-32]:556)}return w*size/1000*(bold?1.06:1)};
const pdfStr=s=>{let o="";for(const ch of s){const c=code(ch);o+=c===40||c===41||c===92?"\\"+ch:c>126?"\\"+c.toString(8).padStart(3,"0"):String.fromCharCode(c)}return "("+o+")"};
const wrap=(s,size,bold,max)=>{const out=[];for(const para of String(s||"").split(/\n/)){let line="";for(const w of para.split(/\s+/).filter(Boolean)){const t=line?line+" "+w:w;if(width(t,size,bold)>max&&line){out.push(line);line=w}else line=t}out.push(line)}return out};
window.SDPDF=m=>{
  const PW=612,PH=792,M=54,TW=PW-2*M,pages=[];let cs="",y=0;
  const G="0.043 0.353 0.263",INK="0.1 0.14 0.125",MUT="0.35 0.4 0.37",LINE="0.87 0.9 0.87";
  const newPage=()=>{if(cs)pages.push(cs);cs="";y=PH-M;if(pages.length){txt("Facility snapshot · "+m.title,M,PH-34,8,false,MUT);y=PH-M-6}};
  const txt=(s,x,yy,size,bold,col)=>{cs+=`BT ${col||INK} rg /${bold?"F2":"F1"} ${size} Tf ${x.toFixed(2)} ${yy.toFixed(2)} Td ${pdfStr(s)} Tj ET\n`};
  const need=h=>{if(y-h<M+24)newPage()};
  const para=(s,size,bold,col,indent=0,gap=1.35)=>{for(const l of wrap(s,size,bold,TW-indent)){need(size*gap);y-=size*gap;txt(l,M+indent,y,size,bold,col)}};
  newPage();
  /* header band */
  cs+=`${G} rg 0 ${PH-96} ${PW} 96 re f\n`;txt("Surveyday",M,PH-44,13,true,"1 1 1");txt("Free facility snapshot",M+76,PH-44,10,false,"0.8 0.9 0.85");
  txt(m.title,M,PH-72,19,true,"1 1 1");if(m.sub)txt(m.sub,M,PH-88,10,false,"0.85 0.93 0.89");y=PH-112;
  for(const sec of m.sections){need(40);y-=14;cs+=`${LINE} RG 0.8 w ${M} ${y+4} m ${PW-M} ${y+4} l S\n`;y-=4;para(sec.h,13.5,true,G);y-=2;
    for(const it of sec.items){need(30);y-=5;if(it.b)para(it.b+(it.r?"  ·  "+it.r:""),10.5,true,INK);if(it.t)para(it.t,9.8,false,INK,0,1.4);if(it.s)para(it.s,8.3,false,MUT)}}
  y-=10;if(m.foot)para(m.foot,8.2,false,MUT);
  pages.push(cs);
  /* objects */
  const objs=[];const add=s=>{objs.push(s);return objs.length};
  const cat=add(""),pagesId=add(""),f1=add("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"),f2=add("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>");
  const kids=[];pages.forEach((c,i)=>{const foot=`BT ${MUT} rg /F1 8 Tf ${M} 30 Td ${pdfStr("Surveyday is an independent company, not affiliated with AHCA or any county emergency management office.   Page "+(i+1)+" of "+pages.length)} Tj ET\n`;
    const body=c+foot,ct=add(`<< /Length ${body.length} >>\nstream\n${body}endstream`);kids.push(add(`<< /Type /Page /Parent ${pagesId} 0 R /MediaBox [0 0 ${PW} ${PH}] /Resources << /Font << /F1 ${f1} 0 R /F2 ${f2} 0 R >> >> /Contents ${ct} 0 R >>`))});
  objs[cat-1]=`<< /Type /Catalog /Pages ${pagesId} 0 R >>`;objs[pagesId-1]=`<< /Type /Pages /Kids [${kids.map(k=>k+" 0 R").join(" ")}] /Count ${kids.length} >>`;
  let out="%PDF-1.4\n%\xe2\xe3\xcf\xd3\n";const off=[];objs.forEach((o,i)=>{off.push(out.length);out+=`${i+1} 0 obj\n${o}\nendobj\n`});
  const xo=out.length;out+=`xref\n0 ${objs.length+1}\n0000000000 65535 f \n`+off.map(o=>String(o).padStart(10,"0")+" 00000 n \n").join("")+`trailer\n<< /Size ${objs.length+1} /Root ${cat} 0 R >>\nstartxref\n${xo}\n%%EOF`;
  return btoa(out);
};
})();
