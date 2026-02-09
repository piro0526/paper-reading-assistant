"""
arxiv.pyのテスト
"""
import pytest
from unittest.mock import Mock, patch

from src.paper_reading_assistant.arxiv import (
    extract_paper_id,
    check_html_availability,
    fetch_html,
    ArxivError,
)


class TestExtractPaperId:
    """extract_paper_id関数のテスト"""

    def test_extract_from_abs_url(self):
        """通常のarXiv URLから論文IDを抽出"""
        url = "https://arxiv.org/abs/2301.12345"
        assert extract_paper_id(url) == "2301.12345"

    def test_extract_from_abs_url_with_version(self):
        """バージョン付きURLから論文IDを抽出"""
        url = "https://arxiv.org/abs/2301.12345v2"
        assert extract_paper_id(url) == "2301.12345v2"

    def test_extract_from_url_with_path(self):
        """パスが含まれるURLから論文IDを抽出"""
        url = "https://arxiv.org/abs/2301.12345?context=cs"
        assert extract_paper_id(url) == "2301.12345"

    def test_invalid_url(self):
        """不正なURLの場合はエラー"""
        with pytest.raises(ArxivError, match="Invalid arXiv URL"):
            extract_paper_id("https://example.com/paper")


class TestCheckHtmlAvailability:
    """check_html_availability関数のテスト"""

    @patch("src.paper_reading_assistant.arxiv.httpx.head")
    def test_html_available(self, mock_head):
        """HTML版が利用可能な場合"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_head.return_value = mock_response

        assert check_html_availability("2301.12345") is True
        mock_head.assert_called_once()

    @patch("src.paper_reading_assistant.arxiv.httpx.head")
    def test_html_not_available(self, mock_head):
        """HTML版が利用不可の場合"""
        mock_response = Mock()
        mock_response.status_code = 404
        mock_head.return_value = mock_response

        assert check_html_availability("2301.12345") is False

    @patch("src.paper_reading_assistant.arxiv.httpx.head")
    def test_network_error(self, mock_head):
        """ネットワークエラーの場合"""
        import httpx
        mock_head.side_effect = httpx.RequestError("Network error")

        assert check_html_availability("2301.12345") is False


class TestFetchHtml:
    """fetch_html関数のテスト"""

    @patch("src.paper_reading_assistant.arxiv.httpx.get")
    def test_fetch_success(self, mock_get):
        """HTML取得成功"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = "<html>Paper content</html>"
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response

        result = fetch_html("2301.12345")
        assert result == "<html>Paper content</html>"

    @patch("src.paper_reading_assistant.arxiv.httpx.get")
    def test_fetch_not_found(self, mock_get):
        """論文が見つからない場合"""
        import httpx
        mock_response = Mock()
        mock_response.status_code = 404
        error = httpx.HTTPStatusError("Not found", request=Mock(), response=mock_response)
        mock_get.return_value.raise_for_status.side_effect = error

        with pytest.raises(ArxivError, match="HTML version not found"):
            fetch_html("2301.12345")

    @patch("src.paper_reading_assistant.arxiv.httpx.get")
    @patch("src.paper_reading_assistant.arxiv.time.sleep")
    def test_fetch_with_retry(self, mock_sleep, mock_get):
        """リトライ後に成功"""
        import httpx

        # 最初は失敗、2回目は成功
        mock_response_success = Mock()
        mock_response_success.status_code = 200
        mock_response_success.text = "<html>Success</html>"
        mock_response_success.raise_for_status = Mock()

        mock_get.side_effect = [
            httpx.RequestError("Network error"),
            mock_response_success,
        ]

        result = fetch_html("2301.12345")
        assert result == "<html>Success</html>"
        assert mock_get.call_count == 2
