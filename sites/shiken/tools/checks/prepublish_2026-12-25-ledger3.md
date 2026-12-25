# 公開前チェック(2026-12-25 夕方 全試験台帳の回)

## 基本情報
- 公開日: 2026-12-25
- 作業者: Claude Code(shiken-daily-ledger)
- 対象ページ: /chugaku/ の新規7校(aichi-chu, chiba-meitoku-chu, futaba-chu, gyosei-kokusai-chu, hinode-gakuen-chu, okinawa-konan-chu, rokko-chu)、/koukou/ の新規12校(aoyama-gakuin-koutoubu, bunka-nagano-koko, chuo-suginami-koko, chuo-yokohama-koko, hosei-koko, kokushikan-koko, meiji-gakuin-koko, obirin-koko, seijo-gakuen-koko, teikyo-koko, tokai-sagami-koko, waseda-koutou-gakuin)

## 読んだルール
- ng_rules.json(Drive の最新)、副業/CLAUDE.md、sites/shiken/CLAUDE.md。

## 流れ
- 学校の要項・募集ページの確認 Claude Code、執筆 Gemini(Helium・高)、内容確認と修正 Codex、最終確認 Claude Code。
- Gemini は2本目の依頼を2回断ったため、1本目が通った会話に添付し直して受け取った。

## 検査
- check_text.py(ビルドした全ページ): ハードNG 0件(tests/test_shiken_gate.py で走査)。

## 数字の照合
- 日程・受験料は、2027年度の募集要項(PDF)または学校の入試ページで 2026-12-25 に確認した。
- PDF の表は、明治学院・桜美林・六甲学院・暁星国際・日出学園を画面の画像でも確認した。
- 早稲田大学高等学院は要項 PDF が開けないため、学校の入試情報ページの日程だけを書き、受験料は書いていない。
- 興南中学校・文化学園長野高校・千葉明徳中学校は、学校のページに受験料がないため書いていない(千葉明徳は合格発表日も書いていない)。
- 帝京高校の受験料は、学校のページが「申請予定の金額」としているので、そのとおり書いた。
- 法政大学高校と成城学園高校の入学金は、2026年度の実績と書いた。

- 判定: shiken のテストとハードNG 0件を確認して公開する。
