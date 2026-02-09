"""
入出力・パス管理
"""
from pathlib import Path
from typing import Optional


class OutputManager:
    """出力ファイルの管理"""

    def __init__(self, paper_id: str, output_root: Optional[Path] = None):
        """
        Args:
            paper_id: 論文ID（arXivのID）
            output_root: 出力ルートディレクトリ（Noneの場合はoutput/）
        """
        self.paper_id = paper_id
        self.output_root = output_root or Path("output")
        self.output_dir = self.output_root / paper_id

    def setup(self) -> None:
        """出力ディレクトリを作成"""
        self.output_dir.mkdir(parents=True, exist_ok=True)

    @property
    def paper_md_path(self) -> Path:
        """論文全体のMarkdownファイルパス"""
        return self.output_dir / "paper.md"

    @property
    def summary_txt_path(self) -> Path:
        """要旨テキストファイルパス"""
        return self.output_dir / "summary.txt"

    @property
    def summary_audio_path(self) -> Path:
        """要旨音声ファイルパス"""
        return self.output_dir / "summary.wav"

    @property
    def log_path(self) -> Path:
        """実行ログファイルパス"""
        return self.output_dir / "run.log"

    @property
    def images_dir(self) -> Path:
        """画像保存ディレクトリパス"""
        return self.output_dir / "images"

    def save_text(self, path: Path, content: str) -> None:
        """
        テキストファイルを保存

        Args:
            path: 保存先パス
            content: 保存する内容
        """
        path.write_text(content, encoding='utf-8')

    def save_binary(self, path: Path, content: bytes) -> None:
        """
        バイナリファイルを保存

        Args:
            path: 保存先パス
            content: 保存する内容
        """
        path.write_bytes(content)
