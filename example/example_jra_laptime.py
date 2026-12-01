"""JRA各馬ラップタイムスクレイパーのサンプルスクリプト

指定したレースの各馬ラップタイムをJRA公式サイトのPDFから読み取って表示する。
requestsを使用するため、ネットワーク接続が必要。optional dependencies の ocr が必要。
"""

from scraping.config import ScrapingConfig
from scraping.jra_laptime import JraLaptimeScraper


def main() -> None:
    """メイン処理

    開催年・回・競馬場コード・日目・レース番号を指定してJraLaptimeScraperで各馬ラップタイムを
    読み取り、データを表示とCSV保存する。
    """
    # https://www.jra.go.jp/datafile/seiseki/laptime/2026/lap_2026-05tokyo08_12.pdf
    # （2026年5回東京8日12R ジャパンカップ）
    year = 2026
    kai = 5
    keibajo_code = "05"
    nichime = 8
    race_num = 12

    # 設定を初期化
    config = ScrapingConfig()

    print(f"対象: {year}年{kai}回 競馬場コード{keibajo_code} {nichime}日目 {race_num}R")
    print("=" * 80)

    try:
        scraper = JraLaptimeScraper(year, kai, keibajo_code, nichime, race_num, config=config)
        df = scraper.get_laptime()

        print(f"取得件数: {len(df)}件")
        print()
        print(df.to_string(index=False))

        # CSV保存
        csv_path = f"jra_laptime_{year}_{kai:02d}{keibajo_code}{nichime:02d}_{race_num:02d}.csv"
        scraper.save_to_csv(df, csv_path)
        print(f"CSVファイルを保存しました: {csv_path}")

    except Exception as e:
        print(f"エラーが発生しました: {e}")


if __name__ == "__main__":
    main()
