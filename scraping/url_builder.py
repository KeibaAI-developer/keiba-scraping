"""URL構築モジュール

netkeibaおよびJRAのURL構築関数を集約する。
"""

from keiba_domain import CENTRAL_KEIBAJO_CODES

from scraping.config import ScrapingConfig

# 各馬ラップタイムのPDFのファイル名に使う、競馬場コードごとの競馬場の表記
_LAPTIME_KEIBAJO_NAMES: dict[str, str] = {
    "01": "sapporo",
    "02": "hakodate",
    "03": "fukushima",
    "04": "niigata",
    "05": "tokyo",
    "06": "nakayama",
    "07": "chukyo",
    "08": "kyoto",
    "09": "hanshin",
    "10": "kokura",
}


def build_race_list_url(year: int, page_num: int, config: ScrapingConfig | None = None) -> str:
    """netkeibaのレース一覧ページのURLを作成する

    Args:
        year (int): 年
        page_num (int): ページ番号
        config (ScrapingConfig | None): 設定オブジェクト

    Returns:
        str: URL
    """
    cfg = config or ScrapingConfig()
    jyo_query = "&".join(f"jyo%5B%5D={jyo_id:02}" for jyo_id in range(1, 11))  # 中央10場
    return (
        f"{cfg.netkeiba_base_url}/race/list.html"
        f"?word=&yf={year}&mf=1&yt={year}&mt=12&{jyo_query}"
        f"&sort=date-desc&limit=100&page={page_num}"
    )


def build_today_race_list_url(
    year: int, month: int, day: int, config: ScrapingConfig | None = None
) -> str:
    """netkeibaの日別レース一覧ページのURLを作成する

    Args:
        year (int): 年
        month (int): 月
        day (int): 日
        config (ScrapingConfig | None): 設定オブジェクト

    Returns:
        str: URL
    """
    cfg = config or ScrapingConfig()
    return f"{cfg.netkeiba_race_url}/top/race_list.html" f"?kaisai_date={year}{month:02}{day:02}"


def build_result_url(race_id: str, config: ScrapingConfig | None = None) -> str:
    """netkeibaのレース結果ページのURLを作成する

    Args:
        race_id (str): レースID
        config (ScrapingConfig | None): 設定オブジェクト

    Returns:
        str: URL
    """
    cfg = config or ScrapingConfig()
    return f"{cfg.netkeiba_race_url}/race/result.html?race_id={race_id}"


def build_entry_url(race_id: str, config: ScrapingConfig | None = None) -> str:
    """netkeibaの出馬表ページのURLを作成する

    Args:
        race_id (str): レースID
        config (ScrapingConfig | None): 設定オブジェクト

    Returns:
        str: URL
    """
    cfg = config or ScrapingConfig()
    return f"{cfg.netkeiba_race_url}/race/shutuba.html?race_id={race_id}"


def build_horse_info_url(horse_id: str, config: ScrapingConfig | None = None) -> str:
    """netkeibaの馬情報ページのURLを作成する

    Args:
        horse_id (str): 馬ID
        config (ScrapingConfig | None): 設定オブジェクト

    Returns:
        str: URL
    """
    cfg = config or ScrapingConfig()
    return f"{cfg.netkeiba_base_url}/horse/{horse_id}"


def build_horse_list_url(year: int, page_num: int, config: ScrapingConfig | None = None) -> str:
    """netkeibaの競走馬一覧ページのURLを作成する

    Args:
        year (int): 年
        page_num (int): ページ番号
        config (ScrapingConfig | None): 設定オブジェクト

    Returns:
        str: URL
    """
    cfg = config or ScrapingConfig()
    return f"{cfg.netkeiba_base_url}/horse/list.html?year={year}&limit=100&page={page_num}"


def build_odds_api_url(race_id: str, config: ScrapingConfig | None = None) -> str:
    """netkeibaのオッズAPIのURLを作成する

    Args:
        race_id (str): レースID
        config (ScrapingConfig | None): 設定オブジェクト

    Returns:
        str: URL
    """
    cfg = config or ScrapingConfig()
    return f"{cfg.netkeiba_race_url}/api/api_get_jra_odds.html?race_id={race_id}&type=1"


def build_jra_graded_race_url(year: int, config: ScrapingConfig | None = None) -> str:
    """JRAの重賞レース一覧ページのURLを作成する

    Args:
        year (int): 年
        config (ScrapingConfig | None): 設定オブジェクト

    Returns:
        str: URL
    """
    cfg = config or ScrapingConfig()
    return f"{cfg.jra_url}/datafile/seiseki/replay/{year}/jyusyo.html"


def build_jra_g1_weight_url(g1_page: str, config: ScrapingConfig | None = None) -> str:
    """JRAのG1特設ページのうち、調教後馬体重のページのURLを作成する

    Args:
        g1_page (str): G1特設ページ名（秋華賞なら"shuka"）
        config (ScrapingConfig | None): 設定オブジェクト

    Returns:
        str: URL
    """
    cfg = config or ScrapingConfig()
    return f"{cfg.jra_url}/keiba/g1/{g1_page}/weight.html"


def build_jra_pre_rating_url(year: int, g1_page: str, config: ScrapingConfig | None = None) -> str:
    """JRAのG1のプレレーティングのページのURLを作成する

    Args:
        year (int): 開催年
        g1_page (str): プレレーティングのページ名（エリザベス女王杯なら"eliza"）
        config (ScrapingConfig | None): 設定オブジェクト

    Returns:
        str: URL
    """
    cfg = config or ScrapingConfig()
    return f"{cfg.jra_url}/datafile/ranking/g1/{year}/{g1_page}.html"


def build_jra_laptime_url(
    year: int,
    kai: int,
    keibajo_code: str,
    nichime: int,
    race_num: int,
    config: ScrapingConfig | None = None,
) -> str:
    """JRAの各馬ラップタイムデータのPDFのURLを作成する

    例: 2026年5回東京8日12R → {jra_url}/datafile/seiseki/laptime/2026/lap_2026-05tokyo08_12.pdf

    Args:
        year (int): 開催年
        kai (int): 開催回
        keibajo_code (str): 競馬場コード（"01"〜"10"）
        nichime (int): 開催日目
        race_num (int): レース番号
        config (ScrapingConfig | None): 設定オブジェクト

    Returns:
        str: URL

    Raises:
        ValueError: keibajo_code が中央10場のコードでない場合
    """
    if keibajo_code not in CENTRAL_KEIBAJO_CODES:
        raise ValueError(f"中央10場の競馬場コードではありません: {keibajo_code!r}")
    cfg = config or ScrapingConfig()
    keibajo = _LAPTIME_KEIBAJO_NAMES[keibajo_code]
    filename = f"lap_{year}-{kai:02d}{keibajo}{nichime:02d}_{race_num:02d}.pdf"
    return f"{cfg.jra_url}/datafile/seiseki/laptime/{year}/{filename}"
