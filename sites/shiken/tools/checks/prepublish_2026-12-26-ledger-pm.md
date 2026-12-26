# 公開前チェック(2026-12-26 夕方 台帳の回)

## 基本情報
- 公開日: 2026-12-26
- 作業者: Claude Code(shiken-daily-ledger)
- 対象ページ: /koukou/ 10件(okinawa-kosen, sogakukan-koko, shutoku-koko, yokohama-shodai-koko, hiroshima-nagisa-koko, tsuruga-kehi-koko, st-joseph-joshi-koko, uguisudani-koko, gifu-shotoku-koko, shohei-koko)と /chugaku/ 3件(naniwa-chu, riseisha-chu, miyagi-gakuin-chu)

## 読んだルール
- 副業/CLAUDE.md、sites/shiken/CLAUDE.md、ng_rules.json(Drive)、全試験調査の依頼書。

## 流れ
- 要項の取得と読み取り Claude Code、執筆 Gemini(Helium・高)、内容確認と修正 Codex、最終確認 Claude Code。

## 検査
- `python tests/run_tests.py --site shiken` は 1203件 OK。node のテストは 23件 OK。
- ビルド後 760ページの NG語走査は PASS(ハードNG 0件)。書き直しは 0回。
- ソフト対象(入っています・載っています・使っています)は、今回の13ページには出ていない。

## 数字の照合
- 日程・受験料は各校の2027年度の募集要項で 2026-12-26 に確認した。画像の要項は画面で読んだ。
- 曜日を暦と、日付と金額を要項の本文と機械照合した。合計額と「〜」で書かれた日付は目で確かめた。
- 長い冒頭文は、日付を変えずに短く書き直した(7校)。

- 判定: 公開する。
