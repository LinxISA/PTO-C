import argparse
from pathlib import Path
from urllib.parse import quote

from reference.render import render as render_reference


def render(html):
    replacements = {
        '</head>': '  <link rel="canonical" href="https://linxisa.github.io/PTO-C/">\n  <meta name="pto-c-version" content="Reader/Writer 规范">\n  <link rel="stylesheet" href="feedback.css">\n</head>',
        '<main id="content">': f'''<main id="content">
      <nav class="feedback" aria-label="文档反馈">
        <a id="feedback-page" href="https://github.com/LinxISA/Linx-TileOP-API/issues/new?title={quote('[TileOP 文档][Reader/Writer 规范] 操作总览：', safe='')}">反馈本页</a>
        <a href="https://github.com/LinxISA/Linx-TileOP-API/issues/335">查看规范讨论</a>
        <a href="0.59/">0.59 (old) 实现手册</a>
      </nav>''',
        '</body>': '  <script src="feedback.js"></script>\n</body>',
    }
    for marker, replacement in replacements.items():
        if html.count(marker) != 1:
            raise ValueError(f'Expected one {marker!r} entry in the offline HTML')
        html = html.replace(marker, replacement, 1)
    return html


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Build the PTO-C Reader/Writer specification (requires Pandoc).')
    parser.parse_args()
    output = Path(__file__).resolve().parent / 'docs' / 'index.html'
    output.write_text(render(render_reference()), encoding='utf-8')
