"""jra_pre_ratingテスト共通設定

jra_pre_ratingテストで使用する共通のヘルパー関数を定義する。
"""

import os
from unittest.mock import MagicMock

from scraping.jra_pre_rating import JraPreRatingScraper

# フィクスチャHTMLのディレクトリ
FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "fixtures", "html")

# 2017年以降の形の、2026年エリザベス女王杯のページ
FIXTURE_CURRENT = "jra_pre_rating_2026_eliza.html"
# 2017年以降の形で前年のJPNランキングの列がある、2026年大阪杯のページ
FIXTURE_CURRENT_WITH_PREVIOUS = "jra_pre_rating_2026_osaka.html"
# 2017年以降の形で外国馬の表がある、2022年エリザベス女王杯のページ
FIXTURE_CURRENT_WITH_FOREIGN = "jra_pre_rating_2022_eliza.html"
# 2017年以降の形で、閉じていないタグで外国馬の表が日本馬の表の中に入る、2020年ジャパンCのページ
FIXTURE_CURRENT_FOREIGN_INSIDE_JAPANESE = "jra_pre_rating_2020_jc.html"
# 2016年以前の形の、2016年エリザベス女王杯のページ
FIXTURE_OLD = "jra_pre_rating_2016_eliza.html"
# 2016年以前の形で前年のJPNランキングの列がある、2014年フェブラリーSのページ
FIXTURE_OLD_WITH_PREVIOUS = "jra_pre_rating_2014_feb.html"
# 2016年以前の形で、前年のJPNランキングの列は1セル、開催年の最高値の列は数値と距離区分の
# 2セルに分かれる、2016年桜花賞のページ
FIXTURE_OLD_WITH_UNSPLIT_PREVIOUS = "jra_pre_rating_2016_ouka.html"
# 2016年以前の形で、距離区分の無い前年のJPNランキングの値が2列分の幅の1セルに入る、
# 2016年皐月賞のページ
FIXTURE_OLD_WITH_MERGED_PREVIOUS = "jra_pre_rating_2016_satsuki.html"
# 2017年以降の形で、前年の距離区分が数値と空白無しの芝ダートの印だけ（「107(D)」）の、
# 2017年NHKマイルCのページ
FIXTURE_CURRENT_SURFACE_ONLY_CATEGORY = "jra_pre_rating_2017_nmc.html"
# 2017年以降の形で、前年の距離区分が芝ダートの印だけ（「104 (D)」）の、2020年皐月賞のページ
FIXTURE_CURRENT_SPACED_SURFACE_ONLY_CATEGORY = "jra_pre_rating_2020_satsuki.html"
# 2016年以前の形で外国馬の表がある、2011年エリザベス女王杯のページ
FIXTURE_OLD_WITH_FOREIGN = "jra_pre_rating_2011_eliza.html"
# 2017年以降の形で、外国馬の距離区分がキリル文字の「М」（U+041C）の、2026年マイルCSのページ
FIXTURE_CURRENT_CYRILLIC_CATEGORY = "jra_pre_rating_2026_mile.html"
# 2017年以降の形で、距離区分を「／」でつなぐ馬（ハピの「M／I（T）」）がいる、
# 2025年チャンピオンズCのページ
FIXTURE_CURRENT_SLASH_CATEGORY = "jra_pre_rating_2025_cc.html"
# 2017年以降の形で、trの開始タグが抜けた行（レモンポップ）がある、2023年フェブラリーSのページ
FIXTURE_CURRENT_MISSING_TR = "jra_pre_rating_2023_feb.html"
# 発表前で表が無く、発表の日時の案内が載る、2026年マイルCSのページ
FIXTURE_UNPUBLISHED = "jra_pre_rating_2026_mile_unpublished.html"


def load_html(fixture_filename: str) -> str:
    """フィクスチャHTMLを読み込んで文字列を返す

    Args:
        fixture_filename (str): フィクスチャファイル名

    Returns:
        str: HTMLテキスト
    """
    filepath = os.path.join(FIXTURES_DIR, fixture_filename)
    with open(filepath, "r", encoding="utf-8") as f:
        return f.read()


def create_scraper_with_mock(html_text: str) -> tuple[JraPreRatingScraper, MagicMock]:
    """HTMLを返すモックから2026年エリザベス女王杯のJraPreRatingScraperを生成する

    Args:
        html_text (str): ページのHTML

    Returns:
        tuple[JraPreRatingScraper, MagicMock]: スクレイパーとsessionのモック
    """
    response = MagicMock()
    response.text = html_text
    response.content = response.text.encode("utf-8")
    response.headers = {}
    response.apparent_encoding = "utf-8"
    mock_session = MagicMock()
    mock_session.get.return_value = response
    return JraPreRatingScraper(2026, "eliza", session=mock_session), mock_session
