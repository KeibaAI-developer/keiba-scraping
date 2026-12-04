# keiba-scraping

## 概要

`keiba-scraping`は、[netkeiba](https://www.netkeiba.com/)および[JRA公式サイト](https://www.jra.go.jp/)から競馬データをスクレイピングし、`pandas.DataFrame`として取得するためのPythonライブラリです。

以下のデータを取得できます：

- レース情報（レース名、距離、コース、天候、馬場状態等）
- 出馬表（出走馬の枠番、馬番、騎手、斤量等）
- レース結果（着順、タイム、払い戻し、ラップタイム等）
- 馬柱（過去の競走成績）
- 馬基本情報（生年月日、血統、調教師、通算成績等）
- 馬情報（馬名、血統、厩舎、総賞金等）
- オッズ（単勝・複勝オッズ、予想オッズ）
- レース一覧（年間のレース検索結果）
- レーススケジュール（日別の開催レース一覧）
- JRA重賞レース一覧（年間の重賞レース一覧）
- JRA調教後馬体重（G1出走馬の調教後の馬体重）
- JRAプレレーティング（G1登録馬のプレレーティング）


## 動作要件

- Python 3.12以上
- Google Chrome / Chromiumがインストールされていること（Selenium使用機能のみ）
- Playwrightがインストールされていること（JRAオッズ取得機能のみ）


## 依存パッケージ

- `pandas>=2.0.0,<3.0.0`
- `requests>=2.28.0`
- `beautifulsoup4>=4.12.0`
- `lxml>=4.9.0`
- `selenium>=4.10.0`
- `playwright>=1.30.0`
- `numpy>=1.24.0`
- `keiba-domain>=0.1.0`
- `rapidocr-onnxruntime>=1.4.0`・`pypdf>=5.0.0`・`pillow>=10.0.0`（optional dependencies の `ocr`。JRA各馬ラップタイムのみ）


## インストール

```bash
pip install -e /path/to/keiba-scraping
```

Selenium使用機能を利用する場合は、ChromeDriverがPATHに含まれているか、環境変数`CHROME_DRIVER_PATH`で指定してください。

JRA各馬ラップタイムの取得（`JraLaptimeScraper`）は、PDFの画像をOCRで読むため、optional dependencies の `ocr` を追加でインストールしてください：

```bash
pip install -e "/path/to/keiba-scraping[ocr]"
```

Playwright使用機能（JRAオッズ取得）を利用する場合は、追加で以下を実行してください：

```bash
playwright install chromium
```


## セットアップ

### 環境変数の設定（任意）

`.env.example`を`.env`にコピーし、必要に応じて編集します。

```dotenv
# ChromeDriverのパス（未設定の場合はSeleniumがPATHから自動検出）
# CHROME_DRIVER_PATH=/usr/local/bin/chromedriver
```


## 使い方

### 出馬表ページ

- **サンプルURL**: `https://race.netkeiba.com/race/shutuba.html?race_id=202505021211`
- **API**: `EntryPageScraper(race_id: str)`
- **サンプルコード**: [example/example_entry_page.py](example/example_entry_page.py)

| 関数 | 説明 | カラム定義 |
|------|------|------------|
| `get_race_info()` | レース情報 | [SCHEMA.md#レース情報](doc/SCHEMA.md#レース情報) |
| `get_entry()` | 出馬表 | [SCHEMA.md#出馬表](doc/SCHEMA.md#出馬表) |

---

### 結果ページ

- **サンプルURL**: `https://race.netkeiba.com/race/result.html?race_id=202505021211`
- **API**: `ResultPageScraper(race_id: str)`
- **サンプルコード**: [example/example_result_page.py](example/example_result_page.py)

| 関数 | 説明 | カラム定義 |
|------|------|------------|
| `get_race_info()` | レース情報 | [SCHEMA.md#レース情報](doc/SCHEMA.md#レース情報) |
| `get_result()` | レース結果 | [SCHEMA.md#レース結果](doc/SCHEMA.md#レース結果) |
| `get_corner()` | コーナー通過順 | [SCHEMA.md#コーナー通過順](doc/SCHEMA.md#コーナー通過順) |
| `get_win_payoff()` | 単勝払い戻し | [SCHEMA.md#単勝払い戻し](doc/SCHEMA.md#単勝払い戻し) |
| `get_show_payoff()` | 複勝払い戻し | [SCHEMA.md#複勝払い戻し](doc/SCHEMA.md#複勝払い戻し) |
| `get_bracket_payoff()` | 枠連払い戻し | [SCHEMA.md#枠連払い戻し](doc/SCHEMA.md#枠連払い戻し) |
| `get_quinella_payoff()` | 馬連払い戻し | [SCHEMA.md#馬連払い戻し](doc/SCHEMA.md#馬連払い戻し) |
| `get_quinella_place_payoff()` | ワイド払い戻し | [SCHEMA.md#ワイド払い戻し](doc/SCHEMA.md#ワイド払い戻し) |
| `get_exacta_payoff()` | 馬単払い戻し | [SCHEMA.md#馬単払い戻し](doc/SCHEMA.md#馬単払い戻し) |
| `get_trio_payoff()` | 3連複払い戻し | [SCHEMA.md#3連複払い戻し](doc/SCHEMA.md#3連複払い戻し) |
| `get_trifecta_payoff()` | 3連単払い戻し | [SCHEMA.md#3連単払い戻し](doc/SCHEMA.md#3連単払い戻し) |
| `get_lap_time()` | ラップタイム | [SCHEMA.md#ラップタイム](doc/SCHEMA.md#ラップタイム) |

---

### 馬情報ページ

- **サンプルURL**: `https://db.netkeiba.com/horse/2022105081`
- **API**: `HorsePageScraper(horse_id: str)` （Selenium使用）
- **サンプルコード**: [example/example_horse_page.py](example/example_horse_page.py)

| 関数 | 説明 | カラム定義 |
|------|------|------------|
| `get_past_performances()` | 馬柱 | [SCHEMA.md#馬柱](doc/SCHEMA.md#馬柱) |
| `get_horse_basic_info()` | 馬基本情報 | [SCHEMA.md#馬基本情報](doc/SCHEMA.md#馬基本情報) |

---

### 馬情報一覧ページ

- **サンプルURL**: `https://db.netkeiba.com/horse/list.html?year=2022&limit=100&page=1`
- **API**: `HorseInfoScraper(year: int)`
- **サンプルコード**: [example/example_horse_info.py](example/example_horse_info.py)

| 関数 | 説明 | カラム定義 |
|------|------|------------|
| `scrape_one_page(page_num: int)` | 指定ページの馬情報を取得 | [SCHEMA.md#馬情報](doc/SCHEMA.md#馬情報) |
| `get_all_horse_info()` | 全ページ分を一括取得 | [SCHEMA.md#馬情報](doc/SCHEMA.md#馬情報) |

---

### オッズ

- **サンプルURL**: `https://race.netkeiba.com/odds/index.html?race_id=202505021211`
- **サンプルコード**:
  - [example/example_odds_netkeiba.py](example/example_odds_netkeiba.py)
  - [example/example_yoso_odds_netkeiba.py](example/example_yoso_odds_netkeiba.py)
  - [example/example_odds_jra.py](example/example_odds_jra.py)

| 関数 | 説明 | カラム定義 |
|------|------|------------|
| `scrape_odds_from_netkeiba(race_id: str)` | netkeibaから現在のオッズを取得 | [SCHEMA.md#オッズ](doc/SCHEMA.md#オッズ) |
| `scrape_odds_from_jra(race_id: str)` | JRAから現在のオッズを取得（Playwright） | [SCHEMA.md#オッズ](doc/SCHEMA.md#オッズ) |
| `scrape_yoso_odds_from_netkeiba(race_id: str)` | netkeibaから予想オッズを取得（Selenium）。発売開始後は `ExpectedOddsUnavailableError` | [SCHEMA.md#予想オッズ](doc/SCHEMA.md#予想オッズ) |

---

### レース一覧ページ

- **サンプルURL**: `https://db.netkeiba.com/race/list.html?word=&yf=2025&mf=1&yt=2025&mt=12&...&page=1`
- **API**: `RaceListScraper(year: int)`
- **サンプルコード**: [example/example_race_list.py](example/example_race_list.py)

| 関数 | 説明 | カラム定義 |
|------|------|------------|
| `scrape_one_page(page_num: int)` | 指定ページのレース一覧を取得 | [SCHEMA.md#レース一覧](doc/SCHEMA.md#レース一覧) |
| `get_race_list(sleep: float = 1.0)` | 全ページ分を一括取得 | [SCHEMA.md#レース一覧](doc/SCHEMA.md#レース一覧) |

---

### 日別レーススケジュールページ

- **サンプルURL**: `https://race.netkeiba.com/top/race_list.html?kaisai_date=20250601`
- **API**: `RaceScheduleScraper(year: int, month: int, day: int)` （Selenium使用）
- **サンプルコード**: [example/example_race_schedule.py](example/example_race_schedule.py)

| 関数 | 説明 | カラム定義 |
|------|------|------------|
| `get_race_schedule()` | レーススケジュール | [SCHEMA.md#レーススケジュール](doc/SCHEMA.md#レーススケジュール) |

開催のない日は0行のDataFrameを返す。
アクセスを拒否されたエラーページなど、レーススケジュールページではないページを取得した場合は `ParseError` にする。

---

### JRA重賞レース一覧ページ

- **サンプルURL**: `https://www.jra.go.jp/datafile/seiseki/replay/2025/jyusyo.html`
- **API**: `JraGradedRaceScraper(year: int)`
- **サンプルコード**: [example/example_jra_graded_race.py](example/example_jra_graded_race.py)

| 関数 | 説明 | カラム定義 |
|------|------|------------|
| `get_graded_races()` | JRA重賞レース一覧 | [SCHEMA.md#jra重賞レース一覧](doc/SCHEMA.md#jra重賞レース一覧) |

---

### JRA調教後馬体重

- **サンプルURL**: `https://www.jra.go.jp/keiba/g1/shuka/weight.html`
- **API**: `JraChokyoBataijuScraper(g1_page: str)`
- **サンプルコード**: [example/example_jra_chokyo_bataiju.py](example/example_jra_chokyo_bataiju.py)

`g1_page` はJRAのG1特設ページ名（URLの `/keiba/g1/{g1_page}/` の部分。秋華賞なら `shuka`）。
調教後馬体重はレース週の木曜17時以降に発表されるJRAニュースに載る。G1特設ページの「調教後馬体重」ボタンのリンク先を辿ってそのニュースの表を取得する。

| 関数 | 説明 | カラム定義 |
|------|------|------------|
| `get_chokyo_bataiju()` | G1出走馬の調教後馬体重。発表前は `ChokyoBataijuUnavailableError`、G1特設ページの公開前は `PageNotFoundError` | [SCHEMA.md#jra調教後馬体重](doc/SCHEMA.md#jra調教後馬体重) |

---

### JRAプレレーティング

- **サンプルURL**: `https://www.jra.go.jp/datafile/ranking/g1/2026/eliza.html`
- **API**: `JraPreRatingScraper(year: int, g1_page: str)`
- **サンプルコード**: [example/example_jra_pre_rating.py](example/example_jra_pre_rating.py)

`g1_page` はプレレーティングのページ名（URLの `/datafile/ranking/g1/{year}/{g1_page}.html` の部分。エリザベス女王杯なら `eliza`）。
レーティングはページに載っている数値のまま返し、性別による加算や前年の値との比較は行わない。

| 関数 | 説明 | カラム定義 |
|------|------|------------|
| `get_pre_rating()` | G1登録馬のプレレーティング。発表前は `PreRatingUnavailableError`、ページの公開前は `PageNotFoundError` | [SCHEMA.md#jraプレレーティング](doc/SCHEMA.md#jraプレレーティング) |

---

### JRA各馬ラップタイム

- **サンプルURL**: `https://www.jra.go.jp/datafile/seiseki/laptime/2026/lap_2026-05tokyo08_12.pdf`
- **API**: `JraLaptimeScraper(year: int, kai: int, keibajo_code: str, nichime: int, race_num: int)`
- **サンプルコード**: [example/example_jra_laptime.py](example/example_jra_laptime.py)

`ocr` の依存が要るため `scraping` からは公開せず、`from scraping.jra_laptime import JraLaptimeScraper` で読み込む。
PDFは文字データを持たない画像で、1ページ目の各馬の表をRapidOCRで読む。
下段のレース全体のハロンタイムと2ページ目のポジションマップは読まない。
読み取った区間ラップの合計が走破タイム・前半3F・1000m通過・上がり4F・上がり3F・上がり2Fと合わない場合は `ParseError` にする。

| 関数 | 説明 | カラム定義 |
|------|------|------------|
| `get_laptime()` | 各馬の区間ラップ・走破タイム・上がり・最高速度。公開前のPDFは `PageNotFoundError` | [SCHEMA.md#jra各馬ラップタイム](doc/SCHEMA.md#jra各馬ラップタイム) |

---

### ユーティリティ関数

| 関数 | 説明 |
|------|------|
| `is_race_existence(url: str, session: requests.Session)` | 指定URLのレースが存在するか確認 |
| `create_chrome_driver(config: ScrapingConfig)` | User-Agentから `HeadlessChrome` を取り除いたheadless ChromeDriverを起動する。netkeibaは `HeadlessChrome` を含むUser-Agentのアクセスを拒否する |
