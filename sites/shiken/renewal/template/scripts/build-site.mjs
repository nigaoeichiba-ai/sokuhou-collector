// Makes the static site (HTML of every page, assets, sitemap, robots, .htaccess) from the browser templates in dist/, the schedule (schedule/registry.json)
// and the old articles (legacy/).  The same templates the visitor's browser runs are run here against a DOM, so the HTML a crawler gets is the page.
//
//   node scripts/build-site.mjs --out <folder>         the folder is made empty first
//   SHIKEN_TODAY=2026-11-13 node scripts/build-site.mjs --out <folder>   (tests: pretend it is that day, Japan time)
//
// Nothing here uploads anything; sites/shiken/build.py (the build of the deploy workflow) calls this, adds the contact receiver and the visit counter, and the workflow checks the result.
import './fake-date.mjs';
import {readFile,writeFile,cp,mkdir,readdir,rm,mkdtemp,chmod} from 'node:fs/promises';
import path from 'node:path';
import os from 'node:os';
import {createHash} from 'node:crypto';
import {execFile} from 'node:child_process';
import {promisify} from 'node:util';
import {fileURLToPath} from 'node:url';
import {parseHTML} from 'linkedom';
import {loadRegistry,digest,generated,today as jstToday} from './schedule-core.mjs';
import {redirects,loadLegacy,legacyMain,siteWideMain,siteWide,config,SITE_NAME} from './legacy-pages.mjs';
import {fillTsuikensa} from './tsuikensa.mjs';
import {apacheConfig} from './apache-config.mjs';
import {loadShikaku,shikakuMain,hubMain,homeSection,HUB} from './shikaku-pages.mjs';
import {loadChugaku,searchTitle,chugakuMain,hubMain as chugakuHub,homeSection as chugakuHome,HUB as CHUB} from './chugaku-pages.mjs';
import {fillSchoolDates} from './school-dates.mjs';
import {loadKoukou,koukouMain,hubMain as koukouHub,homeSection as koukouHome,HUB as KHUB} from './koukou-pages.mjs';
import {listedEdition} from '../dist/current-round.js';
import {gitDates,pageDates} from './content-dates.mjs';

const run=promisify(execFile);
const root=new URL('../',import.meta.url),rootDir=fileURLToPath(root);
export const origin='https://shiken-nittei.com';
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
const escape=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
async function listFiles(dir,prefix=''){const files=[];for(const entry of await readdir(dir,{withFileTypes:true})){const rel=prefix+entry.name;if(entry.isDirectory())files.push(...await listFiles(path.join(dir,entry.name),rel+'/'));else files.push(rel);}return files.sort();}
async function sourceRevision(){const files={};for(const f of await listFiles(path.join(rootDir,'dist')))files['dist/'+f]=sha(await readFile(path.join(rootDir,'dist',f)));for(const f of await listFiles(path.join(rootDir,'legacy')))files['legacy/'+f]=sha(await readFile(path.join(rootDir,'legacy',f)));for(const f of await listFiles(path.join(rootDir,'shikaku')).catch(()=>[]))files['shikaku/'+f]=sha(await readFile(path.join(rootDir,'shikaku',f)));for(const f of await listFiles(path.join(rootDir,'chugaku')).catch(()=>[]))files['chugaku/'+f]=sha(await readFile(path.join(rootDir,'chugaku',f)));for(const f of await listFiles(path.join(rootDir,'koukou')).catch(()=>[]))files['koukou/'+f]=sha(await readFile(path.join(rootDir,'koukou',f)));for(const f of ['scripts/shikaku-pages.mjs','scripts/chugaku-pages.mjs','scripts/koukou-pages.mjs','scripts/build-site.mjs','scripts/render-pages.mjs','scripts/legacy-pages.mjs','scripts/tsuikensa.mjs','scripts/school-dates.mjs','scripts/apache-config.mjs','scripts/content-dates.mjs','package-lock.json'])files[f]=sha(await readFile(path.join(rootDir,f)));return digest(files);}

// exam id -> the newest 4 indexable articles whose "ids:" related list names it
export function articlesByExam(legacy,pageConfig){
 const out={};
 const list=Object.entries(legacy).filter(([slug,d])=>pageConfig[slug]&&!pageConfig[slug].noindex&&d.kind!=='hub').sort((a,b)=>String(b[1].published||'').localeCompare(String(a[1].published||''))||a[0].localeCompare(b[0]));
 for(const [slug,data] of list)for(const scope of pageConfig[slug].related||[]){
  if(!scope.startsWith('ids:'))continue;
  for(const id of scope.slice(4).split(',')){const a=out[id]||=[];if(a.length<4&&!a.some(x=>x.slug===slug))a.push({slug,title:data.title});}
 }
 return out;
}
export async function buildSite(out){
 const registry=await loadRegistry(),today=jstToday();
 const id='v'+sha(digest(registry)+await sourceRevision()).slice(0,12),prefix='/_versions/'+id;
 const source=await mkdtemp(path.join(os.tmpdir(),'shiken-src-'));
 try{
 await cp(path.join(rootDir,'dist'),source,{recursive:true});
 // the browser files are ES modules: this folder is outside the template, so it needs its own marker (Node reads .js as CommonJS otherwise; Deno does not care)
 await writeFile(path.join(source,'package.json'),'{"type":"module"}');
 const g=generated(registry);await writeFile(path.join(source,'schedule-records.js'),g.records);await writeFile(path.join(source,'expanded-catalog.js'),g.catalog);
 for(const name of await listFiles(source)){if(!/\.(js|html|css)$/.test(name))continue;const f=path.join(source,name);let text=await readFile(f,'utf8');text=text.replaceAll('/assets/',prefix+'/assets/');if(name==='index.html')text=text.replace(/(href|src)="\/(?!assets|_versions)([^"/]+\.(?:css|js))"/g,`$1="${prefix}/$2"`);await writeFile(f,text);}
 const chugaku=await loadChugaku(root),koukou=await loadKoukou(root);
 const legacy=fillSchoolDates(fillTsuikensa(await loadLegacy(root),registry),{chugaku,koukou});
 await writeFile(path.join(source,'related-articles.js'),`export const relatedArticles=${JSON.stringify(articlesByExam(legacy,config))};`);
 const result=await run(process.execPath,[path.join(rootDir,'scripts/render-pages.mjs'),source],{cwd:rootDir,maxBuffer:200*1024*1024,env:process.env});
 const pages=JSON.parse(result.stdout);
 const {document:shell}=parseHTML(pages[0].html);
 // round pages (one round of TOEIC / Eiken / Boki / FP) share the parent page's copy: noindex,follow, unless the page already shows in Google (schedule/search-keep.json, from Search Console).  The parent page lists every round with its dates and links to it.
 const ROUND_RE=/^(toeic-\d{8}|eiken-\d{4}-\d|boki-\d{3}|fp1-gakka-\d{8}|fp1-jafp-\d{4}|fp23-(?:jafp|kinzai)-\d{4})$/;
 const keepIndexed=new Set(JSON.parse(await readFile(new URL('schedule/search-keep.json',root),'utf8')).ids);
 // ---- pages that are not made by the browser templates: the old articles and the site-wide pages -----------------------------
 const crumbsOf={};
 const wrap=(main,{pathname,title,description,noindex,h1,kind,published,modified})=>{
  const doc=parseHTML(shell.toString()).document;
  doc.querySelector('main').innerHTML=main.html;
  doc.querySelector('script[src]').setAttribute('src',prefix+'/legacy.js');
  doc.querySelector('.skip-link').setAttribute('href','#legacy-title');doc.querySelector('.skip-link').textContent='本文へ進む';
  crumbsOf[pathname]=main.crumbs;
  pages.push({pathname,html:doc.toString(),title:title+'｜'+SITE_NAME,description,noindex,kind,h1,published,modified});
 };
 for(const [slug,data] of Object.entries(legacy)){
  const main=legacyMain({slug,data,registry,today,prefix,legacy});
  wrap(main,{pathname:`/${slug}/`,title:data.title,description:data.description,noindex:config[slug].noindex,kind:data.kind,h1:data.h1});
 }
 // one deep page per qualification (shikaku/<slug>.json) and their list
 const shikaku=await loadShikaku(root);
 if(Object.keys(shikaku).length){
  wrap(hubMain({all:shikaku,prefix}),{pathname:'/shikaku/',title:HUB.title,description:HUB.description,h1:HUB.h1});
  for(const d of Object.values(shikaku))wrap(shikakuMain({d,all:shikaku,registry,legacy,prefix}),{pathname:`/shikaku/${d.slug}/`,title:d.title,description:d.description,kind:'article',h1:d.h1,published:d.published,modified:d.checked});
 }
 // one page per junior high school exam (chugaku/<slug>.json) and their list
 if(Object.keys(chugaku).length){
  wrap(chugakuHub({all:chugaku,prefix}),{pathname:'/chugaku/',title:CHUB.title,description:CHUB.description,h1:CHUB.h1});
  for(const d of Object.values(chugaku))wrap(chugakuMain({d,all:chugaku,prefix}),{pathname:`/chugaku/${d.slug}/`,title:searchTitle(d),description:d.description,kind:'article',h1:d.h1,published:d.published,modified:d.checked});
 }
 // one page per high school exam (koukou/<slug>.json) and their list
 if(Object.keys(koukou).length){
  wrap(koukouHub({all:koukou,prefix}),{pathname:'/koukou/',title:KHUB.title,description:KHUB.description,h1:KHUB.h1});
  for(const d of Object.values(koukou))wrap(koukouMain({d,all:koukou,prefix}),{pathname:`/koukou/${d.slug}/`,title:searchTitle(d),description:d.description,kind:'article',h1:d.h1,published:d.published,modified:d.checked});
 }
 for(const key of ['about','contact','privacy','thanks']){const p=siteWide[key];wrap(siteWideMain(key,prefix),{pathname:key==='thanks'?'/contact/thanks.html':`/${key}/`,title:p.title,description:p.description,noindex:p.noindex});}
 // ---- every page: title, description, robots, canonical, social tags, structured data ----------------------------------------
 const sitemap=[];const checked=Object.fromEntries(registry.exams.map(e=>[e.id,registry.meta[e.id].checkedAt]));
 const titles=new Set();
 const dates=pageDates({legacy,chugaku,koukou,shikaku},await gitDates(rootDir),today);
 for(const p of pages){
  const {document}=parseHTML(p.html);
  const title=p.title.includes(SITE_NAME)?p.title:p.title+'｜'+SITE_NAME;
  {const exid=p.pathname.startsWith('/exams/')?p.pathname.split('/')[2]:'';if(ROUND_RE.test(exid)&&!keepIndexed.has(exid))p.noindex=true;}
  document.title=title;
  document.querySelector('meta[name=description]').setAttribute('content',p.description);
  document.querySelector('meta[name=robots]').setAttribute('content',p.noindex?'noindex,follow':'index,follow');
  const canonical=origin+p.pathname;
  const crumbs=crumbsOf[p.pathname]||autoCrumbs(p.pathname,registry,document);
  const ld=[{'@context':'https://schema.org','@type':'WebPage',url:canonical,name:title,description:p.description,inLanguage:'ja',isPartOf:{'@type':'WebSite',name:SITE_NAME,url:origin+'/'}}];
  if(crumbs&&crumbs.length>1)ld.push({'@context':'https://schema.org','@type':'BreadcrumbList',itemListElement:crumbs.map((c,i)=>({'@type':'ListItem',position:i+1,name:c.name,item:origin+c.url}))});
  if((p.kind==='article'||p.kind==='analysis')&&p.h1)ld.push({'@context':'https://schema.org','@type':'Article',headline:p.h1,description:p.description,mainEntityOfPage:canonical,inLanguage:'ja',...(p.published?{datePublished:p.published}:{}),dateModified:dates[p.pathname]||p.modified||p.published||today,author:{'@type':'Organization',name:SITE_NAME},publisher:{'@type':'Organization',name:SITE_NAME}});
  const qa=[...document.querySelectorAll('.faq-static details, .ed-faq details')].map(d=>[d.querySelector('summary')?.textContent.trim(),d.querySelector('p')?.textContent.trim()]).filter(([q,a])=>q&&a);
  if(qa.length>=2)ld.push({'@context':'https://schema.org','@type':'FAQPage',mainEntity:qa.map(([q,a])=>({'@type':'Question',name:q,acceptedAnswer:{'@type':'Answer',text:a}}))});
  document.head.insertAdjacentHTML('beforeend',`<link rel="canonical" href="${canonical}"><meta property="og:type" content="website"><meta property="og:site_name" content="${SITE_NAME}"><meta property="og:locale" content="ja_JP"><meta property="og:url" content="${canonical}"><meta property="og:title" content="${escape(title)}"><meta property="og:description" content="${escape(p.description)}"><meta property="og:image" content="${origin+prefix}/assets/hero-wide-v2.webp"><meta name="twitter:card" content="summary_large_image">${ld.map(x=>`<script type="application/ld+json">${JSON.stringify(x).replaceAll('<','\\u003c')}</script>`).join('')}`);
  if(p.pathname==='/')document.querySelector('#catalog-section, #catalog-cards')?.insertAdjacentHTML('afterend','<p class="small-note"><a href="/schedule/">掲載しているすべての試験・実施回を見る ›</a></p>');
  if(p.pathname==='/'){const dated=Object.entries(legacy).filter(([,d])=>d.published&&d.kind==='article'&&!config[d.slug||'']?.noindex).sort((x,y)=>y[1].published.localeCompare(x[1].published)||x[0].localeCompare(y[0]));
   // six, or every article of the newest day when there are more (no page of that day is left off the top page)
   const recent=dated.slice(0,Math.max(6,dated.filter(([,d])=>d.published===dated[0][1].published).length));
   if(recent.length)document.querySelector('#catalog-section')?.insertAdjacentHTML('beforebegin',`<section id="new-articles" class="catalog-section" aria-labelledby="new-articles-heading"><div class="section-heading"><h2 id="new-articles-heading">新しい特集</h2><a class="text-link" href="/yomimono/">特集の一覧 ›</a></div><div class="catalog-cards">${recent.map(([slug,d])=>`<a href="/${slug}/"><span>${escape(d.published.replace(/^(\d+)-0?(\d+)-0?(\d+)$/,'$1年$2月$3日'))}</span><strong>${escape(d.h1)}</strong><b>›</b></a>`).join('')}</div></section>`);}
  if(p.pathname==='/')document.querySelector('#catalog-section')?.insertAdjacentHTML('beforebegin',homeSection(shikaku)+chugakuHome(chugaku,today)+koukouHome(koukou,today));
  // the lists a reader starts from also lead to the qualification pages
  if(Object.keys(chugaku).length&&['/schedule/','/yomimono/'].includes(p.pathname))document.querySelector('main article')?.insertAdjacentHTML('beforeend','<section class="ed-section"><h2>中学入試の学校別の日程</h2><p><a href="/chugaku/">学校ごとの出願期間・試験日・受験料を読む</a></p></section>');
  if(Object.keys(koukou).length&&['/schedule/','/yomimono/'].includes(p.pathname))document.querySelector('main article')?.insertAdjacentHTML('beforeend','<section class="ed-section"><h2>高校入試の学校別の日程</h2><p><a href="/koukou/">学校ごとの出願期間・試験日・受験料を読む</a></p></section>');
  if(Object.keys(shikaku).length&&['/schedule/','/yomimono/'].includes(p.pathname))document.querySelector('main article')?.insertAdjacentHTML('beforeend','<section class="ed-section"><h2>資格ごとのくわしい案内</h2><p><a href="/shikaku/">資格の一覧から、日程・費用・仕事への生かし方を読む</a></p></section>');
  const shells={};for(const sid of ['home-page','guide-page','exam-page']){const element=document.getElementById(sid);if(element?.hasAttribute('hidden')&&element.innerHTML){shells[sid]=element.innerHTML;element.innerHTML='';}}
  if(Object.keys(shells).length){const script=document.createElement('script');script.type='application/json';script.id='page-shells';script.textContent=JSON.stringify(shells).replaceAll('<','\\u003c');document.body.appendChild(script);}
  const file=path.join(out,p.pathname.endsWith('.html')?p.pathname.slice(1):path.join(p.pathname.slice(1),'index.html'));
  await mkdir(path.dirname(file),{recursive:true});await writeFile(file,document.toString());
  if(!p.noindex){const exam=p.pathname.startsWith('/exams/')?p.pathname.split('/')[2]:null;sitemap.push([canonical,exam&&checked[exam]?checked[exam]:dates[p.pathname]||'']);}
  titles.add(title);
 }
 // ---- assets: one folder per version of the browser files (cached for a year) -------------------------------------------------
 await writeFile(path.join(source,'legacy.js'),`document.querySelector('.menu-toggle')?.addEventListener('click',()=>{const b=document.querySelector('.menu-toggle');const open=b.getAttribute('aria-expanded')!=='true';b.setAttribute('aria-expanded',String(open));document.querySelector('#main-nav').classList.toggle('menu-open',open);});`);
 await cp(source,path.join(out,'_versions',id),{recursive:true,filter:src=>!src.endsWith('index.html')});
 // the temporary folder was made private (mode 700) and cp copies the mode: on the server the web server could not read the folder (403 on every css/js/image, 2026-11-13).  Every folder of the site is public.
 for(const f of ['_versions/'+id,...(await listFiles(path.join(out,'_versions',id))).flatMap(n=>n.split('/').slice(0,-1).map((_,i,a)=>'_versions/'+id+'/'+a.slice(0,i+1).join('/')))])await chmod(path.join(out,f),0o755);
 await writeFile(path.join(out,'robots.txt'),`User-agent: *\nAllow: /\nSitemap: ${origin}/sitemap.xml\n`);
 await writeFile(path.join(out,'.htaccess'),apacheConfig());
 sitemap.sort((a,b)=>(a[0]==origin+'/'?-1:b[0]==origin+'/'?1:a[0].localeCompare(b[0])));
 await writeFile(path.join(out,'sitemap.xml'),`<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${sitemap.map(([loc,mod])=>`<url><loc>${loc}</loc>${mod?`<lastmod>${mod}</lastmod>`:''}</url>`).join('\n')}\n</urlset>\n`);
 const nf=parseHTML(shell.toString()).document;
 nf.querySelector('main').innerHTML=`<article class="exam-detail legacy-page" data-theme="cream"><header class="ed-hero"><div><h1 id="legacy-title">お探しのページが見つかりませんでした</h1><p class="ed-intro">アドレスが変わったか、入力に誤りがあるようです。試験の名前から、もう一度探してみてください。</p><p><a class="text-link" href="/">トップページへ ›</a>　<a class="text-link" href="/schedule/">掲載している試験の一覧へ ›</a></p></div></header></article>`;
 nf.querySelector('script[src]').setAttribute('src',prefix+'/legacy.js');nf.querySelector('.skip-link').setAttribute('href','#legacy-title');nf.querySelector('.skip-link').textContent='本文へ進む';
 nf.title='ページが見つかりません｜'+SITE_NAME;nf.querySelector('meta[name=description]').setAttribute('content','お探しのページが見つかりませんでした。');nf.querySelector('meta[name=robots]').setAttribute('content','noindex,follow');
 await writeFile(path.join(out,'404.html'),nf.toString());
 return {id,pages:pages.length,today,files:(await listFiles(out)).length};
 }finally{await rm(source,{recursive:true,force:true});}
}
// breadcrumbs for the pages the browser templates make (the visible breadcrumb of the page has the same trail)
function autoCrumbs(pathname,registry){
 if(pathname==='/')return null;
 if(pathname.startsWith('/guides/'))return [{name:'トップ',url:'/'},{name:'状況から探す',url:'/#situations'},{name:guideName(pathname),url:pathname}];
 if(pathname.startsWith('/exams/')){const e=registry.exams.find(x=>x.id===pathname.split('/')[2]);return e?[{name:'トップ',url:'/'},{name:'試験を探す',url:'/guides/decided/'},{name:e.name+'（'+listedEdition(e,registry.exams,registry.rows)+'）',url:pathname}]:null;}
 return null;
}
const guideName=p=>({'/guides/decided/':'受ける試験が決まっている方','/guides/discover/':'これから選ぶ方','/guides/compare/':'複数の試験を受ける方','/guides/family/':'お子さんの入試を調べる方','/guides/prepared/':'申し込み済みの方'}[p]||'ご案内');

if(process.argv[1]&&fileURLToPath(import.meta.url)===path.resolve(process.argv[1])){
 const i=process.argv.indexOf('--out');if(i<0||!process.argv[i+1]){console.error('usage: node scripts/build-site.mjs --out <folder>');process.exit(2);}
 const out=path.resolve(process.argv[i+1]);
 await mkdir(out,{recursive:true});for(const f of await readdir(out))await rm(path.join(out,f),{recursive:true,force:true,maxRetries:10,retryDelay:100});
 try{console.log(JSON.stringify(await buildSite(out)));}catch(e){console.error(e.stack);process.exit(1);}
}
