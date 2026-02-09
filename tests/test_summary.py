"""
summary.pyのテスト
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
import os

from src.paper_reading_assistant.summary import (
    generate_summary,
    SummaryError,
)


class TestGenerateSummary:
    """generate_summary関数のテスト"""

    @patch("src.paper_reading_assistant.summary.genai")
    def test_generate_summary_success(self, mock_genai):
        """要旨生成成功"""
        # モックの設定
        mock_model = Mock()
        mock_response = Mock()
        mock_response.text = "Generated summary text"
        mock_model.generate_content.return_value = mock_response
        mock_genai.GenerativeModel.return_value = mock_model

        paper_markdown = "# Title\n\nThis is a test paper."
        api_key = "test-api-key"

        result = generate_summary(paper_markdown, api_key=api_key)

        assert result == "Generated summary text"
        mock_genai.configure.assert_called_once_with(api_key=api_key)
        mock_genai.GenerativeModel.assert_called_once()
        mock_model.generate_content.assert_called_once()

    @patch("src.paper_reading_assistant.summary.genai")
    def test_generate_summary_with_env_api_key(self, mock_genai, monkeypatch):
        """環境変数からAPIキーを取得"""
        monkeypatch.setenv("GEMINI_API_KEY", "env-api-key")

        mock_model = Mock()
        mock_response = Mock()
        mock_response.text = "Summary"
        mock_model.generate_content.return_value = mock_response
        mock_genai.GenerativeModel.return_value = mock_model

        result = generate_summary("# Test")

        assert result == "Summary"
        mock_genai.configure.assert_called_once()

    @patch("src.paper_reading_assistant.summary.genai")
    def test_generate_summary_no_api_key(self, mock_genai, monkeypatch):
        """APIキーが設定されていない場合"""
        monkeypatch.delenv("GEMINI_API_KEY", raising=False)

        with pytest.raises(SummaryError, match="GEMINI_API_KEY is not set"):
            generate_summary("# Test")

    @patch("src.paper_reading_assistant.summary.genai")
    def test_generate_summary_empty_response(self, mock_genai):
        """空のレスポンスの場合"""
        mock_model = Mock()
        mock_response = Mock()
        mock_response.text = ""
        mock_model.generate_content.return_value = mock_response
        mock_genai.GenerativeModel.return_value = mock_model

        with pytest.raises(SummaryError, match="Empty response"):
            generate_summary("# Test", api_key="test-key")

    @patch("src.paper_reading_assistant.summary.genai")
    def test_generate_summary_api_error(self, mock_genai):
        """API呼び出しエラー"""
        mock_model = Mock()
        mock_model.generate_content.side_effect = Exception("API Error")
        mock_genai.GenerativeModel.return_value = mock_model

        with pytest.raises(SummaryError, match="Failed to generate summary"):
            generate_summary("# Test", api_key="test-key")
