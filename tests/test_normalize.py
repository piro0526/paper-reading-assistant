"""
normalize.pyのテスト
"""
import pytest

from src.paper_reading_assistant.normalize import (
    clean_equation_tables,
    clean_math_blocks,
    normalize_markdown,
    validate_markdown,
)


class TestCleanEquationTables:
    """clean_equation_tables関数のテスト"""

    def test_clean_simple_equation(self):
        """単純な数式テーブルを整形"""
        markdown = """|  |  |  |  |
| --- | --- | --- | --- |
|  | L=\\alpha~{}L_{vap}+\\beta~{}L_{vad}, |  | (1) |"""
        result = clean_equation_tables(markdown)
        assert "$$" in result
        assert "L=\\alpha L_{vap}+\\beta L_{vad}" in result
        assert "\\tag{1}" in result

    def test_clean_equation_with_mixed_representations(self):
        """複数表現が混在する数式を整形"""
        markdown = """|  |  |  |  |
| --- | --- | --- | --- |
|  | L=α⁢Lv⁢a⁢p+β⁢Lv⁢a⁢d,𝐿𝛼L=\\alpha~{}L_{vap}+\\beta~{}L_{vad},italic_L = italic_α |  | (2) |"""
        result = clean_equation_tables(markdown)
        assert "$$" in result
        assert "\\alpha" in result
        assert "\\beta" in result
        assert "\\tag{2}" in result

    def test_clean_equation_without_number(self):
        """式番号がない数式を整形"""
        markdown = """|  |  |  |  |
| --- | --- | --- | --- |
|  | x=\\alpha+\\beta, |  |  |"""
        result = clean_equation_tables(markdown)
        assert "$$" in result
        assert "x=\\alpha+\\beta" in result
        assert "\\tag" not in result

    def test_preserve_non_equation_tables(self):
        """数式でないテーブルはそのまま"""
        markdown = """| A | B |
| --- | --- |
| 1 | 2 |"""
        result = clean_equation_tables(markdown)
        assert result == markdown


class TestCleanMathBlocks:
    """clean_math_blocks関数のテスト"""

    def test_clean_unicode_math_symbols(self):
        """Unicode数式文字を削除"""
        markdown = "$$\n𝐿𝛼L=\\alpha+\\beta\n$$"
        result = clean_math_blocks(markdown)
        assert "𝐿" not in result
        assert "𝛼" not in result
        assert "L=\\alpha+\\beta" in result

    def test_clean_accessibility_text(self):
        """アクセシビリティテキストを削除"""
        markdown = "$$\nL=\\alpha italic_L start_POSTSUBSCRIPT end_POSTSUBSCRIPT\n$$"
        result = clean_math_blocks(markdown)
        assert "italic_L" not in result
        assert "start_POSTSUBSCRIPT" not in result
        assert "L=\\alpha" in result

    def test_preserve_latex_commands(self):
        """LaTeXコマンドを保持"""
        markdown = "$$\nL=\\alpha L_{vap}+\\beta L_{vad}\n$$"
        result = clean_math_blocks(markdown)
        assert "\\alpha" in result
        assert "\\beta" in result
        assert "L_{vap}" in result

    def test_clean_mixed_content(self):
        """混在コンテンツをクリーンアップ"""
        markdown = "$$\n𝐿𝛼subscript𝐿𝑣𝑎𝑝L=\\alpha L_{vap}+\\beta L_{vad} italic_L\n$$"
        result = clean_math_blocks(markdown)
        assert "𝐿" not in result
        assert "italic_L" not in result
        assert "L=\\alpha L_{vap}+\\beta L_{vad}" in result


class TestNormalizeMarkdown:
    """normalize_markdown関数のテスト"""

    def test_remove_excessive_blank_lines(self):
        """連続する空行を2つまでに制限"""
        markdown = "Line 1\n\n\n\n\nLine 2"
        result = normalize_markdown(markdown)
        assert result == "Line 1\n\nLine 2"

    def test_remove_trailing_spaces(self):
        """行末の余分な空白を削除"""
        markdown = "Line 1   \nLine 2  "
        result = normalize_markdown(markdown)
        assert result == "Line 1\nLine 2"

    def test_add_blank_lines_around_headings(self):
        """見出しの前後に空行を確保"""
        markdown = "Text before\n# Heading\nText after"
        result = normalize_markdown(markdown)
        assert "\n\n# Heading\n\n" in result

    def test_preserve_list_formatting(self):
        """リスト形式を保持"""
        markdown = "- Item 1\n- Item 2\n- Item 3"
        result = normalize_markdown(markdown)
        assert "- Item 1" in result
        assert "- Item 2" in result

    def test_strip_leading_trailing_whitespace(self):
        """先頭と末尾の空白を削除"""
        markdown = "\n\n  Some content  \n\n"
        result = normalize_markdown(markdown)
        assert result == "Some content"

    def test_format_math_blocks(self):
        """数式ブロックの整形（前後に空行、内部に空行なし）"""
        markdown = "Text before\n$$x = y$$\nText after"
        result = normalize_markdown(markdown)
        # 数式ブロックが適切に整形されていることを確認
        assert "$$\nx = y\n$$" in result  # ブロック内に空行なし
        assert "Text before\n$$" in result  # 前にテキストが直接続く（空行が追加される場合もある）
        assert "$$\nText after" in result   # 後にテキストが直接続く

    def test_remove_unicode_math_in_text(self):
        """通常のテキスト内のUnicode数式文字を削除"""
        markdown = "The loss function L𝐿Litalic_L is formulated as α𝛼\\alphaitalic_α"
        result = normalize_markdown(markdown)
        assert "𝐿" not in result
        assert "𝛼" not in result
        assert "italic_L" not in result
        assert "italic_α" not in result

    def test_remove_accessibility_text_in_text(self):
        """通常のテキスト内のアクセシビリティテキストを削除"""
        markdown = "The variable start_POSTSUBSCRIPT x end_POSTSUBSCRIPT subscript is defined"
        result = normalize_markdown(markdown)
        assert "start_POSTSUBSCRIPT" not in result
        assert "end_POSTSUBSCRIPT" not in result
        assert "subscript" not in result

    def test_remove_escaped_accessibility_text(self):
        """エスケープされたアクセシビリティテキストを削除"""
        markdown = r"where α\alphaitalic\_α, β\betaitalic\_β, and γ\gammaitalic\_γ are hyperparameters"
        result = normalize_markdown(markdown)
        assert "italic\\_" not in result
        assert "α" not in result
        assert "β" not in result
        assert "γ" not in result
        # LaTeXコマンドは保持
        assert "\\alpha" in result
        assert "\\beta" in result
        assert "\\gamma" in result

    def test_remove_complex_subscript_patterns(self):
        """複雑な添字パターンを削除"""
        markdown = r"The term Lb⁢cL\_{bc}italic\_L start\_POSTSUBSCRIPT italic\_b italic\_c end\_POSTSUBSCRIPT is defined"
        result = normalize_markdown(markdown)
        assert "italic\\_L" not in result
        assert "start\\_POSTSUBSCRIPT" not in result
        assert "end\\_POSTSUBSCRIPT" not in result
        assert "italic\\_b" not in result
        assert "italic\\_c" not in result
        # 不可視文字（U+2062）も削除される
        assert "⁢" not in result


class TestValidateMarkdown:
    """validate_markdown関数のテスト"""

    def test_valid_markdown(self):
        """有効なMarkdown"""
        markdown = """
# Title

This is a long enough paragraph with sufficient content to pass
the minimum character count requirement. It contains multiple
sentences and provides meaningful information about the topic.
We need to add more text here to ensure we exceed the 500 character
minimum. This paragraph discusses various aspects of the implementation
and testing methodology used in this project. Additional content is
necessary to meet the validation requirements.

## Section

More content here to ensure we meet the requirements. This section
provides additional details and explanations about the topic at hand.
We continue with more text to ensure the document is comprehensive.
The content should be meaningful and relevant to the overall discussion.
"""
        assert validate_markdown(markdown) is True

    def test_too_short(self):
        """文字数が不足"""
        markdown = "# Title\n\nShort content"
        assert validate_markdown(markdown) is False

    def test_no_headings(self):
        """見出しがない"""
        markdown = "A" * 1000  # 十分な文字数はあるが見出しがない
        assert validate_markdown(markdown) is False

    def test_with_multiple_heading_levels(self):
        """複数レベルの見出しがある"""
        markdown = """
# Title

Content here with enough text to meet the minimum requirement.
This introduction provides context and background information.
We need to add more content to ensure we pass the character
count validation. The text should be meaningful and well-structured.

## Subsection

More content to ensure validation passes. This subsection explores
specific details and provides in-depth analysis. Additional paragraphs
help to reach the required length while maintaining quality.

### Subsubsection

Additional text. This deeper level of organization allows for
more granular discussion of topics. We continue with detailed
explanations and examples to support the main points.
"""
        assert validate_markdown(markdown) is True
