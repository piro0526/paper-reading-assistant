"""
Markdown整形・正規化
"""
import re


def clean_equation_tables(markdown: str) -> str:
    """
    テーブル形式の数式をMarkdown数式ブロックに変換

    arXivのHTMLには数式が複数の表現（LaTeX、Unicode、アクセシビリティテキスト）で
    テーブル内に含まれている。LaTeX形式のみを抽出して整形する。

    Args:
        markdown: Markdownテキスト

    Returns:
        数式を整形したMarkdown
    """
    # パターン: テーブル形式の数式を検出
    # |  |  |  |  |
    # | --- | --- | --- | --- |
    # |  | [混在した数式] |  | (番号) |
    pattern = r'\|\s+\|\s+\|\s+\|\s+\|\n\|\s*---\s*\|\s*---\s*\|\s*---\s*\|\s*---\s*\|\n\|\s+\|\s+(.+?)\s+\|\s+\|\s*(?:\((\d+)\))?\s*\|'

    def replace_equation(match):
        equation_text = match.group(1)
        equation_number = match.group(2)

        # LaTeX形式の部分を抽出（バックスラッシュを含む部分）
        # パターン: 最初の非ASCII文字（Unicodeの数式文字）の前で分割し、
        # その後にLaTeXコマンドを含む部分を抽出

        # まず、カンマで分割して複数の表現を分離
        parts = equation_text.split(',')

        latex_eq = None
        for part in parts:
            # LaTeXコマンド（\alpha, \beta など）を含む部分を探す
            if '\\' in part and any(cmd in part for cmd in ['\\alpha', '\\beta', '\\gamma', '\\delta', '\\theta', '\\sigma', '\\mathbf', '\\log', '\\frac', '\\sum', '\\int']):
                # Unicode文字（U+0080以降）を削除
                clean_part = ''.join(char for char in part if ord(char) < 128 or char == '\\')
                # アクセシビリティテキスト（italic_, start_POSTSUBSCRIPT など）を削除
                clean_part = re.sub(r'italic_\w+', '', clean_part)
                clean_part = re.sub(r'start_\w+', '', clean_part)
                clean_part = re.sub(r'end_\w+', '', clean_part)
                clean_part = re.sub(r'roman_\w+', '', clean_part)
                clean_part = re.sub(r'bold_\w+', '', clean_part)
                # 連続する空白を1つに
                clean_part = re.sub(r'\s+', ' ', clean_part)
                # 不要な ~{} を削除
                clean_part = re.sub(r'~\{\}', ' ', clean_part)
                clean_part = clean_part.strip()

                if clean_part:
                    latex_eq = clean_part
                    break

        if latex_eq:
            # 数式ブロックとして整形（前後の改行は1つだけ）
            if equation_number:
                return f'\n$$\n{latex_eq} \\tag{{{equation_number}}}\n$$\n'
            else:
                return f'\n$$\n{latex_eq}\n$$\n'

        # LaTeX形式が見つからない場合はそのまま
        return match.group(0)

    markdown = re.sub(pattern, replace_equation, markdown, flags=re.DOTALL)

    return markdown


def clean_math_blocks(markdown: str) -> str:
    """
    数式ブロック内のUnicode文字やアクセシビリティテキストを削除

    Args:
        markdown: Markdownテキスト

    Returns:
        クリーンアップ後のMarkdown
    """
    def clean_math_content(match):
        content = match.group(1)

        # Unicode数式文字（U+1D400以降の数学用英数字記号）を削除
        content = re.sub(r'[\U0001D400-\U0001D7FF]+', '', content)
        # その他の非ASCII文字（基本的なLaTeX記号を除く）を削除
        content = ''.join(char for char in content if ord(char) < 128 or char in '\\{}[]()^_')
        # アクセシビリティテキストを削除（単一文字の変数名にも対応）
        content = re.sub(r'italic_\w+', '', content)
        content = re.sub(r'start_\w+', '', content)
        content = re.sub(r'end_\w+', '', content)
        content = re.sub(r'roman_\w+', '', content)
        content = re.sub(r'bold_\w+', '', content)
        # 連続する空白を1つに
        content = re.sub(r'\s+', ' ', content)
        content = content.strip()

        return f'$$\n{content}\n$$'

    # $$で囲まれた数式ブロックをクリーンアップ
    markdown = re.sub(r'\$\$(.*?)\$\$', clean_math_content, markdown, flags=re.DOTALL)

    return markdown


def normalize_markdown(markdown: str) -> str:
    """
    Markdownを整形・正規化

    Args:
        markdown: 変換直後のMarkdown

    Returns:
        整形後のMarkdown
    """
    # テーブル形式の数式を整形
    markdown = clean_equation_tables(markdown)

    # 数式ブロック内をクリーンアップ
    markdown = clean_math_blocks(markdown)

    # 通常のテキスト内のUnicode数式文字を削除
    # Unicode数式文字（U+1D400-U+1D7FF）を削除
    markdown = re.sub(r'[\U0001D400-\U0001D7FF]+', '', markdown)

    # ギリシャ文字などの非ASCII数学記号を削除（U+0370-U+03FF: Greek, U+2000-U+206F: General Punctuation including invisible operators）
    markdown = re.sub(r'[α-ωΑ-Ω\u2060-\u206F]+', '', markdown)

    # 孤立したアクセシビリティテキストを削除（エスケープされた\_と通常の_の両方に対応）
    # [_\\]+ は _ または \_ のいずれかにマッチ
    markdown = re.sub(r'italic[\\_]+[^\s]+', '', markdown)
    markdown = re.sub(r'start[\\_]+[A-Z]+', '', markdown)
    markdown = re.sub(r'end[\\_]+[A-Z]+', '', markdown)
    markdown = re.sub(r'roman[\\_]+[^\s]+', '', markdown)
    markdown = re.sub(r'bold[\\_]+[^\s]+', '', markdown)
    markdown = re.sub(r'subscript', '', markdown)

    # 連続するスペースを1つに（削除後の余分なスペースをクリーンアップ）
    markdown = re.sub(r'  +', ' ', markdown)

    # LaTeX表記をインライン数式に変換（段階的に処理）

    # ステップ1: \mathbf{...}\_{...} のような複合パターンを1つのインライン数式に
    # まず、複合パターンの前の重複接頭辞を削除
    # 例: bc\mathbf{o}\_{bc} → \mathbf{o}\_{bc}
    markdown = re.sub(r'[a-z]+\\mathbf', r'\\mathbf', markdown)
    # 複合パターンを変換: \mathbf{o}\_{bc} → $\mathbf{o}_{bc}$
    markdown = re.sub(r'\\mathbf\{([^}]+)\}\\([_\^])\{([^}]+)\}', r'$\\mathbf{\1}\2{\3}$', markdown)

    # ステップ2: 単独の \mathbf{...} をインライン数式に（ただし$の直後にある場合は除外）
    markdown = re.sub(r'(?<!\$)\\mathbf\{([^}]+)\}', r'$\\mathbf{\1}$', markdown)

    # ステップ3: 変数名 + \_{...} または \^{...} の前の重複接頭辞を削除
    # 例: LbcL\_{bc} → L\_{bc}, rbcr\_{bc} → r\_{bc}
    # パターン: 複数文字 + (1文字 + \_{...})  → (1文字 + \_{...})
    markdown = re.sub(r'[A-Za-z]+([A-Za-z]\\[_\^]\{[^}]+\})', r'\1', markdown)

    # ステップ4: 変数名 + \_{...} または \^{...} をインライン数式に（ただし$の直後にある場合は除外）
    # 例: L\_{bc} → $L_{bc}$
    markdown = re.sub(r'(?<!\$)([A-Za-z])\\([_\^])\{([^}]+)\}', r'$\1\2{\3}$', markdown)

    # ステップ5: $$ブロック内のインライン数式マーカー($...$)を削除
    # $$...$$内では$...$は不要（すでに数式ブロック内）
    def remove_inline_in_block(match):
        block_content = match.group(1)
        # $...$を削除（ただしLaTeX自体は保持）
        block_content = re.sub(r'\$([^\$]+)\$', r'\1', block_content)
        return f'$$\n{block_content}\n$$'

    markdown = re.sub(r'\$\$(.*?)\$\$', remove_inline_in_block, markdown, flags=re.DOTALL)

    # 連続する空行を最大2つまでに制限
    markdown = re.sub(r'\n{3,}', '\n\n', markdown)

    # 行末の余分な空白を削除
    markdown = re.sub(r' +\n', '\n', markdown)

    # 見出しの前後に空行を確保
    markdown = re.sub(r'([^\n])\n(#{1,6} )', r'\1\n\n\2', markdown)
    markdown = re.sub(r'(#{1,6} .+)\n([^\n#])', r'\1\n\n\2', markdown)

    # リスト項目の整形
    markdown = re.sub(r'\n([\*\-\+] )', r'\n\1', markdown)

    # 数式ブロックの前後に空行を確保（1つだけ）
    markdown = re.sub(r'([^\n])\n(\$\$)', r'\1\n\n\2', markdown)
    markdown = re.sub(r'(\$\$)\n([^\n$])', r'\1\n\n\2', markdown)

    # 数式ブロック内の空行を削除（上記の処理後に実行）
    # $$\n\n(content) → $$\n(content)
    # (content)\n\n$$ → (content)\n$$
    markdown = re.sub(r'(\$\$)\n\s*\n+', r'\1\n', markdown)  # $$の直後の空行を削除
    markdown = re.sub(r'\n\s*\n+(\$\$)', r'\n\1', markdown)  # $$の直前の空行を削除

    # 先頭と末尾の空白を削除
    markdown = markdown.strip()

    return markdown


def validate_markdown(markdown: str) -> bool:
    """
    Markdownの品質を簡易チェック

    Args:
        markdown: Markdownコンテンツ

    Returns:
        品質が十分な場合True
    """
    # 最低文字数チェック（500文字以上）
    if len(markdown) < 500:
        return False

    # 見出しが少なくとも1つ存在するかチェック
    if not re.search(r'^#{1,6} .+', markdown, re.MULTILINE):
        return False

    return True
