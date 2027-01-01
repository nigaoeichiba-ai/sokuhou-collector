// The page of one junior high school entrance exam (/chugaku/<slug>/) and the list of them (/chugaku/).   (owner 2026-12-10, desk 2026-12-17)
// One page = one file chugaku/<slug>.json.  Only the days checked against the school's own announcement are written.
import {readFile,readdir} from 'node:fs/promises';
import {affiliateSection} from '../dist/affiliate.js';
import {jpDate} from './legacy-pages.mjs';
import {shell} from './shikaku-pages.mjs';

export const SECTIONS=[['schedule','日程と出願'],['eligibility','受験できる人'],['cost','受験料'],['flow','出願と試験の流れ'],['action','今日からやること']];
export const REGIONS=['北海道・東北','関東','中部','近畿','中国・四国','九州・沖縄'];
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const REQUIRED=['slug','name','region','pref','kind','published','checked','title','h1','description','answer','facts','faq'];
export function problemsOf(slug,d){
 const out=[];
 for(const k of REQUIRED)if(d[k]===undefined||d[k]==='')out.push(`${slug}: "${k}" is missing`);
 if(d.slug!==slug)out.push(`${slug}: the slug in the file is "${d.slug}"`);
 if(d.region&&!REGIONS.includes(d.region))out.push(`${slug}: unknown region "${d.region}"`);
 for(const [key] of SECTIONS)if(!d.sections?.[key]?.html)out.push(`${slug}: section "${key}" is missing`);
 if((d.faq||[]).length<3)out.push(`${slug}: fewer than 3 questions`);
 return out;
}
// A school page is searched with the year (「○○ 入試 2027」).  A title written without one gets 2027, when the page's answer is about 2027.
export function searchTitle(d){
 if(/20\d\d|令和/.test(d.title)||!String(d.answer||'').includes('2027年'))return d.title;
 return d.title.replace('の入試日程','の入試日程2027');
}
export async function loadChugaku(root){
 const dir=new URL('chugaku/',root);
 let names=[];try{names=await readdir(dir);}catch(e){if(e.code!=='ENOENT')throw e;}
 const out={};
 for(const f of names.filter(n=>n.endsWith('.json')).sort()){
  const slug=f.slice(0,-5),d=JSON.parse(await readFile(new URL(f,dir),'utf8'));
  const bad=problemsOf(slug,d);if(bad.length)throw new Error(bad.join('\n'));
  out[slug]=d;
 }
 return out;
}
const list=all=>Object.values(all).sort((a,b)=>a.slug.localeCompare(b.slug));
// Six other schools: the next ones after this page in the same region (by prefecture, then slug), going round to the start.
// Taking the first six instead left the schools late in the order with no link from any other school.
export function othersOf(d,all){
 const l=list(all).sort((a,b)=>a.pref.localeCompare(b.pref,'ja'));
 const near=l.filter(x=>x.region===d.region),i=near.findIndex(x=>x.slug===d.slug);
 return near.slice(i+1).concat(near.slice(0,i),l.filter(x=>x.region!==d.region)).slice(0,6);
}
const cards=l=>`<div class="ed-card-grid">${l.map(d=>`<div class="ed-card"><h3><a href="/chugaku/${d.slug}/">${esc(d.h1)}</a></h3><p>${esc(d.pref)} · ${esc(d.kind)}</p></div>`).join('')}</div>`;
export const HUB={
 title:'中学入試の日程（学校ごとの出願期間・試験日・受験料）',
 h1:'中学入試の学校別の日程',
 description:'中学入試の出願期間、試験日、合格発表、受験料を、学校ごとにまとめています。学校が出した案内で確認できた内容だけを、確認した日つきで載せています。気になる学校を開くと、日程を順に読めます。'
};
// The next day on which the school stops taking applications, read from its 出願期間 line.  A day that opens a period (…〜, …から) is not one.
// A month without a year belongs to the school year of the day the page was checked (April to March).
export function nextClosing(d,today){
 const [cy,cm]=d.checked.split('-').map(Number),base=cm>=4?cy:cy-1;
 const days=[];
 for(const [label,value] of d.facts||[]){
  if(!/^(出願期間|出願の締切|WEB出願|Web出願|願書.*受付|出願書類の(提出|受付))/.test(label))continue;
  const text=String(value);let month=0,year=0;
  for(const m of text.matchAll(/(?:(\d{4})年)?(?:(\d{1,2})月)?(\d{1,2})日(\([日月火水木金土・祝]+\))?/g)){
   if(m[2]){month=Number(m[2]);year=m[1]?Number(m[1]):month>=4?base:base+1;}
   else if(!month||!m[4])continue;
   // a day followed by 〜 or から opens a period; "9時から16時" on one day is that day's opening hours, not a period
   const rest=text.slice(m.index+m[0].length);
   if(/^\s*(?:(?:午前|午後)?\d{1,2}(?:時(?:\d{1,2}分)?|:\d\d)|正午)?\s*(?:〜|～|から)(?!\s*(?:\d{1,2}(?:時|:)|正午))/.test(rest))continue;
   days.push(`${year}-${String(month).padStart(2,'0')}-${String(m[3]).padStart(2,'0')}`);
  }
 }
 return days.filter(x=>x>=today).sort()[0]||null;
}
// The top page shows the schools whose applications close soonest; a school that takes no more applications is not shown.
export function homeSection(all,today){
 const l=list(all);if(!l.length)return '';
 const open=l.map(d=>({d,c:nextClosing(d,today)})).filter(x=>x.c).sort((a,b)=>a.c.localeCompare(b.c)||a.d.slug.localeCompare(b.d.slug)).slice(0,6);
 const cardsHtml=open.map(({d,c})=>`<a href="/chugaku/${d.slug}/"><span>${esc(d.pref)} · 出願の締切 ${Number(c.slice(5,7))}月${Number(c.slice(8))}日</span><strong>${esc(d.h1)}</strong><b>›</b></a>`).join('');
 return `<section id="chugaku-pages" class="catalog-section" aria-labelledby="chugaku-pages-heading"><div class="section-heading"><h2 id="chugaku-pages-heading">中学入試の締切が近い学校</h2><a class="text-link" href="/chugaku/">学校の一覧 ›</a></div>${cardsHtml?`<div class="catalog-cards">${cardsHtml}</div>`:''}</section>`;
}
export function chugakuMain({d,all,prefix}){
 const crumbs=[{name:'トップ',url:'/'},{name:'中学入試の日程',url:'/chugaku/'},{name:d.name,url:`/chugaku/${d.slug}/`}];
 const facts=`<section class="ed-section"><h2>早わかり</h2><dl class="ed-info">${d.facts.map(([k,v])=>`<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join('')}</dl><p class="small-note">${esc(jpDate(d.checked))}に確認した内容です。日付と金額は、出願の前に学校の募集要項でも確かめておきましょう。</p></section>`;
 const toc=`<nav class="ed-section" aria-label="このページの内容"><h2>このページの内容</h2><ul class="ed-link-list">${SECTIONS.map(([k,h])=>`<li><a href="#${k}">${esc(h)}</a></li>`).join('')}<li><a href="#faq">よくある質問</a></li></ul></nav>`;
 const body=SECTIONS.map(([k,h])=>`<section class="ed-section legacy-section" id="${k}"><h2>${esc(h)}</h2>${d.sections[k].html}</section>${k==='action'?affiliateSection('nyushigoods','pr-'+d.slug):''}`).join('');
 const faq=`<section class="ed-section" id="faq"><h2>よくある質問</h2><div class="faq-static">${d.faq.map(([q,a])=>`<details><summary>${esc(q)}</summary><p>${esc(a)}</p></details>`).join('')}</div></section>`;
 const others=othersOf(d,all);
 const nav=`${others.length?`<section class="ed-section"><h2>ほかの学校の日程</h2>${cards(others)}</section>`:''}<section class="ed-section"><h2>あわせて読みたい</h2><p><a href="/chugaku-juken-nittei-2027/">中学受験の入試日を日付順に見る</a>　<a href="/chugaku-juken-mochimono-2027/">中学受験の持ち物の違い</a>　${JSON.stringify(d).includes('消印有効')?'<a href="/postmark/">消印有効と必着の違い</a>　':''}<a href="/chugaku/">中学入試の学校の一覧</a>　<a href="/schedule/">掲載している試験の一覧</a>　<a href="/deadlines/">申込の締切が近い試験</a>　<a href="/results/">合格発表の日</a></p></section>`;
 return {html:shell(crumbs,`${d.pref}の${d.kind}中学校`,d.h1,esc(d.answer),facts+toc+body+faq+nav,prefix,'decided'),crumbs};
}
export function hubMain({all,prefix}){
 const crumbs=[{name:'トップ',url:'/'},{name:'中学入試の日程',url:'/chugaku/'}];
 const body=REGIONS.map(r=>{const l=list(all).filter(d=>d.region===r);return l.length?`<section class="ed-section"><h2>${esc(r)}</h2>${cards(l)}</section>`:'';}).join('')
  +affiliateSection('nyushigoods','pr-chugaku')
  +`<section class="ed-section"><h2>日程から探す</h2><p><a href="/chugaku-juken-nittei-2027/">中学受験の入試日を日付順に見る</a>　<a href="/schedule/">掲載している試験の一覧</a>　<a href="/deadlines/">申込の締切が近い試験</a>　<a href="/results/">合格発表の日</a></p></section>`;
 return {html:shell(crumbs,'中学入試を調べる',HUB.h1,'学校が出した案内で確認できた日程だけを載せています。学校を開くと、出願期間から合格発表まで順に読めます。',body,prefix,'discover'),crumbs};
}
