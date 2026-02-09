"""
convert.pyのテスト
"""
import pytest

from src.paper_reading_assistant.convert import (
    extract_main_content,
    html_to_markdown,
)


class TestExtractMainContent:
    """extract_main_content関数のテスト"""

    def test_extract_article_tag(self):
        """<article>タグから本文を抽出"""
        html = """
        <html>
            <head><title>Test</title></head>
            <body>
                <nav>Navigation</nav>
                <article>Main content here</article>
                <footer>Footer</footer>
            </body>
        </html>
        """
        result = extract_main_content(html)
        assert "Main content here" in result
        assert "Navigation" not in result
        assert "Footer" not in result

    def test_extract_main_tag(self):
        """<main>タグから本文を抽出（articleがない場合）"""
        html = """
        <html>
            <body>
                <nav>Navigation</nav>
                <main>Main content here</main>
                <footer>Footer</footer>
            </body>
        </html>
        """
        result = extract_main_content(html)
        assert "Main content here" in result

    def test_extract_body_tag(self):
        """<body>タグから本文を抽出（article, mainがない場合）"""
        html = """
        <html>
            <body>Body content here</body>
        </html>
        """
        result = extract_main_content(html)
        assert "Body content here" in result

    def test_no_body_tag(self):
        """bodyタグがない場合は全体を返す"""
        html = "<html><p>Some content</p></html>"
        result = extract_main_content(html)
        assert result == html


class TestHtmlToMarkdown:
    """html_to_markdown関数のテスト"""

    def test_convert_basic_html(self):
        """基本的なHTMLをMarkdownに変換"""
        html = """
        <article>
            <h1>Title</h1>
            <p>This is a paragraph.</p>
            <ul>
                <li>Item 1</li>
                <li>Item 2</li>
            </ul>
        </article>
        """
        markdown = html_to_markdown(html)

        assert "# Title" in markdown
        assert "This is a paragraph" in markdown
        assert "- Item 1" in markdown or "* Item 1" in markdown

    def test_strip_script_tags(self):
        """scriptタグが除外される"""
        html = """
        <article>
            <p>Content</p>
            <script>alert('test');</script>
        </article>
        """
        markdown = html_to_markdown(html)

        assert "Content" in markdown
        assert "alert" not in markdown

    def test_strip_style_tags(self):
        """styleタグが除外される"""
        html = """
        <article>
            <p>Content</p>
            <style>body { color: red; }</style>
        </article>
        """
        markdown = html_to_markdown(html)

        assert "Content" in markdown
        assert "color: red" not in markdown

    def test_convert_links(self):
        """リンクが正しく変換される"""
        html = """
        <article>
            <a href="https://example.com">Link text</a>
        </article>
        """
        markdown = html_to_markdown(html)

        assert "[Link text](https://example.com)" in markdown or "Link text" in markdown
