"""
tts.pyのテスト
"""
import pytest
from unittest.mock import Mock, patch
import os

from src.paper_reading_assistant.tts import (
    generate_audio,
    TTSError,
)


class TestGenerateAudio:
    """generate_audio関数のテスト"""

    @patch("src.paper_reading_assistant.tts.genai")
    def test_generate_audio_success(self, mock_genai):
        """音声生成成功"""
        # モックの設定
        mock_model = Mock()
        mock_response = Mock()

        # 音声データを含むパートを作成
        mock_part = Mock()
        mock_inline_data = Mock()
        mock_inline_data.data = b"audio data"
        mock_part.inline_data = mock_inline_data

        mock_candidate = Mock()
        mock_candidate.content.parts = [mock_part]
        mock_response.candidates = [mock_candidate]

        mock_model.generate_content.return_value = mock_response
        mock_genai.GenerativeModel.return_value = mock_model

        text = "This is test text."
        api_key = "test-api-key"

        result = generate_audio(text, api_key=api_key)

        assert result == b"audio data"
        mock_genai.configure.assert_called_once_with(api_key=api_key)
        mock_model.generate_content.assert_called_once()

    @patch("src.paper_reading_assistant.tts.genai")
    def test_generate_audio_with_env_api_key(self, mock_genai, monkeypatch):
        """環境変数からAPIキーを取得"""
        monkeypatch.setenv("GEMINI_API_KEY", "env-api-key")

        mock_model = Mock()
        mock_response = Mock()

        mock_part = Mock()
        mock_inline_data = Mock()
        mock_inline_data.data = b"audio"
        mock_part.inline_data = mock_inline_data

        mock_candidate = Mock()
        mock_candidate.content.parts = [mock_part]
        mock_response.candidates = [mock_candidate]

        mock_model.generate_content.return_value = mock_response
        mock_genai.GenerativeModel.return_value = mock_model

        result = generate_audio("Test")

        assert result == b"audio"

    @patch("src.paper_reading_assistant.tts.genai")
    def test_generate_audio_no_api_key(self, mock_genai, monkeypatch):
        """APIキーが設定されていない場合"""
        monkeypatch.delenv("GEMINI_API_KEY", raising=False)

        with pytest.raises(TTSError, match="GEMINI_API_KEY is not set"):
            generate_audio("Test")

    @patch("src.paper_reading_assistant.tts.genai")
    def test_generate_audio_no_candidates(self, mock_genai):
        """候補がない場合"""
        mock_model = Mock()
        mock_response = Mock()
        mock_response.candidates = []
        mock_model.generate_content.return_value = mock_response
        mock_genai.GenerativeModel.return_value = mock_model

        with pytest.raises(TTSError, match="No candidates"):
            generate_audio("Test", api_key="test-key")

    @patch("src.paper_reading_assistant.tts.genai")
    def test_generate_audio_no_parts(self, mock_genai):
        """パートがない場合"""
        mock_model = Mock()
        mock_response = Mock()

        mock_candidate = Mock()
        mock_candidate.content.parts = []
        mock_response.candidates = [mock_candidate]

        mock_model.generate_content.return_value = mock_response
        mock_genai.GenerativeModel.return_value = mock_model

        with pytest.raises(TTSError, match="No parts"):
            generate_audio("Test", api_key="test-key")

    @patch("src.paper_reading_assistant.tts.genai")
    def test_generate_audio_no_audio_data(self, mock_genai):
        """音声データがない場合"""
        mock_model = Mock()
        mock_response = Mock()

        mock_part = Mock()
        mock_part.inline_data = None

        mock_candidate = Mock()
        mock_candidate.content.parts = [mock_part]
        mock_response.candidates = [mock_candidate]

        mock_model.generate_content.return_value = mock_response
        mock_genai.GenerativeModel.return_value = mock_model

        with pytest.raises(TTSError, match="No audio data"):
            generate_audio("Test", api_key="test-key")
