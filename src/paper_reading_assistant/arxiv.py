"""
arXiv URL解析とHTML取得
"""
import re
import time
from typing import Optional

import httpx


class ArxivError(Exception):
    """arXiv関連のエラー"""
    pass


def extract_paper_id(url: str) -> str:
    """
    arXiv URLから論文IDを抽出

    Args:
        url: arXivのURL（例: https://arxiv.org/abs/2301.12345）

    Returns:
        論文ID（例: 2301.12345）

    Raises:
        ArxivError: URLが不正な場合
    """
    # https://arxiv.org/abs/2301.12345 or https://arxiv.org/abs/2301.12345v1
    pattern = r'arxiv\.org/abs/(\d+\.\d+(?:v\d+)?)'
    match = re.search(pattern, url)

    if not match:
        raise ArxivError(f"Invalid arXiv URL: {url}")

    return match.group(1)


def check_html_availability(paper_id: str) -> bool:
    """
    HTML版が提供されているか確認

    Args:
        paper_id: 論文ID

    Returns:
        HTML版が利用可能な場合True
    """
    html_url = f"https://arxiv.org/html/{paper_id}"

    try:
        response = httpx.head(html_url, timeout=10.0, follow_redirects=True)
        return response.status_code == 200
    except httpx.RequestError:
        return False


def fetch_html(
    paper_id: str,
    max_retries: int = 3,
    backoff_factor: float = 2.0
) -> str:
    """
    arXivのHTMLページを取得

    Args:
        paper_id: 論文ID
        max_retries: 最大リトライ回数
        backoff_factor: リトライ時の待機時間の倍率

    Returns:
        HTMLコンテンツ

    Raises:
        ArxivError: 取得に失敗した場合
    """
    html_url = f"https://arxiv.org/html/{paper_id}"

    for attempt in range(max_retries):
        try:
            response = httpx.get(html_url, timeout=30.0, follow_redirects=True)
            response.raise_for_status()
            return response.text

        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                raise ArxivError(f"HTML version not found for paper {paper_id}")
            if attempt == max_retries - 1:
                raise ArxivError(f"Failed to fetch HTML: {e}")

        except httpx.RequestError as e:
            if attempt == max_retries - 1:
                raise ArxivError(f"Network error: {e}")

        # 指数バックオフ
        wait_time = backoff_factor ** attempt
        time.sleep(wait_time)

    raise ArxivError(f"Failed to fetch HTML after {max_retries} retries")
