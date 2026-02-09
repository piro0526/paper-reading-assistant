"""
Gemini TTSを使った音声生成
"""
import io
import os
import wave
from typing import Optional

import google.generativeai as genai


class TTSError(Exception):
    """TTS生成エラー"""
    pass


def generate_audio(
    text: str,
    api_key: Optional[str] = None,
    model_name: str = "gemini-2.5-flash-preview-tts",
    voice_name: str = "Puck"
) -> bytes:
    """
    テキストから音声を生成

    Args:
        text: 音声化するテキスト
        api_key: Gemini API Key（Noneの場合は環境変数から取得）
        model_name: 使用するGeminiモデル
        voice_name: 使用する音声名

    Returns:
        生成された音声データ（バイナリ）

    Raises:
        TTSError: 音声生成に失敗した場合
    """
    # API Keyの設定
    if api_key:
        genai.configure(api_key=api_key)
    else:
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise TTSError("GEMINI_API_KEY is not set")
        genai.configure(api_key=api_key)

    try:
        # モデルの初期化
        model = genai.GenerativeModel(model_name)

        # 音声生成の設定
        generation_config = {
            "response_modalities": ["AUDIO"],
            "speech_config": {
                "voice_config": {
                    "prebuilt_voice_config": {
                        "voice_name": voice_name
                    }
                }
            }
        }

        # 音声生成
        response = model.generate_content(
            text,
            generation_config=generation_config
        )

        # 音声データを取得
        if not response.candidates:
            raise TTSError("No candidates in response")

        candidate = response.candidates[0]
        if not candidate.content.parts:
            raise TTSError("No parts in candidate content")

        # 音声データを抽出（PCM形式）
        pcm_data = b""
        for part in candidate.content.parts:
            if hasattr(part, 'inline_data') and part.inline_data:
                pcm_data += part.inline_data.data

        if not pcm_data:
            raise TTSError("No audio data in response")

        # PCMデータをWAV形式に変換
        # Gemini TTS: 16-bit signed PCM, 24kHz, mono
        wav_buffer = io.BytesIO()
        with wave.open(wav_buffer, 'wb') as wav_file:
            wav_file.setnchannels(1)  # モノラル
            wav_file.setsampwidth(2)  # 16ビット = 2バイト
            wav_file.setframerate(24000)  # 24kHz
            wav_file.writeframes(pcm_data)

        return wav_buffer.getvalue()

    except Exception as e:
        raise TTSError(f"Failed to generate audio: {e}")
