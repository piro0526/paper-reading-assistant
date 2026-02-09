"""
CLI引数解析と実行制御
"""
import sys
from pathlib import Path
from typing import Optional

import click

from .pipeline import Pipeline, PipelineError


@click.command()
@click.argument('arxiv_url')
@click.option(
    '--output-dir',
    '-o',
    type=click.Path(path_type=Path),
    help='出力ディレクトリ（デフォルト: output/）'
)
@click.option(
    '--api-key',
    '-k',
    envvar='GEMINI_API_KEY',
    help='Gemini API Key（環境変数GEMINI_API_KEYからも読み込み可）'
)
def main(
    arxiv_url: str,
    output_dir: Optional[Path],
    api_key: Optional[str]
) -> None:
    """
    arXiv論文から要旨と音声を自動生成

    ARXIV_URL: arXivの論文URL（例: https://arxiv.org/abs/2301.12345）

    環境変数:
        GEMINI_API_KEY: Gemini APIキー
    """
    try:
        # パイプラインの実行
        pipeline = Pipeline(
            arxiv_url=arxiv_url,
            output_root=output_dir,
            api_key=api_key
        )
        pipeline.run()

        click.echo(f"\n成功: {pipeline.output_manager.output_dir}")
        click.echo(f"  - Markdown: {pipeline.output_manager.paper_md_path.name}")
        click.echo(f"  - 要旨: {pipeline.output_manager.summary_txt_path.name}")
        click.echo(f"  - 音声: {pipeline.output_manager.summary_audio_path.name}")

    except PipelineError as e:
        click.echo(f"エラー: {e}", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"予期しないエラー: {e}", err=True)
        sys.exit(1)


if __name__ == '__main__':
    main()
