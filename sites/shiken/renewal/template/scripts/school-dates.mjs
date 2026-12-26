// {{SCHOOL_COUNT:chugaku}} {{SCHOOL_PEAK:chugaku}} {{SCHOOL_PEAKN:chugaku}} {{SCHOOL_DATES:chugaku}} (and :koukou) in an article:
// counted from the school pages at build time, so the numbers follow the pages that exist.  The day counted is the first date written in the "試験日" fact.
const LABELS=['試験日','適性検査の日','検査日'];
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
export function firstExamDay(school){
 const facts=new Map(school.facts);
 const value=LABELS.map(k=>facts.get(k)).find(Boolean)||'';
 const m=/(?:(20\d\d)年)?(\d{1,2})月(\d{1,2})日/.exec(value);
 if(!m)return null;
 const month=Number(m[2]),day=Number(m[3]);
 // the 2027 entrance exams: December belongs to 2026
 const year=m[1]?Number(m[1]):month>=9?2026:2027;
 return `${year}-${String(month).padStart(2,'0')}-${String(day).padStart(2,'0')}`;
}
const label=iso=>{const [y,m,d]=iso.split('-').map(Number);return `${m}月${d}日(${'日月火水木金土'[new Date(Date.UTC(y,m-1,d)).getUTCDay()]})`;};
export function schoolDates(schools){
 const days=new Map();
 for(const s of Object.values(schools)){const iso=firstExamDay(s);if(!iso)continue;(days.get(iso)??days.set(iso,[]).get(iso)).push(s);}
 const list=[...days].sort((a,b)=>a[0].localeCompare(b[0]));
 const count=list.reduce((n,[,l])=>n+l.length,0);
 const peak=list.reduce((a,b)=>b[1].length>a[1].length?b:a,list[0]);
 return {list,count,peak};
}
function table(kind,{list}){
 const rows=list.map(([iso,l])=>`<tr><td>${label(iso)}</td><td class="num">${l.length}件</td></tr>`).join('');
 const detail=list.map(([iso,l])=>`<h3>${label(iso)}の${l.length}件</h3><ul>${[...l].sort((a,b)=>a.pref.localeCompare(b.pref,'ja')||a.slug.localeCompare(b.slug)).map(s=>`<li><a href="/${kind}/${s.slug}/">${esc(s.name)}</a>(${esc(s.pref)})</li>`).join('')}</ul>`).join('');
 return `<div class="tablewrap"><table class="ed-table"><caption>試験の最初の日ごとの件数(当サイトの掲載分)</caption><thead><tr><th>試験の最初の日</th><th class="num">件数</th></tr></thead><tbody>${rows}</tbody></table></div>${detail}`;
}
export function fillSchoolDates(legacy,sets){
 const stats=Object.fromEntries(Object.entries(sets).filter(([,s])=>Object.keys(s).length).map(([k,s])=>[k,schoolDates(s)]));
 const fill=text=>text.replace(/\{\{SCHOOL_(COUNT|PEAKN|PEAK|DATES):(chugaku|koukou)\}\}/g,(m,what,kind)=>{
  const s=stats[kind];if(!s||!s.count)throw new Error('no school pages for '+m);
  return what==='COUNT'?String(s.count):what==='PEAKN'?String(s.peak[1].length):what==='PEAK'?label(s.peak[0]):table(kind,s);
 });
 return Object.fromEntries(Object.entries(legacy).map(([slug,d])=>[slug,JSON.stringify(d).includes('{{SCHOOL_')?{...d,answer:fill(d.answer),description:fill(d.description),sections:d.sections.map(x=>({...x,html:fill(x.html)}))}:d]));
}
