"""
Gemini APIを使った要旨生成
"""
import os
from typing import Optional

import google.generativeai as genai


class SummaryError(Exception):
    """要旨生成エラー"""
    pass


SUMMARY_PROMPT = """
以下の論文のMarkdownテキストを読んで、音声で聞くための要旨を作成してください。

要件:
- 音声で聞いて理解できるように、通しで読める自然な文章にしてください
- 論文の主張、貢献、背景、方法、結果、限界を含めてください
- 約3分程度で読める長さ（日本語で800〜1200文字程度）にしてください
- 箇条書きは避け、段落形式で書いてください
- 専門用語は必要最小限にし、説明を加えてください

論文のMarkdown:
{paper_markdown}

要旨を作成してください:
"""


def generate_summary(
    paper_markdown: str,
    api_key: Optional[str] = None,
    model_name: str = "gemini-2.5-flash"
) -> str:
    """
    論文から要旨を生成

    Args:
        paper_markdown: 論文のMarkdownテキスト
        api_key: Gemini API Key（Noneの場合は環境変数から取得）
        model_name: 使用するGeminiモデル

    Returns:
        生成された要旨テキスト

    Raises:
        SummaryError: 要旨生成に失敗した場合
    """
    # API Keyの設定
    if api_key:
        genai.configure(api_key=api_key)
    else:
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise SummaryError("GEMINI_API_KEY is not set")
        genai.configure(api_key=api_key)

    try:
        # モデルの初期化
        model = genai.GenerativeModel(model_name)

        # プロンプトの作成
        prompt = SUMMARY_PROMPT.format(paper_markdown=paper_markdown)

        # 要旨生成
        response = model.generate_content(prompt)

        if not response.text:
            raise SummaryError("Empty response from Gemini API")

        return response.text.strip()

    except Exception as e:
        raise SummaryError(f"Failed to generate summary: {e}")
