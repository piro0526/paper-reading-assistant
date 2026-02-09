# 実装プラン: arXivリンクから要約/音声までの自動化

## 目的
arXivのリンクを入力すると、以下を自動生成するアプリを作る。
1. 論文全体のMarkdownファイル
2. 論文全体の要旨プレーンテキスト（Gemini APIで生成）
3. 要旨の音声ファイル（Gemini TTSで生成）

## 前提・制約
- 対象はarXivでHTML形式が提供されている論文。
- HTML→Markdown変換後の精度が要旨と音声の品質に直結する。
- 中間ファイル（要旨）は再編集不要のため、プレーンテキストのみを作成する。
- 失敗時のリトライや手動介入ポイントを設ける。
- 入力URLは `https://arxiv.org/abs/...` のみを対象とする。
- 出力先は `output/{paper_id}/` に固定する。
- 要旨は音声文字起こしで約3分程度になる長さを目標とする。

## 成果物
- `output/{paper_id}/paper.md`（論文全体のMarkdown）
- `output/{paper_id}/summary.txt`（要旨プレーンテキスト）
- `output/{paper_id}/summary.mp3` または `summary.wav`
- 実行ログ（`output/{paper_id}/run.log`）

## フォルダ構成（案）
```
paper-reading-assistant/
├── src/
│   └── paper_reading_assistant/
│       ├── __init__.py        # パッケージ初期化
│       ├── cli.py             # 引数解析・CLI実行制御
│       ├── pipeline.py        # パイプライン全体のオーケストレーション
│       ├── arxiv.py           # URL解析・HTML存在確認・HTML取得
│       ├── convert.py         # HTML→Markdown変換
│       ├── normalize.py       # Markdown整形・正規化
│       ├── summary.py         # Gemini要旨生成（プレーンテキスト）
│       ├── tts.py             # Gemini TTS生成
│       ├── io.py              # 入出力・パス管理
│       └── logging.py         # ログ設定
├── output/                    # 生成物の保存先
├── plans/                     # 実装プラン
├── tests/                     # テスト
└── main.py                    # CLIエントリーポイント
```

## アーキテクチャ概要
- CLIでarXivリンクを受け取る
- パイプライン実行ステップ:
  1) arXiv HTML取得
  2) HTML→Markdown変換
  3) 変換後Markdownの正規化・整形
  4) Gemini APIで要旨生成
  5) Gemini TTSで音声生成
  6) 成果物の保存

## 実装ステップ

### 1. 入力/識別子処理
- arXiv URLから `paper_id` を抽出。
- HTML版が提供されているかを確認し、無ければ終了する。

### 2. HTML取得
- arXivのHTMLページを取得。
- 取得失敗時のリトライ（指数バックオフ）。

### 3. HTML→Markdown変換
- HTMLの本文部分だけを抽出。
- html-to-markdownライブラリ or `pandoc` を利用。
- 数式・図表・参考文献の扱いを明確化。

### 4. Markdown整形
- 変換後のMarkdownを正規化:
  - 連続空白・不要な改行の整理
  - 見出し階層の調整
  - 数式ブロックの整形

### 5. Gemini APIで要旨生成
- プロンプト設計:
  - 「論文全体の主張・貢献・背景・方法・結果・限界」を含む要旨
  - 音声化を前提に、冗長でなく通しで読める文章
- 出力は `summary.txt` に保存。

### 6. Gemini TTSで音声生成
- `summary.txt` を入力し音声生成。
- 長文入力に対応した分割/結合処理。
- 音声ファイルを保存。

### 7. エラーハンドリング・品質管理
- 各ステップの失敗をログに記録。
- 変換品質の簡易チェック:
  - 文字数・節数の最低条件
  - 要旨の長さチェック
- 失敗時に中間ファイルを残す。

## 技術選定案
- 言語: Python
- HTML取得: `httpx` or `requests`
- HTML→Markdown変換: `pandoc`
- Gemini API: `google-generativeai` SDK
- TTS: Gemini TTS API

## MVP優先度
1. arXiv HTML取得とHTML→Markdown変換
2. Gemini要旨生成
3. Gemini TTS生成
4. ログとエラーハンドリング強化

## リスクと対策
- HTML構造変更: HTML抽出のロバスト化
- 変換品質低下: 事前の整形処理を強化
- TTS品質: 要旨生成プロンプトの改善
