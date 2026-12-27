// Affiliate links of the study-material / course sections (PR).  The same file builds the section in the browser and in the static pages.
// Rakuten: the codes the affiliate screen issued, as they are (rakuten-codes.js, made by sites/shiken/tools/rakuten_codes.py); only the words inside the link are ours.
// Amazon: search page with the tag (the tracking ID is public, it sits in every affiliate URL).  A8: the text ads as the codes given.
// Rules (sokuhou-sites/docs/AFFILIATE_RULES.md, the CLAUDE.md of the 副業 folder): "PR" is shown, rel="nofollow sponsored noopener" target="_blank", the link text is words (never a URL),
// the Rakuten part and the Amazon part are separate paragraphs.
import {RAKUTEN_LINKS,RAKUTEN_TRAVEL} from './rakuten-codes.js';
// 2026-12-01(オーナー指示「発行のままに戻す」): A8 の広告は、広告リンク作成画面(試験日程カレンダーの掲載サイト)で取り直したコードを、そのまま出す。
// 足さない・引かない(rel・target・文言も)。変えるときは画面で取り直して data/ad_code_hashes.json にも登録する(sokuhou/adcodes.py)。
export const A8={
 // オンスク.JP(2026-12-25 窓口依頼)。コードは data/ad_code_texts.json の登録分をビルドの最後に差し込む
 'onsuku':`{{ad:a8-onsuku-shiken}}`,
 'sq-takken':`<a href="https://px.a8.net/svt/ejp?a8mat=4BGJFS+FXCMIA+373C+7CX1E" rel="nofollow">宅建士試験の合格を目指すなら資格スクエアのオンライン講座</a>
<img border="0" width="1" height="1" src="https://www16.a8.net/0.gif?a8mat=4BGJFS+FXCMIA+373C+7CX1E" alt="">`,
 'sq-gyosei':`<a href="https://px.a8.net/svt/ejp?a8mat=4BGJFS+FXCMIA+373C+7CPBM" rel="nofollow">行政書士講座　| 資格スクエア</a>
<img border="0" width="1" height="1" src="https://www18.a8.net/0.gif?a8mat=4BGJFS+FXCMIA+373C+7CPBM" alt="">`,
 'ag-sogo':`<a href="https://px.a8.net/svt/ejp?a8mat=4BGJFS+GCTW8I+44M0+5YJRM" rel="nofollow">難関資格試験の通信講座ならアガルートアカデミー</a>
<img border="0" width="1" height="1" src="https://www16.a8.net/0.gif?a8mat=4BGJFS+GCTW8I+44M0+5YJRM" alt="">`,
 'ag-gyosei':`<a href="https://px.a8.net/svt/ejp?a8mat=4BGJFS+GCTW8I+44M0+609HU" rel="nofollow">フルカラーテキストの行政書士講座</a> 
<img border="0" width="1" height="1" src="https://www11.a8.net/0.gif?a8mat=4BGJFS+GCTW8I+44M0+609HU" alt="">`,
 'ag-takken':`<a href="https://px.a8.net/svt/ejp?a8mat=4BGJFS+GCTW8I+44M0+61Z82" rel="nofollow">宅建士講座・ゼロから始めて1年合格！</a>
<img border="0" width="1" height="1" src="https://www12.a8.net/0.gif?a8mat=4BGJFS+GCTW8I+44M0+61Z82" alt="">`,
 'ag-sharoshi':`<a href="https://px.a8.net/svt/ejp?a8mat=4BGJFS+GCTW8I+44M0+60H7M" rel="nofollow">フルカラーテキストの社労士講座</a> 
<img border="0" width="1" height="1" src="https://www14.a8.net/0.gif?a8mat=4BGJFS+GCTW8I+44M0+60H7M" alt="">`,
 'ito-sogo':`<a href="https://px.a8.net/svt/ejp?a8mat=4BGJFT+ZQ78Y+2GHA+5YJRM" rel="nofollow">法律資格・公務員試験のスクール【伊藤塾】</a>
<img border="0" width="1" height="1" src="https://www17.a8.net/0.gif?a8mat=4BGJFT+ZQ78Y+2GHA+5YJRM" alt="">`,
 'ito-gyosei':`<a href="https://px.a8.net/svt/ejp?a8mat=4BGJFT+ZQ78Y+2GHA+60H7M" rel="nofollow">『行政書士』になるなら法律資格専門の受験指導校・伊藤塾！</a>
<img border="0" width="1" height="1" src="https://www12.a8.net/0.gif?a8mat=4BGJFT+ZQ78Y+2GHA+60H7M" alt="">`,
 'ito-komuin':`<a href="https://px.a8.net/svt/ejp?a8mat=4BGJFT+ZQ78Y+2GHA+5ZEMQ" rel="nofollow">『公務員試験』対策なら法律資格・公務員試験専門の受験指導校・伊藤塾！</a>
<img border="0" width="1" height="1" src="https://www12.a8.net/0.gif?a8mat=4BGJFT+ZQ78Y+2GHA+5ZEMQ" alt="">`,
};
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
export const rakutenLink=word=>{const a=RAKUTEN_LINKS[word];if(!a)throw new Error('no issued Rakuten code for: '+word);return a;};
// Amazon search addresses, finished (the form of Amazon's help: /s?k=<words>&tag=<the site's tracking ID>); a word with no entry is an error, no address is put together here.
// To add a word: add its address here (sokuhou/adgate.py checks every address of this table).
const AMAZON_LINKS={
 'はり師きゅう師 国家試験 過去問':'https://www.amazon.co.jp/s?k=%E3%81%AF%E3%82%8A%E5%B8%AB%E3%81%8D%E3%82%85%E3%81%86%E5%B8%AB%20%E5%9B%BD%E5%AE%B6%E8%A9%A6%E9%A8%93%20%E9%81%8E%E5%8E%BB%E5%95%8F&tag=amazonmacs-22',
 '臨床工学技士 国家試験 過去問':'https://www.amazon.co.jp/s?k=%E8%87%A8%E5%BA%8A%E5%B7%A5%E5%AD%A6%E6%8A%80%E5%A3%AB%20%E5%9B%BD%E5%AE%B6%E8%A9%A6%E9%A8%93%20%E9%81%8E%E5%8E%BB%E5%95%8F&tag=amazonmacs-22',
 '理学療法士 作業療法士 国家試験 過去問':'https://www.amazon.co.jp/s?k=%E7%90%86%E5%AD%A6%E7%99%82%E6%B3%95%E5%A3%AB%20%E4%BD%9C%E6%A5%AD%E7%99%82%E6%B3%95%E5%A3%AB%20%E5%9B%BD%E5%AE%B6%E8%A9%A6%E9%A8%93%20%E9%81%8E%E5%8E%BB%E5%95%8F&tag=amazonmacs-22',
 '臨床検査技師 国家試験 過去問':'https://www.amazon.co.jp/s?k=%E8%87%A8%E5%BA%8A%E6%A4%9C%E6%9F%BB%E6%8A%80%E5%B8%AB%20%E5%9B%BD%E5%AE%B6%E8%A9%A6%E9%A8%93%20%E9%81%8E%E5%8E%BB%E5%95%8F&tag=amazonmacs-22',
 '診療放射線技師 国家試験 過去問':'https://www.amazon.co.jp/s?k=%E8%A8%BA%E7%99%82%E6%94%BE%E5%B0%84%E7%B7%9A%E6%8A%80%E5%B8%AB%20%E5%9B%BD%E5%AE%B6%E8%A9%A6%E9%A8%93%20%E9%81%8E%E5%8E%BB%E5%95%8F&tag=amazonmacs-22',
 '視能訓練士 国家試験 過去問':'https://www.amazon.co.jp/s?k=%E8%A6%96%E8%83%BD%E8%A8%93%E7%B7%B4%E5%A3%AB%20%E5%9B%BD%E5%AE%B6%E8%A9%A6%E9%A8%93%20%E9%81%8E%E5%8E%BB%E5%95%8F&tag=amazonmacs-22',
 '柔道整復師 国家試験 過去問':'https://www.amazon.co.jp/s?k=%E6%9F%94%E9%81%93%E6%95%B4%E5%BE%A9%E5%B8%AB%20%E5%9B%BD%E5%AE%B6%E8%A9%A6%E9%A8%93%20%E9%81%8E%E5%8E%BB%E5%95%8F&tag=amazonmacs-22',
 '宅建 参考書':'https://www.amazon.co.jp/s?k=%E5%AE%85%E5%BB%BA%20%E5%8F%82%E8%80%83%E6%9B%B8&tag=amazonmacs-22',
 '行政書士 参考書':'https://www.amazon.co.jp/s?k=%E8%A1%8C%E6%94%BF%E6%9B%B8%E5%A3%AB%20%E5%8F%82%E8%80%83%E6%9B%B8&tag=amazonmacs-22',
 '社会保険労務士 テキスト':'https://www.amazon.co.jp/s?k=%E7%A4%BE%E4%BC%9A%E4%BF%9D%E9%99%BA%E5%8A%B4%E5%8B%99%E5%A3%AB%20%E3%83%86%E3%82%AD%E3%82%B9%E3%83%88&tag=amazonmacs-22',
 '中小企業診断士 テキスト':'https://www.amazon.co.jp/s?k=%E4%B8%AD%E5%B0%8F%E4%BC%81%E6%A5%AD%E8%A8%BA%E6%96%AD%E5%A3%AB%20%E3%83%86%E3%82%AD%E3%82%B9%E3%83%88&tag=amazonmacs-22',
 '司法書士 テキスト':'https://www.amazon.co.jp/s?k=%E5%8F%B8%E6%B3%95%E6%9B%B8%E5%A3%AB%20%E3%83%86%E3%82%AD%E3%82%B9%E3%83%88&tag=amazonmacs-22',
 '介護福祉士 参考書':'https://www.amazon.co.jp/s?k=%E4%BB%8B%E8%AD%B7%E7%A6%8F%E7%A5%89%E5%A3%AB%20%E5%8F%82%E8%80%83%E6%9B%B8&tag=amazonmacs-22',
 '看護師国家試験 参考書':'https://www.amazon.co.jp/s?k=%E7%9C%8B%E8%AD%B7%E5%B8%AB%E5%9B%BD%E5%AE%B6%E8%A9%A6%E9%A8%93%20%E5%8F%82%E8%80%83%E6%9B%B8&tag=amazonmacs-22',
 '管理業務主任者 テキスト':'https://www.amazon.co.jp/s?k=%E7%AE%A1%E7%90%86%E6%A5%AD%E5%8B%99%E4%B8%BB%E4%BB%BB%E8%80%85%20%E3%83%86%E3%82%AD%E3%82%B9%E3%83%88&tag=amazonmacs-22',
 '日商簿記 テキスト':'https://www.amazon.co.jp/s?k=%E6%97%A5%E5%95%86%E7%B0%BF%E8%A8%98%20%E3%83%86%E3%82%AD%E3%82%B9%E3%83%88&tag=amazonmacs-22',
 '簿記 ネット試験 問題集':'https://www.amazon.co.jp/s?k=%E7%B0%BF%E8%A8%98%20%E3%83%8D%E3%83%83%E3%83%88%E8%A9%A6%E9%A8%93%20%E5%95%8F%E9%A1%8C%E9%9B%86&tag=amazonmacs-22',
 'FP技能検定 テキスト':'https://www.amazon.co.jp/s?k=FP%E6%8A%80%E8%83%BD%E6%A4%9C%E5%AE%9A%20%E3%83%86%E3%82%AD%E3%82%B9%E3%83%88&tag=amazonmacs-22',
 '英検 過去問':'https://www.amazon.co.jp/s?k=%E8%8B%B1%E6%A4%9C%20%E9%81%8E%E5%8E%BB%E5%95%8F&tag=amazonmacs-22',
 'TOEIC 公式問題集':'https://www.amazon.co.jp/s?k=TOEIC%20%E5%85%AC%E5%BC%8F%E5%95%8F%E9%A1%8C%E9%9B%86&tag=amazonmacs-22',
 '漢検 問題集':'https://www.amazon.co.jp/s?k=%E6%BC%A2%E6%A4%9C%20%E5%95%8F%E9%A1%8C%E9%9B%86&tag=amazonmacs-22',
 '公務員試験 参考書':'https://www.amazon.co.jp/s?k=%E5%85%AC%E5%8B%99%E5%93%A1%E8%A9%A6%E9%A8%93%20%E5%8F%82%E8%80%83%E6%9B%B8&tag=amazonmacs-22',
 '共通テスト 過去問':'https://www.amazon.co.jp/s?k=%E5%85%B1%E9%80%9A%E3%83%86%E3%82%B9%E3%83%88%20%E9%81%8E%E5%8E%BB%E5%95%8F&tag=amazonmacs-22',
 '応用情報技術者 参考書':'https://www.amazon.co.jp/s?k=%E5%BF%9C%E7%94%A8%E6%83%85%E5%A0%B1%E6%8A%80%E8%A1%93%E8%80%85%20%E5%8F%82%E8%80%83%E6%9B%B8&tag=amazonmacs-22',
 '数学検定 問題集':'https://www.amazon.co.jp/s?k=%E6%95%B0%E5%AD%A6%E6%A4%9C%E5%AE%9A%20%E5%95%8F%E9%A1%8C%E9%9B%86&tag=amazonmacs-22',
 'ITパスポート 参考書':'https://www.amazon.co.jp/s?k=IT%E3%83%91%E3%82%B9%E3%83%9D%E3%83%BC%E3%83%88%20%E5%8F%82%E8%80%83%E6%9B%B8&tag=amazonmacs-22',
 '基本情報技術者 参考書':'https://www.amazon.co.jp/s?k=%E5%9F%BA%E6%9C%AC%E6%83%85%E5%A0%B1%E6%8A%80%E8%A1%93%E8%80%85%20%E5%8F%82%E8%80%83%E6%9B%B8&tag=amazonmacs-22',
 '登録販売者 テキスト':'https://www.amazon.co.jp/s?k=%E7%99%BB%E9%8C%B2%E8%B2%A9%E5%A3%B2%E8%80%85%20%E3%83%86%E3%82%AD%E3%82%B9%E3%83%88&tag=amazonmacs-22',
 '施工管理技士 過去問':'https://www.amazon.co.jp/s?k=%E6%96%BD%E5%B7%A5%E7%AE%A1%E7%90%86%E6%8A%80%E5%A3%AB%20%E9%81%8E%E5%8E%BB%E5%95%8F&tag=amazonmacs-22',
 '高校入試 過去問':'https://www.amazon.co.jp/s?k=%E9%AB%98%E6%A0%A1%E5%85%A5%E8%A9%A6%20%E9%81%8E%E5%8E%BB%E5%95%8F&tag=amazonmacs-22',
 '東京大学 過去問':'https://www.amazon.co.jp/s?k=%E6%9D%B1%E4%BA%AC%E5%A4%A7%E5%AD%A6%20%E9%81%8E%E5%8E%BB%E5%95%8F&tag=amazonmacs-22',
 '京都大学 過去問':'https://www.amazon.co.jp/s?k=%E4%BA%AC%E9%83%BD%E5%A4%A7%E5%AD%A6%20%E9%81%8E%E5%8E%BB%E5%95%8F&tag=amazonmacs-22',
 '北海道大学 過去問':'https://www.amazon.co.jp/s?k=%E5%8C%97%E6%B5%B7%E9%81%93%E5%A4%A7%E5%AD%A6%20%E9%81%8E%E5%8E%BB%E5%95%8F&tag=amazonmacs-22',
 '国公立大学 過去問':'https://www.amazon.co.jp/s?k=%E5%9B%BD%E5%85%AC%E7%AB%8B%E5%A4%A7%E5%AD%A6%20%E9%81%8E%E5%8E%BB%E5%95%8F&tag=amazonmacs-22',
 'キャリアコンサルタント 試験 テキスト':'https://www.amazon.co.jp/s?k=%E3%82%AD%E3%83%A3%E3%83%AA%E3%82%A2%E3%82%B3%E3%83%B3%E3%82%B5%E3%83%AB%E3%82%BF%E3%83%B3%E3%83%88%20%E8%A9%A6%E9%A8%93%20%E3%83%86%E3%82%AD%E3%82%B9%E3%83%88&tag=amazonmacs-22',
 '電験三種 参考書':'https://www.amazon.co.jp/s?k=%E9%9B%BB%E9%A8%93%E4%B8%89%E7%A8%AE%20%E5%8F%82%E8%80%83%E6%9B%B8&tag=amazonmacs-22',
 '第二種電気工事士 テキスト':'https://www.amazon.co.jp/s?k=%E7%AC%AC%E4%BA%8C%E7%A8%AE%E9%9B%BB%E6%B0%97%E5%B7%A5%E4%BA%8B%E5%A3%AB%20%E3%83%86%E3%82%AD%E3%82%B9%E3%83%88&tag=amazonmacs-22',
 '第二種電気工事士 技能試験 工具セット':'https://www.amazon.co.jp/s?k=%E7%AC%AC%E4%BA%8C%E7%A8%AE%E9%9B%BB%E6%B0%97%E5%B7%A5%E4%BA%8B%E5%A3%AB%20%E6%8A%80%E8%83%BD%E8%A9%A6%E9%A8%93%20%E5%B7%A5%E5%85%B7%E3%82%BB%E3%83%83%E3%83%88&tag=amazonmacs-22',
 '保育士試験 テキスト':'https://www.amazon.co.jp/s?k=%E4%BF%9D%E8%82%B2%E5%A3%AB%E8%A9%A6%E9%A8%93%20%E3%83%86%E3%82%AD%E3%82%B9%E3%83%88&tag=amazonmacs-22',
 'マークシート 鉛筆 HB 試験用':'https://www.amazon.co.jp/s?k=%E3%83%9E%E3%83%BC%E3%82%AF%E3%82%B7%E3%83%BC%E3%83%88%20%E9%89%9B%E7%AD%86%20HB%20%E8%A9%A6%E9%A8%93%E7%94%A8&tag=amazonmacs-22',
 'アナログ 腕時計 試験用':'https://www.amazon.co.jp/s?k=%E3%82%A2%E3%83%8A%E3%83%AD%E3%82%B0%20%E8%85%95%E6%99%82%E8%A8%88%20%E8%A9%A6%E9%A8%93%E7%94%A8&tag=amazonmacs-22',
 '角形2号 封筒':'https://www.amazon.co.jp/s?k=%E8%A7%92%E5%BD%A22%E5%8F%B7%20%E5%B0%81%E7%AD%92&tag=amazonmacs-22',
 '秘書検定 テキスト':'https://www.amazon.co.jp/s?k=%E7%A7%98%E6%9B%B8%E6%A4%9C%E5%AE%9A%20%E3%83%86%E3%82%AD%E3%82%B9%E3%83%88&tag=amazonmacs-22',
 '衛生管理者 テキスト':'https://www.amazon.co.jp/s?k=%E8%A1%9B%E7%94%9F%E7%AE%A1%E7%90%86%E8%80%85%20%E3%83%86%E3%82%AD%E3%82%B9%E3%83%88&tag=amazonmacs-22',
 '危険物取扱者 乙4 テキスト':'https://www.amazon.co.jp/s?k=%E5%8D%B1%E9%99%BA%E7%89%A9%E5%8F%96%E6%89%B1%E8%80%85%20%E4%B9%994%20%E3%83%86%E3%82%AD%E3%82%B9%E3%83%88&tag=amazonmacs-22',
 '不動産鑑定士 テキスト':'https://www.amazon.co.jp/s?k=%E4%B8%8D%E5%8B%95%E7%94%A3%E9%91%91%E5%AE%9A%E5%A3%AB%20%E3%83%86%E3%82%AD%E3%82%B9%E3%83%88&tag=amazonmacs-22',
 '調理師試験 テキスト':'https://www.amazon.co.jp/s?k=%E8%AA%BF%E7%90%86%E5%B8%AB%E8%A9%A6%E9%A8%93%20%E3%83%86%E3%82%AD%E3%82%B9%E3%83%88&tag=amazonmacs-22',
 '日本語教員試験 テキスト':'https://www.amazon.co.jp/s?k=%E6%97%A5%E6%9C%AC%E8%AA%9E%E6%95%99%E5%93%A1%E8%A9%A6%E9%A8%93%20%E3%83%86%E3%82%AD%E3%82%B9%E3%83%88&tag=amazonmacs-22',
 'ドローン 国家資格 テキスト':'https://www.amazon.co.jp/s?k=%E3%83%89%E3%83%AD%E3%83%BC%E3%83%B3%20%E5%9B%BD%E5%AE%B6%E8%B3%87%E6%A0%BC%20%E3%83%86%E3%82%AD%E3%82%B9%E3%83%88&tag=amazonmacs-22',
 'メンタルヘルス・マネジメント検定 公式テキスト':'https://www.amazon.co.jp/s?k=%E3%83%A1%E3%83%B3%E3%82%BF%E3%83%AB%E3%83%98%E3%83%AB%E3%82%B9%E3%83%BB%E3%83%9E%E3%83%8D%E3%82%B8%E3%83%A1%E3%83%B3%E3%83%88%E6%A4%9C%E5%AE%9A%20%E5%85%AC%E5%BC%8F%E3%83%86%E3%82%AD%E3%82%B9%E3%83%88&tag=amazonmacs-22',
 '知的財産管理技能検定 過去問':'https://www.amazon.co.jp/s?k=%E7%9F%A5%E7%9A%84%E8%B2%A1%E7%94%A3%E7%AE%A1%E7%90%86%E6%8A%80%E8%83%BD%E6%A4%9C%E5%AE%9A%20%E9%81%8E%E5%8E%BB%E5%95%8F&tag=amazonmacs-22',
 '管理栄養士国家試験 過去問':'https://www.amazon.co.jp/s?k=%E7%AE%A1%E7%90%86%E6%A0%84%E9%A4%8A%E5%A3%AB%E5%9B%BD%E5%AE%B6%E8%A9%A6%E9%A8%93%20%E9%81%8E%E5%8E%BB%E5%95%8F&tag=amazonmacs-22',
 '気象予報士 テキスト':'https://www.amazon.co.jp/s?k=%E6%B0%97%E8%B1%A1%E4%BA%88%E5%A0%B1%E5%A3%AB%20%E3%83%86%E3%82%AD%E3%82%B9%E3%83%88&tag=amazonmacs-22',
 'G検定 公式テキスト':'https://www.amazon.co.jp/s?k=G%E6%A4%9C%E5%AE%9A%20%E5%85%AC%E5%BC%8F%E3%83%86%E3%82%AD%E3%82%B9%E3%83%88&tag=amazonmacs-22',
 '第一級陸上特殊無線技士 過去問':'https://www.amazon.co.jp/s?k=%E7%AC%AC%E4%B8%80%E7%B4%9A%E9%99%B8%E4%B8%8A%E7%89%B9%E6%AE%8A%E7%84%A1%E7%B7%9A%E6%8A%80%E5%A3%AB%20%E9%81%8E%E5%8E%BB%E5%95%8F&tag=amazonmacs-22',
 '測量士補 過去問':'https://www.amazon.co.jp/s?k=%E6%B8%AC%E9%87%8F%E5%A3%AB%E8%A3%9C%20%E9%81%8E%E5%8E%BB%E5%95%8F&tag=amazonmacs-22',
 '薬剤師国家試験 過去問':'https://www.amazon.co.jp/s?k=%E8%96%AC%E5%89%A4%E5%B8%AB%E5%9B%BD%E5%AE%B6%E8%A9%A6%E9%A8%93%20%E9%81%8E%E5%8E%BB%E5%95%8F&tag=amazonmacs-22',
 '資格試験 テキスト':'https://www.amazon.co.jp/s?k=%E8%B3%87%E6%A0%BC%E8%A9%A6%E9%A8%93%20%E3%83%86%E3%82%AD%E3%82%B9%E3%83%88&tag=amazonmacs-22'
};
export const amazonUrl=word=>{const a=AMAZON_LINKS[word];if(!a)throw new Error('no Amazon address for: '+word);return a;};
const REL='rel="nofollow sponsored noopener" target="_blank"';
// group -> {name (in the heading), word (the search words), course / agaroot / ito (the key in A8 of that partner's ad; only for the exams it has an ad for)}
export const GROUPS={
 takken:{name:'宅建',word:'宅建 参考書',course:'sq-takken',agaroot:'ag-takken',onsuku:true},
 gyosei:{name:'行政書士',word:'行政書士 参考書',course:'sq-gyosei',agaroot:'ag-gyosei',ito:'ito-gyosei',onsuku:true},
 sharoshi:{name:'社会保険労務士',word:'社会保険労務士 テキスト',agaroot:'ag-sharoshi',ito:'ito-sogo'},
 shindanshi:{name:'中小企業診断士',word:'中小企業診断士 テキスト',agaroot:'ag-sogo',ito:'ito-sogo'},
 shihoshoshi:{name:'司法書士',word:'司法書士 テキスト',agaroot:'ag-sogo',ito:'ito-sogo'},
 kaigo:{name:'介護福祉士',word:'介護福祉士 参考書',agaroot:'ag-sogo'},
 nurse:{name:'看護師国家試験',word:'看護師国家試験 参考書'},
 kanri:{name:'管理業務主任者',word:'管理業務主任者 テキスト',agaroot:'ag-sogo',onsuku:true},
 boki:{name:'日商簿記',word:'日商簿記 テキスト',onsuku:true},
 bokinet:{name:'簿記のネット試験',word:'簿記 ネット試験 問題集',onsuku:true},
 fp:{name:'FP技能検定',word:'FP技能検定 テキスト',agaroot:'ag-sogo',onsuku:true},
 eiken:{name:'英検',word:'英検 過去問'},
 toeic:{name:'TOEIC',word:'TOEIC 公式問題集',agaroot:'ag-sogo'},
 kanken:{name:'漢検',word:'漢検 問題集'},
 komuin:{name:'公務員試験',word:'公務員試験 参考書',agaroot:'ag-sogo',ito:'ito-komuin'},
 kyotsu:{name:'共通テスト',word:'共通テスト 過去問'},
 itpassport:{name:'ITパスポート',word:'ITパスポート 参考書',agaroot:'ag-sogo',onsuku:true},
 ouyou:{name:'応用情報技術者試験',word:'応用情報技術者 参考書'},
 suken:{name:'数学検定',word:'数学検定 問題集'},
 fe:{name:'基本情報技術者',word:'基本情報技術者 参考書'},
 touroku:{name:'登録販売者',word:'登録販売者 テキスト',onsuku:true},
 koko:{name:'公立高校入試',word:'高校入試 過去問'},
 kokoshiritsu:{name:'高校入試',word:'高校入試 過去問'},
 todai:{name:'東京大学の入試',word:'東京大学 過去問'},
 kyodai:{name:'京都大学の入試',word:'京都大学 過去問'},
 hokudai:{name:'北海道大学の入試',word:'北海道大学 過去問'},
 daigaku:{name:'国公立大学の入試',word:'国公立大学 過去問'},
 careercon:{name:'キャリアコンサルタント',word:'キャリアコンサルタント 試験 テキスト'},
 denken:{name:'電験三種',word:'電験三種 参考書',agaroot:'ag-sogo'},
 denko:{name:'第二種電気工事士',word:'第二種電気工事士 テキスト',also:'第二種電気工事士 技能試験 工具セット',agaroot:'ag-sogo'},
 hoikushi:{name:'保育士試験',word:'保育士試験 テキスト',agaroot:'ag-sogo'},
 // no code of the Rakuten screen for these words yet: Rakuten shows the general study-book search, Amazon (`amazon`) searches the exam itself
 hisho:{name:'秘書検定',word:'資格試験 テキスト',amazon:'秘書検定 テキスト',onsuku:true},
 eisei:{name:'衛生管理者',word:'資格試験 テキスト',amazon:'衛生管理者 テキスト',agaroot:'ag-sogo',onsuku:true},
 kikenbutsu:{name:'危険物乙4',word:'資格試験 テキスト',amazon:'危険物取扱者 乙4 テキスト',onsuku:true},
 mental:{name:'メンタルヘルス・マネジメント検定',word:'資格試験 テキスト',amazon:'メンタルヘルス・マネジメント検定 公式テキスト'},
 chizai:{name:'知的財産管理技能検定',word:'資格試験 テキスト',amazon:'知的財産管理技能検定 過去問'},
 // the qualification pages (/shikaku/, 2026-12-09)
 kantei:{name:'不動産鑑定士',word:'資格試験 テキスト',amazon:'不動産鑑定士 テキスト',agaroot:'ag-sogo'},
 chourishi:{name:'調理師試験',word:'資格試験 テキスト',amazon:'調理師試験 テキスト'},
 nihongo:{name:'日本語教員試験',word:'資格試験 テキスト',amazon:'日本語教員試験 テキスト'},
 drone:{name:'ドローンの国家資格',word:'資格試験 テキスト',amazon:'ドローン 国家資格 テキスト'},
 kishou:{name:'気象予報士試験',word:'資格試験 テキスト',amazon:'気象予報士 テキスト',agaroot:'ag-sogo'},
 shienshi:{name:'情報処理安全確保支援士試験',word:'資格試験 テキスト'},
 kanrieiyoshi:{name:'管理栄養士国家試験',word:'資格試験 テキスト',amazon:'管理栄養士国家試験 過去問'},
 // the medical national exams (2026-12-13)
 harikyu:{name:'はり師・きゅう師国家試験',word:'資格試験 テキスト',amazon:'はり師きゅう師 国家試験 過去問'},
 rinshokogaku:{name:'臨床工学技士国家試験',word:'資格試験 テキスト',amazon:'臨床工学技士 国家試験 過去問'},
 ptot:{name:'理学療法士・作業療法士国家試験',word:'資格試験 テキスト',amazon:'理学療法士 作業療法士 国家試験 過去問'},
 rinshokensa:{name:'臨床検査技師国家試験',word:'資格試験 テキスト',amazon:'臨床検査技師 国家試験 過去問'},
 hoshasen:{name:'診療放射線技師国家試験',word:'資格試験 テキスト',amazon:'診療放射線技師 国家試験 過去問'},
 shinou:{name:'視能訓練士国家試験',word:'資格試験 テキスト',amazon:'視能訓練士 国家試験 過去問'},
 judo:{name:'柔道整復師国家試験',word:'資格試験 テキスト',amazon:'柔道整復師 国家試験 過去問'},
 // 2026-12-14
 gkentei:{name:'G検定',word:'資格試験 テキスト',amazon:'G検定 公式テキスト',agaroot:'ag-sogo'},
 rikutoku:{name:'第一級陸上特殊無線技士',word:'資格試験 テキスト',amazon:'第一級陸上特殊無線技士 過去問',agaroot:'ag-sogo'},
 // 2026-12-18
 sekou:{name:'施工管理技士',word:'資格試験 テキスト',amazon:'施工管理技士 過去問'},
 // 2026-12-16
 yakuzaishi:{name:'薬剤師国家試験',word:'資格試験 テキスト',amazon:'薬剤師国家試験 過去問'},
 // 2026-12-15
 sokuryo:{name:'測量士・測量士補',word:'資格試験 テキスト',amazon:'測量士補 過去問',agaroot:'ag-sogo'},
 // supplies for the day of the welfare national exams (the admission-ticket page)
 shakaigoods:{name:'社会福祉士国家試験',word:'マークシート 鉛筆 HB 試験用',also:'アナログ 腕時計 試験用',goods:'当日の鉛筆と時計を探すなら',note:'鉛筆はHBを選びます。時計は、通信や辞書などの機能がないものにしましょう。',agaroot:'ag-sogo'},
 // supplies for the day of the public combined junior and senior high school aptitude tests (2026-12-14)
 chugakugoods:{name:'公立中高一貫校の適性検査',word:'マークシート 鉛筆 HB 試験用',also:'アナログ 腕時計 試験用',goods:'検査当日の鉛筆と時計を探すなら',note:'持ち物と時計の条件は学校ごとに違います。募集要項の指定に合わせてください。'},
 // supplies for the day of a private school entrance exam (2026-12-14)
 nyushigoods:{name:'入試',word:'マークシート 鉛筆 HB 試験用',also:'アナログ 腕時計 試験用',goods:'入試当日の鉛筆と時計を探すなら',note:'持ち物の条件は学校ごとに違います。募集要項の指定に合わせてください。'},
 // supplies for the day of the public high school exams (the belongings page, 2026-12-09)
 kokogoods:{name:'公立高校入試',word:'マークシート 鉛筆 HB 試験用',also:'アナログ 腕時計 試験用',goods:'鉛筆と時計を探すなら',note:'鉛筆はHBかBを選びます。時計は、計算や通信の機能がないものにしてください。茨城県は検査室に時計を持ち込めません。'},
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
 return {takken:'takken',gyosei:'gyosei',sharoshi:'sharoshi',shindanshi:'shindanshi',kaigo:'kaigo',nurse:'nurse',kanri:'kanri',boki:'boki',eiken:'eiken',toeic:'toeic','career-consultant':'careercon',denken:'denken',kanken:'kanken',kyotsu:'kyotsu',itpassport:'itpassport',fe:'fe',touroku:'touroku',todai:'todai',kyodai:'kyodai',hokudai:'hokudai',harikyu:'harikyu','rinsho-kogaku':'rinshokogaku',rigaku:'ptot',sagyo:'ptot','rinsho-kensa':'rinshokensa',hoshasen:'hoshasen',shinou:'shinou',judo:'judo'}[fam]||null;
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
 const onsuku=g.onsuku?`<p>月額制のオンライン講座、オンスク.JPという選び方もあります。扱う講座と料金は、申し込む前に運営会社のページで確かめておきましょう。</p><p>${A8.onsuku}</p>`:'';
 const courses=course+agaroot+ito+onsuku;
 return `<section class="ed-pr" aria-labelledby="${idPrefix}-title"><div class="ed-section-title"><div><span class="ed-kicker">PR・広告</span><h2 id="${idPrefix}-title">【PR】${g.goods?g.goods:esc(g.name)+'の'+(courses?'勉強を始めるなら':'参考書・問題集を探すなら')}</h2></div></div><p class="small-note">この項目には、広告（PR）が含まれます。リンク先の販売ページで購入されると、当サイトに紹介料が入ることがあります。</p><p class="small-note amazon-notice">Amazonのアソシエイトとして、資格・試験への道は適格販売により収入を得ています。</p>${g.goods?'':courses}${courses&&!g.goods?'<h3>参考書・問題集を探すなら</h3>':''}${g.note?`<p>${g.note}</p>`:''}<p>楽天市場でも探せます。${rakutenLink(g.word)}</p><p>Amazonでも、<a href="${amazonUrl(g.amazon||g.word)}" ${REL}>「${esc(g.amazon||g.word)}」を探す</a>ことができます。</p>${g.also?`<p>楽天市場では、あわせて必要な物も探せます。${rakutenLink(g.also)}</p><p>Amazonでも、<a href="${amazonUrl(g.also)}" ${REL}>「${esc(g.also)}」を探す</a>こともできます。</p>`:''}${g.goods&&courses?'<h3>講座で学び直すなら</h3>'+courses:''}</section>`;
}
// the qualification pages: a lodging search for exams held in few cities, and a job search for people who look at their way of working.
// `lead` is the page's own sentence; the links are the issued codes, unchanged.
const prHead=(id,title)=>`<section class="ed-pr" aria-labelledby="${id}-title"><div class="ed-section-title"><div><span class="ed-kicker">PR・広告</span><h2 id="${id}-title">【PR】${title}</h2></div></div>`;
export function travelSection(opt,idPrefix='travel'){
 return `${prHead(idPrefix,'試験会場の近くで泊まるなら')}<p>${esc(opt.lead)}</p><p>${RAKUTEN_TRAVEL}</p><p class="small-note">試験の日は宿が混むことがあります。キャンセルできる期限を見てから予約してください。</p></section>`;
}
export function jobSection(opt,idPrefix='job'){
 // nothing is shown until the owner has registered the issued code (A8['ws-job'])
 if(!A8['ws-job'])return '';
 return `${prHead(idPrefix,'働き方や次の仕事を探すなら')}<p>${esc(opt.lead)}</p><p>ワークスタッフナビは、製造・物流、事務、介護、ITなどの仕事を扱う派遣・転職の求人サイトです。扱っている職種と勤務地は、登録や応募の前に確かめておきましょう。</p><p>${A8['ws-job']}</p></section>`;
}
