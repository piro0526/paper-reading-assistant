"""
パイプライン全体のオーケストレーション
"""
import logging
from pathlib import Path
from typing import Optional

from . import arxiv, convert, images, normalize, summary, tts
from .io import OutputManager
from .logging import setup_logger


class PipelineError(Exception):
    """パイプラインエラー"""
    pass


class Pipeline:
    """論文処理パイプライン"""

    def __init__(
        self,
        arxiv_url: str,
        output_root: Optional[Path] = None,
        api_key: Optional[str] = None
    ):
        """
        Args:
            arxiv_url: arXivのURL
            output_root: 出力ルートディレクトリ
            api_key: Gemini API Key
        """
        self.arxiv_url = arxiv_url
        self.api_key = api_key

        # 論文IDを抽出
        self.paper_id = arxiv.extract_paper_id(arxiv_url)

        # 出力管理
        self.output_manager = OutputManager(self.paper_id, output_root)

        # ロガーの設定
        self.output_manager.setup()
        self.logger = setup_logger(
            log_file=self.output_manager.log_path
        )

    def run(self) -> None:
        """パイプライン全体を実行"""
        try:
            self.logger.info(f"Starting pipeline for paper {self.paper_id}")

            # 1. HTML版の存在確認
            self.logger.info("Checking HTML availability...")
            if not arxiv.check_html_availability(self.paper_id):
                raise PipelineError(f"HTML version not available for {self.paper_id}")

            # 2. HTML取得
            self.logger.info("Fetching HTML...")
            html_content = arxiv.fetch_html(self.paper_id)
            self.logger.info(f"Fetched HTML: {len(html_content)} characters")

            # 3. 画像のダウンロード
            self.logger.info("Processing images...")
            url_mapping = images.process_images(
                html_content,
                self.paper_id,
                self.output_manager.images_dir,
                self.output_manager
            )
            self.logger.info(f"Downloaded {len(url_mapping)} images")

            # 4. HTML→Markdown変換
            self.logger.info("Converting HTML to Markdown...")
            markdown = convert.html_to_markdown(html_content)
            self.logger.info(f"Converted to Markdown: {len(markdown)} characters")

            # 5. Markdown内の画像URLを置換
            if url_mapping:
                self.logger.info("Replacing image URLs in Markdown...")
                markdown = images.replace_markdown_image_urls(markdown, url_mapping)
                self.logger.info("Image URLs replaced")

            # 5.5. 論文内部参照リンクをローカルアンカーに置換
            self.logger.info("Replacing internal links with local anchors...")
            markdown = images.replace_internal_links(markdown, self.paper_id)
            self.logger.info("Internal links replaced")

            # 6. Markdown整形
            self.logger.info("Normalizing Markdown...")
            markdown = normalize.normalize_markdown(markdown)

            # 品質チェック
            if not normalize.validate_markdown(markdown):
                raise PipelineError("Markdown quality validation failed")

            # Markdownを保存
            self.logger.info("Saving Markdown...")
            self.output_manager.save_text(
                self.output_manager.paper_md_path,
                markdown
            )

            # 7. 要旨生成
            self.logger.info("Generating summary...")
            summary_text = summary.generate_summary(
                markdown,
                api_key=self.api_key
            )
            self.logger.info(f"Generated summary: {len(summary_text)} characters")

            # 要旨を保存
            self.logger.info("Saving summary...")
            self.output_manager.save_text(
                self.output_manager.summary_txt_path,
                summary_text
            )

            # 8. 音声生成
            self.logger.info("Generating audio...")
            audio_data = tts.generate_audio(
                summary_text,
                api_key=self.api_key
            )
            self.logger.info(f"Generated audio: {len(audio_data)} bytes")

            # 音声を保存
            self.logger.info("Saving audio...")
            self.output_manager.save_binary(
                self.output_manager.summary_audio_path,
                audio_data
            )

            self.logger.info("Pipeline completed successfully!")
            self.logger.info(f"Output directory: {self.output_manager.output_dir}")

        except Exception as e:
            self.logger.error(f"Pipeline failed: {e}", exc_info=True)
            raise PipelineError(f"Pipeline failed: {e}") from e
