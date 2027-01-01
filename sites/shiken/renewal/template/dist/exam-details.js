import {renderDetailDates} from './detail-dates.js';
import {CHECKED_AT,scheduleMeta,scheduleSources,eventLabel as officialEventLabel,fieldStatusLabel} from './official-schedule.js';
import {sourceHtml,eventSourceHtml,futureHtml} from './schedule-ui.js';
import {examDetails,detailPhases} from './exam-details-data.js';
import {affiliateSection,groupFor} from './affiliate.js';
import {shownRound} from './current-round.js';
import {relatedArticles} from './related-articles.js';
let detailAbort;
export function mountExam(id,params,c){
 detailAbort?.abort();detailAbort=new AbortController();const signal=detailAbort.signal;
 const {state,exams,events,formatDate,esc,checklist,updateProgress}=c;
 const base=exams.find(e=>e.id===id),meta=examDetails[id];if(!base||!meta){location.hash='#/guide/decided';return;}
 // the TOEIC parent page (2026-11-27): once its own round stops taking applications, it shows the next round of the series that still does (sid = the round whose dates are shown); a link to one of the old round's events keeps the old round
 const sid=events.some(e=>e.exam===id&&e.id===params.get('event'))?id:shownRound(id,events);
 const exam=sid===id?base:{...base,edition:exams.find(e=>e.id===sid).edition};
 const root=document.querySelector('#exam-page'),ownEvents=events.filter(e=>e.exam===sid).sort((a,b)=>a.date.localeCompare(b.date));
 const eventLabel=e=>officialEventLabel(e)+(e.planned?'（予定）':'');
 // the page's own dates in the first view (2026-11-20): pages of the same kind (a prefecture, a round) no longer open with the same sentences; only for the pages whose copy is made from a shared pattern
 // a parent page (TOEIC, Eiken, Boki, FP) lists its rounds with their dates and links to each (the round pages are noindex,follow; the dates stay findable on the parent)
 const ROUND_RE=/^(toeic-\d{8}|eiken-\d{4}-\d|boki-\d{3}|fp1-gakka-\d{8}|fp1-jafp-\d{4}|fp23-(?:jafp|kinzai)-\d{4})$/;
 const roundsHtml=()=>{const rs=exams.filter(e=>e.family===exam.family&&e.id!==sid&&(ROUND_RE.test(e.id)||(sid!==id&&e.id===id))&&!ROUND_RE.test(id));if(!rs.length)return '';return `<section class="ed-rounds"><div class="ed-section-title"><h2>${esc(exam.short)}の各回の日程</h2></div><ul>${rs.map(r=>{const ev=events.filter(x=>x.exam===r.id).sort((x,y)=>x.date.localeCompare(y.date)).slice(0,4).map(x=>eventLabel(x)+' '+formatDate(x.date,true)+(x.time?' '+x.time:''));const label=esc(r.name+'（'+r.edition+'）');return `<li>${r.id===id?label:`<a href="#/exam/${r.id}">${label}</a>`}：${ev.map(esc).join('、')}</li>`;}).join('')}</ul></section>`;};
 // the general selection's exam-type date of a prefecture page (shared by the lead sentence and the description)
 const kokoMain=list=>{const side=/追|二次|2次|第三次|再募集|補充/,pick=(ok,no)=>list.find(e=>ok.test(e.label)&&!side.test(e.label)&&!(no&&no.test(e.label)));return (id==='koko-kyoto'?pick(/前期/):null)||pick(/一般/)||pick(/学力検査/,/推薦|特色|総合|併設型）/)||pick(/本検査|第一次|第1次|一次|1次|A日程|後期/,/推薦|特色/);};
 const ownLead=()=>{if(!meta.autoLead||!ownEvents.length)return '';if(id.startsWith('koko-')){const first=ty=>ownEvents.find(e=>e.type===ty),last=ty=>[...ownEvents].reverse().find(e=>e.type===ty),f=(e,w)=>e?`${w}は${formatDate(e.date,true)}(${esc(e.label)})`:'';const main=kokoMain(ownEvents.filter(e=>e.type==='exam')),lead=main&&main.date>=todayJ?main:null;const parts=(lead?[`${esc(lead.label.replace(/[（(][12]日目[）)]/g,'').trim())}は${formatDate(lead.date,true)}`,f(last('result'),'最後の結果発表'),f(first('deadline'),'最も早い出願の締切')]:[f(first('deadline'),'最も早い出願の締切'),f(first('exam'),'最も早い検査'),f(last('result'),'最後の結果発表')]).filter(Boolean);return `<p class="ed-own-dates">${esc(exam.name+'（'+exam.edition+'）')}は、${parts.map(x=>x+'です。').join('')}選抜の日程は全部で${ownEvents.length}件載せています。</p>`;}
 const shown=ownEvents.slice(0,6).map(e=>eventLabel(e)+' '+formatDate(e.date,true)+(e.time?' '+e.time:''));return `<p class="ed-own-dates">${esc(exam.name+'（'+exam.edition+'）')}の主な日付は、${shown.map(esc).join('、')}${ownEvents.length>6?'、ほか':''}です。</p>`;};
 // applications over (every deadline of this round has passed): the page stops telling the reader to prepare an application (2026-11-30)
 const applyClosed=(()=>{const today=new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Tokyo',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date()),dl=ownEvents.filter(e=>e.type==='deadline');return dl.length>0&&dl.every(e=>e.date<today)&&!['rolling','regional'].includes(scheduleMeta[sid]?.fields?.deadline);})();
 const APPLY_STEP=/^(申し込み前|出願前|申込期間内|受付期間内|申請期間内|出願期間内|準備を始めるとき|受付の案内を見たら|書類をそろえるとき)$/;
 const steps=applyClosed?meta.steps.filter(s=>!APPLY_STEP.test(s[0])):meta.steps;
 const phases=applyClosed?detailPhases.filter(p=>p.id!=='apply'):detailPhases;
 const dateText=e=>formatDate(e.date,true)+(e.time?' '+e.time+(e.type==='deadline'?'まで':''):'');
 const applyOpen=(()=>{const v=scheduleMeta[sid];if(!v?.applyPage?.url)return false;const today=new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Tokyo',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
  if((v.availability?.suspensions||[]).some(x=>x.start<=today&&(!x.end||x.end>=today)))return false;
  if(v.fields.deadline==='rolling')return true;
  if(v.fields.deadline==='regional')return ownEvents.some(e=>e.type==='exam'&&e.date>today);
  const starts=(v.application||[]).map(a=>a.start).filter(Boolean).sort(),opens=!starts.length||starts[0]<=today;
  return opens&&ownEvents.some(e=>e.type==='deadline'&&e.date>=today);})();
 const applySection=applyOpen?`<section class="ed-apply" id="exam-${id}-apply" aria-labelledby="exam-${id}-apply-title"><div class="ed-section-title"><div><span class="ed-kicker">準備ができたら</span><h2 id="exam-${id}-apply-title">申し込みのページへ</h2></div></div><p>${esc(scheduleMeta[sid].applyPage.note||'受ける回と受け方を確かめたら、主催者の申し込みのページへ進めます。')}別のサイトが開きます。</p><a class="primary ed-apply-button" href="${scheduleMeta[sid].applyPage.url}" target="_blank" rel="noopener nofollow">申し込みのページへ <span aria-hidden="true">↗</span></a></section>`:'';
 const todayJ=new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Tokyo',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
 const siblings=exams.filter(e=>exam.field==='高校入試'?e.field==='高校入試':e.family===exam.family&&(sid===id||e.id!==id));
 const key=s=>`exam-${id}-${s}`;
 // the way back from an exam page to the articles that link to it (2026-12-01)
 const articles=relatedArticles[id]||[];
 const articlesHtml=articles.length?`<section class="ed-rounds ed-articles"><div class="ed-section-title"><h2>${esc(exam.short)}のくわしい解説</h2></div><ul>${articles.map(a=>`<li><a href="/${a.slug}/">${esc(a.title)}</a></li>`).join('')}</ul></section>`:'';
 const nav=[['dates','日程'],['flow','受験までの流れ'],['packing','持ち物・当日の流れ'],['faq','よくある質問']];
 const verified=scheduleMeta[sid];
 // the make-up exam page (2027-01-01): who applies when, where and with what, then the practice books right under it (until the make-up days are over)
 const tsuiHtml=id==='kyotsu-tsuishi-2027'&&todayJ<='2027-01-24'?`<section class="ed-section legacy-section"><h2>追試験の申請は、いつまで・どこへ</h2><div class="tablewrap"><table class="ed-table"><caption>追試験の申請の受付時間と、持っていくもの(2027年度)</caption><thead><tr><th>本試験を受けられない理由</th><th>申請の受付時間</th><th>持っていくもの</th></tr></thead><tbody><tr><td>病気・けが</td><td>1月12日から15日は9:00〜17:00。1月16日は8:00〜18:20、17日は8:00〜18:00</td><td>受験票と、治療期間が書かれた医師の診断書</td></tr><tr><td>試験場へ向かう途中の事故、交通機関の遅れや運休など</td><td>その日の試験が終わる時刻まで</td><td>受験票と、事故や遅れが分かる証明書</td></tr><tr><td>家族の危篤・死亡、自宅の火災、事件に巻き込まれたなど</td><td>1月12日から15日は9:00〜17:00。1月16日は8:00〜18:20、17日は8:00〜18:00</td><td>受験票と、事情が分かる証明書</td></tr></tbody></table></div><p>申請の窓口は、受験票に書かれた「問合せ大学」です。先に電話をしてから、本人か代理の人が持っていきます。受付時間のうちに行けないときは、その時間内に電話をして指示を受けます。受付時間を過ぎると申請できません。2日目に、1日目の分を申請することもできません。</p></section>${affiliateSection(groupFor(exam),key('pr'))}`:'';
 root.dataset.theme=meta.theme;
 root.innerHTML=`<nav class="ed-breadcrumb" aria-label="現在のページ"><a href="#/">トップ</a><span aria-hidden="true">›</span><a href="#/guide/decided">試験を探す</a><span aria-hidden="true">›</span><span>${exam.short}</span></nav>
 <header class="ed-hero"><div><span class="ed-eyebrow">${exam.field} の試験案内</span><h1 id="exam-title">${sid!==id?exam.name+'の次の回（'+exam.edition+'）':exams.filter(e=>e.name===exam.name).length>1?exam.name+'（'+exam.edition+'）':exam.name}</h1><p class="ed-scope">${meta.scope}</p><p class="ed-intro">${meta.intro}</p>${ownLead()}<div class="ed-hero-actions"><button class="save-button" data-save="${id}" aria-pressed="${state.saved.includes(id)}">${state.saved.includes(id)?'✓ 保存済み':'♧ 保存'}</button><span>保存すると、あとから見返せます。</span></div></div><figure><img src="/assets/guide-${meta.art}.webp" width="1536" height="1024" alt="${meta.art==='family'?'親子で受験の予定を確認する様子':meta.art==='prepared'?'試験当日の持ち物をそろえる様子':'明るい部屋で試験の準備を相談する様子'}" decoding="async"></figure></header>
 ${siblings.length>1?`<div class="ed-round-selector"><label>${exam.field==='高校入試'?'地域を選ぶ':'実施回・方式を選ぶ'}<select id="exam-round-select">${siblings.map(e=>`<option value="${e.id}" ${e.id===sid?'selected':''}>${e.name}｜${e.edition}</option>`).join('')}</select></label></div>`:''}
 <nav class="ed-page-nav" aria-label="このページの内容">${nav.map(([section,label])=>`<button data-detail-section="${section}">${label}<span aria-hidden="true">↓</span></button>`).join('')}</nav>
 ${renderDetailDates({id:sid,meta,ownEvents,params,key,dateText,formatDate,eventLabel,esc})}
 ${tsuiHtml}
 <div class="ed-content-layout"><div class="ed-main"><section id="${key('flow')}" class="ed-flow-section" aria-labelledby="${key('flow-title')}"><div class="ed-section-title"><div><span class="ed-kicker">準備の順番が分かるように</span><h2 id="${key('flow-title')}">${applyClosed?'受験票を受け取ってからの流れ':'申し込みから当日までの流れ'}</h2></div></div><p class="ed-section-intro">いまのご自身に近いところから、ご覧ください。済んでいることは、下のチェックに残せます。</p><ol class="ed-timeline">${steps.map(([when,title,body],i)=>`<li><span class="ed-step-number" aria-hidden="true">${String(i+1).padStart(2,'0')}</span><div><span class="ed-when">${when}</span><h3>${title}</h3><p>${body}</p></div></li>`).join('')}</ol></section>
 <section class="ed-check-section" aria-labelledby="${key('check-title')}"><div class="ed-section-title"><div><span class="ed-kicker">確認したことを、ひとつずつ</span><h2 id="${key('check-title')}">いま、確かめておきたいこと</h2></div></div><div class="ed-phase-tabs" role="group" aria-label="準備を確認する時期">${phases.map(p=>`<button data-detail-phase="${p.id}" aria-pressed="false">${p.label}</button>`).join('')}</div><div class="ed-check-caption"><h3 id="ed-phase-title"></h3><span id="ed-check-count" aria-live="polite"></span></div><div id="ed-check-items"></div><p class="ed-disclaimer">チェックはこのブラウザに保存されます。${applyClosed?'今回の申し込みの受付は終わっています。':'主催者への申し込み・支払いは別に行ってください。'}</p></section>
 <section id="${key('packing')}" class="ed-packing" aria-labelledby="${key('packing-title')}"><div class="ed-section-title"><div><span class="ed-kicker">前日までに見ておくと安心です</span><h2 id="${key('packing-title')}">持ち物と、当日の過ごし方</h2></div></div><p class="ed-section-intro">持っていくものは試験ごとに違います。ここを手がかりに、ご自身の受験案内と照らし合わせてそろえてみましょう。</p><div class="ed-kit-grid">${meta.kit.map(([title,body],i)=>`<article><span class="ed-kit-symbol" aria-hidden="true">${['▤','✓','⌁'][i]}</span><h3>${title}</h3><p>${body}</p></article>`).join('')}</div><div class="ed-day-flow"><h3>当日は、この順番で</h3><ol>${meta.day.map((s,i)=>`<li><span>${i+1}</span><p>${s}</p></li>`).join('')}</ol><p>当日の注意事項は、申し込みの前に主催者の最新の案内もご確認ください。</p></div></section>
 <section class="ed-after"><span class="ed-kicker">受験、おつかれさまでした</span><h2>試験が終わったあとも</h2><p>${meta.after}</p><a class="text-link" href="#/guide/${id==='kyotsu'?'family':'prepared?exam='+id}">${id==='kyotsu'?'学校ごとの予定をメモする':'試験後の準備チェックを見る'} ›</a></section>
 <section id="${key('faq')}" class="ed-faq" aria-labelledby="${key('faq-title')}"><h2 id="${key('faq-title')}">気になることを、もう少し</h2>${meta.faq.map(([q,a])=>`<details><summary>${q}</summary><p>${a}</p></details>`).join('')}</section>
 </div><aside class="ed-sidebar"><div class="ed-adviser"><span class="ed-adviser-mark">ひとこと</span><h2>${meta.advice}</h2><p>${meta.adviceBody}</p></div><div class="ed-official-card"><h2>${applyClosed?'受験の前に、主催者の最新の案内も':'申し込むときは、主催者の最新の案内も'}</h2><p>このページの試験・受け方が、ご自身の申し込みと合っているか確かめてからお進みください。</p><label class="applied-label"><input type="checkbox" data-applied="${id}" ${state.applied.includes(id)?'checked':''}>申し込みを済ませた</label><p class="small-note">ご自身の確認用のチェックです。</p></div>${applyClosed?'':`<div class="ed-focus"><h2>申し込み前の確認に</h2><ul>${meta.focus.map(t=>`<li>${t}</li>`).join('')}</ul></div>`}<a class="ed-compare-link" href="#/guide/compare">ほかの試験も受ける予定の方へ<span>日程を並べて確認できます ›</span></a></aside></div>
 ${tsuiHtml?'':affiliateSection(groupFor(exam),key('pr'))}
 ${applySection}
 ${articlesHtml}
 ${roundsHtml()}<section class="ed-other"><div class="ed-section-title"><h2>ほかの試験も見てみる</h2><a href="#/guide/decided">試験を探す ›</a></div><div>${exams.filter(e=>e.id!==id).map(e=>`<a href="#/exam/${e.id}"><span>${e.field}</span><strong>${e.short}</strong><b aria-hidden="true">›</b></a>`).join('')}</div></section>`;
 const $=s=>root.querySelector(s);
 $('#exam-round-select')?.addEventListener('change',e=>location.hash='#/exam/'+e.target.value,{signal});
 const phaseChecks={
  apply:[[meta.focus[0],'ご自身が受ける回・区分に合っているか、主催者の案内で確かめましょう。'],[meta.focus[1],'申込方法や必要な手続きを、案内と照らし合わせてみましょう。'],['申し込みと支払いの期限を確認する','登録・提出・支払いなど、期限が分かれていないかも見ておきましょう。']],
  ticket:[['受付の状況を確かめる','申込窓口やマイページの案内で、手続きが済んだことを確認しましょう。'],['受験票の受け取り方・準備方法を確認する',(applyClosed?'受験票の届く時期と、受け取り方を見ておきましょう。':meta.steps[2][2])],['受験票の会場・時刻を確認する','会場が分かったら、交通手段や出発の時刻も考えておきたいですね。']],
  day:meta.kit.map(([title,sub])=>[title+'を確認する',sub]),
  after:[['結果の確認方法を見ておく',meta.after],['その後に必要な手続きを確認する','証明書や登録、大学への出願など、ご自身に必要な案内を見ておきましょう。']]
 };
 const progress=()=>{const all=[...root.querySelectorAll('[data-check]')];$('#ed-check-count').textContent=`${all.filter(x=>x.checked).length} / ${all.length} 確認済み`;updateProgress();};
 const setPhase=phase=>{root.querySelectorAll('[data-detail-phase]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.detailPhase===phase)));$('#ed-phase-title').textContent=detailPhases.find(p=>p.id===phase).label+'に';$('#ed-check-items').innerHTML=checklist(`detail-${id}-${phase}`,phaseChecks[phase]);progress();};
 const selectedEvent=ownEvents.find(e=>e.id===params.get('event'));const initial=params.get('stage')||(selectedEvent?.type==='result'?'after':selectedEvent?.type==='exam'?'day':phases[0].id);setPhase(phases.some(p=>p.id===initial)?initial:phases[0].id);
 root.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;if(b.dataset.detailPhase)setPhase(b.dataset.detailPhase);if(b.dataset.detailSection)document.getElementById(key(b.dataset.detailSection))?.scrollIntoView({block:'start',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});},{signal});
 root.addEventListener('change',e=>{if(e.target.matches('[data-check]'))progress();},{signal});
 if(selectedEvent)$('.ed-date-tools').open=true;
 const word=e=>e.edition.replace('実施回','');
 // the prefecture pages (2026-11-27): people search '◯◯県公立高校入試日程 2027', so the title says those words and names only the kinds of dates the page has
 const kokoTitle=()=>{if(!id.startsWith('koko-'))return '';
  // 2026-12-25: the general selection's day goes into the title (searchers ask for the day), only when its own label says 一般 and it is still ahead
  const main=kokoMain(ownEvents.filter(e=>e.type==='exam').sort((x,y)=>x.date.localeCompare(y.date)));
  if(main&&main.date>=todayJ&&main.label.includes('一般')&&ownEvents.some(e=>e.type==='deadline')&&ownEvents.some(e=>e.type==='result'))return exam.name.replace(/\s+/g,'')+'日程 '+exam.edition+'｜一般選抜は'+Number(main.date.slice(5,7))+'月'+Number(main.date.slice(8,10))+'日・出願締切と合格発表｜資格・試験への道';
  const kinds=[['deadline','出願締切'],['exam','試験日'],['result','合格発表']].filter(([t])=>ownEvents.some(e=>e.type===t)).map(([,w])=>w);return exam.name.replace(/\s+/g,'')+'日程 '+exam.edition+(kinds.length?'｜'+kinds.join('・'):'')+'｜資格・試験への道';};
 const md=d=>Number(d.slice(5,7))+'月'+Number(d.slice(8,10))+'日';
 // several days: the month is written once while it stays the same ('2月25日・26日')
 const mdList=es=>es.map((e,i)=>i&&es[i-1].date.slice(0,7)===e.date.slice(0,7)?Number(e.date.slice(8,10))+'日':md(e.date)).join('・');
 // the Kanken round pages (2026-12-01): people search '漢検 第三回' and '漢検 日程 申し込み 個人', so the title gives the round, the exam day and the individual application period (dates from the registry)
 const kankenTitle=()=>{if(!id.startsWith('kanken-'))return '';const day=ownEvents.find(e=>e.type==='exam'),dl=ownEvents.find(e=>e.type==='deadline');if(!day||!dl)return '';
  const from=(scheduleMeta[sid]?.application||[]).map(a=>a.start).filter(Boolean).sort()[0];
  const apply=dl.date<todayJ?'個人受検の申込は締め切り済み':from&&from>todayJ?'個人の申込は'+md(from)+'〜'+md(dl.date):'個人の申込は'+md(dl.date)+'まで';
  return '漢検'+exam.edition.replace(/\s+/g,'')+'の日程｜検定日'+day.date.slice(0,4)+'年'+md(day.date)+'、'+apply+'｜資格・試験への道';};
 // the Kyoto University page (2026-12-01): its searches ask for the announcement day ('京大 合格発表 2027'), so the title leads with it
 const kyodaiTitle=()=>{if(id!=='kyodai-2027')return '';const exams2=ownEvents.filter(e=>e.type==='exam'&&!e.label.includes('医学科のみ')),last=[...ownEvents].reverse().find(e=>e.type==='result');if(!exams2.length||!last)return '';
  return exam.short+' '+exam.edition.split(' ')[0]+'の合格発表は'+md(last.date)+'｜前期日程の第2次試験は'+mdList(exams2)+'｜資格・試験への道';};
 // the TOEIC round pages (2026-12-08): people search 'toeic 12/6' and '12月6日 toeic', and after the day they wait for the result, so the title gives the day and the certificate day (dates from the registry)
 const toeicTitle=()=>{if(!/^toeic-\d{8}$/.test(id))return '';const day=ownEvents.find(e=>e.type==='exam'),cert=ownEvents.find(e=>e.type==='result'),dl=ownEvents.find(e=>e.type==='deadline');if(!day||!cert)return '';
  const issue='認定証の発行は'+md(cert.date)+(cert.planned?'（予定）':'');
  const rest=todayJ>=day.date?'結果はいつ？'+issue:dl&&dl.date>=todayJ?'申込は'+md(dl.date)+'まで・'+issue:issue;
  return 'TOEIC '+day.date.slice(0,4)+'年'+md(day.date)+'の公開テスト｜'+rest+'｜資格・試験への道';};
 document.title=(sid===id?meta.seoTitle:meta.seoTitle?.replace(word(base),word(exam)))||kokoTitle()||kankenTitle()||kyodaiTitle()||toeicTitle()||exam.name+'｜'+exam.edition+'の日程・受験準備｜資格・試験への道';
 const upcoming=t=>ownEvents.filter(e=>e.type===t&&e.date>=todayJ).sort((x,y)=>x.date.localeCompare(y.date))[0];
 const dlE=upcoming('deadline'),exE=upcoming('exam'),reE=upcoming('result'),rolling=scheduleMeta[sid]?.fields?.deadline==='rolling',bits=[dlE?'申込の締切は'+formatDate(dlE.date,true)+(dlE.time?' '+dlE.time+'まで':''):'',exE?'試験日は'+formatDate(exE.date,true):'',reE?(/認定証|成績/.test(reE.label)?reE.label+(reE.planned?'（予定）':'')+'は':'合格発表は')+formatDate(reE.date,true):''].filter(Boolean);
 // the prefecture pages (2026-12-18): the earliest exam-type date is often only for a recommendation or one course (Osaka: the music course), so the description names the general selection's day with its own label, and says what an earlier day is for
 const kokoDesc=()=>{if(!id.startsWith('koko-'))return '';const list=ownEvents.filter(e=>e.type==='exam').sort((x,y)=>x.date.localeCompare(y.date));
  const main=kokoMain(list);
  if(!main||main.date<todayJ)return '';const first=list.find(e=>e.date>=todayJ),clean=l=>l.replace(/[（(][12]日目[）)]/g,'').trim();
  return exam.name.replace(/\s+/g,'')+'（'+exam.edition+'）は、'+clean(main.label)+'が'+formatDate(main.date,true)+'です。'+(first&&first.date<main.date?'それより早い'+md(first.date)+'は「'+clean(first.label)+'」の日です。':'')+'出願の締切と合格発表の日もまとめています。';};
 // Kyoto University has two result days (first screening, final): the generic sentence would call the first one the announcement
 const kyodaiDesc=()=>{if(!kyodaiTitle())return '';const results=ownEvents.filter(e=>e.type==='result'),exams2=ownEvents.filter(e=>e.type==='exam'&&!e.label.includes('医学科のみ')),dl=ownEvents.find(e=>e.type==='deadline');
  return exam.short+'の'+exam.edition.split(' ')[0]+'一般選抜（前期日程）は、'+(dl?'出願の最終日が'+md(dl.date)+'、':'')+'第2次学力試験が'+mdList(exams2)+'、合格者の発表が'+md(results.at(-1).date)+'です。'+(results.length>1?'第1段階選抜の合格者発表は'+md(results[0].date)+'です。':'')+'出願から当日までの流れと持ち物もまとめています。';};
 document.querySelector('meta[name="description"]').content=meta.seoDesc||kyodaiDesc()||kokoDesc()||(bits.length?(sid===id?exam.name+'（'+exam.edition+'）の':exam.name+'で次に申し込めるのは'+exam.edition+'です。')+bits.join('、')+'。申し込みから当日までの流れと持ち物を、確認日つきでまとめています。':rolling?exam.name+'（'+exam.edition+'）は、受ける日と会場を選んで予約する試験です。申し込みから当日までの流れと、受けられない期間を、確認日つきでまとめています。':(exam.name+'（'+exam.edition+'）の日程と申し込みから当日までの準備をご案内します。確認日と、公表状況を分けて掲載しています。'));
}
