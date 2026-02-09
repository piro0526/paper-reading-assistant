"""
io.pyのテスト
"""
import pytest
from pathlib import Path
import tempfile
import shutil

from src.paper_reading_assistant.io import OutputManager


class TestOutputManager:
    """OutputManagerクラスのテスト"""

    def setup_method(self):
        """各テストの前に一時ディレクトリを作成"""
        self.temp_dir = Path(tempfile.mkdtemp())

    def teardown_method(self):
        """各テストの後に一時ディレクトリを削除"""
        if self.temp_dir.exists():
            shutil.rmtree(self.temp_dir)

    def test_init(self):
        """初期化のテスト"""
        manager = OutputManager("2301.12345", self.temp_dir)
        assert manager.paper_id == "2301.12345"
        assert manager.output_root == self.temp_dir
        assert manager.output_dir == self.temp_dir / "2301.12345"

    def test_init_default_output_root(self):
        """デフォルトの出力ルートディレクトリ"""
        manager = OutputManager("2301.12345")
        assert manager.output_root == Path("output")

    def test_setup(self):
        """出力ディレクトリの作成"""
        manager = OutputManager("2301.12345", self.temp_dir)
        manager.setup()
        assert manager.output_dir.exists()
        assert manager.output_dir.is_dir()

    def test_paper_md_path(self):
        """論文Markdownファイルのパス"""
        manager = OutputManager("2301.12345", self.temp_dir)
        expected = self.temp_dir / "2301.12345" / "paper.md"
        assert manager.paper_md_path == expected

    def test_summary_txt_path(self):
        """要旨テキストファイルのパス"""
        manager = OutputManager("2301.12345", self.temp_dir)
        expected = self.temp_dir / "2301.12345" / "summary.txt"
        assert manager.summary_txt_path == expected

    def test_summary_audio_path(self):
        """要旨音声ファイルのパス"""
        manager = OutputManager("2301.12345", self.temp_dir)
        expected = self.temp_dir / "2301.12345" / "summary.mp3"
        assert manager.summary_audio_path == expected

    def test_log_path(self):
        """ログファイルのパス"""
        manager = OutputManager("2301.12345", self.temp_dir)
        expected = self.temp_dir / "2301.12345" / "run.log"
        assert manager.log_path == expected

    def test_save_text(self):
        """テキストファイルの保存"""
        manager = OutputManager("2301.12345", self.temp_dir)
        manager.setup()

        test_path = manager.output_dir / "test.txt"
        test_content = "Test content with 日本語"

        manager.save_text(test_path, test_content)

        assert test_path.exists()
        assert test_path.read_text(encoding='utf-8') == test_content

    def test_save_binary(self):
        """バイナリファイルの保存"""
        manager = OutputManager("2301.12345", self.temp_dir)
        manager.setup()

        test_path = manager.output_dir / "test.bin"
        test_content = b"\x00\x01\x02\x03"

        manager.save_binary(test_path, test_content)

        assert test_path.exists()
        assert test_path.read_bytes() == test_content
