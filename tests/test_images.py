"""
images.pyのテスト
"""
import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

from src.paper_reading_assistant.images import (
    extract_image_urls,
    determine_extension,
    download_image,
    replace_markdown_image_urls,
    replace_internal_links,
    process_images,
)


class TestExtractImageUrls:
    """extract_image_urls関数のテスト"""

    def test_extract_absolute_urls(self):
        """絶対URLの画像を抽出"""
        html = '''
        <html>
            <body>
                <img src="https://example.com/image1.png" />
                <img src="https://example.com/image2.jpg" />
            </body>
        </html>
        '''
        urls = extract_image_urls(html, "2301.12345")
        assert len(urls) == 2
        assert "https://example.com/image1.png" in urls
        assert "https://example.com/image2.jpg" in urls

    def test_extract_relative_urls(self):
        """相対URLを絶対URLに変換"""
        html = '''
        <html>
            <body>
                <img src="figure1.png" />
                <img src="./figure2.jpg" />
            </body>
        </html>
        '''
        urls = extract_image_urls(html, "2301.12345")
        assert len(urls) == 2
        assert "https://arxiv.org/html/2301.12345/figure1.png" in urls
        assert "https://arxiv.org/html/2301.12345/figure2.jpg" in urls

    def test_remove_duplicates(self):
        """重複URLを除外"""
        html = '''
        <html>
            <body>
                <img src="image.png" />
                <img src="image.png" />
                <img src="./image.png" />
            </body>
        </html>
        '''
        urls = extract_image_urls(html, "2301.12345")
        assert len(urls) == 1

    def test_skip_images_without_src(self):
        """src属性がない画像をスキップ"""
        html = '''
        <html>
            <body>
                <img alt="No src" />
                <img src="valid.png" />
            </body>
        </html>
        '''
        urls = extract_image_urls(html, "2301.12345")
        assert len(urls) == 1
        assert "https://arxiv.org/html/2301.12345/valid.png" in urls


class TestDetermineExtension:
    """determine_extension関数のテスト"""

    def test_from_content_type_png(self):
        """Content-TypeからPNGを判定"""
        ext = determine_extension("https://example.com/img", "image/png")
        assert ext == "png"

    def test_from_content_type_jpeg(self):
        """Content-TypeからJPEGを判定"""
        ext = determine_extension("https://example.com/img", "image/jpeg")
        assert ext == "jpg"

    def test_from_url_extension(self):
        """URLの拡張子から判定"""
        ext = determine_extension("https://example.com/image.svg", None)
        assert ext == "svg"

    def test_default_extension(self):
        """判定できない場合はデフォルト"""
        ext = determine_extension("https://example.com/image", None)
        assert ext == "png"


class TestDownloadImage:
    """download_image関数のテスト"""

    @patch("src.paper_reading_assistant.images.httpx.get")
    def test_successful_download(self, mock_get):
        """画像のダウンロード成功"""
        mock_response = Mock()
        mock_response.content = b"image_data"
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response

        result = download_image("https://example.com/image.png")
        assert result == b"image_data"
        mock_get.assert_called_once()

    @patch("src.paper_reading_assistant.images.httpx.get")
    def test_download_failure(self, mock_get):
        """ダウンロード失敗時はNoneを返す"""
        import httpx
        mock_get.side_effect = httpx.RequestError("Network error")

        result = download_image("https://example.com/image.png", max_retries=1)
        assert result is None


class TestReplaceMarkdownImageUrls:
    """replace_markdown_image_urls関数のテスト"""

    def test_replace_simple_image(self):
        """単純な画像URLを置換"""
        markdown = "![alt text](https://example.com/image.png)"
        mapping = {"https://example.com/image.png": "images/local.png"}

        result = replace_markdown_image_urls(markdown, mapping)
        assert result == "![alt text](images/local.png)"

    def test_replace_image_with_title(self):
        """タイトル付き画像URLを置換"""
        markdown = '![alt](https://example.com/image.png "title")'
        mapping = {"https://example.com/image.png": "images/local.png"}

        result = replace_markdown_image_urls(markdown, mapping)
        assert result == '![alt](images/local.png "title")'

    def test_replace_multiple_images(self):
        """複数の画像URLを置換"""
        markdown = """
        ![img1](https://example.com/img1.png)
        ![img2](https://example.com/img2.jpg)
        """
        mapping = {
            "https://example.com/img1.png": "images/img1.png",
            "https://example.com/img2.jpg": "images/img2.jpg",
        }

        result = replace_markdown_image_urls(markdown, mapping)
        assert "images/img1.png" in result
        assert "images/img2.jpg" in result

    def test_keep_unmapped_urls(self):
        """マッピングにないURLはそのまま"""
        markdown = "![alt](https://example.com/image.png)"
        mapping = {}

        result = replace_markdown_image_urls(markdown, mapping)
        assert result == markdown


class TestReplaceInternalLinks:
    """replace_internal_links関数のテスト"""

    def test_replace_simple_link(self):
        """単純な内部リンクを置換"""
        markdown = "See Figure [1](https://arxiv.org/html/2301.12345#S1.F1)"
        result = replace_internal_links(markdown, "2301.12345")
        assert result == "See Figure [1](#S1.F1)"

    def test_replace_link_with_title(self):
        """タイトル付き内部リンクを置換"""
        markdown = 'See [Figure 1](https://arxiv.org/html/2301.12345#S1.F1 "Figure 1 title")'
        result = replace_internal_links(markdown, "2301.12345")
        assert result == 'See [Figure 1](#S1.F1 "Figure 1 title")'

    def test_replace_multiple_links(self):
        """複数の内部リンクを置換"""
        markdown = """
        See Figure [1](https://arxiv.org/html/2301.12345#S1.F1) and
        Table [2](https://arxiv.org/html/2301.12345#S2.T1).
        """
        result = replace_internal_links(markdown, "2301.12345")
        assert "[1](#S1.F1)" in result
        assert "[2](#S2.T1)" in result
        assert "arxiv.org" not in result

    def test_keep_external_links(self):
        """外部リンクはそのまま"""
        markdown = "See [external](https://example.com)"
        result = replace_internal_links(markdown, "2301.12345")
        assert result == markdown

    def test_different_paper_id_not_replaced(self):
        """異なる論文IDのリンクは置換しない"""
        markdown = "See [Figure](https://arxiv.org/html/9999.99999#S1.F1)"
        result = replace_internal_links(markdown, "2301.12345")
        assert result == markdown


class TestProcessImages:
    """process_images関数のテスト"""

    @patch("src.paper_reading_assistant.images.download_image")
    @patch("src.paper_reading_assistant.images.extract_image_urls")
    def test_process_images_success(self, mock_extract, mock_download):
        """画像処理の正常系"""
        # モックの設定
        mock_extract.return_value = [
            "https://example.com/img1.png",
            "https://example.com/img2.jpg"
        ]
        mock_download.return_value = b"image_data"

        # OutputManagerのモック
        mock_output_manager = Mock()
        mock_output_manager.save_binary = Mock()

        # 一時ディレクトリ
        images_dir = Path("/tmp/test_images")

        # 実行
        result = process_images(
            "<html><img src='img1.png'/></html>",
            "2301.12345",
            images_dir,
            mock_output_manager
        )

        # 検証: 絶対URLと相対パスの両方がマッピングに含まれる
        assert len(result) == 4  # 絶対URL 2つ + 相対パス 2つ
        assert "https://example.com/img1.png" in result
        assert "img1.png" in result
        assert "https://example.com/img2.jpg" in result
        assert "img2.jpg" in result
        assert result["https://example.com/img1.png"] == "images/2301.12345_img_1.png"
        assert result["img1.png"] == "images/2301.12345_img_1.png"
        assert result["https://example.com/img2.jpg"] == "images/2301.12345_img_2.jpg"
        assert result["img2.jpg"] == "images/2301.12345_img_2.jpg"
        assert mock_output_manager.save_binary.call_count == 2

    @patch("src.paper_reading_assistant.images.download_image")
    @patch("src.paper_reading_assistant.images.extract_image_urls")
    def test_process_images_with_failure(self, mock_extract, mock_download):
        """画像ダウンロード失敗時はスキップ"""
        # モックの設定
        mock_extract.return_value = [
            "https://example.com/img1.png",
            "https://example.com/img2.jpg"
        ]
        # 最初は成功、2番目は失敗
        mock_download.side_effect = [b"image_data", None]

        # OutputManagerのモック
        mock_output_manager = Mock()
        mock_output_manager.save_binary = Mock()

        # 一時ディレクトリ
        images_dir = Path("/tmp/test_images")

        # 実行
        result = process_images(
            "<html></html>",
            "2301.12345",
            images_dir,
            mock_output_manager
        )

        # 検証: 成功した1つのみ（絶対URLと相対パスの両方）
        assert len(result) == 2
        assert "https://example.com/img1.png" in result
        assert "img1.png" in result
        assert mock_output_manager.save_binary.call_count == 1

    @patch("src.paper_reading_assistant.images.extract_image_urls")
    def test_process_images_no_images(self, mock_extract):
        """画像がない場合は空のマッピング"""
        mock_extract.return_value = []

        mock_output_manager = Mock()
        images_dir = Path("/tmp/test_images")

        result = process_images(
            "<html></html>",
            "2301.12345",
            images_dir,
            mock_output_manager
        )

        assert result == {}
        assert mock_output_manager.save_binary.call_count == 0
