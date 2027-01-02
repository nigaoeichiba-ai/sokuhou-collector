// The pages of the old site (33 URLs) that stay at their address, the pages every site needs (about, contact, privacy) and the 301s.
// Bodies of the old articles are in legacy/<slug>.json (converted once from the old generator's content; evergreen text only).  Everything that depends on the day
// (the lists of coming dates) is made here from schedule/registry.json at build time, so it is right on the day the site is built (the site is built again every day).
import {readFile} from 'node:fs/promises';
import {affiliateSection,travelSection} from '../dist/affiliate.js';
import {listedEdition} from '../dist/current-round.js';

// Equivalent single-exam pages go to the detail page of the same exam (HTTP 301).
export const redirects={
 '/takken/':'/exams/takken/','/gyosei/':'/exams/gyosei/','/sharoshi/':'/exams/sharoshi/',
 '/kangoshi/':'/exams/nurse/','/kaigo-fukushi/':'/exams/kaigo/',
 '/kyotsu/':'/exams/kyotsu/','/kyotsu-tsuishi/':'/exams/kyotsu-tsuishi-2027/',
 '/tokushu-nyushi/':'/nyushi/'
};
export const SITE_NAME='資格・試験への道';
export const OPERATOR='資格・試験への道運営部';
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const W=['日','月','火','水','木','金','土'];
export const jpDate=iso=>{const d=new Date(iso+'T00:00:00Z');return `${d.getUTCFullYear()}年${d.getUTCMonth()+1}月${d.getUTCDate()}日（${W[d.getUTCDay()]}）`;};
const TYPE={deadline:'申込締切',exam:'試験日',result:'結果発表等'};

// scope strings: 'all' | 'cat:school' | 'fam:boki' | 'pre:koko-' | 'ids:a,b'   (an array = any of them)
export function inScope(exam,scope){
 return [].concat(scope).some(s=>s==='all'||(s.startsWith('cat:')&&exam.category===s.slice(4))||(s.startsWith('fam:')&&(exam.family===s.slice(4)||exam.family.startsWith(s.slice(4)+'-')))||(s.startsWith('pre:')&&exam.id.startsWith(s.slice(4)))||(s.startsWith('ids:')&&s.slice(4).split(',').includes(exam.id)));
}
const FEATURED='ids:takken,gyosei,sharoshi,nurse,kaigo,kanri,shindanshi,eiken,toeic,boki,fp,kyotsu,komuin-sogo,itpassport-cbt';
// per page: parent (breadcrumb), art picture, related exams (cards), live list (coming dates made from the registry), pr group (affiliate section),
// prAfter (the start of a heading: the affiliate section goes right after that section instead of after the lists)
export const config={
 'boki-net':{parent:'/yomimono/',art:'decided',related:['ids:boki-net-2026,boki,boki-175'],live:{scope:'ids:boki,boki-173,boki-175',types:['exam']},pr:'bokinet'},
 'boki':{parent:'/schedule/',art:'decided',related:['ids:boki,boki-173,boki-175,boki-net-2026'],live:{scope:'fam:boki',types:['exam']},pr:'boki'},
 'cbt':{parent:'/yomimono/',art:'decided',related:['ids:itpassport-cbt,fe-cbt,boki-net-2026,fp23-jafp-2026,fp23-kinzai-2026'],pr:'fp'},
 'corrections':{noindex:true,parent:'/',art:'decided',related:[FEATURED]},
 'deadlines':{parent:'/schedule/',art:'decided',live:{scope:'all',types:['deadline'],limit:40,heading:'これから締切が来る申込'},pr:'shikaku'},
 'eiken':{parent:'/schedule/',art:'decided',related:['fam:eiken'],live:{scope:'fam:eiken',types:['deadline','exam','result'],limit:14},pr:'eiken'},
 'fees':{parent:'/yomimono/',art:'decided',related:[FEATURED],pr:'shikaku'},
 'flow':{parent:'/yomimono/',art:'prepared',related:[FEATURED],pr:'shikaku'},
 'fp':{parent:'/schedule/',art:'decided',related:['fam:fp'],live:{scope:'fam:fp',types:['deadline','exam','result'],limit:12},pr:'fp'},
 'goukaku-ritsu':{parent:'/yomimono/',art:'decided',related:['ids:takken,gyosei,sharoshi,kaigo,nurse'],pr:'takken'},
 'nyugaku-tetsuzuki':{parent:'/nyushi/',art:'family',related:['ids:national-zenki-2027,national-koki-2027'],pr:'daigaku'},
 'kokkoritsu':{parent:'/nyushi/',art:'family',related:['cat:university'],live:{scope:'cat:university',types:['deadline','exam','result'],limit:14,heading:'これから先の日程'},pr:'daigaku'},
 'koko':{parent:'/nyushi/',art:'family',related:[],list:'pre:koko-',pr:'koko'},
 'kaigo-hakuhyo':{parent:'/yomimono/',art:'decided',related:['ids:kaigo'],live:{scope:'ids:kaigo',types:['deadline','exam','result'],limit:6,heading:'第39回の日程'},pr:'kaigo'},
 'kangoshi-hakuhyo':{parent:'/yomimono/',art:'decided',related:['ids:nurse'],live:{scope:'ids:nurse',types:['deadline','exam','result'],limit:6,heading:'第116回の日程'},pr:'nurse'},
 'kangoshi-menkyo':{parent:'/yomimono/',art:'decided',related:['ids:nurse'],live:{scope:'ids:nurse',types:['deadline','exam','result'],limit:6,heading:'第116回の日程'},pr:'nurse'},
 'takken-hakuhyo':{parent:'/yomimono/',art:'decided',related:['ids:takken'],live:{scope:'ids:takken',types:['deadline','exam','result'],limit:6,heading:'宅建の日程'},pr:'takken'},
 'gyosei-hakuhyo':{parent:'/yomimono/',art:'decided',related:['ids:gyosei'],live:{scope:'ids:gyosei',types:['deadline','exam','result'],limit:6,heading:'行政書士試験の日程'},pr:'gyosei'},
 'gyosei-toroku':{parent:'/yomimono/',art:'decided',related:['ids:gyosei'],pr:'gyosei'},
 'kanri-toroku':{parent:'/yomimono/',art:'decided',related:['ids:kanri'],live:{scope:'ids:kanri',types:['deadline','exam','result'],limit:6,heading:'管理業務主任者試験の日程'},pr:'kanri'},
 'kyotsu-tsuishi-annai':{parent:'/yomimono/',art:'decided',related:['ids:kyotsu,kyotsu-tsuishi-2027'],live:{scope:'ids:kyotsu-tsuishi-2027',types:['exam','result'],limit:4,heading:'追試験・再試験の日程'},pr:'kyotsu'},
 'koko-1gatsu-shutsugan':{parent:'/nyushi/',art:'family',related:['ids:koko-yamagata,koko-tokyo,koko-hokkaido,koko-hiroshima'],pr:'koko'},
 'kasanaru-shiken-bi':{parent:'/yomimono/',art:'decided',related:['ids:eiken,fp,toeic-20270124,kyotsu-tsuishi-2027'],pr:'toeic'},
 'kanken-2027-nittei':{parent:'/yomimono/',art:'decided',related:['fam:kanken','ids:toeic-20270214,nurse'],live:{scope:'fam:kanken',types:['deadline','exam'],limit:8,heading:'漢検の日程'},pr:'kanken'},
 'kanto-koko-nyushi-2027':{parent:'/nyushi/',art:'family',related:['ids:koko-tokyo,koko-kanagawa,koko-chiba,koko-saitama,koko-ibaraki,koko-tochigi,koko-gunma'],pr:'koko'},
 'kinki-koko-nyushi-2027':{parent:'/nyushi/',art:'family',related:['ids:koko-shiga,koko-kyoto,koko-osaka,koko-hyogo,koko-nara,koko-wakayama'],pr:'koko'},
 'chugoku-koko-nyushi-2027':{parent:'/nyushi/',art:'family',related:['ids:koko-tottori,koko-shimane,koko-okayama,koko-hiroshima,koko-yamaguchi'],pr:'koko'},
 'koko-tsuikensa-2027':{parent:'/nyushi/',art:'family',related:['ids:koko-chiba,koko-okayama,koko-kumamoto,koko-hokkaido'],pr:'koko'},
 'koko-ippan-kensa-bi-2027':{parent:'/nyushi/',art:'family',related:['ids:koko-nara,koko-toyama,koko-tottori,koko-yamaguchi'],pr:'koko'},
 'tokai-koko-nyushi-2027':{parent:'/nyushi/',art:'family',related:['ids:koko-shizuoka,koko-aichi,koko-gifu,koko-mie'],pr:'koko'},
 'shihoshoshi-shiken-nagare':{parent:'/yomimono/',art:'decided',related:['ids:gyosei,sharoshi,shindanshi'],pr:'shihoshoshi'},
 'denken3-shimoki-moshikomi':{parent:'/yomimono/',art:'decided',related:['ids:denken3-r8-2'],live:{scope:'ids:denken3-r8-2',types:['deadline','exam','result'],limit:6,heading:'電験三種 令和8年度下期の日程'},pr:'denken'},
 'takken-ken-goukakuritsu':{parent:'/yomimono/',art:'decided',related:['ids:takken,gyosei,sharoshi,kanri'],pr:'takken'},
 'hokuriku-koko-nyushi-2027':{parent:'/nyushi/',art:'family',related:['ids:koko-niigata,koko-toyama,koko-ishikawa,koko-fukui'],pr:'koko'},
 'toeic-moshikomi-2027':{parent:'/yomimono/',art:'decided',related:['ids:toeic,toeic-20270124,toeic-20270214,toeic-20270306,toeic-20270314'],live:{scope:'fam:toeic',types:['deadline','exam','result'],limit:8,heading:'TOEICのこれからの日程'},pr:'toeic'},
 'zenki-goukaku-to-koki-shiken':{parent:'/nyushi/',art:'decided',related:['ids:todai-2027,kyodai-2027,hokudai-zenki-2027,hokudai-koki-2027'],pr:'daigaku'},
 'yamaguchi-koko-nyushi':{parent:'/nyushi/',art:'family',related:['ids:koko-yamaguchi'],pr:'koko'},
 'hyogo-koko-nyushi-2027':{parent:'/nyushi/',art:'family',related:['ids:koko-hyogo'],live:{scope:'ids:koko-hyogo',types:['exam','result'],limit:8,heading:'兵庫県のこれからの日程'},pr:'koko'},
 'koko-goukaku-happyo-2027':{parent:'/nyushi/',art:'family',related:['ids:koko-gunma,koko-kanagawa,koko-hyogo,koko-osaka'],pr:'koko'},
 'touroku-hanbaisha-nittei':{parent:'/yomimono/',art:'decided',related:['ids:touroku-tokyo-2027,touroku-tokyo-2026'],pr:'touroku'},
 'kyushu-koko-nyushi-2027':{parent:'/nyushi/',art:'family',related:['ids:koko-fukuoka,koko-saga,koko-nagasaki,koko-kumamoto,koko-oita,koko-miyazaki,koko-kagoshima,koko-okinawa'],pr:'koko',prAfter:'今日から決めておくこと'},
 'tokyo-koko-nyushi-2027':{parent:'/nyushi/',art:'family',related:['ids:koko-tokyo'],live:{scope:'ids:koko-tokyo',types:['deadline','exam','result'],limit:12,heading:'東京都のこれからの日程'},pr:'koko',prAfter:'いまから2月までにやること'},
 'kanagawa-koko-nyushi-2027':{parent:'/nyushi/',art:'family',related:['ids:koko-kanagawa'],live:{scope:'ids:koko-kanagawa',types:['deadline','exam','result'],limit:12,heading:'神奈川県のこれからの日程'},pr:'koko',prAfter:'いまから2月までにやること'},
 'aichi-koko-nyushi-2027':{parent:'/nyushi/',art:'family',related:['ids:koko-aichi'],live:{scope:'ids:koko-aichi',types:['deadline','exam','result'],limit:12,heading:'愛知県のこれからの日程'},pr:'koko',prAfter:'いまから3月までにやること'},
 'fukuoka-koko-nyushi-2027':{parent:'/nyushi/',art:'family',related:['ids:koko-fukuoka'],live:{scope:'ids:koko-fukuoka',types:['deadline','exam','result'],limit:12,heading:'福岡県のこれからの日程'},pr:'koko',prAfter:'いまから3月までにやること'},
 'saitama-koko-nyushi-2027':{parent:'/nyushi/',art:'family',related:['ids:koko-saitama'],live:{scope:'ids:koko-saitama',types:['deadline','exam','result'],limit:12,heading:'埼玉県のこれからの日程'},pr:'koko',prAfter:'いまから3月までにやること'},
 'koko-shigansaki-henko-2027':{parent:'/nyushi/',art:'family',related:['ids:koko-saitama,koko-fukuoka,koko-fukui,koko-tokushima,koko-iwate'],pr:'koko',prAfter:'変更を考える人が、先に決めておくこと'},
 'eiken-nijishiken-2027':{parent:'/yomimono/',art:'decided',related:['fam:eiken'],live:{scope:'fam:eiken',types:['deadline','exam','result'],limit:10,heading:'英検のこれからの日程'},pr:'eiken',prAfter:'二次までの過ごし方'},
 'chiba-koko-nyushi-2027':{parent:'/nyushi/',art:'family',related:['ids:koko-chiba'],live:{scope:'ids:koko-chiba',types:['deadline','exam','result'],limit:12,heading:'千葉県のこれからの日程'},pr:'koko',prAfter:'いまから2月までの準備'},
 'kyotsu-mochimono-2027':{parent:'/nyushi/',art:'prepared',related:['ids:kyotsu,kyotsu-tsuishi-2027'],live:{scope:'ids:kyotsu',types:['deadline','exam','result'],limit:6,heading:'共通テストのこれからの日程'},pr:'kyotsugoods',prAfter:'受験票を印刷する日までにそろえる'},
 'tohoku-koko-nyushi-2027':{parent:'/nyushi/',art:'family',related:['ids:koko-hokkaido,koko-aomori,koko-iwate,koko-miyagi,koko-akita,koko-yamagata,koko-fukushima'],pr:'koko',prAfter:'今日から決めておくこと'},
 'koko-shutsugan-shimekiri-2027':{parent:'/nyushi/',art:'family',related:['ids:koko-miyagi,koko-fukushima,koko-kagawa,koko-kochi,koko-miyazaki,koko-kanagawa,koko-saitama,koko-hokkaido,koko-iwate'],pr:'koko',prAfter:'冬休みに出願の準備と勉強を分けて進める'},
 'shikoku-koko-nyushi-2027':{parent:'/nyushi/',art:'family',related:['ids:koko-tokushima,koko-kagawa,koko-ehime,koko-kochi'],pr:'koko',prAfter:'今日から決めておくこと'},
 'toeic-nittei-2027nendo':{parent:'/yomimono/',art:'decided',related:['ids:toeic,toeic-20270124,toeic-20270214,toeic-20270314,eiken'],pr:'toeic',prAfter:'申込の案内が出るまでにしておくこと'},
 'boki-nittei-2027':{parent:'/yomimono/',art:'decided',related:['ids:boki,boki-175,boki-net-2026'],pr:'boki',prAfter:'次に決めること'},
 'denken3-nittei-2027':{parent:'/yomimono/',art:'decided',related:['ids:denken3-r8-2'],pr:'denken',prAfter:'今から決めておくこと'},
 'denko2-nittei-2027':{parent:'/yomimono/',art:'decided',related:['ids:denken3-r8-2'],pr:'denko',prAfter:'今から決めておくこと'},
 'career-consultant-34-moshikomi':{parent:'/yomimono/',art:'decided',related:['ids:career-consultant-34'],live:{scope:'ids:career-consultant-34',types:['deadline','exam','result'],limit:6,heading:'第34回のこれからの日程'},pr:'careercon',prAfter:'申し込みの前にしておくこと'},
 'komuin-haru-2027-moshikomi':{parent:'/yomimono/',art:'decided',related:['ids:komuin-sogo,komuin-ippan'],live:{scope:'ids:komuin-sogo,komuin-ippan',types:['deadline','exam','result'],limit:10,heading:'2027年春の国家公務員試験のこれからの日程'},pr:'komuin',prAfter:'申し込みの前にしておくこと'},
 'ouyou-joho-2027-moshikomi':{parent:'/yomimono/',art:'decided',related:['ids:itpassport-cbt,fe-cbt'],pr:'ouyou',prAfter:'申し込みの前に決めておくこと'},
 'shienshi-2027-moshikomi':{parent:'/yomimono/',art:'decided',related:['ids:itpassport-cbt,fe-cbt'],pr:'shienshi',prAfter:'次にやること'},
 'suken-2027-1-3gatsu-moshikomi':{parent:'/yomimono/',art:'decided',related:['ids:kanken-2027-02-14,eiken-2027-1'],pr:'suken',prAfter:'申し込みの前にしておくこと'},
 'eiken-2026-3-moshikomi-2027nendo':{parent:'/yomimono/',art:'decided',related:['ids:eiken,eiken-2027-1'],pr:'eiken',prAfter:'申し込みの前にしておくこと'},
 'fp-cbt-goukaku-happyo-2027':{parent:'/yomimono/',art:'decided',related:['ids:fp'],pr:'fp',prAfter:'発表を待つあいだに、次の級を決める'},
 'kokkoritsu-zenki-chuki-koki-2027':{parent:'/nyushi/',art:'decided',related:['ids:national-zenki-2027,national-koki-2027,public-chuki-2027'],pr:'daigaku',prAfter:'出願の前にしておくこと'},
 'todai-kyodai-hokudai-nyushi-hikaku-2027':{parent:'/nyushi/',art:'family',related:['ids:todai-2027,kyodai-2027,hokudai-zenki-2027'],pr:'daigaku',prAfter:'出願の前にしておくこと'},
 'nenmatsu-nenshi-moshikomi-shimekiri-2027':{parent:'/yomimono/',art:'decided',related:['ids:eiken,toeic-20270124,kanken-2027-02-14'],pr:'shikaku',prAfter:'年内にしておくこと'},
 '1gatsu-goukaku-happyo-2027':{parent:'/yomimono/',art:'decided',related:['ids:shindanshi,kanri,gyosei'],pr:'shikaku',prAfter:'発表のあとで、読んでおくページ'},
 '2-3gatsu-goukaku-happyo-2027':{parent:'/yomimono/',art:'decided',related:['ids:nurse,kaigo,eiken'],pr:'shikaku',prAfter:'発表を待つあいだに、決めておくこと'},
 'kanri-shiken-go-goukaku-happyo-2027':{parent:'/yomimono/',art:'decided',related:['ids:kanri'],pr:'kanri',prAfter:'発表のあとで、読んでおくページ'},
 'shindanshi-2ji-goukaku-happyo-2027':{parent:'/yomimono/',art:'decided',related:['ids:shindanshi'],live:{scope:'ids:shindanshi',types:['deadline','exam','result'],limit:6,heading:'中小企業診断士試験のこれからの日程'},pr:'shindanshi',prAfter:'発表を待つあいだにしておくこと'},
 'hoikushi-moshikomi-2027':{parent:'/yomimono/',art:'prepared',related:['ids:kaigo'],pr:'hoikushi',prAfter:'12月のうちにしておくこと'},
 'it-passport-kyushi-2027':{parent:'/yomimono/',art:'decided',related:['ids:itpassport-cbt,fe-cbt'],pr:'itpassport',prAfter:'今日決めておくこと'},
 'todai-nyushi-2027':{parent:'/nyushi/',art:'family',related:['ids:todai-2027,kyotsu'],live:{scope:'ids:todai-2027',types:['deadline','exam','result'],limit:8,heading:'東京大学のこれからの日程'},pr:'todai',prAfter:'出願の前に済ませる準備'},
 'kaigo-jukenhyo-2027':{parent:'/yomimono/',art:'prepared',related:['ids:kaigo'],live:{scope:'ids:kaigo',types:['exam','result'],limit:6,heading:'第39回のこれからの日程'},pr:'kaigo',prAfter:'試験日までの準備'},
 'kanken-goukaku-happyo-2026':{parent:'/yomimono/',art:'decided',related:['ids:kanken-2027-02-14,kanken-2027-06-20'],live:{scope:'fam:kanken',types:['deadline','exam'],limit:6,heading:'漢検のこれからの日程'},pr:'kanken',prAfter:'申込までに決めること'},
 'takken-toroku':{parent:'/yomimono/',art:'decided',related:['ids:takken'],pr:'takken',prAfter:'落ちていたときは'},
 'kangoshi-ganshu':{parent:'/yomimono/',art:'decided',related:['ids:nurse'],live:{scope:'ids:nurse',types:['deadline','exam','result'],limit:6,heading:'第116回の日程'},pr:'nurse',prAfter:'試験日までの準備'},
 'hisho-kentei-nittei-2027':{parent:'/yomimono/',art:'decided',related:[FEATURED],pr:'hisho',prAfter:'申込の前に決めること'},
 'eisei-kanrisha-nittei-2027':{parent:'/yomimono/',art:'prepared',related:[FEATURED],pr:'eisei',prAfter:'申込の前に決めること'},
 'shakaifukushishi-jukenhyo-2027':{parent:'/yomimono/',art:'prepared',related:['ids:kaigo'],pr:'shakaigoods',prAfter:'当日の持ち物と、試験日までの準備'},
 'kikenbutsu-otsu4-tokyo-nittei-2027':{parent:'/yomimono/',art:'decided',related:[FEATURED],pr:'kikenbutsu',prAfter:'申し込む前に決めること'},
 'kokkoritsu-goukaku-happyo-2027':{parent:'/nyushi/',art:'family',related:['ids:national-zenki-2027,national-koki-2027,public-chuki-2027,todai-2027,kyodai-2027,hokudai-zenki-2027'],pr:'daigaku',prAfter:'後期まで受けるときの3月の過ごし方'},
 'toeic-12gatsu-kekka-2026':{parent:'/yomimono/',art:'decided',related:['ids:toeic-20261206,toeic-20261219,toeic-20270214,toeic-20270306,toeic-20270314'],live:{scope:'fam:toeic',types:['deadline','exam','result'],limit:8,heading:'TOEICのこれからの日程'},pr:'toeic',prAfter:'結果を待つ間にできること'},
 'koko-nyushi-mochimono-2027':{parent:'/nyushi/',art:'prepared',related:['ids:koko-hokkaido,koko-ibaraki,koko-saitama,koko-chiba,koko-kanagawa,koko-shizuoka,koko-aichi'],pr:'kokogoods',prAfter:'鉛筆は濃さと本数を決めておく'},
 'mental-health-kentei-2027-3gatsu':{parent:'/yomimono/',art:'decided',related:[FEATURED],pr:'mental',prAfter:'申込の前にそろえておくこと'},
 'ishikawa-koko-nyushi-2027':{parent:'/nyushi/',art:'family',related:['ids:koko-ishikawa'],live:{scope:'ids:koko-ishikawa',types:['deadline','exam','result'],limit:12,heading:'石川県のこれからの日程'},pr:'koko',prAfter:'12月から2月にやること'},
 'chizai-kentei-56kai-2027':{parent:'/yomimono/',art:'decided',related:[FEATURED],pr:'chizai',prAfter:'申込を終えたら勉強を始める'},
 'touroku-hanbaisha-heigan-2027':{parent:'/yomimono/',art:'decided',related:['ids:touroku-tokyo-2027,touroku-tokyo-2026'],pr:'touroku',prAfter:'2027年の併願に向けて決めておくこと'},
 'fukushima-koko-nyushi-2027':{parent:'/nyushi/',art:'family',related:['ids:koko-fukushima'],live:{scope:'ids:koko-fukushima',types:['deadline','exam','result'],limit:12,heading:'福島県のこれからの日程'},pr:'koko',prAfter:'12月から2月にやること'},
 'kagoshima-koko-nyushi-2027':{parent:'/nyushi/',art:'family',related:['ids:koko-kagoshima'],live:{scope:'ids:koko-kagoshima',types:['deadline','exam','result'],limit:12,heading:'鹿児島県のこれからの日程'},pr:'koko',prAfter:'12月から2月にやること'},
 'touroku-hanbaisha-shigoto-naiyou':{parent:'/yomimono/',art:'decided',related:['ids:touroku-tokyo-2027,touroku-tokyo-2026'],pr:'touroku',prAfter:'受験する人と合格した人が次にやること'},
 'tokushima-koko-nyushi-2027':{parent:'/nyushi/',art:'family',related:['ids:koko-tokushima'],live:{scope:'ids:koko-tokushima',types:['deadline','exam','result'],limit:12,heading:'徳島県のこれからの日程'},pr:'koko',prAfter:'受験生と保護者が次にやること'},
 'takken-shigoto-naiyou':{parent:'/yomimono/',art:'decided',related:['ids:takken'],pr:'takken',prAfter:'合格した人と受験する人が次にやること'},
 'toeic-shushoku-tensu':{parent:'/yomimono/',art:'decided',related:['ids:toeic,toeic-20270214,toeic-20270306'],pr:'toeic',prAfter:'受験する人が次にやること'},
 'eisei-kanrisha-shigoto-naiyou':{parent:'/yomimono/',art:'prepared',related:[FEATURED],pr:'eisei',prAfter:'選任や受験に向けた次の行動'},
 'boki3-shushoku':{parent:'/yomimono/',art:'decided',related:['ids:boki,boki-175,boki-net-2026'],pr:'boki',prAfter:'就職活動と受験に向けた次の行動'},
 'it-passport-shushoku':{parent:'/yomimono/',art:'decided',related:['ids:itpassport-cbt'],pr:'itpassport',prAfter:'応募前の手順'},
 'hoikushi-touroku-tetsuzuki':{parent:'/yomimono/',art:'prepared',related:['ids:kaigo'],pr:'hoikushi',prAfter:'合格通知のあとに進める次の行動'},
 'it-passport-shinseido-2027':{parent:'/yomimono/',art:'decided',related:['ids:itpassport-cbt'],pr:'itpassport',prAfter:'次の行動'},
 'ouyou-joho-shuryo-2026':{parent:'/yomimono/',art:'decided',related:['ids:itpassport-cbt,fe-cbt'],pr:'ouyou',prAfter:'次の行動'},
 'kaigo-touroku-tetsuzuki-2027':{parent:'/yomimono/',art:'prepared',related:['ids:kaigo'],live:{scope:'ids:kaigo',types:['deadline','exam','result'],limit:6,heading:'第39回の日程'},pr:'kaigo',prAfter:'次の行動'},
 'boki-shutsudai-kubun-2027':{parent:'/yomimono/',art:'decided',related:['ids:boki,boki-173,boki-175,boki-net-2026'],pr:'boki',prAfter:'次の行動'},
 'chintai-kanrishi-touroku-2027':{parent:'/yomimono/',art:'decided',related:['ids:takken,kanri'],pr:'takken',prAfter:'次の行動'},
 'kosen-nyushi-nittei-2027':{parent:'/nyushi/',art:'family',related:[],pr:'nyushigoods',prAfter:'次の行動',series:'kosen'},
 'chugaku-juken-mochimono-2027':{parent:'/nyushi/',art:'prepared',related:[],pr:'nyushigoods',prAfter:'次の行動'},
 'kaigo-shakai-mochimono-2027':{parent:'/yomimono/',art:'decided',related:['ids:kaigo'],live:{scope:'ids:kaigo',types:['exam','result'],limit:6,heading:'第39回介護福祉士のこれからの日程'},pr:'shakaigoods',prAfter:'次の行動'},
 'gansho-shashin-2027':{parent:'/nyushi/',art:'prepared',related:[],pr:'postmark',prAfter:'次の行動'},
 'juken-shukuhaku-yoyaku-2027':{parent:'/nyushi/',art:'decided',related:['ids:kyotsu,national-zenki-2027,nurse'],travel:{lead:'試験の前の日に泊まる宿は、取消の期限を見てから選びます。'},prAfter:'次の行動'},
 'juken-hyou-wasure-chikoku-2027':{parent:'/yomimono/',art:'prepared',related:['ids:kyotsu,nurse,eiken,toeic'],pr:'kyotsugoods',prAfter:'次の行動'},
 'kyotsu-jikosaiten-shutsugan-2027':{parent:'/nyushi/',art:'decided',related:['ids:kyotsu,national-zenki-2027'],live:{scope:'ids:kyotsu',types:['exam','result'],limit:6,heading:'共通テストのこれからの日程'},pr:'kyotsugoods',prAfter:'次の行動'},
 'mankan-touroku-2027':{parent:'/yomimono/',art:'decided',related:['ids:kanri,takken'],pr:'kanri',prAfter:'次の行動'},
 'touroku-hanbaisha-benkyou-itsukara':{parent:'/yomimono/',art:'decided',related:['ids:touroku-tokyo-2027,touroku-tokyo-2026'],pr:'touroku',prAfter:'次の行動'},
 'koko-juken-itsu-2027':{parent:'/nyushi/',art:'family',related:['ids:koko-tokyo,koko-chiba,koko-saitama'],pr:'kokoshiritsu',prAfter:'次の行動'},
 'chugaku-juken-nittei-2027':{parent:'/nyushi/',art:'family',related:[],pr:'nyushigoods',prAfter:'次の行動'},
 'data-management-shiken-2027':{parent:'/yomimono/',art:'decided',related:['ids:itpassport-cbt,fe-cbt'],pr:'itpassport',prAfter:'次の行動'},
 'kangoshi-tourokuzumi-shoumeisho':{parent:'/yomimono/',art:'decided',related:['ids:nurse'],pr:'nurse',prAfter:'次の行動'},
 'shikaku-seishiki-meisho-rirekisho':{parent:'/yomimono/',art:'decided',related:[FEATURED],pr:'shikaku',prAfter:'履歴書を書く前に進める次の行動'},
 'goukaku-happyo-made-sugoshikata':{parent:'/yomimono/',art:'decided',related:['ids:kanri,nurse,kaigo'],pr:'shikaku',prAfter:'合格発表までに取る次の行動'},
 'kangoshi-mochimono-2027':{parent:'/yomimono/',art:'decided',related:['ids:nurse'],live:{scope:'ids:nurse',types:['deadline','exam','result'],limit:6,heading:'第116回の日程'},pr:'nurse',prAfter:'試験の前の日までにやること'},
 'toeic-score-yuko-kigen':{parent:'/yomimono/',art:'decided',related:['ids:toeic,toeic-20270214,toeic-20270306'],pr:'toeic',prAfter:'受験する人が次にやること'},
 'touroku-hanbaisha-goukakugo-tetsuzuki':{parent:'/yomimono/',art:'decided',related:['ids:touroku-tokyo-2027,touroku-tokyo-2026'],pr:'touroku',prAfter:'合格したら今週やること'},
 'osaka-koko-nyushi-2027':{parent:'/nyushi/',art:'family',related:['ids:koko-osaka'],live:{scope:'ids:koko-osaka',types:['deadline','exam','result'],limit:12,heading:'大阪府のこれからの日程'},pr:'koko',prAfter:'12月から3月にやること'},
 'kanri-eiyoshi-kokushi-2027':{parent:'/yomimono/',art:'decided',related:[FEATURED],pr:'kanrieiyoshi',prAfter:'2月28日までの勉強の進め方'},
 'mie-koko-nyushi-2027':{parent:'/nyushi/',art:'family',related:['ids:koko-mie'],live:{scope:'ids:koko-mie',types:['deadline','exam','result'],limit:12,heading:'三重県のこれからの日程'},pr:'koko',prAfter:'1月の出願までにやること'},
 'kisho-yohoshi-nittei-2027':{parent:'/yomimono/',art:'decided',related:[FEATURED],pr:'kishou',prAfter:'1月31日の試験までにやること'},
 'touroku-hanbaisha-goukakuritsu':{parent:'/yomimono/',art:'prepared',related:['ids:touroku-tokyo-2027,touroku-tokyo-2026'],pr:'touroku',prAfter:'次の行動'},
'touroku-hanbaisha-mochimono-2027':{parent:'/yomimono/',art:'prepared',related:['ids:touroku-tokyo-2027,touroku-tokyo-2026'],pr:'touroku',prAfter:'次の行動'},
 'touroku-hanbaisha-moshikomi-2027':{parent:'/yomimono/',art:'decided',related:['ids:touroku-tokyo-2027,touroku-tokyo-2026'],pr:'touroku',prAfter:'受付が始まる前にやること'},
 'gkentei-nittei-2027':{parent:'/yomimono/',art:'decided',related:['ids:itpassport-cbt,fe-cbt'],pr:'gkentei',prAfter:'申し込みの前に決めること'},
 'rikujo-tokushu-musen-2027-2gatsu':{parent:'/yomimono/',art:'decided',related:[FEATURED],pr:'rikutoku',prAfter:'12月20日の締切までにやること'},
 'kumamoto-koko-nyushi-2027':{parent:'/nyushi/',art:'family',related:['ids:koko-kumamoto'],live:{scope:'ids:koko-kumamoto',types:['deadline','exam','result'],limit:12,heading:'熊本県のこれからの日程'},pr:'koko',prAfter:'12月から2月にやること'},
 'sokuryoshi-nittei-2027':{parent:'/yomimono/',art:'decided',related:[FEATURED],pr:'sokuryo',prAfter:'1月14日の締切までにやること'},
 'shizuoka-koko-nyushi-2027':{parent:'/nyushi/',art:'family',related:['ids:koko-shizuoka'],live:{scope:'ids:koko-shizuoka',types:['deadline','exam','result'],limit:12,heading:'静岡県のこれからの日程'},pr:'koko',prAfter:'2月の願書受付までにやること'},
 'kyodai-nyushi-2027':{parent:'/nyushi/',art:'family',related:['ids:kyodai-2027,kyotsu'],live:{scope:'ids:kyodai-2027',types:['deadline','exam','result'],limit:8,heading:'京都大学のこれからの日程'},pr:'kyodai',prAfter:'2月3日の締切までにやること'},
 'yakuzaishi-kokushi-2027':{parent:'/yomimono/',art:'decided',related:[FEATURED],pr:'yakuzaishi',prAfter:'1月14日の締切までにやること',series:'iryo'},
 'oita-koko-nyushi-2027':{parent:'/nyushi/',art:'family',related:['ids:koko-oita'],live:{scope:'ids:koko-oita',types:['deadline','exam','result'],limit:12,heading:'大分県のこれからの日程'},pr:'koko',prAfter:'1月と2月にやること'},
 'miyazaki-koko-nyushi-2027':{parent:'/nyushi/',art:'family',related:['ids:koko-miyazaki'],live:{scope:'ids:koko-miyazaki',types:['deadline','exam','result'],limit:12,heading:'宮崎県のこれからの日程'},pr:'koko',prAfter:'2月と3月にやること'},
 'gifu-koko-nyushi-2027':{parent:'/nyushi/',art:'family',related:['ids:koko-gifu'],live:{scope:'ids:koko-gifu',types:['deadline','exam','result'],limit:12,heading:'岐阜県のこれからの日程'},pr:'koko',prAfter:'合格に向けて次にやること'},
 'nara-koko-nyushi-2027':{parent:'/nyushi/',art:'family',related:['ids:koko-nara'],live:{scope:'ids:koko-nara',types:['deadline','exam','result'],limit:12,heading:'奈良県のこれからの日程'},pr:'koko',prAfter:'合格に向けて次にやること'},
 'sekou-kanri-gishi-nittei-2027':{parent:'/yomimono/',art:'decided',related:[FEATURED],pr:'sekou',prAfter:'申込と合格に向けて次にやること'},
 'nagasaki-koko-nyushi-2027':{parent:'/nyushi/',art:'family',related:['ids:koko-nagasaki'],live:{scope:'ids:koko-nagasaki',types:['deadline','exam','result'],limit:12,heading:'長崎県のこれからの日程'},pr:'koko',prAfter:'出願前に決めることと次にやること'},
 'kangoshi-jukenhyo-2027':{parent:'/yomimono/',art:'decided',related:['ids:nurse'],live:{scope:'ids:nurse',types:['deadline','exam','result'],limit:6,heading:'第116回の日程'},pr:'nurse',prAfter:'受験票が届いてから次にやること'},
 'fp1kyu-shikenbi-2027':{parent:'/yomimono/',art:'decided',related:['ids:fp'],pr:'fp',prAfter:'次にやること'},
 'touroku-hanbaisha-higashinihon-2027':{parent:'/yomimono/',art:'decided',related:['ids:touroku-tokyo-2027,touroku-tokyo-2026'],pr:'touroku',prAfter:'2027年に北海道・東北・北関東・甲信越で受ける人がやること'},
 'touroku-hanbaisha-kansai-2027':{parent:'/yomimono/',art:'decided',related:['ids:touroku-tokyo-2027,touroku-tokyo-2026'],pr:'touroku',prAfter:'次の年に関西と徳島での受験を考える人が進めておくこと'},
 'touroku-hanbaisha-hokuriku-tokai-2027':{parent:'/yomimono/',art:'decided',related:['ids:touroku-tokyo-2027,touroku-tokyo-2026'],pr:'touroku',prAfter:'北陸・東海で2027年の試験をめざす人の進め方'},
 'touroku-hanbaisha-shutoken-2027':{parent:'/yomimono/',art:'decided',related:['ids:touroku-tokyo-2027,touroku-tokyo-2026'],pr:'touroku',prAfter:'首都圏で来年の受験をねらう人の準備手順'},
 'touroku-hanbaisha-chugoku-shikoku-2027':{parent:'/yomimono/',art:'decided',related:['ids:touroku-tokyo-2027,touroku-tokyo-2026'],pr:'touroku',prAfter:'中国・四国で2027年度の受験を予定する人が進めること'},
 'touroku-hanbaisha-kyushu-fukui-2027':{parent:'/yomimono/',art:'decided',related:['ids:touroku-tokyo-2027,touroku-tokyo-2026'],pr:'touroku',prAfter:'発表を待つ人と、来年受験をめざす人がやること'},
 'hokudai-nyushi-2027':{parent:'/nyushi/',art:'family',related:['ids:hokudai-zenki-2027,hokudai-koki-2027,kyotsu'],live:{scope:'ids:hokudai-zenki-2027,hokudai-koki-2027',types:['deadline','exam','result'],limit:10,heading:'北海道大学のこれからの日程'},pr:'hokudai',prAfter:'2月3日の締切までにやること'},
 'lasalle-koko-nyushi-2027':{parent:'/nyushi/',art:'family',related:['ids:koko-kagoshima'],pr:'kokoshiritsu',prAfter:'次にやること'},
 'minami-fuzoku-chu-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'chugakugoods',prAfter:'次にやること',series:'chukou'},
 'yokohama-sf-fuzoku-chu-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'chugakugoods',prAfter:'次にやること',series:'chukou'},
 'kawasaki-fuzoku-chu-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'chugakugoods',prAfter:'次にやること',series:'chukou'},
 'omiya-kokusai-chutou-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'chugakugoods',prAfter:'次にやること',series:'chukou'},
 'ina-gakuen-chu-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'chugakugoods',prAfter:'次にやること',series:'chukou'},
 'hosei2-chu-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'nyushigoods',prAfter:'次にやること',series:'shiritsu'},
 'tomiyama-daiichi-koko-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'kokoshiritsu',prAfter:'次にやること',series:'shiritsu'},
 'shiba-kokusai-koko-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'kokoshiritsu',prAfter:'次にやること',series:'shiritsu'},
 'tokushima-bunri-koko-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'kokoshiritsu',prAfter:'次にやること',series:'shiritsu'},
 'lasalle-chu-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'nyushigoods',prAfter:'次にやること',series:'shiritsu'},
 'kurume-fusetsu-chu-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'nyushigoods',prAfter:'次にやること',series:'shiritsu'},
 'sapporo-kosei-chu-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'nyushigoods',prAfter:'次にやること',series:'shiritsu'},
 'tohoku-gakuin-chu-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'nyushigoods',prAfter:'次にやること',series:'shiritsu'},
 'ogaki-nihon-daigaku-koko-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'kokoshiritsu',prAfter:'次にやること',series:'shiritsu'},
 'mie-koko-shiritsu-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'kokoshiritsu',prAfter:'次にやること',series:'shiritsu'},
 'kogyokusha-chu-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'nyushigoods',prAfter:'次にやること',series:'shiritsu'},
 'miyakonojo-kosen-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'nyushigoods',prAfter:'次にやること',series:'kosen'},
 'wakayama-fuzoku-chu-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'nyushigoods',prAfter:'次にやること',series:'shiritsu'},
 'nagoya-daigaku-fuzoku-chu-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'nyushigoods',prAfter:'次にやること',series:'shiritsu'},
 'nagoya-daigaku-fuzoku-koko-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'kokoshiritsu',prAfter:'次にやること',series:'shiritsu'},
 'johoku-chu-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'nyushigoods',prAfter:'次にやること',series:'shiritsu'},
 'osaka-kyoiku-ikeda-chu-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'nyushigoods',prAfter:'次にやること',series:'shiritsu'},
 'oita-kosen-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'nyushigoods',prAfter:'次にやること',series:'kosen'},
 'aikyodai-nagoya-fuzoku-chu-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'nyushigoods',prAfter:'次にやること',series:'shiritsu'},
 'matsue-kosen-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'nyushigoods',prAfter:'次にやること',series:'kosen'},
 'oshima-shosen-kosen-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'nyushigoods',prAfter:'次にやること',series:'kosen'},
 'suzuka-kosen-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'nyushigoods',prAfter:'次にやること',series:'kosen'},
 'nagano-kosen-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'nyushigoods',prAfter:'次にやること',series:'kosen'},
 'hiroshima-shosen-kosen-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'nyushigoods',prAfter:'次にやること',series:'kosen'},
 'sendai-kosen-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'nyushigoods',prAfter:'次にやること',series:'kosen'},
 'gunma-kosen-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'nyushigoods',prAfter:'次にやること',series:'kosen'},
 'yonago-kosen-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'nyushigoods',prAfter:'次にやること',series:'kosen'},
 'tsuyama-kosen-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'nyushigoods',prAfter:'次にやること',series:'kosen'},
 'hakodate-kosen-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'nyushigoods',prAfter:'次にやること',series:'kosen'},
 'akita-kosen-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'nyushigoods',prAfter:'次にやること',series:'kosen'},
 'ube-kosen-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'nyushigoods',prAfter:'次にやること',series:'kosen'},
 'nara-kosen-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'nyushigoods',prAfter:'次にやること',series:'kosen'},
 'kagoshima-kosen-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'nyushigoods',prAfter:'次にやること',series:'kosen'},
 'kochi-kosen-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'nyushigoods',prAfter:'次にやること',series:'kosen'},
 'ichinoseki-kosen-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'nyushigoods',prAfter:'次にやること',series:'kosen'},
 'kagawa-kosen-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'nyushigoods',prAfter:'次にやること',series:'kosen'},
 'ishikawa-kosen-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'nyushigoods',prAfter:'次にやること',series:'kosen'},
 'hiroshima-daigaku-fuzoku-chu-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'nyushigoods',prAfter:'次にやること',series:'shiritsu'},
 'hiroshima-daigaku-shinonome-chu-nyushi-2027':{parent:'/nyushi/',art:'family',related:[],pr:'nyushigoods',prAfter:'次にやること',series:'shiritsu'},
 'kaisei-koko-nyushi-2027':{parent:'/nyushi/',art:'family',related:['ids:koko-tokyo'],pr:'kokoshiritsu',prAfter:'次にやること'},
 'harikyu-kokushi-2027':{parent:'/yomimono/',art:'decided',related:[FEATURED],pr:'harikyu',prAfter:'次にやること',series:'iryo'},
 'rinsho-kogaku-gishi-kokushi-2027':{parent:'/yomimono/',art:'decided',related:[FEATURED],pr:'rinshokogaku',prAfter:'次にやること',series:'iryo'},
 'rigaku-sagyo-ryohoshi-kokushi-2027':{parent:'/yomimono/',art:'decided',related:[FEATURED],pr:'ptot',prAfter:'次にやること',series:'iryo'},
 'rinsho-kensa-gishi-kokushi-2027':{parent:'/yomimono/',art:'decided',related:[FEATURED],pr:'rinshokensa',prAfter:'次にやること',series:'iryo'},
 'shinryo-hoshasen-gishi-kokushi-2027':{parent:'/yomimono/',art:'decided',related:[FEATURED],pr:'hoshasen',prAfter:'次にやること',series:'iryo'},
 'shinou-kunrenshi-kokushi-2027':{parent:'/yomimono/',art:'decided',related:[FEATURED],pr:'shinou',prAfter:'次にやること',series:'iryo'},
 'judo-seifukushi-kokushi-2027':{parent:'/yomimono/',art:'decided',related:[FEATURED],pr:'judo',prAfter:'次にやること',series:'iryo'},
 'iryo-kokushi-nittei-2027':{parent:'/yomimono/',art:'decided',related:['ids:nurse,rigaku,sagyo,judo'],pr:'shakaigoods',prAfter:'次の行動',series:'iryo'},
 'gansho-yuso-houhou-2027':{parent:'/nyushi/',art:'prepared',related:['ids:rigaku,sagyo'],pr:'postmark',prAfter:'次の行動'},
 '1gatsu-shikaku-shiken-2027':{parent:'/yomimono/',art:'prepared',related:['ids:toeic-20270124,kaigo,eiken,fp'],pr:'shikaku',prAfter:'次の行動'},
 '2gatsu-shikaku-shiken-2027':{parent:'/yomimono/',art:'prepared',related:['ids:toeic-20270214,denken3-r8-2,nurse,boki-175'],pr:'shikaku',prAfter:'次の行動'},
 '3gatsu-shikaku-shiken-2027':{parent:'/yomimono/',art:'prepared',related:['ids:toeic-20270306,toeic-20270314,denken3-r8-2,judo'],pr:'shikaku',prAfter:'次の行動'},
 'jukenhyo-itsu-todoku-2027':{parent:'/yomimono/',art:'prepared',related:['ids:nurse,rigaku,sagyo,judo'],pr:'shikaku',prAfter:'次の行動'},
 'komuin':{parent:'/schedule/',art:'decided',related:['fam:komuin'],live:{scope:'fam:komuin',types:['deadline','exam','result'],limit:10},pr:'komuin'},
 'method':{parent:'/yomimono/',art:'decided',related:[FEATURED]},
 'minkan':{parent:'/schedule/',art:'decided',related:['fam:toeic','fam:kanken','ids:itpassport-cbt,fe-cbt'],live:{scope:['ids:toeic,toeic-20261206,toeic-20261219,toeic-20270124,toeic-20270214,toeic-20270306,toeic-20270314','fam:kanken'],types:['deadline','exam'],limit:16},pr:'toeic'},
 'nendo':{parent:'/yomimono/',art:'decided',related:[FEATURED],pr:'komuin'},
 'nyushi':{parent:'/',art:'family',children:'/nyushi/',childrenHeading:'入試のくわしい解説',related:['ids:kyotsu,kyotsu-tsuishi-2027,todai-2027,kyodai-2027,hokudai-zenki-2027'],live:{scope:['cat:university','cat:school'],types:['deadline','exam','result'],limit:24,heading:'これから先の入試の日程'},pr:'kyotsu'},
 'postmark':{parent:'/yomimono/',art:'decided',related:['ids:takken,gyosei,sharoshi,kangoshi,nurse,kaigo'],pr:'postmark'},
 'results':{parent:'/schedule/',art:'prepared',today:true,related:[],live:{scope:'all',types:['result'],limit:30,heading:'これから先の合格発表・結果の日'},reading:{match:/(goukaku-happyo|hakuhyo)/,heading:'合格発表についての記事'},pr:'shikaku'},
 'schedule':{parent:'/',art:'discover',related:[],list:'all',children:'/schedule/',childrenHeading:'試験ごとのまとめと、日付の一覧',pr:'shikaku'},
 'takken-junbi':{parent:'/yomimono/',art:'decided',related:['ids:takken'],pr:'takken'},
 'yama':{parent:'/schedule/',art:'compare',related:[FEATURED],live:{scope:'all',types:['exam'],limit:30,heading:'これから先の試験日'},pr:'shikaku'},
 'yomimono':{parent:'/',art:'discover',related:[],children:'/yomimono/',childrenHeading:'特集の一覧',pr:'shikaku'},
 'zenki-koki':{parent:'/nyushi/',art:'family',related:['ids:todai-2027,kyodai-2027,hokudai-zenki-2027,hokudai-koki-2027,national-zenki-2027,national-koki-2027'],pr:'daigaku'}
};
const PARENT_TITLE={'/schedule/':'資格試験日程一覧','/yomimono/':'特集','/nyushi/':'入試カレンダー','/':null};
const KINDS=['日程・内容の誤りのご指摘','ご意見・ご要望','その他'];
export async function loadLegacy(root){
 const out={};
 for(const slug of Object.keys(config)){try{out[slug]=JSON.parse(await readFile(new URL('legacy/'+slug+'.json',root),'utf8'));}catch(e){if(e.code!=='ENOENT')throw e;}}
 return out;
}
const examCard=registry=>e=>`<a href="/exams/${e.id}/"><span>${esc(e.field)} · ${esc(listedEdition(e,registry.exams,registry.rows))}</span><strong>${esc(e.name)}</strong><b>›</b></a>`;
const fmtTime=r=>r.time?`${r.time}${r.type==='deadline'?'まで':''}`:'';
export function liveSection(registry,live,today){
 const ids=new Map(registry.exams.filter(e=>inScope(e,live.scope)).map(e=>[e.id,e]));
 const rows=registry.rows.filter(r=>ids.has(r.exam)&&live.types.includes(r.type)&&r.date>=today&&r.primary!==false).sort((a,b)=>a.date.localeCompare(b.date)||(a.time||'').localeCompare(b.time||'')).slice(0,live.limit||20);
 const heading=live.heading||'これから先の日程';
 if(!rows.length)return `<section class="ed-section"><h2>${esc(heading)}</h2><p>いま掲載している、${esc(jpDate(today))}より先の日程はありません。日程が発表されたら追加します。</p></section>`;
 const trs=rows.map(r=>{const e=ids.get(r.exam);return `<tr><td>${esc(jpDate(r.date))}${r.time?`<br><small>${esc(fmtTime(r))}</small>`:''}</td><td><a href="/exams/${e.id}/">${esc(e.name)}</a><br><small>${esc(e.edition)}</small></td><td>${esc(TYPE[r.type])}${r.planned?'（予定）':''}${r.label&&r.label!=='試験日'?`<br><small>${esc(r.label)}</small>`:''}</td></tr>`;}).join('');
 return `<section class="ed-section"><h2>${esc(heading)}</h2><p>${esc(jpDate(today))}以降の日程です。日付の早い順に表示しています。${live.types.length===1&&live.types[0]==='result'?'結果の確かめ方は':'申込の方法や時刻は'}、試験ごとのページで確かめられます。</p><div class="tablewrap"><table class="ed-table"><thead><tr><th>日付</th><th>試験・実施回</th><th>区分</th></tr></thead><tbody>${trs}</tbody></table></div></section>`;
}
// the result days of this very day (the site is built again every day), for people who search for today's announcements
export function todaySection(registry,today){
 const ids=new Map(registry.exams.map(e=>[e.id,e]));
 const rows=registry.rows.filter(r=>ids.has(r.exam)&&r.type==='result'&&r.date>=today&&r.primary!==false).sort((a,b)=>a.date.localeCompare(b.date)||(a.time||'').localeCompare(b.time||''));
 const item=r=>{const e=ids.get(r.exam);return `<li><a href="/exams/${e.id}/">${esc(e.name)}</a>（${esc(r.label||TYPE.result)}${r.time?'、'+esc(r.time):''}${r.planned?'、予定':''}）</li>`;};
 const now=rows.filter(r=>r.date===today),next=rows.length&&!now.length?rows.filter(r=>r.date===rows[0].date):[];
 const body=now.length?`<p>${esc(jpDate(today))}に結果の日がある試験は、次のとおりです。</p><ul>${now.map(item).join('')}</ul>`
  :next.length?`<p>このサイトの日程表では、${esc(jpDate(today))}が結果の日の試験はありません。次の結果の日は${esc(jpDate(next[0].date))}です。</p><ul>${next.map(item).join('')}</ul>`
  :'<p>これから先の結果の日は、発表されたら追加します。</p>';
 return `<section class="ed-section"><h2>今日の合格発表</h2>${body}</section>`;
}
function relatedSection(registry,related,heading='日程と申し込みの案内'){
 const exams=registry.exams.filter(e=>inScope(e,related));
 if(!exams.length)return '';
 return `<section class="ed-other"><h2>${esc(heading)}</h2><div>${exams.slice(0,24).map(examCard(registry)).join('')}</div></section>`;
}
function listSection(registry,mode){
 const groups=mode==='all'?[['資格・検定','cat:qualification'],['大学入試','cat:university'],['公立高校入試','cat:school']]:[['都道府県別の公立高校入試',mode]];
 return groups.map(([name,scope])=>{const exams=registry.exams.filter(e=>inScope(e,scope));return `<section class="ed-section"><h2>${esc(name)}（${exams.length}件）</h2><ul class="ed-link-list">${exams.map(e=>`<li><a href="/exams/${e.id}/">${esc(e.name)}</a><span>${esc(listedEdition(e,registry.exams,registry.rows))}</span></li>`).join('')}</ul></section>`;}).join('');
}
function childrenSection(legacy,parent,heading,self){
 const items=Object.values(legacy).filter(d=>config[d.slug]&&config[d.slug].parent===parent&&d.slug!==self);
 if(!items.length)return '';
 return `<section class="ed-section"><h2>${esc(heading)}</h2><div class="ed-card-grid">${items.map(d=>`<div class="ed-card"><h3><a href="/${d.slug}/">${esc(d.h1)}</a></h3><p>${esc(d.answer)}</p></div>`).join('')}</div></section>`;
}
// the articles about results and announcement days, listed on the results page (they had only 2 or 3 links each, 2026-12-22)
function readingSection(legacy,reading,self){
 const items=Object.values(legacy).filter(d=>config[d.slug]&&d.kind==='article'&&d.slug!==self&&reading.match.test(d.slug)).sort((a,b)=>(b.published||'').localeCompare(a.published||'')||a.slug.localeCompare(b.slug));
 if(!items.length)return '';
 return `<section class="ed-section"><h2>${esc(reading.heading)}</h2><ul class="links">${items.map(d=>`<li><a href="/${d.slug}/">${esc(d.h1)}</a></li>`).join('')}</ul></section>`;
}
// 「関連するページ」: 同じ広告の組・同じ試験を扱う記事どうしを結ぶ。両方向に同じ組になるように、組を先に決める(1記事あたり4件まで)。
function relatedPairs(legacy){
 const slugs=Object.keys(legacy).filter(s=>config[s]&&legacy[s].kind==='article').sort();
 const ids=s=>(config[s].related||[]).filter(r=>typeof r==='string'&&r.startsWith('ids:')).flatMap(r=>r.slice(4).split(','));
 const pairs=[];
 for(let i=0;i<slugs.length;i++)for(let j=i+1;j<slugs.length;j++){
  const a=slugs[i],b=slugs[j],ca=config[a],cb=config[b];
  const shared=ids(a).filter(x=>ids(b).includes(x)).length;
  const group=ca.pr&&ca.pr===cb.pr&&ca.pr!=='shikaku';
  // the same series (the medical national exams) goes first: each page lists its sisters
  const series=ca.series&&ca.series===cb.series;
  if(!shared&&!group&&!series)continue;
  const newer=[legacy[a].published||'',legacy[b].published||''].sort()[1];
  pairs.push({a,b,score:(series?5:0)+(group?3:0)+Math.min(shared,3),newer});
 }
 pairs.sort((x,y)=>y.score-x.score||y.newer.localeCompare(x.newer)||x.a.localeCompare(y.a)||x.b.localeCompare(y.b));
 const map=new Map(slugs.map(s=>[s,[]]));
 // four a page; the pages of one series list all their sisters (up to six)
 const cap=s=>config[s].series?6:4;
 for(const {a,b} of pairs)if(map.get(a).length<cap(a)&&map.get(b).length<cap(b)){map.get(a).push(b);map.get(b).push(a);}
 return map;
}
export function legacyMain({slug,data,registry,today,prefix,legacy}){
 const c=config[slug];
 const parentTitle=PARENT_TITLE[c.parent];
 const crumbs=[['トップ','/']];if(parentTitle)crumbs.push([parentTitle,c.parent]);
 const bc=crumbs.map(([t,h])=>`<a href="${h}">${esc(t)}</a>`).join('<span aria-hidden="true">›</span>')+`<span aria-hidden="true">›</span><span aria-current="page">${esc(data.h1)}</span>`;
 const tok=h=>h.replace(/\{\{LEFT:(\d{4}-\d{2}-\d{2})\}\}/g,(m,d)=>{const n=Math.round((Date.parse(d+'T00:00:00Z')-Date.parse(today+'T00:00:00Z'))/86400000);return n>0?`締切まで、残り${n}日`:n===0?'締切は、きょうです':'締切は、過ぎています';}).replace(/\{\{TODAY\}\}/g,jpDate(today)).replace(/\{\{EXAM:(\d{4}-\d{2}-\d{2})\}\}/g,(m,d)=>{const n=Math.round((Date.parse(d+'T00:00:00Z')-Date.parse(today+'T00:00:00Z'))/86400000);return n>0?`試験の日まで残り${n}日です`:n===0?'今日が試験の日です':'今回の試験の日は過ぎています';});
 const pr=(c.travel?travelSection(c.travel,'travel-'+slug):'')+(c.pr?affiliateSection(c.pr,'pr-'+slug):'');
 const at=c.prAfter?data.sections.findIndex(s=>(s.h2||'').startsWith(c.prAfter)):-1;
 if(c.prAfter&&at<0)throw new Error(`${slug}: no section starts with "${c.prAfter}" (prAfter)`);
 const sections=data.sections.map((s,i)=>`<section class="ed-section legacy-section">${s.h2?`<h2>${esc(s.h2)}</h2>`:''}${tok(s.html)}</section>${i===at?pr:''}`).join('');
 const live=(c.today?todaySection(registry,today):'')+(c.live?liveSection(registry,c.live,today):'')+(c.reading?readingSection(legacy,c.reading,slug):'');
 const list=c.list?listSection(registry,c.list):'';
 const articles=c.children?childrenSection(legacy,c.children,c.childrenHeading||'あわせて読みたい',slug):'';
 const related=(c.related||[]).length?relatedSection(registry,c.related):'';
 const nav=`<section class="ed-section"><h2>あわせて読みたい</h2><p><a href="/guides/decided/">受ける試験の日程を探す</a>　<a href="/guides/compare/">試験の予定を比べる</a>　<a href="/yomimono/">特集の一覧</a>　<a href="/schedule/">掲載している試験の一覧</a>　<a href="/deadlines/">申込の締切が近い試験</a>　<a href="/results/">合格発表の日</a>　<a href="/nyushi/">入試カレンダー</a></p></section>`;
 const peers=relatedPairs(legacy).get(slug)||[];
 const peerLinks=peers.length?`<section class="ed-section"><h2>関連するページ</h2><ul class="links">${peers.map(p=>`<li><a href="/${p}/">${esc(legacy[p].h1)}</a></li>`).join('')}</ul></section>`:'';
 const crumbData=crumbs.map(([t,h])=>({name:t,url:h}));crumbData.push({name:data.h1,url:`/${slug}/`});
 return {html:`<article class="exam-detail legacy-page" data-theme="cream"><nav class="ed-breadcrumb" aria-label="現在のページ">${bc}</nav><header class="ed-hero"><div><span class="ed-eyebrow">${c.parent==='/yomimono/'?'受験の前の読みもの':'試験の日程と準備'}</span><h1 id="legacy-title">${esc(data.h1)}</h1><p class="ed-intro">${esc(data.answer||data.description)}</p></div><figure><img src="${prefix}/assets/guide-${c.art}.webp" width="1536" height="1024" alt="" decoding="async"></figure></header>${live}${sections}${list}${articles}${at<0?pr:''}${related}${peerLinks}${nav}</article>`,crumbs:crumbData};
}

// ---- site-wide pages -------------------------------------------------------------------------------------------------
export const siteWide={
 about:{title:'運営者情報と日程の扱い方',description:`${SITE_NAME}の運営者情報です。サイトの目的、日程の取り方と更新のしかた、免責事項、広告の扱い、お問い合わせ先を、試験の日程や申込期限を調べる方に向けてまとめています。`,h1:'運営者情報',intro:'このサイトを運営している者と、日程の扱い方をご案内します。',body:()=>`<section class="ed-section"><h2>サイトの概要</h2><dl class="ed-info"><dt>サイト名</dt><dd>${SITE_NAME}</dd><dt>運営者</dt><dd>${OPERATOR}</dd><dt>連絡先</dt><dd><a href="/contact/">お問い合わせフォーム</a></dd><dt>目的</dt><dd>資格試験と入学試験の、申込・出願の期間、試験日、合格発表の日を、確かめた日付で表示し、受験する方が締切を見落とさないようにすることです。</dd><dt>日程の取り方</dt><dd>公式の発表をはじめとする複数の情報をもとにしています。各試験のページには、確認日を載せています。確かめられなかった日付は「未確認」と表示し、日付を推測で補うことはしません。</dd><dt>更新</dt><dd>日程の発表や変更を見つけたら、内容を確かめて入れ替えます。年度が替わるたびに、日付を取り直します。直した内容は<a href="/corrections/">訂正と更新の記録</a>に残します。</dd></dl></section><section class="ed-section"><h2>免責事項</h2><p>日程は、試験団体や教育委員会が変更することがあります。申し込む前に、必ず主催者の最新の案内を確かめておきましょう。</p><p>このサイトは、日付と制度の事実を伝えるものです。個々の受験について、出願先や受験資格の判断はしません。掲載した情報を使って行った行動の結果については、責任を負えません。</p></section><section class="ed-section"><h2>関連するページ</h2><p><a href="/method/">日程の調べ方</a>　<a href="/privacy/">プライバシーポリシー</a>　<a href="/contact/">お問い合わせ</a></p></section>`},
 contact:{noindex:true,title:'お問い合わせ(日程の誤りのご指摘・ご意見)',description:`${SITE_NAME}へのお問い合わせフォームです。掲載している試験の日程や申込期限の誤りのご指摘、ご意見・ご要望を、種類を選んでお送りいただけます。いただいた内容は、サイトの改善に役立てます。`,h1:'お問い合わせ',intro:'日程の誤りのご指摘、ご意見・ご要望は、次のフォームからお送りください。内容によっては、お返事に日数がかかったり、お返事できなかったりします。',body:()=>`<section class="ed-section"><form class="cf" action="/contact/send.php" method="post" accept-charset="UTF-8"><label>お問い合わせの種類<select name="kind" required>${KINDS.map((k,i)=>`<option value="${esc(k)}"${i===0?' selected':''}>${esc(k)}</option>`).join('')}</select></label><label>ご用件<small>日本語で、5文字以上、2000文字以内。</small><textarea name="message" required minlength="5" maxlength="2000" placeholder=""></textarea></label><label>該当するページのアドレス（わかれば）<input type="text" name="page" maxlength="200" placeholder="例：https://shiken-nittei.com/exams/takken/" autocomplete="off"></label><label>お返事がほしいときのメールアドレス<small>省略できます。いただいても、お返事できない場合があります。</small><input type="email" name="email" maxlength="200" autocomplete="email"></label><div class="cf-hp" aria-hidden="true"><label>この欄は空のままにしてください<input type="text" name="website" tabindex="-1" autocomplete="off"></label></div><button type="submit">送信する</button><p class="cf-note">送信すると、<a href="/privacy/">プライバシーポリシー</a>の内容に同意したものとみなします。いただいた内容は、サイトの改善と、お返事のためだけに使います。</p></form></section>`},
 privacy:{noindex:true,title:'プライバシーポリシーと広告・アクセス解析の扱い',description:`${SITE_NAME}のプライバシーポリシーです。取得する情報、ブラウザへの保存、アクセス解析、広告(アフィリエイト)のリンクの扱い、お問い合わせの内容の取り扱いをまとめています。`,h1:'プライバシーポリシー',intro:'取得する情報と、ブラウザに保存する内容、広告のリンクの扱いをご案内します。',body:()=>`<section class="ed-section"><h2>取得する情報</h2><p>当サイトには、会員登録などの機能がありません。お問い合わせの際にいただいた内容やメールアドレスは、サイトの改善とお返事のためだけに使い、法令に基づく場合を除いて、第三者へ提供しません。</p></section><section class="ed-section"><h2>お問い合わせフォームで取得する情報</h2><p>お問い合わせフォームでは、ご用件の内容と、任意で該当ページのアドレス、メールアドレスをお預かりします。あわせて、迷惑なメッセージを防ぐため、送信元のIPアドレスを、毎日変わる値で変換した記号（元のIPアドレスには戻せません）と、ブラウザの種類を記録します。これらは、サイトの改善とお返事のためだけに使い、法令に基づく場合を除いて、第三者へ提供しません。</p></section><section class="ed-section" id="storage"><h2>保存した試験について</h2><p>試験の保存や、申し込みを済ませたことのチェックは、いまお使いのブラウザに保存します。このサイトのプログラムから、保存した内容をサーバーへ送ることはありません。</p><p>別の端末には引き継がれません。ブラウザのデータを消したり、プライベートモードを閉じたりすると、保存した内容が消えることがあります。共有の端末では、使い終えたあとに保存した内容をご確認ください。</p></section><section class="ed-section"><h2>アクセス解析</h2><p>当サイトは、Google アナリティクスなどの外部のアクセス解析ツールを使っていません。代わりに、ページの利用の様子を数えるための小さなスクリプトを、当サイトの中だけで動かしています。</p><p>数えるのは、訪問の始まり、紹介リンクや外部サイトへのリンクを押した回数（種類だけで、リンク先もページも記録しません）、ページを開いていた時間とその訪問で見たページ数（おおまかな区間）、7日以内にこのブラウザで来たことがあるかどうかです。クッキーは使いません。お名前・IPアドレス・端末を見分けるための番号は、取得も保存もしません。</p><p>「7日以内に来たことがあるか」を知るため、お使いのブラウザの中にだけ、前に開いた時刻と、この訪問で見たページ数を残します。この値は当サイトのサーバーへは送られません。ブラウザの設定でサイトデータを消せば、なくなります。ブラウザの「トラッキング拒否（Do Not Track）」を有効にしている場合は、数えません。</p></section><section class="ed-section"><h2>アフィリエイトについて</h2><p>当サイトの一部のページには、書籍や講座などの紹介リンク（アフィリエイトリンク）があります。該当する場所には「PR」と表示しています。リンク先で商品やサービスが購入・申し込みされると、当サイトの運営者に報酬が支払われることがあります。リンクの有無や報酬の大小で、日程や解説の内容を変えることはしません。</p><p>当サイトが参加しているのは、楽天アフィリエイト、Amazonアソシエイト、A8.netです。</p><p>Amazonのアソシエイトとして、${SITE_NAME}は適格販売により収入を得ています。</p></section><section class="ed-section"><h2>免責事項・著作権</h2><p>免責事項は、<a href="/about/">運営者情報</a>に記載しています。</p></section><section class="ed-section"><h2>お問い合わせ</h2><p>このポリシーに関するお問い合わせは、<a href="/contact/">お問い合わせフォーム</a>からお願いします。</p><h2>改定</h2><p>このポリシーは、必要に応じて見直し、変更します。変更後の内容は、このページに載せた時点から効力を持ちます。</p></section>`},
 thanks:{title:'送信しました',description:'お問い合わせを受け付けました。',h1:'送信しました',intro:'お問い合わせを受け付けました。ありがとうございます。内容は確認して、サイトの改善に役立てます。',noindex:true,body:()=>`<section class="ed-section"><p>お返事は、できない場合があります。</p><p><a class="text-link" href="/">トップページへ戻る ›</a></p></section>`}
};
export function siteWideMain(key,prefix){
 const p=siteWide[key];
 const bc=`<a href="/">トップ</a><span aria-hidden="true">›</span><span aria-current="page">${esc(p.h1)}</span>`;
 return {html:`<article class="exam-detail legacy-page" data-theme="cream"><nav class="ed-breadcrumb" aria-label="現在のページ">${bc}</nav><header class="ed-hero"><div><h1 id="legacy-title">${esc(p.h1)}</h1><p class="ed-intro">${esc(p.intro)}</p></div><figure><img src="${prefix}/assets/guide-decided.webp" width="1536" height="1024" alt="" decoding="async"></figure></header>${p.body()}</article>`,crumbs:[{name:'トップ',url:'/'},{name:p.h1,url:key==='thanks'?'/contact/thanks.html':`/${key}/`}]};
}
