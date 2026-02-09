"""
画像のダウンロードとMarkdown内のURL置換
"""
import logging
import re
from pathlib import Path
from typing import Dict, List, Optional
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


class ImageError(Exception):
    """画像処理関連のエラー"""
    pass


def extract_image_urls(html: str, paper_id: str) -> List[str]:
    """
    HTMLから画像URLを抽出し、絶対URLに変換

    Args:
        html: HTMLコンテンツ
        paper_id: 論文ID（相対URLの解決に使用）

    Returns:
        画像URLのリスト（重複除外済み）
    """
    soup = BeautifulSoup(html, 'html.parser')
    base_url = f"https://arxiv.org/html/{paper_id}/"

    image_urls = []
    seen_urls = set()

    for img in soup.find_all('img'):
        src = img.get('src')
        if not src:
            continue

        # 相対URLを絶対URLに変換
        absolute_url = urljoin(base_url, src)

        # 重複除外
        if absolute_url not in seen_urls:
            image_urls.append(absolute_url)
            seen_urls.add(absolute_url)

    return image_urls


def determine_extension(url: str, content_type: Optional[str]) -> str:
    """
    URLとContent-Typeから画像の拡張子を決定

    Args:
        url: 画像URL
        content_type: HTTPレスポンスのContent-Type

    Returns:
        拡張子（例: 'png', 'jpg', 'svg'）
    """
    # Content-Typeから判定
    if content_type:
        content_type_lower = content_type.lower()
        if 'png' in content_type_lower:
            return 'png'
        elif 'jpeg' in content_type_lower or 'jpg' in content_type_lower:
            return 'jpg'
        elif 'gif' in content_type_lower:
            return 'gif'
        elif 'svg' in content_type_lower:
            return 'svg'
        elif 'webp' in content_type_lower:
            return 'webp'

    # URLの拡張子から判定
    parsed = urlparse(url)
    path = parsed.path.lower()
    if path.endswith('.png'):
        return 'png'
    elif path.endswith('.jpg') or path.endswith('.jpeg'):
        return 'jpg'
    elif path.endswith('.gif'):
        return 'gif'
    elif path.endswith('.svg'):
        return 'svg'
    elif path.endswith('.webp'):
        return 'webp'

    # デフォルト
    return 'png'


def download_image(
    url: str,
    timeout: float = 30.0,
    max_retries: int = 2
) -> Optional[bytes]:
    """
    画像をダウンロード

    Args:
        url: 画像URL
        timeout: タイムアウト（秒）
        max_retries: 最大リトライ回数

    Returns:
        画像データ（失敗時はNone）
    """
    for attempt in range(max_retries + 1):
        try:
            response = httpx.get(url, timeout=timeout, follow_redirects=True)
            response.raise_for_status()
            return response.content
        except (httpx.HTTPError, httpx.RequestError) as e:
            logger.warning(f"Failed to download image (attempt {attempt + 1}/{max_retries + 1}): {url} - {e}")
            if attempt == max_retries:
                return None

    return None


def replace_markdown_image_urls(markdown: str, url_mapping: Dict[str, str]) -> str:
    """
    Markdown内の画像URLをローカルパスに置換

    Args:
        markdown: Markdownテキスト
        url_mapping: URL -> ローカルパスのマッピング

    Returns:
        置換後のMarkdown
    """
    # Markdownの画像記法: ![alt](url) または ![alt](url "title")
    # 正規表現で画像URLを抽出して置換
    def replace_url(match):
        alt_text = match.group(1)
        url = match.group(2)
        title = match.group(3) if match.lastindex >= 3 and match.group(3) else None

        # マッピングにあれば置換
        if url in url_mapping:
            local_path = url_mapping[url]
            if title:
                return f'![{alt_text}]({local_path} "{title}")'
            else:
                return f'![{alt_text}]({local_path})'

        # マッピングになければそのまま
        return match.group(0)

    # ![...](...) または ![...](...) の形式にマッチ
    pattern = r'!\[(.*?)\]\((.*?)(?:\s+"(.*?)")?\)'
    result = re.sub(pattern, replace_url, markdown)

    return result


def replace_internal_links(markdown: str, paper_id: str) -> str:
    """
    Markdown内の論文内部参照リンクをローカルアンカーに置換

    Args:
        markdown: Markdownテキスト
        paper_id: 論文ID

    Returns:
        置換後のMarkdown
    """
    # https://arxiv.org/html/{paper_id}#anchor → #anchor
    # 例: https://arxiv.org/html/2410.15929v1#S1.F1 → #S1.F1

    # パターン1: [text](https://arxiv.org/html/{paper_id}#anchor)
    pattern1 = rf'\[([^\]]+)\]\(https://arxiv\.org/html/{re.escape(paper_id)}#([^\s\)]+)\)'
    markdown = re.sub(pattern1, r'[\1](#\2)', markdown)

    # パターン2: [text](https://arxiv.org/html/{paper_id}#anchor "title")
    pattern2 = rf'\[([^\]]+)\]\(https://arxiv\.org/html/{re.escape(paper_id)}#([^\s\)]+)\s+"([^"]+)"\)'
    markdown = re.sub(pattern2, r'[\1](#\2 "\3")', markdown)

    return markdown


def process_images(
    html: str,
    paper_id: str,
    images_dir: Path,
    output_manager
) -> Dict[str, str]:
    """
    画像をダウンロードして保存し、URL→ローカルパスのマッピングを返す

    Args:
        html: HTMLコンテンツ
        paper_id: 論文ID
        images_dir: 画像保存先ディレクトリ
        output_manager: OutputManagerインスタンス

    Returns:
        URL -> ローカルパスのマッピング
    """
    logger.info("Extracting image URLs from HTML...")
    image_urls = extract_image_urls(html, paper_id)
    logger.info(f"Found {len(image_urls)} images")

    if not image_urls:
        return {}

    # 画像ディレクトリを作成
    images_dir.mkdir(parents=True, exist_ok=True)

    url_mapping = {}

    for index, url in enumerate(image_urls, start=1):
        logger.info(f"Downloading image {index}/{len(image_urls)}: {url}")

        # 画像をダウンロード
        image_data = download_image(url)

        if image_data is None:
            logger.warning(f"Skipping image (download failed): {url}")
            continue

        # 拡張子を決定（Content-Typeは取得していないのでURLから判定）
        ext = determine_extension(url, None)

        # ファイル名を生成
        filename = f"{paper_id}_img_{index}.{ext}"
        filepath = images_dir / filename

        # 保存
        output_manager.save_binary(filepath, image_data)
        logger.info(f"Saved image: {filepath}")

        # マッピングに追加（Markdownからの相対パス）
        local_path = f"images/{filename}"
        url_mapping[url] = local_path

        # 相対パスもキーとして追加（markdownifyが相対パスを生成する場合に対応）
        from urllib.parse import urlparse
        relative_path = urlparse(url).path.split('/')[-1]
        url_mapping[relative_path] = local_path

    logger.info(f"Successfully downloaded {len(url_mapping)} images")
    return url_mapping
