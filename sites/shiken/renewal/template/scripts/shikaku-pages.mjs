// The deep-dive page of one qualification (/shikaku/<slug>/) and the list of them (/shikaku/).   (owner 2026-12-09)
// One page = one file shikaku/<slug>.json.  Adding a file adds the page, its place in the list, the links from the top page, the sitemap and the exam pages:
// nothing else is edited by hand.  The order of the sections is fixed here (SECTIONS), so every page answers the same questions in the same order, and a file that
// lacks one of them stops the build.
import {readFile,readdir} from 'node:fs/promises';
import {pathToFileURL} from 'node:url';
import {affiliateSection,jobSection,travelSection} from '../dist/affiliate.js';
import {listedEdition} from '../dist/current-round.js';
import {jpDate} from './legacy-pages.mjs';

// key -> the heading used when the file gives no heading of its own
export const SECTIONS=[
 ['schedule','試験の日程と申し込み'],
 ['eligibility','受験できる人'],
 ['cost','かかる費用'],
 ['difficulty','試験の中身と難しさ'],
 ['study','勉強の進め方'],
 ['venue','試験会場と遠方からの受け方'],
 ['work','仕事への生かし方'],
 ['related','あわせて持つと役立つ資格'],
 ['action','今日からやること']
];
export const FIELDS=['不動産・建築','食・調理','教育・語学','乗り物・操縦','医療・福祉','ビジネス・法律','IT・デジタル','暮らし・趣味'];
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const REQUIRED=['slug','name','field','type','published','checked','title','h1','description','answer','facts','faq','ads'];

export function problemsOf(slug,d){
 const out=[];
 for(const k of REQUIRED)if(d[k]===undefined||d[k]==='')out.push(`${slug}: "${k}" is missing`);
 if(d.slug!==slug)out.push(`${slug}: the slug in the file is "${d.slug}"`);
 if(d.field&&!FIELDS.includes(d.field))out.push(`${slug}: unknown field "${d.field}"`);
 for(const [key] of SECTIONS)if(!d.sections?.[key]?.html)out.push(`${slug}: section "${key}" is missing`);
 for(const key of Object.keys(d.sections||{}))if(!SECTIONS.some(([k])=>k===key))out.push(`${slug}: unknown section "${key}"`);
 if((d.faq||[]).length<3)out.push(`${slug}: fewer than 3 questions`);
 if(!d.ads?.study)out.push(`${slug}: the study-material advertisement (ads.study) is missing`);
 return out;
}
export async function loadShikaku(root){
 // SHIKEN_SHIKAKU_DIR: the tests build the site with files of their own
 const dir=process.env.SHIKEN_SHIKAKU_DIR?pathToFileURL(process.env.SHIKEN_SHIKAKU_DIR+'/'):new URL('shikaku/',root);
 let names=[];try{names=await readdir(dir);}catch(e){if(e.code!=='ENOENT')throw e;}
 const out={};
 for(const f of names.filter(n=>n.endsWith('.json')).sort()){
  const slug=f.slice(0,-5),d=JSON.parse(await readFile(new URL(f,dir),'utf8'));
  const bad=problemsOf(slug,d);if(bad.length)throw new Error(bad.join('\n'));
  out[slug]=d;
 }
 for(const [slug,d] of Object.entries(out))for(const other of d.relatedPages||[])if(!out[other])throw new Error(`${slug}: relatedPages names "${other}", which has no file`);
 return out;
}
// related pages go both ways: A naming B makes B link back to A
export function relatedOf(all,slug){
 const named=all[slug].relatedPages||[];
 const back=Object.keys(all).filter(k=>(all[k].relatedPages||[]).includes(slug));
 const same=Object.keys(all).filter(k=>k!==slug&&all[k].field===all[slug].field);
 return [...new Set([...named,...back,...same])].filter(k=>k!==slug);
}
const newestFirst=all=>Object.values(all).sort((a,b)=>b.published.localeCompare(a.published)||a.slug.localeCompare(b.slug));
export const shikakuCards=list=>`<div class="ed-card-grid">${list.map(d=>`<div class="ed-card"><h3><a href="/shikaku/${d.slug}/">${esc(d.h1)}</a></h3><p>${esc(d.description)}</p></div>`).join('')}</div>`;
// the tiles of the top page: the newest pages, made from the files
export function homeSection(all){
 const list=newestFirst(all).slice(0,6);
 if(!list.length)return '';
 return `<section id="shikaku-pages" class="catalog-section" aria-labelledby="shikaku-pages-heading"><div class="section-heading"><h2 id="shikaku-pages-heading">資格ごとのくわしい案内</h2><a class="text-link" href="/shikaku/">資格の一覧 ›</a></div><div class="catalog-cards">${list.map(d=>`<a href="/shikaku/${d.slug}/"><span>${esc(d.field)} · ${esc(d.type)}</span><strong>${esc(d.h1)}</strong><b>›</b></a>`).join('')}</div></section>`;
}
export const shell=(crumbs,eyebrow,h1,intro,body,prefix,art)=>{
 const bc=crumbs.map((c,i)=>i<crumbs.length-1?`<a href="${c.url}">${esc(c.name)}</a>`:`<span aria-current="page">${esc(c.name)}</span>`).join('<span aria-hidden="true">›</span>');
 return `<article class="exam-detail legacy-page shikaku-page" data-theme="cream"><nav class="ed-breadcrumb" aria-label="現在のページ">${bc}</nav><header class="ed-hero"><div><span class="ed-eyebrow">${esc(eyebrow)}</span><h1 id="legacy-title">${esc(h1)}</h1><p class="ed-intro">${intro}</p></div><figure><img src="${prefix}/assets/guide-${art}.webp" width="1536" height="1024" alt="" decoding="async"></figure></header>${body}</article>`;
};
function examLinks(registry,ids){
 const exams=(ids||[]).map(id=>{const e=registry.exams.find(x=>x.id===id);if(!e)throw new Error('no exam "'+id+'" in the registry');return e;});
 if(!exams.length)return '';
 return `<section class="ed-other"><h2>日程と申し込みの案内</h2><div>${exams.map(e=>`<a href="/exams/${e.id}/"><span>${esc(e.field)} · ${esc(listedEdition(e,registry.exams,registry.rows))}</span><strong>${esc(e.name)}</strong><b>›</b></a>`).join('')}</div></section>`;
}
export function shikakuMain({d,all,registry,legacy,prefix}){
 const crumbs=[{name:'トップ',url:'/'},{name:'資格ごとの案内',url:'/shikaku/'},{name:d.name,url:`/shikaku/${d.slug}/`}];
 const ads=d.ads;
 const after={
  study:affiliateSection(ads.study,'pr-'+d.slug),
  venue:ads.travel?travelSection(ads.travel,'travel-'+d.slug):'',
  work:ads.job?jobSection(ads.job,'job-'+d.slug):''
 };
 const toc=`<nav class="ed-section" aria-label="このページの内容"><h2>このページの内容</h2><ul class="ed-link-list">${SECTIONS.map(([k,h])=>`<li><a href="#${k}">${esc(d.sections[k].h2||h)}</a></li>`).join('')}<li><a href="#faq">よくある質問</a></li></ul></nav>`;
 const facts=`<section class="ed-section"><h2>早わかり</h2><dl class="ed-info">${d.facts.map(([k,v])=>`<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join('')}</dl><p class="small-note">${esc(jpDate(d.checked))}に確認した内容です。日付と金額は、申し込みの前に募集の要項でも確かめておきましょう。このページには広告（PR）が含まれます。</p></section>`;
 const body=SECTIONS.map(([k,h])=>`<section class="ed-section legacy-section" id="${k}"><h2>${esc(d.sections[k].h2||h)}</h2>${d.sections[k].html}</section>${after[k]||''}`).join('');
 const faq=`<section class="ed-section" id="faq"><h2>よくある質問</h2><div class="faq-static">${d.faq.map(([q,a])=>`<details><summary>${esc(q)}</summary><p>${esc(a)}</p></details>`).join('')}</div></section>`;
 const others=relatedOf(all,d.slug).slice(0,6).map(k=>all[k]);
 const arts=(d.articles||[]).map(slug=>{const a=legacy[slug];if(!a)throw new Error(`${d.slug}: no article "${slug}"`);return `<li><a href="/${slug}/">${esc(a.h1)}</a></li>`;}).join('');
 const nav=`${others.length?`<section class="ed-section"><h2>ほかの資格の案内</h2>${shikakuCards(others)}</section>`:''}${arts?`<section class="ed-section"><h2>関係する特集</h2><ul class="ed-link-list">${arts}</ul></section>`:''}<section class="ed-section"><h2>あわせて読みたい</h2><p><a href="/shikaku/">資格の一覧</a>　<a href="/schedule/">掲載している試験の一覧</a>　<a href="/deadlines/">申込の締切が近い試験</a>　<a href="/results/">合格発表の日</a>　<a href="/yomimono/">特集の一覧</a></p></section>`;
 return {html:shell(crumbs,`${d.field}の${d.type}`,d.h1,esc(d.answer),facts+toc+body+faq+examLinks(registry,d.exams)+nav,prefix,'decided'),crumbs};
}
export const HUB={
 title:'資格ごとのくわしい案内（日程・費用・仕事への生かし方）',
 h1:'資格ごとのくわしい案内',
 description:'国家資格や免許、新しい資格を、ひとつずつくわしくまとめています。試験の日程、受験できる人、費用、勉強の進め方、会場、仕事への生かし方、あわせて持つと役立つ資格を分野から探せます。'
};
export function hubMain({all,prefix}){
 const crumbs=[{name:'トップ',url:'/'},{name:'資格ごとの案内',url:'/shikaku/'}];
 const body=FIELDS.map(f=>{const list=newestFirst(all).filter(d=>d.field===f);return list.length?`<section class="ed-section"><h2>${esc(f)}</h2>${shikakuCards(list)}</section>`:'';}).join('')
  +`<section class="ed-section"><h2>日程から探す</h2><p><a href="/schedule/">掲載している試験の一覧</a>　<a href="/deadlines/">申込の締切が近い試験</a>　<a href="/yomimono/">特集の一覧</a></p></section>`;
 return {html:shell(crumbs,'資格を選ぶ・調べる',HUB.h1,'気になる資格を1つ開くと、日程から仕事への生かし方まで順に読めます。分野から選んでください。',body,prefix,'discover'),crumbs};
}
