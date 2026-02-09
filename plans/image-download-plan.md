# 画像ダウンロード機能 実装プラン

## 目的
- arXiv HTML内の画像を取得し、ローカルに保存してMarkdownの画像参照をローカルパスに置換する。
- デフォルトでON（CLIでOFFにできる）。

## 前提
- HTML取得は `arxiv.fetch_html` で実施済み。
- HTML→Markdown変換は `convert.html_to_markdown`（markdownify）で実施。
- 出力は `OutputManager` に集約。

## 仕様
- 保存先: `output/{paper_id}/images/`
- ファイル名: 論文IDベース（例: `{paper_id}_img_{index}.{ext}`）
- Markdown内の画像URLは保存先の相対パス（`images/<filename>`）に置換
- 常時有効（OFFにするCLIオプションは用意しない）

## 実装ステップ
1. 画像抽出とURL解決
- HTMLから `img[src]` を抽出
- `src` が相対の場合は `https://arxiv.org/html/{paper_id}` を基準に絶対URL化
- 重複URLは除外

2. ダウンロード処理
- 画像を `httpx.get` で取得（リトライ/タイムアウトは既存 `arxiv.fetch_html` と同等の方針）
- Content-Type とURL拡張子から保存拡張子を決定
- `OutputManager.save_binary` で保存
- 失敗時はログに記録し、パイプライン自体は継続

3. Markdownの画像URL置換
- `![](<url>)` / `![](<url> "title")` を対象にURLをローカルに置換
- 置換マップ: `original_url -> images/<filename>`

4. パイプライン統合
- `pipeline.py` に画像処理ステップを追加（HTML取得直後〜Markdown保存前）

5. I/O拡張
- `OutputManager` に `images_dir` を追加し `setup()` 内で作成

6. テスト
- URL解決（相対/絶対）
- ファイル保存・命名
- Markdown置換
- 画像取得失敗時の挙動（ログ出力、パイプライン継続）

7. ドキュメント更新
- `README.md` に画像出力とCLIオプションを追記
- `CLAUDE.md` の出力構造に `images/` を追記

## 影響ファイル
- 追加: `src/paper_reading_assistant/images.py`（新規ユーティリティ）
- 変更: `src/paper_reading_assistant/pipeline.py`
- 変更: `src/paper_reading_assistant/io.py`
- 変更: `src/paper_reading_assistant/cli.py`（変更なしでも可）
- 変更: `README.md`, `CLAUDE.md`
- 追加: `tests/test_images.py`
