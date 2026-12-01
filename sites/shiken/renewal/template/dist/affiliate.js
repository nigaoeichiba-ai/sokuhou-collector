// Affiliate links of the study-material / course sections (PR).  The same file builds the section in the browser and in the static pages.
// Rakuten ID and Amazon tracking ID are the sites' public affiliate IDs (they sit in every affiliate URL on the web).
// The shapes follow the links this site has used since 2026-11-13: Rakuten Affiliate "hgc" link around a search page, Amazon search page with the tag, A8 text ads as the codes given.
// Rules (sokuhou-sites/docs/AFFILIATE_RULES.md, the CLAUDE.md of the 副業 folder): "PR" is shown, rel="nofollow sponsored noopener" target="_blank", the link text is words (never a URL),
// the Rakuten part and the Amazon part are separate paragraphs.
export const RAKUTEN_ID='583f273a.77c989b6.583f273b.0a6a5fff';
export const AMAZON_TAG='amazonmacs-22';
// 2026-12-01(オーナー指示「発行のままに戻す」): A8 の広告は、広告リンク作成画面(試験日程カレンダーの掲載サイト)で取り直したコードを、そのまま出す。
// 足さない・引かない(rel・target・文言も)。変えるときは画面で取り直して data/ad_code_hashes.json にも登録する(sokuhou/adcodes.py)。
export const A8={
 'sq-takken':"<a href=\"https://px.a8.net/svt/ejp?a8mat=4BGJFS+FXCMIA+373C+7CX1E\" rel=\"nofollow\">宅建士試験の合格を目指すなら資格スクエアのオンライン講座</a>\n<img border=\"0\" width=\"1\" height=\"1\" src=\"https://www16.a8.net/0.gif?a8mat=4BGJFS+FXCMIA+373C+7CX1E\" alt=\"\">",
 'sq-gyosei':"<a href=\"https://px.a8.net/svt/ejp?a8mat=4BGJFS+FXCMIA+373C+7CPBM\" rel=\"nofollow\">行政書士講座　| 資格スクエア</a>\n<img border=\"0\" width=\"1\" height=\"1\" src=\"https://www18.a8.net/0.gif?a8mat=4BGJFS+FXCMIA+373C+7CPBM\" alt=\"\">",
 'ag-sogo':"<a href=\"https://px.a8.net/svt/ejp?a8mat=4BGJFS+GCTW8I+44M0+5YJRM\" rel=\"nofollow\">難関資格試験の通信講座ならアガルートアカデミー</a>\n<img border=\"0\" width=\"1\" height=\"1\" src=\"https://www16.a8.net/0.gif?a8mat=4BGJFS+GCTW8I+44M0+5YJRM\" alt=\"\">",
 'ag-gyosei':"<a href=\"https://px.a8.net/svt/ejp?a8mat=4BGJFS+GCTW8I+44M0+609HU\" rel=\"nofollow\">フルカラーテキストの行政書士講座</a> \n<img border=\"0\" width=\"1\" height=\"1\" src=\"https://www11.a8.net/0.gif?a8mat=4BGJFS+GCTW8I+44M0+609HU\" alt=\"\">",
 'ag-takken':"<a href=\"https://px.a8.net/svt/ejp?a8mat=4BGJFS+GCTW8I+44M0+61Z82\" rel=\"nofollow\">宅建士講座・ゼロから始めて1年合格！</a>\n<img border=\"0\" width=\"1\" height=\"1\" src=\"https://www12.a8.net/0.gif?a8mat=4BGJFS+GCTW8I+44M0+61Z82\" alt=\"\">",
 'ag-sharoshi':"<a href=\"https://px.a8.net/svt/ejp?a8mat=4BGJFS+GCTW8I+44M0+60H7M\" rel=\"nofollow\">フルカラーテキストの社労士講座</a> \n<img border=\"0\" width=\"1\" height=\"1\" src=\"https://www14.a8.net/0.gif?a8mat=4BGJFS+GCTW8I+44M0+60H7M\" alt=\"\">",
 'ito-sogo':"<a href=\"https://px.a8.net/svt/ejp?a8mat=4BGJFT+ZQ78Y+2GHA+5YJRM\" rel=\"nofollow\">法律資格・公務員試験のスクール【伊藤塾】</a>\n<img border=\"0\" width=\"1\" height=\"1\" src=\"https://www17.a8.net/0.gif?a8mat=4BGJFT+ZQ78Y+2GHA+5YJRM\" alt=\"\">",
 'ito-gyosei':"<a href=\"https://px.a8.net/svt/ejp?a8mat=4BGJFT+ZQ78Y+2GHA+60H7M\" rel=\"nofollow\">『行政書士』になるなら法律資格専門の受験指導校・伊藤塾！</a>\n<img border=\"0\" width=\"1\" height=\"1\" src=\"https://www12.a8.net/0.gif?a8mat=4BGJFT+ZQ78Y+2GHA+60H7M\" alt=\"\">",
 'ito-komuin':"<a href=\"https://px.a8.net/svt/ejp?a8mat=4BGJFT+ZQ78Y+2GHA+5ZEMQ\" rel=\"nofollow\">『公務員試験』対策なら法律資格・公務員試験専門の受験指導校・伊藤塾！</a>\n<img border=\"0\" width=\"1\" height=\"1\" src=\"https://www12.a8.net/0.gif?a8mat=4BGJFT+ZQ78Y+2GHA+5ZEMQ\" alt=\"\">",
};
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
export const rakutenUrl=word=>`https://hb.afl.rakuten.co.jp/hgc/${RAKUTEN_ID}/?pc=${encodeURIComponent('https://search.rakuten.co.jp/search/mall/'+encodeURIComponent(word)+'/')}`;
export const amazonUrl=word=>`https://www.amazon.co.jp/s?k=${encodeURIComponent(word)}&tag=${AMAZON_TAG}`;
const REL='rel="nofollow sponsored noopener" target="_blank"';
// group -> {name (in the heading), word (the search words), course / agaroot / ito (the key in A8 of that partner's ad; only for the exams it has an ad for)}
export const GROUPS={
 takken:{name:'宅建',word:'宅建 参考書',course:'sq-takken',agaroot:'ag-takken'},
 gyosei:{name:'行政書士',word:'行政書士 参考書',course:'sq-gyosei',agaroot:'ag-gyosei',ito:'ito-gyosei'},
 sharoshi:{name:'社会保険労務士',word:'社会保険労務士 テキスト',agaroot:'ag-sharoshi',ito:'ito-sogo'},
 shindanshi:{name:'中小企業診断士',word:'中小企業診断士 テキスト',agaroot:'ag-sogo',ito:'ito-sogo'},
 shihoshoshi:{name:'司法書士',word:'司法書士 テキスト',agaroot:'ag-sogo',ito:'ito-sogo'},
 kaigo:{name:'介護福祉士',word:'介護福祉士 参考書'},
 nurse:{name:'看護師国家試験',word:'看護師国家試験 参考書'},
 kanri:{name:'管理業務主任者',word:'管理業務主任者 テキスト'},
 boki:{name:'日商簿記',word:'日商簿記 テキスト'},
 bokinet:{name:'簿記のネット試験',word:'簿記 ネット試験 問題集'},
 fp:{name:'FP技能検定',word:'FP技能検定 テキスト'},
 eiken:{name:'英検',word:'英検 過去問'},
 toeic:{name:'TOEIC',word:'TOEIC 公式問題集'},
 kanken:{name:'漢検',word:'漢検 問題集'},
 komuin:{name:'公務員試験',word:'公務員試験 参考書',agaroot:'ag-sogo',ito:'ito-komuin'},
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
 shikaku:{name:'資格試験',word:'資格試験 テキスト',course:'sq-takken',agaroot:'ag-sogo',ito:'ito-sogo'}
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
// what the sentence before each partner's ad calls it
const AGAROOT_TEXT={'ag-sogo':'アガルートアカデミーの講座一覧','ag-gyosei':'アガルートアカデミーの行政書士試験の講座','ag-takken':'アガルートアカデミーの宅建士試験の講座','ag-sharoshi':'アガルートアカデミーの社労士試験の講座'};
const ITO_TEXT={'ito-sogo':'伊藤塾の講座一覧','ito-gyosei':'伊藤塾の行政書士試験の講座','ito-komuin':'伊藤塾の公務員試験の講座'};
// the section (an HTML string).  `idPrefix` makes the heading id unique in a page.
export function affiliateSection(group,idPrefix='pr'){
 const g=GROUPS[group];if(!g)return '';
 const course=g.course?`<p>${g.name}の講座をオンラインで探している方は、資格スクエアの講座ページを見てみてください。講座の内容や料金は、申し込む前に運営会社のページで確かめておきましょう。</p><p>${A8[g.course]}</p>`:'';
 const agaroot=g.agaroot?`<p>講座を比べたい方は、${AGAROOT_TEXT[g.agaroot]}もあります。動画の講義とオリジナルのテキストで進める通信講座で、質問できるサービスも使えます。内容や料金は、申し込む前に運営会社のページで確かめておきましょう。</p><p>${A8[g.agaroot]}</p>`:'';
 const ito=g.ito?`<p>講座を比べたい方は、${ITO_TEXT[g.ito]}も選べます。法律資格と公務員試験を中心にしたスクールです。内容や料金は、申し込む前に運営会社のページで確かめておきましょう。</p><p>${A8[g.ito]}</p>`:'';
 const courses=course+agaroot+ito;
 return `<section class="ed-pr" aria-labelledby="${idPrefix}-title"><div class="ed-section-title"><div><span class="ed-kicker">PR・広告</span><h2 id="${idPrefix}-title">【PR】${g.goods?g.goods:esc(g.name)+'の'+(courses?'勉強を始めるなら':'参考書・問題集を探すなら')}</h2></div></div><p class="small-note">この項目には、広告（PR）が含まれます。リンク先の販売ページで購入されると、当サイトに紹介料が入ることがあります。</p><p class="small-note amazon-notice">Amazonのアソシエイトとして、資格・試験への道は適格販売により収入を得ています。</p>${courses}${courses?'<h3>参考書・問題集を探すなら</h3>':''}${g.note?`<p>${g.note}</p>`:''}<p>楽天市場では、<a href="${rakutenUrl(g.word)}" ${REL}>「${esc(g.word)}」を探す</a>ことができます。</p><p>Amazonでも、<a href="${amazonUrl(g.word)}" ${REL}>「${esc(g.word)}」を探す</a>ことができます。</p>${g.also?`<p>楽天市場では、<a href="${rakutenUrl(g.also)}" ${REL}>「${esc(g.also)}」を探す</a>こともできます。</p><p>Amazonでも、<a href="${amazonUrl(g.also)}" ${REL}>「${esc(g.also)}」を探す</a>こともできます。</p>`:''}</section>`;
}
