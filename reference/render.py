import concurrent.futures
import html
import json
import re
import subprocess
from collections import defaultdict
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit


ROOT = Path(__file__).resolve().parent
PAGES = ROOT / 'TileOpReference'
SNAPSHOT = ('https://github.com/mouliangyu/Linx-TileOP-API/blob/'
            '91e1be62bf6f909e20cae4b2c98dddd5823e9a64/docs/reader-writer-design/LinxISA/')
COMMON = {
    'Reader': 'Reader · 分片输入', 'Writer': 'Writer · 组装输出',
    'OperandRoles': '参数角色', 'FragmentGeometry': '片段位置与范围',
    'StorageBoundaries': '存储与发布', 'CommonTypes': '公共类型',
    'Options': 'Options', 'Predicate': '谓词', 'Numerics': '数值规则',
    'ElementwiseRules': '逐元素规则', 'ScalarRules': '标量规则',
    'ReductionRules': '归约规则', 'BroadcastRules': '广播规则',
    'CompareConvertRules': '比较与转换规则', 'LayoutRules': '布局规则',
    'TransportRules': '传输规则', 'IndexedMemoryRules': '索引访存规则',
    'AtomicsRules': '原子规则', 'MatrixRules': '矩阵规则', 'IrregularRules': '不规则操作规则',
}
LOWERINGS = {
    'TCI_2D': 'TCI', 'TCI_COL': 'TCI', 'TCI_ROW': 'TCI',
}
LEGACY_OPERATIONS = {
    'TLOAD_CUBE': ('TLOAD', 'overload-2'),
    'TMOV_CUBE_TO_SHARED_ND': ('TMOV', 'overload-2'),
    'TMOV_SHARED_ND_TO_CUBE': ('TMOV', 'overload-4'),
    'TSTORE_PART': ('TSTORE', 'overload-2'),
}
SECTION_NAMES = {
    '声明与重载': 'c-接口', '操作语义': '数学语义',
    '合法组合与限制': '约束与默认值', '公共规则与相关接口': '参考',
}


def nav_link(key, title, search=''):
    return (f'<li><a href="#{key}" data-search="{html.escape(search, quote=True)}">'
            f'{html.escape(title)}</a></li>')


def categories(index, operations):
    classified = []
    for row in re.findall(r'^\| (.*?) \| (.*?) \|$', index.split('## 0.59 补充入口')[0], re.M):
        names = re.findall(r'\]\(([A-Z][A-Z0-9_]+)\.md\)', row[1])
        if names:
            classified.append((row[0], names))
    classified.extend([
        ('地址与块操作', ['TLEA', 'TIMG2COL']),
        ('规则地址原子写回', sorted(name for name in operations if name.startswith('TSTORE_ATOMIC_'))),
    ])
    names = [name for _, group in classified for name in group]
    if sorted(names) != sorted(operations):
        raise ValueError('The operation index does not match the overload ledger')
    return classified


def variants(operations, ledger):
    writer = sorted(name for name in operations if any(
        re.search(r'\b(?:Shared|Predicate)?Writable\b', item['signature']) for item in ledger[name]
    ))
    atomic = sorted(name for name in operations if name.startswith('TSTORE_ATOMIC_'))
    links = lambda names: '、'.join(f'[{name}]({name}.md)' for name in names)
    return f'''# TileOP 变体索引

## Writer 输出

用对应的操作名传入 [Writer 输出描述](Writer.md)。以操作页的重载、参数角色和专用约束为准。

{links(writer)}

## 二维索引

{links(['TCI', 'TCI_2D', 'TCI_COL', 'TCI_ROW'])}

## 存储与布局

{links(['TLOAD', 'TMOV', 'TSTORE', 'TIMG2COL'])}

## 规则地址原子写回

{links(atomic)}
'''


def bundle(name, records, encoding):
    base = 'TSTORE' if name.startswith('TSTORE_ATOMIC_') else LOWERINGS.get(name, name)
    if base in encoding:
        command, engine, mode, function, selector = encoding[base]
        fields = [f'引擎 `{engine}`']
        fields.extend(f'{label} `{value}`' for label, value in (
            ('Mode', mode), ('Function', function), ('选择码', selector)
        ) if value != '-')
        summary = f'ISA 操作 `{base}`：`{command}`，' + '、'.join(fields) + '。'
    elif name == 'TIMG2COL':
        summary = '使用专用 `TIMG2COL` 图像展开块，按参数字和每 PE 的结果几何绑定输出。'
    else:
        raise ValueError(f'Missing encoding for {name}')
    lines = [summary, '']
    signatures = '\n'.join(record['signature'] for record in records)
    if re.search(r'\b(?:Shared|Predicate|IndexedMask)?Readable\b', signatures):
        lines.append('普通输入绑定完整已定义 Tile；参数角色允许 Reader 时，`B.SUBVIEW` 绑定已完成 Parent、Part 容量、128B CELL 偏移及片段有效维度。')
    if re.search(r'\b(?:Shared|Predicate)?Writable\b', signatures):
        lines.append('普通输出绑定完整目标；参数角色允许 Writer 时，`B.ASSEMBLE` 绑定 Parent 身份及容量、Part 的 WriterSizeCode、CELL 偏移及阶段。按操作选择实际计算维度；Shared 结果还须满足发布和同步条件。')
    lines += ['', '| 重载（按声明顺序） | 参数及指令绑定 |', '| --- | --- |']
    for record in records:
        detail = record['checks']['parameters']['evidence'].replace('|', '\\|').replace('\n', ' ')
        if not record['closed']:
            detail += ' **搁置：普通 Shared TLSU 跨调用点的 generation / ordinal 提交映射待核实。**'
        lines.append(f"| {record['ordinal']} | {detail} |")
    return '\n'.join(lines)


def operation(text, name, records, encoding):
    intro, *sections = re.split(r'^## ', text, flags=re.M)
    heading, _, intro = intro.rstrip().partition('\n')
    sections = dict(section.split('\n', 1) for section in sections)
    declarations = sections['声明与重载'].strip()
    return '\n\n'.join([
        heading, '## 简介\n' + intro.strip(), '## 数学语义\n' + sections['操作语义'].strip(),
        '## C++ 接口\n' + declarations,
        '### 参数与操作数角色\n' + sections['参数与操作数角色'].strip(),
        '## 约束与默认值\n' + sections['合法组合与限制'].strip(),
        '## 示例\n' + sections['示例'].strip(),
        '## Bundle 对照\n' + bundle(name, records, encoding),
        '## 参考\n' + sections['公共规则与相关接口'].strip(),
        '公共协议：[Reader](Reader.md) · [Writer](Writer.md) · [参数角色](OperandRoles.md) · [片段位置与范围](FragmentGeometry.md)。',
    ])


def render():
    ledger = defaultdict(list)
    for record in json.loads((ROOT / 'TileOpContractLedger.json').read_text())['overloads']:
        ledger[record['op']].append(record)
    encoding = dict((name, fields) for name, *fields in (
        row.split('\t') for row in (ROOT / 'encoding.tsv').read_text().splitlines()
    ))
    groups = categories((PAGES / 'README.md').read_text(), ledger)
    home = (ROOT / 'home.md').read_text() + '\n## 操作索引\n'
    titles = {'home': '操作总览', 'ProgrammingModel': '编程模型', 'variants': '变体索引', 'helpers': '辅助接口', **COMMON}
    docs = {'home': home, 'variants': variants(ledger, ledger), 'helpers': (ROOT / 'helpers.md').read_text()}
    docs.update({key: (PAGES / f'{key}.md').read_text() for key in ('ProgrammingModel', *COMMON)})
    docs['Reader'] += '\n## 支持的操作\n\n在[操作索引](README.md#操作索引)选择操作，检查参数角色中的 Reader 片段一列。\n'
    docs['Writer'] += '\n## 支持的操作\n\n通过[变体索引](variants.md#writer-输出)查找使用 Writer 的操作，再检查该页的重载及参数角色。\n'
    sidebar = '<ul class="overview">' + ''.join(nav_link(key, titles[key]) for key in ('home', 'ProgrammingModel', 'variants', 'helpers')) + '</ul>'
    sidebar += '<details class="category"><summary>公共参考</summary><ul>'
    sidebar += ''.join(nav_link(key, title, (docs[key].split('\n', 1)[0])) for key, title in COMMON.items()) + '</ul></details>'
    for group, names in groups:
        sidebar += f'<details class="category"><summary>{html.escape(group)}</summary><ul>'
        docs['home'] += f'\n### {group}（{len(names)} 项）\n\n| 操作 | 用途 |\n| --- | --- |\n'
        for name in names:
            text = (PAGES / f'{name}.md').read_text()
            summary = text.split('\n\n', 2)[1].splitlines()[0]
            sidebar += nav_link(name, name, ' '.join([summary, *encoding.get(name, [])[:2]]))
            docs['home'] += f'| [{name}]({name}.md) | {summary} |\n'
            docs[name] = operation(text, name, ledger[name], encoding)
        sidebar += '</ul></details>'

    def page(item):
        key, text = item
        body = subprocess.check_output([
            'pandoc', '-f', 'gfm-raw_html', '-t', 'html5', '--no-highlight', f'--id-prefix={key}--',
        ], input=text, text=True)
        for record in ledger.get(key, []):
            signature = html.escape(record['signature'], quote=False)
            if body.count(signature) != 1:
                raise ValueError(f'{key}: rendered overload {record["ordinal"]} is not unique')
            body = body.replace(signature, f'<span id="{key}--overload-{record["ordinal"]}"></span>' + signature, 1)
        if key == 'FragmentGeometry':
            body = re.sub(r'^(<h1 id=")[^"]+', r'\g<1>FragmentGeometry--分片几何与局部坐标', body, count=1)
        body = re.sub(r'<table>(.*?)</table>', r'<div class="table-wrap" tabindex="0"><table>\1</table></div>', body, flags=re.S)

        def rewrite(match):
            href = html.unescape(match[1])
            url = urlsplit(href)
            if url.scheme or url.path == '0.59/':
                return match[0]
            if not url.path:
                prefix = key + '--'
                fragment = unquote(url.fragment)
                section = fragment.removeprefix(prefix)
                if key not in ledger or not fragment.startswith(prefix) or section not in SECTION_NAMES:
                    return match[0]
                href = '#' + prefix + quote(SECTION_NAMES[section], safe='-_')
            elif url.path.startswith('../') and url.path.endswith('.md'):
                href = SNAPSHOT + href.removeprefix('../')
            else:
                target = 'home' if url.path == 'README.md' else Path(url.path).stem
                legacy = LEGACY_OPERATIONS.get(target)
                if legacy:
                    target = legacy[0]
                if url.path != f'{Path(url.path).stem}.md' or target not in docs:
                    raise ValueError(f'{key}: unresolved link {href}')
                fragment = unquote(url.fragment)
                if legacy and not fragment:
                    fragment = legacy[1]
                if target in ledger:
                    fragment = SECTION_NAMES.get(fragment, fragment)
                fragment = quote(fragment, safe='-_')
                href = '#' + target + ('--' + fragment if fragment else '')
            return f'href="{html.escape(href, quote=True)}"'

        body = re.sub(r'href="([^"]+)"', rewrite, body)
        sections = ''.join(f'<a href="#{heading}">{label}</a>' for heading, label in
                           re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', body, re.S))
        if sections and key != 'home':
            body = body.replace('</h1>', f'</h1><nav class="sections" aria-label="本页目录">{sections}</nav>', 1)
        return f'<article id="{key}" data-title="{titles.get(key, key)}">\n{body}</article>'

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as workers:
        content = '\n'.join(workers.map(page, docs.items()))
    aliases = {old: target + '--' + section for old, (target, section) in LEGACY_OPERATIONS.items()}
    return ((ROOT / 'site.html').read_text().replace('@@SIDEBAR@@', sidebar)
            .replace('@@PAGES@@', content).replace('@@LEGACY_OPERATIONS@@', json.dumps(aliases)))
