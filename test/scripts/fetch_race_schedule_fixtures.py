"""テスト用レーススケジュールHTMLフィクスチャ取得スクリプト

Seleniumでnetkeibaのレーススケジュールページを取得し、
test/fixtures/html/にUTF-8で保存する。

使用方法:
    python test/scripts/fetch_race_schedule_fixtures.py
"""

import os
import time

from scraping.config import ScrapingConfig
from scraping.utils import create_chrome_driver

# フィクスチャ保存先ディレクトリ
FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "..", "fixtures", "html")

# 取得対象の日付（YYYYMMDD形式）
TARGET_DATES = [
    "20260301",
    "20261207",
]

# netkeibaのURL
URL_TEMPLATE = "https://race.netkeiba.com/top/race_list.html?kaisai_date={date}"

# ページ読み込み待機時間（秒）
PAGE_LOAD_WAIT = 5

# リクエスト間隔（秒）
REQUEST_INTERVAL = 2.0


def main() -> None:
    """テスト用レーススケジュールHTMLフィクスチャを取得して保存する"""
    fixtures_dir = os.path.normpath(FIXTURES_DIR)
    os.makedirs(fixtures_dir, exist_ok=True)

    # ChromeDriverを起動
    driver = create_chrome_driver(ScrapingConfig())

    total_fetched = 0
    total_skipped = 0

    try:
        for date_str in TARGET_DATES:
            filepath = os.path.join(fixtures_dir, f"race_schedule_{date_str}.html")
            if os.path.exists(filepath):
                print(f"[{date_str}] → 既に存在")
                total_skipped += 1
                continue

            print(f"[{date_str}] → 取得中...")
            url = URL_TEMPLATE.format(date=date_str)

            try:
                driver.get(url)
                time.sleep(PAGE_LOAD_WAIT)
                html_text = driver.page_source

                with open(filepath, "w", encoding="utf-8") as f:
                    f.write(html_text)
                print(f"[{date_str}] → 保存完了: {filepath}")
                total_fetched += 1
            except Exception as exc:
                print(f"[{date_str}] → 取得失敗: {exc}")

            if date_str != TARGET_DATES[-1]:
                time.sleep(REQUEST_INTERVAL)
    finally:
        driver.quit()

    print(f"\n完了: {total_fetched}件取得, {total_skipped}件スキップ")


if __name__ == "__main__":
    main()
