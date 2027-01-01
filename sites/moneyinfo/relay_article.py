"""文章リレー(2026-12-09 オーナー指示)の記事: Gemini 執筆 → Muse 確認 → Codex 最終確認。原稿 consult/*.md は 04_Codex最終.md が指す部分をそのまま写したもの
(本文のあとに「説明文:」の行)。画像はこの工程に無いので、記事・一覧・トップは文字だけで出す。"""
from html import escape

from year_end_article import SOURCE, parse

CHECKED = "2026-12-09"
META = (
    {
        "slug": "case-takehome-270k-living", "file": "takehome-270k-living.md", "theme": "日常の家計", "household": "単身", "tag": "手取り27万円の内訳", "checked": "2027-01-01",
        "amount": "毎月51,000円の貯金", "condition": "家賃80,000円で一人暮らしと仮定した内訳の場合",
        "related": (("case-takehome-260k-living.html", "手取り26万円の一人暮らしの内訳を読む"), ("case-takehome-280k-living.html", "手取り28万円の一人暮らしの内訳を読む"), ("case-rent-ratio-takehome.html", "家賃は手取りの何割かの計算を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-saving-800k-one-year", "file": "saving-800k-one-year.md", "theme": "貯蓄・資産", "household": "会社員・一人暮らし", "tag": "1年で80万円", "checked": "2027-01-01",
        "amount": "毎月約66,667円", "condition": "賞与と利息を含めず1年で80万円を貯める場合",
        "related": (("case-saving-70k-monthly.html", "毎月7万円の貯金で貯まる額を読む"), ("case-saving-500k-one-year.html", "1年で50万円を貯める毎月の額を読む"), ("case-saving-1million-yearly.html", "1年で100万円を貯金する計算を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-saving-70k-monthly", "file": "saving-70k-monthly.md", "theme": "貯蓄・資産", "household": "会社員・一人暮らし", "tag": "毎月7万円の貯金", "checked": "2027-01-01",
        "amount": "1年で840,000円", "condition": "毎月7万円を利息を含めず積み立てる場合",
        "related": (("case-saving-800k-one-year.html", "1年で80万円を貯める毎月の額を読む"), ("case-saving-60k-monthly.html", "毎月6万円の貯金で貯まる額を読む"), ("case-saving-80k-monthly.html", "毎月8万円の貯金で貯まる額を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-takehome-120k-living", "file": "takehome-120k-living.md", "theme": "日常の家計", "household": "単身", "tag": "手取り12万円の内訳", "checked": "2026-12-31",
        "amount": "毎月8,000円の貯金", "condition": "家賃40,000円で一人暮らしと仮定した内訳の場合",
        "related": (("case-takehome-130k-living.html", "手取り13万円の一人暮らしの内訳を読む"), ("case-takehome-140k-living.html", "手取り14万円の一人暮らしの内訳を読む"), ("case-rent-ratio-takehome.html", "家賃は手取りの何割かの計算を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-saving-1million-three-years", "file": "saving-1million-three-years.md", "theme": "貯蓄・資産", "household": "会社員・一人暮らし", "tag": "3年で100万円", "checked": "2026-12-31",
        "amount": "毎月約27,778円", "condition": "賞与と利息を含めず3年で100万円を貯める場合",
        "related": (("case-saving-1million-yearly.html", "1年で100万円を貯金する計算を読む"), ("case-saving-3million-three-years.html", "社会人3年目で貯金300万円の計算を読む"), ("case-saving-20k-monthly.html", "毎月2万円の貯金で貯まる額を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-saving-500k-half-year", "file": "saving-500k-half-year.md", "theme": "貯蓄・資産", "household": "会社員・一人暮らし", "tag": "半年で50万円", "checked": "2026-12-31",
        "amount": "毎月約83,334円", "condition": "賞与と利息を含めず半年で50万円を貯める場合",
        "related": (("case-saving-500k-one-year.html", "1年で50万円を貯める毎月の額を読む"), ("case-saving-1million-half-year.html", "半年で100万円を貯める毎月の額を読む"), ("case-saving-80k-monthly.html", "毎月8万円の貯金で貯まる額を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-takehome-260k-living", "file": "takehome-260k-living.md", "theme": "日常の家計", "household": "単身", "tag": "手取り26万円の内訳", "checked": "2026-12-29",
        "amount": "毎月50,000円の貯金", "condition": "家賃80,000円で一人暮らしと仮定した内訳の場合",
        "related": (("case-takehome-270k-living.html", "手取り27万円の一人暮らしの内訳を読む"), ("case-takehome-280k-living.html", "手取り28万円の一人暮らしの内訳を読む"), ("case-takehome-250k-living.html", "手取り25万円の一人暮らしの内訳を読む"), ("case-rent-ratio-takehome.html", "家賃は手取りの何割かの計算を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-saving-60k-monthly", "file": "saving-60k-monthly.md", "theme": "貯蓄・資産", "household": "一人暮らし・2人暮らし", "tag": "毎月6万円の貯金", "checked": "2026-12-29",
        "amount": "毎月60,000円", "condition": "利息を含めず積み上げる場合",
        "related": (("case-saving-70k-monthly.html", "毎月7万円の貯金で貯まる額を読む"), ("case-saving-50k-monthly.html", "毎月5万円の貯金で貯まる額を読む"), ("case-saving-80k-monthly.html", "毎月8万円の貯金で貯まる額を読む"), ("case-advance-saving-how-to.html", "先取り貯金の額と移し方を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-saving-2million-two-years", "file": "saving-2million-two-years.md", "theme": "貯蓄・資産", "household": "会社員・一人暮らし", "tag": "2年で200万円", "checked": "2026-12-29",
        "amount": "毎月約83,334円", "condition": "賞与と利息を含めず2年で200万円を貯める場合",
        "related": (("case-saving-2million-one-year.html", "1年で200万円を貯める毎月の額を読む"), ("case-saving-5million-three-years.html", "3年で500万円を貯める毎月の額を読む"), ("case-saving-1million-yearly.html", "1年で100万円を貯金する計算を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-saving-5million-three-years", "file": "saving-5million-three-years.md", "theme": "貯蓄・資産", "household": "会社員・2人暮らし", "tag": "3年で500万円", "checked": "2026-12-28",
        "amount": "毎月約138,889円", "condition": "賞与と利息を含めず3年で500万円を貯める場合",
        "related": (("case-saving-2million-two-years.html", "2年で200万円を貯める毎月の額を読む"), ("case-savings-5million-years.html", "貯金500万円で暮らせる年数の計算を読む"), ("case-saving-3million-three-years.html", "社会人3年目で貯金300万円の計算を読む"), ("case-saving-100k-monthly.html", "毎月10万円の貯金で貯まる額を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-saving-40k-monthly", "file": "saving-40k-monthly.md", "theme": "貯蓄・資産", "household": "一人暮らし・2人暮らし", "tag": "毎月4万円の貯金", "checked": "2026-12-28",
        "amount": "毎月40,000円", "condition": "利息を含めず積み上げる場合",
        "related": (("case-saving-50k-monthly.html", "毎月5万円の貯金で貯まる額を読む"), ("case-saving-20k-monthly.html", "毎月2万円の貯金で貯まる額を読む"), ("case-advance-saving-how-to.html", "先取り貯金の額と移し方を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-takehome-280k-living", "file": "takehome-280k-living.md", "theme": "日常の家計", "household": "単身", "tag": "手取り28万円の内訳", "checked": "2026-12-28",
        "amount": "毎月48,000円の貯金", "condition": "家賃85,000円で一人暮らしと仮定した内訳の場合",
        "related": (("case-takehome-270k-living.html", "手取り27万円の一人暮らしの内訳を読む"), ("case-takehome-260k-living.html", "手取り26万円の一人暮らしの内訳を読む"), ("case-takehome-300k-living.html", "手取り30万円の一人暮らしの内訳を読む"), ("case-takehome-250k-living.html", "手取り25万円の一人暮らしの内訳を読む"), ("case-rent-ratio-takehome.html", "家賃は手取りの何割かの計算を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-takehome-210k-living", "file": "takehome-210k-living.md", "theme": "日常の家計", "household": "単身", "tag": "手取り21万円の内訳", "checked": "2026-12-27",
        "amount": "毎月36,000円の貯金", "condition": "家賃65,000円で車のない一人暮らしと仮定した内訳の場合",
        "related": (("case-takehome-200k-living.html", "手取り20万円の一人暮らしの内訳を読む"), ("case-takehome-220k-living.html", "手取り22万円の一人暮らしの内訳を読む"), ("case-rent-ratio-takehome.html", "家賃は手取りの何割かの計算を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-saving-300k-one-year", "file": "saving-300k-one-year.md", "theme": "貯蓄・資産", "household": "会社員・一人暮らし", "tag": "1年で30万円", "checked": "2026-12-27",
        "amount": "月25,000円", "condition": "利息を含めず12か月で30万円を貯める場合",
        "related": (("case-saving-500k-one-year.html", "1年で50万円を貯める毎月の額を読む"), ("case-saving-20k-monthly.html", "毎月2万円の貯金で貯まる額を読む"), ("case-advance-saving-how-to.html", "先取り貯金の額と移し方を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-takehome-240k-living", "file": "takehome-240k-living.md", "theme": "日常の家計", "household": "単身", "tag": "手取り24万円の内訳", "checked": "2026-12-26",
        "amount": "毎月42,000円の貯金", "condition": "家賃75,000円で車のない一人暮らしと仮定した内訳の場合",
        "related": (("case-takehome-230k-living.html", "手取り23万円の一人暮らしの内訳を読む"), ("case-takehome-250k-living.html", "手取り25万円の一人暮らしの内訳を読む"), ("case-rent-ratio-takehome.html", "家賃は手取りの何割かの計算を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-saving-1million-half-year", "file": "saving-1million-half-year.md", "theme": "貯蓄・資産", "household": "会社員", "tag": "半年で100万円", "checked": "2026-12-26",
        "amount": "月約167,000円", "condition": "賞与を使わず6か月で100万円を貯める場合",
        "related": (("case-saving-500k-half-year.html", "半年で50万円を貯める毎月の額を読む"), ("case-saving-1million-yearly.html", "1年で100万円を貯金する計算を読む"), ("case-saving-500k-one-year.html", "1年で50万円を貯める毎月の額を読む"), ("case-saving-100k-monthly.html", "毎月10万円の貯金で貯まる額を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-saving-3million-one-year", "file": "saving-3million-one-year.md", "theme": "貯蓄・資産", "household": "会社員・二人暮らし", "tag": "1年で300万円", "checked": "2026-12-26",
        "amount": "月250,000円", "condition": "賞与を使わず12か月で300万円を貯める場合",
        "related": (("case-saving-2million-one-year.html", "1年で200万円を貯める毎月の額を読む"), ("case-saving-1500k-one-year.html", "1年で150万円を貯める毎月の額を読む"), ("case-saving-100k-monthly.html", "毎月10万円の貯金で貯まる額を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-takehome-130k-living", "file": "takehome-130k-living.md", "theme": "日常の家計", "household": "単身", "tag": "手取り13万円の内訳", "checked": "2026-12-25",
        "amount": "毎月20,000円の貯金", "condition": "家賃40,000円の一人暮らしと仮定した内訳の場合",
        "related": (("case-takehome-120k-living.html", "手取り12万円の一人暮らしの内訳を読む"), ("case-takehome-140k-living.html", "手取り14万円の一人暮らしの内訳を読む"), ("case-takehome-150k-living.html", "手取り15万円の一人暮らしの内訳を読む"), ("case-rent-ratio-takehome.html", "家賃は手取りの何割かの計算を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-takehome-230k-living", "file": "takehome-230k-living.md", "theme": "日常の家計", "household": "単身", "tag": "手取り23万円の内訳", "checked": "2026-12-25",
        "amount": "毎月40,000円の貯金", "condition": "家賃70,000円で車のない一人暮らしと仮定した内訳の場合",
        "related": (("case-takehome-240k-living.html", "手取り24万円の一人暮らしの内訳を読む"), ("case-takehome-220k-living.html", "手取り22万円の一人暮らしの内訳を読む"), ("case-takehome-250k-living.html", "手取り25万円の一人暮らしの内訳を読む"), ("case-rent-ratio-takehome.html", "家賃は手取りの何割かの計算を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-saving-1500k-one-year", "file": "saving-1500k-one-year.md", "theme": "貯蓄・資産", "household": "会社員・二人暮らし", "tag": "1年で150万円", "checked": "2026-12-25",
        "amount": "月125,000円", "condition": "賞与を使わず12か月で150万円を貯める場合",
        "related": (("case-saving-3million-one-year.html", "1年で300万円を貯める毎月の額を読む"), ("case-saving-2million-one-year.html", "1年で200万円を貯める毎月の額を読む"), ("case-saving-1million-yearly.html", "1年で100万円を貯金する計算を読む"), ("case-saving-100k-monthly.html", "毎月10万円の貯金で貯まる額を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-takehome-140k-living", "file": "takehome-140k-living.md", "theme": "日常の家計", "household": "単身", "tag": "手取り14万円の内訳", "checked": "2026-12-24",
        "amount": "毎月18,000円の貯金", "condition": "家賃45,000円で車のない一人暮らしと仮定した内訳の場合",
        "related": (("case-takehome-120k-living.html", "手取り12万円の一人暮らしの内訳を読む"), ("case-takehome-130k-living.html", "手取り13万円の一人暮らしの内訳を読む"), ("case-takehome-150k-living.html", "手取り15万円の一人暮らしの内訳を読む"), ("case-takehome-160k-living.html", "手取り16万円の一人暮らしの内訳を読む"), ("case-rent-ratio-takehome.html", "家賃は手取りの何割かの計算を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-saving-80k-monthly", "file": "saving-80k-monthly.md", "theme": "貯蓄・資産", "household": "会社員", "tag": "毎月8万円の貯金", "checked": "2026-12-24",
        "amount": "5年で4,800,000円", "condition": "利息を含めず毎月8万円を貯金した場合",
        "related": (("case-saving-70k-monthly.html", "毎月7万円の貯金で貯まる額を読む"), ("case-saving-500k-half-year.html", "半年で50万円を貯める毎月の額を読む"), ("case-saving-60k-monthly.html", "毎月6万円の貯金で貯まる額を読む"), ("case-saving-50k-monthly.html", "毎月5万円の貯金で貯まる額を読む"), ("case-saving-100k-monthly.html", "毎月10万円の貯金で貯まる額を読む"), ("case-advance-saving-how-to.html", "先取り貯金の額と移し方を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-saving-500k-one-year", "file": "saving-500k-one-year.md", "theme": "貯蓄・資産", "household": "会社員・一人暮らし", "tag": "1年で50万円", "checked": "2026-12-24",
        "amount": "月約41,667円", "condition": "利息を含めず12か月で50万円を貯める場合",
        "related": (("case-saving-800k-one-year.html", "1年で80万円を貯める毎月の額を読む"), ("case-saving-500k-half-year.html", "半年で50万円を貯める毎月の額を読む"), ("case-saving-300k-one-year.html", "1年で30万円を貯める毎月の額を読む"), ("case-saving-1million-half-year.html", "半年で100万円を貯める毎月の額を読む"), ("case-saving-1million-yearly.html", "1年で100万円を貯金する計算を読む"), ("case-saving-2million-one-year.html", "1年で200万円を貯める毎月の額を読む"), ("case-saving-20k-monthly.html", "毎月2万円の貯金で貯まる額を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-takehome-190k-living", "file": "takehome-190k-living.md", "theme": "日常の家計", "household": "単身", "tag": "手取り19万円の内訳", "checked": "2026-12-23",
        "amount": "毎月24,000円の貯金", "condition": "家賃60,000円の一人暮らしと仮定した内訳の場合",
        "related": (("case-takehome-180k-living.html", "手取り18万円の一人暮らしの内訳を読む"), ("case-takehome-200k-living.html", "手取り20万円の一人暮らしの内訳を読む"), ("case-takehome-220k-living.html", "手取り22万円の一人暮らしの内訳を読む"), ("case-rent-ratio-takehome.html", "家賃は手取りの何割かの計算を読む"), ("case-fixed-cost-review.html", "固定費の確認表と見直し方を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-saving-3million-three-years", "file": "saving-3million-three-years.md", "theme": "貯蓄・資産", "household": "会社員", "tag": "3年で300万円", "checked": "2026-12-23",
        "amount": "賞与なしで月約83,334円", "condition": "利息を含めず36か月で300万円を貯める場合",
        "related": (("case-saving-1million-three-years.html", "3年で100万円を貯める毎月の額を読む"), ("case-saving-5million-three-years.html", "3年で500万円を貯める毎月の額を読む"), ("case-saving-1million-yearly.html", "1年で100万円を貯金する計算を読む"), ("case-saving-2million-one-year.html", "1年で200万円を貯める毎月の額を読む"), ("case-saving-50k-monthly.html", "毎月5万円の貯金で貯まる額を読む"), ("case-savings-10million-years.html", "貯金1000万円までの年数を読む"), ("case-saving-20k-monthly.html", "毎月2万円の貯金で貯まる額を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-saving-20k-monthly", "file": "saving-20k-monthly.md", "theme": "貯蓄・資産", "household": "一人暮らし・家族", "tag": "毎月2万円の貯金", "checked": "2026-12-23",
        "amount": "5年で1,200,000円", "condition": "利息を含めず毎月2万円を貯金した場合",
        "related": (("case-saving-1million-three-years.html", "3年で100万円を貯める毎月の額を読む"), ("case-saving-40k-monthly.html", "毎月4万円の貯金で貯まる額を読む"), ("case-saving-300k-one-year.html", "1年で30万円を貯める毎月の額を読む"), ("case-saving-500k-one-year.html", "1年で50万円を貯める毎月の額を読む"), ("case-saving-50k-monthly.html", "毎月5万円の貯金で貯まる額を読む"), ("case-monthly-30000-accumulation.html", "毎月3万円の積立の試算を読む"), ("case-tsumori-saving.html", "つもり貯金のやり方と1年の計算を読む"), ("case-advance-saving-how-to.html", "先取り貯金の額と移し方を読む"), ("case-saving-3million-three-years.html", "社会人3年目で貯金300万円の計算を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-takehome-160k-living", "file": "takehome-160k-living.md", "theme": "日常の家計", "household": "単身", "tag": "手取り16万円の内訳", "checked": "2026-12-22",
        "amount": "毎月16,000円の貯金", "condition": "家賃50,000円で車のない一人暮らしと仮定した内訳の場合",
        "related": (("case-takehome-140k-living.html", "手取り14万円の一人暮らしの内訳を読む"), ("case-takehome-170k-living.html", "手取り17万円の一人暮らしの内訳を読む"), ("case-takehome-150k-living.html", "手取り15万円の一人暮らしの内訳を読む"), ("case-takehome-180k-living.html", "手取り18万円の一人暮らしの内訳を読む"), ("case-rent-ratio-takehome.html", "家賃は手取りの何割かの計算を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-cooking-vs-eating-out", "file": "cooking-vs-eating-out.md", "theme": "日常の家計", "household": "単身", "tag": "自炊と外食", "checked": "2026-12-22",
        "amount": "月18,000円の差", "condition": "1食300円と900円を仮定し、外食を30回から0回に減らした場合",
        "related": (("case-weekly-food-budget.html", "1週間の食費の計算を読む"), ("case-food-1000yen-per-day.html", "食費を1日1000円にする計算を読む"), ("case-food-cost-saving.html", "食費を下げる回数別の計算を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-homecoming-cost", "file": "homecoming-cost.md", "theme": "日常の家計", "household": "一人暮らし", "tag": "帰省費用", "checked": "2026-12-22",
        "amount": "年2回で86,000円", "condition": "往復の交通費を30,000円と仮定した場合",
        "related": (("case-special-expense-annual.html", "特別費の年間予算と月割りの計算を読む"), ("case-short-before-payday.html", "給料日までお金がないときの予算の出し方を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-saving-100k-monthly", "file": "saving-100k-monthly.md", "theme": "貯蓄・資産", "household": "一人暮らし・実家暮らし", "tag": "毎月10万円の貯金", "checked": "2026-12-21",
        "amount": "5年で6,000,000円", "condition": "利息を含めず毎月10万円を貯金した場合",
        "related": (("case-saving-5million-three-years.html", "3年で500万円を貯める毎月の額を読む"), ("case-saving-1million-half-year.html", "半年で100万円を貯める毎月の額を読む"), ("case-saving-3million-one-year.html", "1年で300万円を貯める毎月の額を読む"), ("case-saving-1500k-one-year.html", "1年で150万円を貯める毎月の額を読む"), ("case-saving-80k-monthly.html", "毎月8万円の貯金で貯まる額を読む"), ("case-saving-50k-monthly.html", "毎月5万円の貯金で貯まる額を読む"), ("case-saving-2million-one-year.html", "1年で200万円を貯める毎月の額を読む"), ("case-saving-1million-yearly.html", "1年で100万円を貯金する計算を読む"), ("case-takehome-170k-living.html", "手取り17万円の一人暮らしの内訳を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-takehome-170k-living", "file": "takehome-170k-living.md", "theme": "日常の家計", "household": "一人暮らし", "tag": "手取り17万円", "checked": "2026-12-21",
        "amount": "家賃50,000円で年240,000円の貯金", "condition": "手取り月17万円の計算例の場合",
        "related": (("case-takehome-160k-living.html", "手取り16万円の一人暮らしの内訳を読む"), ("case-takehome-180k-living.html", "手取り18万円の一人暮らしの内訳を読む"), ("case-takehome-150k-living.html", "手取り15万円の一人暮らしの内訳を読む"), ("case-weekly-food-budget.html", "1週間の食費の計算を読む"), ("case-saving-100k-monthly.html", "毎月10万円の貯金で貯まる額を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-weekly-food-budget", "file": "weekly-food-budget.md", "theme": "日常の家計", "household": "一人暮らし", "tag": "1週間の食費", "checked": "2026-12-21",
        "amount": "月30,000円は週7,000円", "condition": "月の食費を30日で割って7日分にする場合",
        "related": (("case-cooking-vs-eating-out.html", "自炊と外食の費用の比較を読む"), ("case-food-1000yen-per-day.html", "食費を1日1000円にする計算を読む"), ("case-food-cost-saving.html", "食費を下げる回数別の計算を読む"), ("case-household-book-how-to.html", "家計簿のつけ方と6つの費目を読む"), ("case-takehome-170k-living.html", "手取り17万円の一人暮らしの内訳を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-saving-50k-monthly", "file": "saving-50k-monthly.md", "theme": "貯蓄・資産", "household": "一人暮らし・2人暮らし", "tag": "毎月5万円の貯金", "checked": "2026-12-20",
        "amount": "5年で3,000,000円", "condition": "利息を含めず毎月5万円を貯金した場合",
        "related": (("case-saving-60k-monthly.html", "毎月6万円の貯金で貯まる額を読む"), ("case-saving-40k-monthly.html", "毎月4万円の貯金で貯まる額を読む"), ("case-saving-80k-monthly.html", "毎月8万円の貯金で貯まる額を読む"), ("case-saving-20k-monthly.html", "毎月2万円の貯金で貯まる額を読む"), ("case-saving-3million-three-years.html", "社会人3年目で貯金300万円の計算を読む"), ("case-saving-100k-monthly.html", "毎月10万円の貯金で貯まる額を読む"), ("case-saving-2million-one-year.html", "1年で200万円を貯める毎月の額を読む"), ("case-saving-1million-yearly.html", "1年で100万円を貯金する計算を読む"), ("case-savings-10million-years.html", "貯金1000万円までの年数を読む"), ("case-advance-saving-how-to.html", "先取り貯金の額と移し方を読む"), ("case-bonus-saving-ratio.html", "ボーナスの貯金割合の決め方を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-short-before-payday", "file": "short-before-payday.md", "theme": "日常の家計", "household": "一人暮らし・家族", "tag": "給料日までの予算", "checked": "2026-12-20",
        "amount": "残り20,000円であと10日なら1日2,000円", "condition": "支払い分を引いた残りを日数で割る場合",
        "related": (("case-homecoming-cost.html", "帰省費用の月割りの計算を読む"), ("case-emergency-fund-amount.html", "生活防衛資金の必要額の計算を読む"), ("case-envelope-budget-how-to.html", "袋分け家計簿のやり方を読む"), ("case-food-1000yen-per-day.html", "食費を1日1000円にする計算を読む"), ("case-household-book-how-to.html", "家計簿のつけ方と6つの費目を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-saving-2million-one-year", "file": "saving-2million-one-year.md", "theme": "貯蓄・資産", "household": "一人暮らし・2人暮らし", "tag": "1年で200万円", "checked": "2026-12-20",
        "amount": "賞与なしで月約166,667円", "condition": "利息を含めず12か月で200万円を貯める場合",
        "related": (("case-saving-2million-two-years.html", "2年で200万円を貯める毎月の額を読む"), ("case-saving-3million-one-year.html", "1年で300万円を貯める毎月の額を読む"), ("case-saving-1500k-one-year.html", "1年で150万円を貯める毎月の額を読む"), ("case-saving-500k-one-year.html", "1年で50万円を貯める毎月の額を読む"), ("case-saving-3million-three-years.html", "社会人3年目で貯金300万円の計算を読む"), ("case-saving-100k-monthly.html", "毎月10万円の貯金で貯まる額を読む"), ("case-saving-50k-monthly.html", "毎月5万円の貯金で貯まる額を読む"), ("case-saving-1million-yearly.html", "1年で100万円を貯金する計算を読む"), ("case-savings-5million-years.html", "貯金500万円で暮らせる期間を読む"), ("case-fixed-cost-review.html", "固定費の確認表と見直し方を読む"), ("case-bonus-saving-ratio.html", "ボーナスの貯金割合の決め方を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-food-1000yen-per-day", "file": "food-1000yen-per-day.md", "theme": "日常の家計", "household": "一人暮らし・家族", "tag": "食費1日1000円", "checked": "2026-12-19",
        "amount": "30日で30,000円", "condition": "1人分の食費を1日1,000円とした場合",
        "related": (("case-cooking-vs-eating-out.html", "自炊と外食の費用の比較を読む"), ("case-weekly-food-budget.html", "1週間の食費の計算を読む"), ("case-short-before-payday.html", "給料日までお金がないときの予算の出し方を読む"), ("case-takehome-220k-living.html", "手取り22万円の一人暮らしの内訳を読む"), ("case-food-cost-saving.html", "食費を下げる回数別の計算を読む"), ("case-household-book-how-to.html", "家計簿のつけ方と6つの費目を読む"), ("case-single-living-saving.html", "一人暮らしの手元残高を増やす手順を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-takehome-220k-living", "file": "takehome-220k-living.md", "theme": "日常の家計", "household": "単身", "tag": "手取り22万円の内訳", "checked": "2026-12-19",
        "amount": "毎月25,000円の貯金", "condition": "家賃66,000円の一人暮らしと仮定した内訳の場合",
        "related": (("case-takehome-210k-living.html", "手取り21万円の一人暮らしの内訳を読む"), ("case-takehome-230k-living.html", "手取り23万円の一人暮らしの内訳を読む"), ("case-takehome-190k-living.html", "手取り19万円の一人暮らしの内訳を読む"), ("case-food-1000yen-per-day.html", "食費を1日1000円にする計算を読む"), ("case-takehome-200k-living.html", "手取り20万円の一人暮らしの内訳を読む"), ("case-takehome-250k-living.html", "手取り25万円の一人暮らしの内訳を読む"), ("case-rent-ratio-takehome.html", "家賃は手取りの何割かの計算を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-savings-5million-years", "file": "savings-5million-years.md", "theme": "貯蓄・資産", "household": "一人暮らし・家族", "tag": "貯金の取り崩し", "checked": "2026-12-19",
        "amount": "月15万円の支出で約2年9か月", "condition": "収入と利息がなく、500万円を全部使うと仮定した場合",
        "related": (("case-saving-5million-three-years.html", "3年で500万円を貯める毎月の額を読む"), ("case-saving-2million-one-year.html", "1年で200万円を貯める毎月の額を読む"), ("case-savings-30million-years.html", "貯金3000万円で暮らせる年数を読む"), ("case-emergency-fund-amount.html", "生活防衛資金の必要額の計算を読む"), ("case-fixed-cost-review.html", "固定費の確認表と見直し方を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-subscription-review", "file": "subscription-review.md", "theme": "日常の家計", "household": "一人暮らし・家族", "tag": "サブスクの見直し", "checked": "2026-12-18",
        "amount": "3件やめると年111,360円の差", "condition": "例の7件のうち使っていない3件をやめると仮定した場合",
        "related": (("case-fixed-cost-review.html", "固定費の確認表と見直し方を読む"), ("case-special-expense-annual.html", "特別費の年間予算と月割りの計算を読む"), ("case-household-book-how-to.html", "家計簿のつけ方と6つの費目を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-allowance-ratio-takehome", "file": "allowance-ratio-takehome.md", "theme": "日常の家計", "household": "2人暮らし・家族", "tag": "お小遣いの割合", "checked": "2026-12-18",
        "amount": "手取り30万円の1割なら30,000円", "condition": "1人分の割合を手取りに掛けた場合",
        "related": (("case-two-person-living-cost.html", "二人暮らしの生活費の内訳を読む"), ("case-cohabitation-cost-split.html", "同棲の生活費の分け方を読む"), ("case-special-expense-annual.html", "特別費の年間予算と月割りの計算を読む"), ("case-envelope-budget-how-to.html", "袋分け家計簿のやり方を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-special-expense-annual", "file": "special-expense-annual.md", "theme": "日常の家計", "household": "一人暮らし・家族", "tag": "特別費", "checked": "2026-12-18",
        "amount": "月35,834円の積立", "condition": "年430,000円の特別費を12か月で分けると仮定した場合",
        "related": (("case-homecoming-cost.html", "帰省費用の月割りの計算を読む"), ("case-emergency-fund-amount.html", "生活防衛資金の必要額の計算を読む"), ("case-subscription-review.html", "サブスクの見直しの計算を読む"), ("case-allowance-ratio-takehome.html", "お小遣いは手取りの何割かの計算を読む"), ("case-household-book-how-to.html", "家計簿のつけ方と6つの費目を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-takehome-300k-living", "file": "takehome-300k-living.md", "theme": "日常の家計", "household": "単身", "tag": "手取り30万円の内訳", "checked": "2026-12-17",
        "amount": "毎月64,000円の貯金", "condition": "家賃85,000円で車のない一人暮らしと仮定した内訳の場合",
        "related": (("case-takehome-280k-living.html", "手取り28万円の一人暮らしの内訳を読む"), ("case-takehome-250k-living.html", "手取り25万円の一人暮らしの内訳を読む"), ("case-rent-ratio-takehome.html", "家賃は手取りの何割かの計算を読む"), ("case-moving-cost-saving.html", "引っ越し費用を抑える計算手順を読む"), ("case-fixed-cost-review.html", "固定費の確認表と見直し方を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-takehome-180k-living", "file": "takehome-180k-living.md", "theme": "日常の家計", "household": "単身", "tag": "手取り18万円の内訳", "checked": "2026-12-17",
        "amount": "毎月25,000円の貯金", "condition": "家賃55,000円で車のない一人暮らしと仮定した内訳の場合",
        "related": (("case-takehome-190k-living.html", "手取り19万円の一人暮らしの内訳を読む"), ("case-takehome-160k-living.html", "手取り16万円の一人暮らしの内訳を読む"), ("case-takehome-170k-living.html", "手取り17万円の一人暮らしの内訳を読む"), ("case-takehome-150k-living.html", "手取り15万円の一人暮らしの内訳を読む"), ("case-takehome-200k-living.html", "手取り20万円の一人暮らしの内訳を読む"), ("case-rent-ratio-takehome.html", "家賃は手取りの何割かの計算を読む"), ("case-single-living-saving.html", "一人暮らしの手元残高を増やす手順を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-savings-10million-years", "file": "savings-10million-years.md", "theme": "貯蓄・資産", "household": "一人暮らし・家族", "tag": "貯金1000万円までの年数", "checked": "2026-12-17",
        "amount": "月5万円なら16年8か月", "condition": "利息を考えず、ゼロから毎月月末に積み立てた場合",
        "related": (("case-saving-3million-three-years.html", "社会人3年目で貯金300万円の計算を読む"), ("case-saving-50k-monthly.html", "毎月5万円の貯金で貯まる額を読む"), ("case-savings-30million-years.html", "貯金3000万円で暮らせる年数を読む"), ("case-monthly-30000-accumulation.html", "毎月3万円の積立の試算を読む"), ("case-saving-1million-yearly.html", "1年で100万円を貯金する計算を読む"), ("case-emergency-fund-amount.html", "生活防衛資金の必要額の計算を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-tsumori-saving", "file": "tsumori-saving.md", "theme": "貯蓄・資産", "household": "一人暮らし・家族", "tag": "つもり貯金", "checked": "2026-12-16",
        "amount": "4つの例で12か月204,000円", "condition": "差額の月17,000円を毎月そのまま移せた場合",
        "related": (("case-saving-20k-monthly.html", "毎月2万円の貯金で貯まる額を読む"), ("case-365day-saving.html", "365日貯金の合計と月ごとの額を読む"), ("case-coin500-saving.html", "500円玉貯金の合計と重さを読む"), ("case-advance-saving-how-to.html", "先取り貯金の額と移し方を読む"), ("case-household-book-how-to.html", "家計簿のつけ方と6つの費目を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-takehome-250k-living", "file": "takehome-250k-living.md", "theme": "日常の家計", "household": "単身", "tag": "手取り25万円の内訳", "checked": "2026-12-16",
        "amount": "毎月35,000円の貯金", "condition": "家賃75,000円で車のない一人暮らしと仮定した内訳の場合",
        "related": (("case-takehome-260k-living.html", "手取り26万円の一人暮らしの内訳を読む"), ("case-takehome-280k-living.html", "手取り28万円の一人暮らしの内訳を読む"), ("case-takehome-240k-living.html", "手取り24万円の一人暮らしの内訳を読む"), ("case-takehome-230k-living.html", "手取り23万円の一人暮らしの内訳を読む"), ("case-takehome-220k-living.html", "手取り22万円の一人暮らしの内訳を読む"), ("case-takehome-300k-living.html", "手取り30万円の一人暮らしの内訳を読む"), ("case-takehome-200k-living.html", "手取り20万円の一人暮らしの内訳を読む"), ("case-takehome-150k-living.html", "手取り15万円の一人暮らしの内訳を読む"), ("case-rent-ratio-takehome.html", "家賃は手取りの何割かの計算を読む"), ("case-fixed-cost-review.html", "固定費の確認表と見直し方を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-two-person-living-cost", "file": "two-person-living-cost.md", "theme": "日常の家計", "household": "2人暮らし", "tag": "二人暮らしの内訳", "checked": "2026-12-16",
        "amount": "家賃込みで月285,000円", "condition": "家賃110,000円の賃貸で車のない二人暮らしと仮定した内訳の場合",
        "related": (("case-allowance-ratio-takehome.html", "お小遣いは手取りの何割かの計算を読む"), ("case-cohabitation-cost-split.html", "同棲の生活費の分け方を読む"), ("case-rent-ratio-takehome.html", "家賃は手取りの何割かの計算を読む"), ("case-household-book-how-to.html", "家計簿のつけ方と6つの費目を読む"), ("case-emergency-fund-amount.html", "生活防衛資金の必要額の計算を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-rent-ratio-takehome", "file": "rent-ratio-takehome.md", "theme": "日常の家計", "household": "一人暮らし・2人暮らし", "tag": "家賃の割合", "checked": "2026-12-15",
        "amount": "残したい貯金30,000円なら家賃60,000円", "condition": "手取り20万円で家賃以外の支出が110,000円と仮定した場合",
        "related": (("case-takehome-270k-living.html", "手取り27万円の一人暮らしの内訳を読む"), ("case-takehome-120k-living.html", "手取り12万円の一人暮らしの内訳を読む"), ("case-takehome-260k-living.html", "手取り26万円の一人暮らしの内訳を読む"), ("case-takehome-280k-living.html", "手取り28万円の一人暮らしの内訳を読む"), ("case-takehome-210k-living.html", "手取り21万円の一人暮らしの内訳を読む"), ("case-takehome-240k-living.html", "手取り24万円の一人暮らしの内訳を読む"), ("case-takehome-230k-living.html", "手取り23万円の一人暮らしの内訳を読む"), ("case-takehome-130k-living.html", "手取り13万円の一人暮らしの内訳を読む"), ("case-takehome-140k-living.html", "手取り14万円の一人暮らしの内訳を読む"), ("case-takehome-190k-living.html", "手取り19万円の一人暮らしの内訳を読む"), ("case-takehome-220k-living.html", "手取り22万円の一人暮らしの内訳を読む"), ("case-takehome-180k-living.html", "手取り18万円の一人暮らしの内訳を読む"), ("case-takehome-300k-living.html", "手取り30万円の一人暮らしの内訳を読む"), ("case-takehome-250k-living.html", "手取り25万円の一人暮らしの内訳を読む"), ("case-two-person-living-cost.html", "二人暮らしの生活費の内訳を読む"), ("case-takehome-200k-living.html", "手取り20万円の一人暮らしの内訳を読む"), ("case-takehome-150k-living.html", "手取り15万円の一人暮らしの内訳を読む"), ("case-moving-cost-saving.html", "引っ越し費用を抑える計算手順を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-envelope-budget-how-to", "file": "envelope-budget-how-to.md", "theme": "日常の家計", "household": "一人暮らし・家族", "tag": "袋分け家計簿", "checked": "2026-12-15",
        "amount": "袋に分けるのは月87,000円", "condition": "手取り月200,000円の家計を仮定した場合",
        "related": (("case-short-before-payday.html", "給料日までお金がないときの予算の出し方を読む"), ("case-special-expense-annual.html", "特別費の年間予算と月割りの計算を読む"), ("case-household-book-how-to.html", "家計簿のつけ方と6つの費目を読む"), ("case-advance-saving-how-to.html", "先取り貯金の額と移し方を読む"), ("case-takehome-200k-living.html", "手取り20万円の一人暮らしの内訳を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-saving-without-bonus", "file": "saving-without-bonus.md", "theme": "貯蓄・資産", "household": "会社員", "tag": "ボーナスなしの貯金", "checked": "2026-12-15",
        "amount": "毎月30,000円で1年360,000円", "condition": "賞与がなく、利息を含めず積み立てる場合",
        "related": (("case-bonus-saving-ratio.html", "ボーナスの貯金割合の決め方を読む"), ("case-saving-1million-yearly.html", "1年で100万円を貯金する計算を読む"), ("case-emergency-fund-amount.html", "生活防衛資金の必要額の計算を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-cohabitation-cost-split", "file": "cohabitation-cost-split.md", "theme": "日常の家計", "household": "2人暮らし", "tag": "同棲の生活費", "checked": "2026-12-14",
        "amount": "折半と手取りの比で月15,000円の差", "condition": "手取り28万円と20万円の2人が月18万円を分ける場合",
        "related": (("case-allowance-ratio-takehome.html", "お小遣いは手取りの何割かの計算を読む"), ("case-two-person-living-cost.html", "二人暮らしの生活費の内訳を読む"), ("case-fixed-cost-review.html", "固定費の確認表と見直し方を読む"), ("case-moving-cost-saving.html", "引っ越し費用を抑える計算手順を読む"), ("case-household-book-how-to.html", "家計簿のつけ方と6つの費目を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-takehome-150k-living", "file": "takehome-150k-living.md", "theme": "日常の家計", "household": "単身", "tag": "手取り15万円の内訳", "checked": "2026-12-14",
        "amount": "毎月10,000円の貯金", "condition": "家賃50,000円の一人暮らしと仮定した内訳の場合",
        "related": (("case-takehome-130k-living.html", "手取り13万円の一人暮らしの内訳を読む"), ("case-takehome-140k-living.html", "手取り14万円の一人暮らしの内訳を読む"), ("case-takehome-160k-living.html", "手取り16万円の一人暮らしの内訳を読む"), ("case-takehome-170k-living.html", "手取り17万円の一人暮らしの内訳を読む"), ("case-takehome-180k-living.html", "手取り18万円の一人暮らしの内訳を読む"), ("case-takehome-250k-living.html", "手取り25万円の一人暮らしの内訳を読む"), ("case-rent-ratio-takehome.html", "家賃は手取りの何割かの計算を読む"), ("case-takehome-200k-living.html", "手取り20万円の一人暮らしの内訳を読む"), ("case-single-living-saving.html", "一人暮らしの手元残高を増やす手順を読む"), ("case-first-living.html", "初めての一人暮らしの初期費用を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-coin500-saving", "file": "coin500-saving.md", "theme": "貯蓄・資産", "household": "一人暮らし・家族", "tag": "500円玉貯金", "checked": "2026-12-14",
        "amount": "1日1枚で年182,500円", "condition": "500円玉を1日1枚ずつ入れた場合",
        "related": (("case-tsumori-saving.html", "つもり貯金のやり方と1年の計算を読む"), ("case-365day-saving.html", "365日貯金の合計と月ごとの額を読む"), ("case-advance-saving-how-to.html", "先取り貯金の額と移し方を読む"), ("case-household-book-how-to.html", "家計簿のつけ方と6つの費目を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-advance-saving-how-to", "file": "advance-saving-how-to.md", "theme": "貯蓄・資産", "household": "会社員", "tag": "先取り貯金", "checked": "2026-12-13",
        "amount": "毎月30,000円の先取り", "condition": "手取り月250,000円の家計を仮定した場合",
        "related": (("case-saving-60k-monthly.html", "毎月6万円の貯金で貯まる額を読む"), ("case-saving-40k-monthly.html", "毎月4万円の貯金で貯まる額を読む"), ("case-saving-80k-monthly.html", "毎月8万円の貯金で貯まる額を読む"), ("case-saving-20k-monthly.html", "毎月2万円の貯金で貯まる額を読む"), ("case-saving-50k-monthly.html", "毎月5万円の貯金で貯まる額を読む"), ("case-tsumori-saving.html", "つもり貯金のやり方と1年の計算を読む"), ("case-envelope-budget-how-to.html", "袋分け家計簿のやり方を読む"), ("case-coin500-saving.html", "500円玉貯金の合計と重さを読む"), ("case-emergency-fund-amount.html", "生活防衛資金の必要額の計算を読む"), ("case-saving-1million-yearly.html", "1年で100万円を貯金する計算を読む"), ("case-household-book-how-to.html", "家計簿のつけ方と6つの費目を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-emergency-fund-amount", "file": "emergency-fund-amount.md", "theme": "貯蓄・資産", "household": "一人暮らし・家族", "tag": "生活防衛資金", "checked": "2026-12-13",
        "amount": "一人暮らしの6か月分は900,000円", "condition": "毎月どうしても払う額が150,000円と仮定した場合",
        "related": (("case-short-before-payday.html", "給料日までお金がないときの予算の出し方を読む"), ("case-savings-5million-years.html", "貯金500万円で暮らせる期間を読む"), ("case-special-expense-annual.html", "特別費の年間予算と月割りの計算を読む"), ("case-savings-10million-years.html", "貯金1000万円までの年数を読む"), ("case-two-person-living-cost.html", "二人暮らしの生活費の内訳を読む"), ("case-saving-without-bonus.html", "ボーナスなしの貯金の計算を読む"), ("case-advance-saving-how-to.html", "先取り貯金の額と移し方を読む"), ("case-fixed-cost-review.html", "固定費の確認表と見直し方を読む"), ("case-deposit-types.html", "定期預金と普通預金の違いを読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-365day-saving", "file": "365day-saving.md", "theme": "貯蓄・資産", "household": "一人暮らし・家族", "tag": "365日貯金", "checked": "2026-12-13",
        "amount": "365日で合計66,795円", "condition": "1日目の1円から1円ずつ増やした場合",
        "related": (("case-tsumori-saving.html", "つもり貯金のやり方と1年の計算を読む"), ("case-coin500-saving.html", "500円玉貯金の合計と重さを読む"), ("case-advance-saving-how-to.html", "先取り貯金の額と移し方を読む"), ("case-monthly-30000-accumulation.html", "毎月3万円の積立の試算を読む"), ("case-household-book-how-to.html", "家計簿のつけ方と6つの費目を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-bonus-saving-ratio", "file": "bonus-saving-ratio.md", "theme": "貯蓄・資産", "household": "会社員", "tag": "ボーナスの貯金", "checked": "2026-12-12",
        "amount": "5割の貯金で200,000円", "condition": "ボーナスの手取りが400,000円と仮定した場合",
        "related": (("case-saving-50k-monthly.html", "毎月5万円の貯金で貯まる額を読む"), ("case-saving-2million-one-year.html", "1年で200万円を貯める毎月の額を読む"), ("case-special-expense-annual.html", "特別費の年間予算と月割りの計算を読む"), ("case-saving-without-bonus.html", "ボーナスなしの貯金の計算を読む"), ("case-saving-1million-yearly.html", "1年で100万円を貯金する計算を読む"), ("case-household-book-how-to.html", "家計簿のつけ方と6つの費目を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-takehome-200k-living", "file": "takehome-200k-living.md", "theme": "日常の家計", "household": "単身", "tag": "手取り20万円の内訳", "checked": "2026-12-12",
        "amount": "毎月25,000円の貯金", "condition": "家賃65,000円の一人暮らしと仮定した内訳の場合",
        "related": (("case-takehome-210k-living.html", "手取り21万円の一人暮らしの内訳を読む"), ("case-takehome-190k-living.html", "手取り19万円の一人暮らしの内訳を読む"), ("case-takehome-220k-living.html", "手取り22万円の一人暮らしの内訳を読む"), ("case-takehome-180k-living.html", "手取り18万円の一人暮らしの内訳を読む"), ("case-takehome-250k-living.html", "手取り25万円の一人暮らしの内訳を読む"), ("case-rent-ratio-takehome.html", "家賃は手取りの何割かの計算を読む"), ("case-envelope-budget-how-to.html", "袋分け家計簿のやり方を読む"), ("case-takehome-150k-living.html", "手取り15万円の一人暮らしの内訳を読む"), ("case-single-living-saving.html", "一人暮らしの手元残高を増やす手順を読む"), ("case-first-living.html", "初めての一人暮らしの初期費用を読む"), ("case-household-book-how-to.html", "家計簿のつけ方と6つの費目を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-household-book-how-to", "file": "household-book-how-to.md", "theme": "日常の家計", "household": "会社員", "tag": "家計簿のつけ方", "checked": "2026-12-12",
        "amount": "1週間の目安は約23,000円", "condition": "固定費以外の支出が月100,000円と仮定した場合",
        "related": (("case-weekly-food-budget.html", "1週間の食費の計算を読む"), ("case-short-before-payday.html", "給料日までお金がないときの予算の出し方を読む"), ("case-food-1000yen-per-day.html", "食費を1日1000円にする計算を読む"), ("case-allowance-ratio-takehome.html", "お小遣いは手取りの何割かの計算を読む"), ("case-subscription-review.html", "サブスクの見直しの計算を読む"), ("case-tsumori-saving.html", "つもり貯金のやり方と1年の計算を読む"), ("case-two-person-living-cost.html", "二人暮らしの生活費の内訳を読む"), ("case-envelope-budget-how-to.html", "袋分け家計簿のやり方を読む"), ("case-cohabitation-cost-split.html", "同棲の生活費の分け方を読む"), ("case-takehome-200k-living.html", "手取り20万円の一人暮らしの内訳を読む"), ("case-bonus-saving-ratio.html", "ボーナスの貯金割合の決め方を読む"), ("case-fixed-cost-review.html", "固定費の確認表と見直し方を読む"), ("case-advance-saving-how-to.html", "先取り貯金の額と移し方を読む"), ("case-365day-saving.html", "365日貯金の合計と月ごとの額を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-savings-30million-years", "file": "savings-30million-years.md", "theme": "老後のお金", "household": "独身・ご夫婦", "tag": "貯金の取り崩し", "checked": "2026-12-11",
        "amount": "月20万円の取り崩しで12年6か月", "condition": "3,000万円を、利息と物価の変化を含めず取り崩す場合",
        "related": (("case-savings-5million-years.html", "貯金500万円で暮らせる期間を読む"), ("case-savings-10million-years.html", "貯金1000万円までの年数を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる"), ("case-retirement-30million.html", "老後の3000万円は足りるかを読む"), ("case-monthly-30000-accumulation.html", "毎月3万円の積立の試算を読む")),
    },
    {
        "slug": "case-fixed-cost-review", "file": "fixed-cost-review.md", "theme": "日常の家計", "household": "2人暮らし", "tag": "固定費の見直し", "checked": "2026-12-11",
        "amount": "年216,000円の差", "condition": "2人暮らしの固定費4項目を見直すと仮定した場合",
        "related": (("case-takehome-190k-living.html", "手取り19万円の一人暮らしの内訳を読む"), ("case-saving-2million-one-year.html", "1年で200万円を貯める毎月の額を読む"), ("case-savings-5million-years.html", "貯金500万円で暮らせる期間を読む"), ("case-subscription-review.html", "サブスクの見直しの計算を読む"), ("case-takehome-300k-living.html", "手取り30万円の一人暮らしの内訳を読む"), ("case-takehome-250k-living.html", "手取り25万円の一人暮らしの内訳を読む"), ("case-cohabitation-cost-split.html", "同棲の生活費の分け方を読む"), ("case-emergency-fund-amount.html", "生活防衛資金の必要額の計算を読む"), ("case-household-book-how-to.html", "家計簿のつけ方と6つの費目を読む"), ("case-single-living-saving.html", "一人暮らしの手元残高を増やす手順を読む"), ("case-family4-saving.html", "4人家族の節約の順番を読む"), ("case-saving-1million-yearly.html", "1年で100万円を貯金する計算を読む")),
    },
    {
        "slug": "case-monthly-30000-accumulation", "file": "monthly-30000-accumulation.md", "theme": "貯蓄・資産", "household": "会社員", "tag": "積立の試算", "checked": "2026-12-11",
        "amount": "10年で元本360万円", "condition": "毎月末に3万円を積み立てた場合",
        "related": (("case-saving-20k-monthly.html", "毎月2万円の貯金で貯まる額を読む"), ("case-savings-10million-years.html", "貯金1000万円までの年数を読む"), ("case-365day-saving.html", "365日貯金の合計と月ごとの額を読む"), ("case-saving-1million-yearly.html", "1年で100万円を貯金する計算を読む"), ("case-savings-30million-years.html", "貯金3000万円で暮らせる年数を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-side-job-employer-notice", "file": "side-job-employer-notice.md", "theme": "副業・収入", "household": "会社員", "tag": "副業と勤務先", "checked": "2026-12-10",
        "amount": "年20万円以下でも住民税は申告", "condition": "会社員が副業を始める前に確認する場合",
        "related": (("case-side-job-tax-return.html", "副業の確定申告はいくらからかを読む"), ("case-hobby-side-income.html", "趣味の費用を副業で用意する計算を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-saving-1million-yearly", "file": "saving-1million-yearly.md", "theme": "貯蓄・資産", "household": "会社員", "tag": "1年の貯金計画", "checked": "2026-12-10",
        "amount": "月83,334円", "condition": "ボーナスを使わず1年で100万円を貯める場合",
        "related": (("case-saving-800k-one-year.html", "1年で80万円を貯める毎月の額を読む"), ("case-saving-1million-three-years.html", "3年で100万円を貯める毎月の額を読む"), ("case-saving-2million-two-years.html", "2年で200万円を貯める毎月の額を読む"), ("case-saving-1million-half-year.html", "半年で100万円を貯める毎月の額を読む"), ("case-saving-1500k-one-year.html", "1年で150万円を貯める毎月の額を読む"), ("case-saving-500k-one-year.html", "1年で50万円を貯める毎月の額を読む"), ("case-saving-3million-three-years.html", "社会人3年目で貯金300万円の計算を読む"), ("case-saving-100k-monthly.html", "毎月10万円の貯金で貯まる額を読む"), ("case-saving-50k-monthly.html", "毎月5万円の貯金で貯まる額を読む"), ("case-saving-2million-one-year.html", "1年で200万円を貯める毎月の額を読む"), ("case-savings-10million-years.html", "貯金1000万円までの年数を読む"), ("case-saving-without-bonus.html", "ボーナスなしの貯金の計算を読む"), ("case-advance-saving-how-to.html", "先取り貯金の額と移し方を読む"), ("case-bonus-saving-ratio.html", "ボーナスの貯金割合の決め方を読む"), ("case-monthly-30000-accumulation.html", "毎月3万円の積立の試算を読む"), ("case-fixed-cost-review.html", "固定費の確認表と見直し方を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-moving-cost-saving", "file": "moving-cost-saving.md", "theme": "仕事・転居", "household": "一人暮らし・夫婦", "tag": "引っ越しの費用", "checked": "2026-12-10",
        "amount": "二重家賃は10日で約26,667円", "condition": "家賃8万円を1か月30日で日割りする仮定の場合",
        "related": (("case-takehome-300k-living.html", "手取り30万円の一人暮らしの内訳を読む"), ("case-rent-ratio-takehome.html", "家賃は手取りの何割かの計算を読む"), ("case-cohabitation-cost-split.html", "同棲の生活費の分け方を読む"), ("case-first-living.html", "初めての一人暮らしの初期費用を読む"), ("case-single-living-saving.html", "一人暮らしの手元残高を増やす手順を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-family4-saving", "file": "family4-saving.md", "theme": "日常の家計", "household": "4人家族", "tag": "4人家族の節約", "checked": "2026-12-09",
        "amount": "残りは月35,000円", "condition": "手取り月40万円のモデルケースで5項目を見直した場合",
        "related": (("case-food-cost-saving.html", "食費を下げる回数別の計算を読む"), ("case-fixed-cost-review.html", "固定費の確認表と見直し方を読む"), ("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる")),
    },
    {
        "slug": "case-food-cost-saving", "file": "food-cost-saving.md", "theme": "日常の家計", "household": "1人分の食費", "tag": "食費の節約", "checked": "2026-12-09",
        "amount": "月5,400円の差", "condition": "1か月90食のモデルで回数を変えた場合",
        "related": (("case-cooking-vs-eating-out.html", "自炊と外食の費用の比較を読む"), ("case-weekly-food-budget.html", "1週間の食費の計算を読む"), ("case-food-1000yen-per-day.html", "食費を1日1000円にする計算を読む"), ("case-family4-saving.html", "4人家族の節約の順番を読む"), ("case-single-living-saving.html", "一人暮らしの手元残高を増やす手順を読む"), ("basics-household.html", "年に数回の支出を家計に入れる")),
    },
    {
        "slug": "case-single-living-saving", "file": "single-living-saving.md", "theme": "日常の家計", "household": "単身", "tag": "一人暮らしの節約", "checked": "2026-12-09",
        "amount": "月11,500円の差", "condition": "手取り月20万円の仮定で4項目を見直した場合",
        "related": (("case-food-1000yen-per-day.html", "食費を1日1000円にする計算を読む"), ("case-subscription-review.html", "サブスクの見直しの計算を読む"), ("case-takehome-180k-living.html", "手取り18万円の一人暮らしの内訳を読む"), ("case-takehome-150k-living.html", "手取り15万円の一人暮らしの内訳を読む"), ("case-takehome-200k-living.html", "手取り20万円の一人暮らしの内訳を読む"), ("case-fixed-cost-review.html", "固定費の確認表と見直し方を読む"), ("case-food-cost-saving.html", "食費を下げる回数別の計算を読む"), ("case-moving-cost-saving.html", "引っ越し費用を抑える計算手順を読む")),
    },
    {
        "slug": "case-household-check-50s", "file": "household-check-50s.md", "theme": "家計の診断", "household": "50代の世帯", "tag": "50代・家計診断",
        "amount": "60歳までの10年で6,720,000円", "condition": "教育費が4年後に終わり、収入とほかの支出が変わらないと仮定したモデルケースの場合",
        "related": (("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる"), ("case-retirement-30million.html", "老後の3000万円は足りるかを読む"),
                    ("case-hobby-cost-compare.html", "趣味の年間支出の比べ方を読む")),
    },
    {
        "slug": "case-retirement-30million", "file": "retirement-30million.md", "theme": "老後のお金", "household": "独身・ご夫婦", "tag": "老後資金の計算",
        "amount": "月の不足10万円なら25年", "condition": "3,000万円を、運用の利益と物価の変化を含めず取り崩す場合",
        "related": (("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる"), ("case-household-check-50s.html", "50代の家計診断を読む"),
                    ("tools.html#annual", "年ごとの積立計画を作る"),
                    ("case-savings-30million-years.html", "貯金3000万円で暮らせる年数を読む")),
    },
    {
        "slug": "case-hobby-cost-compare", "file": "hobby-cost-compare.md", "theme": "日常の家計", "household": "会社員", "tag": "趣味の支出の比べ方",
        "amount": "年150,000円の予算でゴルフは年8回まで", "condition": "道具代・使う年数・1回の費用を仮定した場合",
        "related": (("kakei-shindan.html", "家計診断で毎月の残りと不足額を調べる"), ("case-household-check-50s.html", "50代の家計診断を読む"),
                    ("basics-household.html", "年に数回の支出を家計に入れる")),
    },
)


def read(meta):
    """(body markdown, description): the closing 「説明文:」 line is the search description, not a paragraph."""
    text = (SOURCE.parent / meta["file"]).read_text(encoding="utf-8")
    body, mark, description = text.partition("\n説明文:")
    if not mark or not description.strip():
        raise ValueError(f"{meta['file']}: no 説明文 line")
    return body, description.strip()


def build(meta):
    text, description = read(meta)
    d = parse(text)
    toc = "".join(f'<li><a href="#part-{i}">{escape(s["h"])}</a></li>' for i, s in enumerate(d["sections"], 1))
    body = "".join(f'<section class="guide-section consult-section" id="part-{i}"><h2>{escape(s["h"])}</h2>{"".join(s["html"])}</section>'
                   for i, s in enumerate(d["sections"], 1))
    return {
        **{k: meta[k] for k in ("slug", "theme", "household", "tag", "amount", "condition", "related")},
        "checked": meta.get("checked", CHECKED), "image": None, "hero": None, "hero_alt": "", "alt": "", "title": d["title"], "lead": d["lead"], "description": description,
        "points": tuple(d["points"]), "sections": (), "consult": True, "kind": "計算・比較型", "toc_html": toc,
        "body_html": body + f'<p class="consult-footnote">{escape(d["foot"])}</p>',
    }


RELAY = tuple(build(m) for m in META)
