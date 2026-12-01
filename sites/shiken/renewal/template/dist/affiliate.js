// Affiliate links of the study-material / course sections (PR).  The same file builds the section in the browser and in the static pages.
// Rakuten ID and Amazon tracking ID are the sites' public affiliate IDs (they sit in every affiliate URL on the web).
// The shapes follow the links this site has used since 2026-11-13: Rakuten Affiliate "hgc" link around a search page, Amazon search page with the tag.
// Rules (sokuhou-sites/docs/AFFILIATE_RULES.md, the CLAUDE.md of the 副業 folder): "PR" is shown, rel="nofollow sponsored noopener" target="_blank", the link text is words (never a URL),
// the Rakuten part and the Amazon part are separate paragraphs.
export const RAKUTEN_ID='583f273a.77c989b6.583f273b.0a6a5fff';
export const AMAZON_TAG='amazonmacs-22';
// 2026-12-01(オーナー指示「発行のままに戻す」): 取得した原本が控えに無いリンクは外した。原本を取り直したら、発行されたままの形で足す(sokuhou/adcodes.py)。
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
export const rakutenUrl=word=>`https://hb.afl.rakuten.co.jp/hgc/${RAKUTEN_ID}/?pc=${encodeURIComponent('https://search.rakuten.co.jp/search/mall/'+encodeURIComponent(word)+'/')}`;
export const amazonUrl=word=>`https://www.amazon.co.jp/s?k=${encodeURIComponent(word)}&tag=${AMAZON_TAG}`;
const REL='rel="nofollow sponsored noopener" target="_blank"';
// group -> {name (in the heading), word (the search words), course (A8 course link: only for the exams a course page of the partner covers)}
export const GROUPS={
 takken:{name:'宅建',word:'宅建 参考書',course:true,agaroot:'takken'},
 gyosei:{name:'行政書士',word:'行政書士 参考書',course:true,agaroot:'gyosei',ito:'gyosei'},
 sharoshi:{name:'社会保険労務士',word:'社会保険労務士 テキスト',course:true,agaroot:'sharoshi',ito:'sogo'},
 shindanshi:{name:'中小企業診断士',word:'中小企業診断士 テキスト',course:true,agaroot:'sogo',ito:'sogo'},
 shihoshoshi:{name:'司法書士',word:'司法書士 テキスト',agaroot:'sogo',ito:'sogo'},
 kaigo:{name:'介護福祉士',word:'介護福祉士 参考書'},
 nurse:{name:'看護師国家試験',word:'看護師国家試験 参考書'},
 kanri:{name:'管理業務主任者',word:'管理業務主任者 テキスト'},
 boki:{name:'日商簿記',word:'日商簿記 テキスト'},
 bokinet:{name:'簿記のネット試験',word:'簿記 ネット試験 問題集'},
 fp:{name:'FP技能検定',word:'FP技能検定 テキスト',course:true,link:'fp'},
 eiken:{name:'英検',word:'英検 過去問'},
 toeic:{name:'TOEIC',word:'TOEIC 公式問題集'},
 kanken:{name:'漢検',word:'漢検 問題集'},
 komuin:{name:'公務員試験',word:'公務員試験 参考書',agaroot:'sogo',ito:'komuin'},
 kyotsu:{name:'共通テスト',word:'共通テスト 過去問'},
 itpassport:{name:'ITパスポート',word:'ITパスポート 参考書'},
 fe:{name:'基本情報技術者',word:'基本情報技術者 参考書'},
 touroku:{name:'登録販売者',word:'登録販売者 テキスト'},
 koko:{name:'公立高校入試',word:'高校入試 過去問'},
 todai:{name:'東京大学の入試',word:'東京大学 過去問'},
 kyodai:{name:'京都大学の入試',word:'京都大学 過去問'},
 hokudai:{name:'北海道大学の入試',word:'北海道大学 過去問'},
 daigaku:{name:'国公立大学の入試',word:'国公立大学 過去問'},
 careercon:{name:'キャリアコンサルタント',word:'キャリアコンサルタント 試験 テキスト'},
 denken:{name:'電験三種',word:'電験三種 参考書'},
 denko:{name:'第二種電気工事士',word:'第二種電気工事士 テキスト',also:'第二種電気工事士 技能試験 工具セット'},
 hoikushi:{name:'保育士試験',word:'保育士試験 テキスト'},
 // supplies for the day of the common test (2026-11-28)
 kyotsugoods:{name:'共通テスト',word:'マークシート 鉛筆 HB 試験用',also:'アナログ 腕時計 試験用',goods:'当日の鉛筆と時計を探すなら',note:'鉛筆はH・F・HBで、和歌や格言の印刷がないものを選びます。時計は、時刻表示だけのものを選びましょう。'},
 // supplies for sending an application by post (the page about postmark rules)
 postmark:{name:'出願の郵送',word:'角形2号 封筒',goods:'角形2号の封筒を探すなら',note:'封筒の大きさや書き方は、募集要項の指定に合わせてください。'},
 // the pages that compare many exams (fees, flow, busiest months, deadlines, result days): the general course lists of the partners
 shikaku:{name:'資格試験',word:'資格試験 テキスト',course:true,agaroot:'sogo',ito:'sogo'}
};
// exam id / family -> group
export function groupFor(exam){
 if(!exam)return null;
 const id=exam.id,fam=exam.family||'';
 if(id==='boki-net-2026')return 'bokinet';
 if(id.startsWith('koko-'))return 'koko';
 if(id.startsWith('fp'))return 'fp';
 if(fam.startsWith('komuin'))return 'komuin';
 if(fam.startsWith('national')||fam.startsWith('public'))return 'daigaku';
 return {takken:'takken',gyosei:'gyosei',sharoshi:'sharoshi',shindanshi:'shindanshi',kaigo:'kaigo',nurse:'nurse',kanri:'kanri',boki:'boki',eiken:'eiken',toeic:'toeic','career-consultant':'careercon',denken:'denken',kanken:'kanken',kyotsu:'kyotsu',itpassport:'itpassport',fe:'fe',touroku:'touroku',todai:'todai',kyodai:'kyodai',hokudai:'hokudai'}[fam]||null;
}
// the section (an HTML string).  `idPrefix` makes the heading id unique in a page.
export function affiliateSection(group,idPrefix='pr'){
 const g=GROUPS[group];if(!g)return '';
 return `<section class="ed-pr" aria-labelledby="${idPrefix}-title"><div class="ed-section-title"><div><span class="ed-kicker">PR・広告</span><h2 id="${idPrefix}-title">【PR】${g.goods?g.goods:esc(g.name)+'の参考書・問題集を探すなら'}</h2></div></div><p class="small-note">この項目には、広告（PR）が含まれます。リンク先の販売ページで購入されると、当サイトに紹介料が入ることがあります。</p><p class="small-note amazon-notice">Amazonのアソシエイトとして、資格・試験への道は適格販売により収入を得ています。</p>${g.note?`<p>${g.note}</p>`:''}<p>楽天市場では、<a href="${rakutenUrl(g.word)}" ${REL}>「${esc(g.word)}」を探す</a>ことができます。</p><p>Amazonでも、<a href="${amazonUrl(g.word)}" ${REL}>「${esc(g.word)}」を探す</a>ことができます。</p>${g.also?`<p>楽天市場では、<a href="${rakutenUrl(g.also)}" ${REL}>「${esc(g.also)}」を探す</a>こともできます。</p><p>Amazonでも、<a href="${amazonUrl(g.also)}" ${REL}>「${esc(g.also)}」を探す</a>こともできます。</p>`:''}</section>`;
}
