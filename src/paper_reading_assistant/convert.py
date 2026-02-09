"""
HTML→Markdown変換
"""
import re

from bs4 import BeautifulSoup, Tag
from markdownify import markdownify as md


def extract_main_content(html: str) -> str:
    """
    HTMLから本文部分を抽出

    Args:
        html: HTMLコンテンツ

    Returns:
        本文部分のHTML
    """
    soup = BeautifulSoup(html, 'html.parser')

    # arXivのHTML構造に応じて本文を抽出
    # 一般的にarXivのHTMLは<article>タグ内に本文がある
    main_content = soup.find('article')

    if not main_content:
        # 代替として<main>タグを探す
        main_content = soup.find('main')

    if not main_content:
        # それでもない場合は全体を使う
        main_content = soup.find('body')

    if not main_content:
        # bodyもない場合は全体
        return html

    return str(main_content)


def _has_merged_cells(table: Tag) -> bool:
    """テーブルにcolspanまたはrowspanが含まれるか判定"""
    for cell in table.find_all(['td', 'th']):
        if cell.get('colspan') or cell.get('rowspan'):
            return True
    return False


def _clean_table_html(table: Tag) -> str:
    """
    結合セルを持つテーブルをクリーンなHTMLに変換

    arXivのHTMLからltx_*クラスや不要な属性を除去し、
    colspan/rowspanを保持したシンプルなHTMLテーブルを生成する
    """
    rows = table.find_all('tr')
    if not rows:
        return str(table)

    # theadとtbodyの境界を判定
    thead = table.find('thead')
    thead_rows = thead.find_all('tr') if thead else []
    tbody = table.find('tbody')
    tbody_rows = tbody.find_all('tr') if tbody else []

    def _cell_text(cell: Tag) -> str:
        """セル内のテキストを抽出（phantom/hidden要素を除去）"""
        for phantom in cell.find_all(style=re.compile(r'visibility:\s*hidden')):
            phantom.decompose()
        for phantom in cell.find_all(class_=re.compile(r'ltx_phantom')):
            phantom.decompose()
        return cell.get_text(strip=True)

    def _render_row(row: Tag, default_tag: str = 'td') -> str:
        """行をクリーンなHTMLに変換"""
        cells_html = []
        for cell in row.find_all(['td', 'th']):
            tag = 'th' if (cell.name == 'th' or default_tag == 'th') else 'td'
            text = _cell_text(cell)
            attrs = []
            colspan = cell.get('colspan')
            rowspan = cell.get('rowspan')
            if colspan and str(colspan) != '1':
                attrs.append(f'colspan="{colspan}"')
            if rowspan and str(rowspan) != '1':
                attrs.append(f'rowspan="{rowspan}"')
            attr_str = (' ' + ' '.join(attrs)) if attrs else ''
            cells_html.append(f'<{tag}{attr_str}>{text}</{tag}>')
        return '<tr>' + ''.join(cells_html) + '</tr>'

    parts = ['<table>']
    if thead_rows:
        parts.append('<thead>')
        for row in thead_rows:
            parts.append(_render_row(row, default_tag='th'))
        parts.append('</thead>')
    if tbody_rows:
        parts.append('<tbody>')
        for row in tbody_rows:
            parts.append(_render_row(row))
        parts.append('</tbody>')
    elif not thead_rows:
        # thead/tbodyがない場合は全行をそのまま出力
        for row in rows:
            parts.append(_render_row(row))
    parts.append('</table>')

    return '\n'.join(parts)


def html_to_markdown(html: str) -> str:
    """
    HTMLをMarkdownに変換

    colspan/rowspanを持つテーブルはHTMLのまま保持する。

    Args:
        html: HTMLコンテンツ

    Returns:
        Markdownコンテンツ
    """
    # 本文部分を抽出
    main_html = extract_main_content(html)

    # BeautifulSoupで不要なタグを削除
    soup = BeautifulSoup(main_html, 'html.parser')

    # scriptとstyleタグを削除
    for tag in soup.find_all(['script', 'style']):
        tag.decompose()

    # colspan/rowspanを持つテーブルをプレースホルダーに置換
    merged_tables: dict[str, str] = {}
    for i, table in enumerate(soup.find_all('table')):
        if _has_merged_cells(table):
            placeholder = f"MERGEDTABLE{i}PLACEHOLDER"
            clean_html = _clean_table_html(table)
            merged_tables[placeholder] = clean_html
            table.replace_with(placeholder)

    # Markdownに変換
    markdown = md(
        str(soup),
        heading_style="ATX",  # #形式の見出し
        bullets="-",  # リストマーカー
    )

    # プレースホルダーをHTMLテーブルに置換
    for placeholder, table_html in merged_tables.items():
        markdown = markdown.replace(placeholder, '\n' + table_html + '\n')

    return markdown
