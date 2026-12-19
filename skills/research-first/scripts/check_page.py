import html as htmlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import defaultdict
from html.parser import HTMLParser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import measure_page as ruler

HELP = '''usage: check_page.py [--css FILE]... [--root DIR] PAGE.html [PAGE.html ...]

查渲染之后的页面的结构问题：标签闭合，样式表语法，没定义的变量，减少动效里的布局声明，内联脚本语法，JSON-LD。
另外列出不计入问题数的提示：重复定义，无障碍的基础项，注释里留下的待办，外链样式表没读到。

  --css FILE  额外读入的样式表，可以重复；放在页面旁边的外链样式表会自动读
  --root DIR  以斜杠开头的样式表地址从这个目录找

退出码：1 有问题，2 参数错误，3 有页面读不到
'''
VOID = {'area', 'base', 'br', 'col', 'command', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr', 'circle', 'ellipse', 'line', 'path', 'polygon', 'polyline', 'rect', 'stop', 'use'}
MOTION_ONLY = ('animation', 'transition', 'scroll-behavior')
MOTION_SAFE = ('opacity', 'transform', 'translate', 'rotate', 'scale', 'display', 'visibility', 'stroke-dasharray', 'stroke-dashoffset', 'stroke-dash', 'clip-path', 'offset-distance', 'offset-path', 'view-timeline-name', 'scroll-timeline-name', 'content', 'pointer-events')
JS_TYPES = ('', 'text/javascript', 'application/javascript', 'module')
TODO_WORDS = re.compile(r'\bTODO\b|\bFIXME\b|待补|待定|待填|占位|lorem|以下内容', re.I)


def tag_problems(html):
    out = []

    class P(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=False)
            self.stack = []

        def handle_starttag(self, tag, attrs):
            if tag not in VOID:
                self.stack.append((tag, self.getpos()[0]))

        def handle_endtag(self, tag):
            if tag in VOID:
                return
            if self.stack and self.stack[-1][0] == tag:
                self.stack.pop()
                return
            opened = [ln for name, ln in self.stack if name == tag]
            where = '与第 %d 行的开始标签不配对' % opened[-1] if opened else '前面没有开始标签'
            tail = self.stack[-1] if self.stack else None
            out.append('第 %d 行 </%s> %s%s' % (self.getpos()[0], tag, where, '，此时未闭合的是第 %d 行的 <%s>' % (tail[1], tail[0]) if tail else ''))
            for i in range(len(self.stack) - 1, -1, -1):
                if self.stack[i][0] == tag:
                    del self.stack[i:]
                    return

    p = P()
    p.feed(html)
    out += ['第 %d 行的 <%s> 到文件结束都没有闭合' % (ln, tag) for tag, ln in p.stack]
    return out


def css_scan(css, base):
    events = []
    stack = []
    i = 0
    n = len(css)
    line = base
    while i < n:
        c = css[i]
        if c == '\n':
            line += 1
            i += 1
        elif c.isspace():
            i += 1
        elif css.startswith('/*', i):
            j = css.find('*/', i + 2)
            if j < 0:
                events.append('第 %d 行 注释没有结束' % line)
                i = n
            else:
                line += css.count('\n', i, j)
                i = j + 2
        elif c in '"\'':
            start = line
            warned = False
            i += 1
            while i < n and css[i] != c:
                if css[i] == '\n':
                    if not warned:
                        events.append('第 %d 行开始的字符串里换了行（样式表里的字符串不能换行）' % start)
                        warned = True
                    line += 1
                if css[i] == '\\':
                    i += 1
                i += 1
            if i >= n:
                events.append('第 %d 行 字符串没有结束' % start)
            i += 1
        elif css[i:i + 4].lower() == 'url(' and (i == 0 or not (css[i - 1].isalnum() or css[i - 1] in '-_')):
            j = css.find(')', i)
            k = css.find('\n', i)
            if j < 0 or 0 <= k < j:
                events.append('第 %d 行 url() 没有在同一行闭合' % line)
                break
            i = j + 1
        elif c == '\\':
            i += 2
        elif c in '({':
            stack.append((line, c))
            i += 1
        elif c in ')}':
            if not stack:
                events.append('第 %d 行 多出一个 %s' % (line, c))
            else:
                at, opener = stack.pop()
                if (opener == '(') != (c == ')'):
                    events.append('第 %d 行 %s 关的是第 %d 行的 %s' % (line, c, at, opener))
            i += 1
        else:
            i += 1
    events += ['第 %d 行的 %s 到样式表结束都没有闭合' % (at, opener) for at, opener in stack]
    return events


def short(text, limit=48):
    tail = text.split(';')[-1].strip()
    return re.sub(r'\s+', ' ', tail)[:limit]


def css_problems(html, files):
    problems = []
    notes = []
    defined = {}
    used = defaultdict(int)
    sources = [(None, m.group(1), html.count('\n', 0, m.start()) + 1) for m in re.finditer(r'<style[^>]*>(.*?)</style>', html, flags=re.S | re.I)]
    sources += [(os.path.basename(path), ruler.read_page(path), 1) for path in files]
    for name, raw, base in sources:
        label = name + ' ' if name else ''
        problems += [label + x for x in css_scan(raw, base)]
        top = defaultdict(lambda: defaultdict(list))
        for stack, selector, body, line in ruler.parse_rules(ruler.strip_comments(raw)):
            decls = ruler.decls_of(body)
            place = '%s第 %d 行' % (label, base + line - 1)
            parents = [head for head, _ in stack if not head.lstrip().startswith('@')]
            if parents:
                problems.append('%s %s 嵌在 %s 里面（原生嵌套，或者上一条规则漏了右括号）' % (place, short(selector), short(parents[-1])))
            heads = [head for head, _ in stack]
            reducing = any(re.search(r'prefers-reduced-motion\s*:\s*reduce', head) for head in heads)
            in_keyframes = any(head.lstrip().startswith('@keyframes') for head in heads)
            if reducing and not in_keyframes:
                wrong = [k for k, _ in decls if k not in MOTION_SAFE and not k.startswith(MOTION_ONLY) and not k.startswith('--')]
                if wrong:
                    problems.append('%s %s 在减少动效的媒体查询里写了 %s（这里只该放动画，过渡和它们的归位）' % (place, short(selector), ', '.join(wrong[:4])))
            if not stack:
                for k, v in decls:
                    top[re.sub(r'\s+', ' ', selector.lower().strip())][k].append((place, re.sub(r'\s+', ' ', v)))
            for k, v in decls:
                if k.startswith('--'):
                    defined[k] = place
                for name_ in re.findall(r'var\(\s*(--[\w-]+)', v):
                    used[name_] += 1
        for selector, props in sorted(top.items()):
            for k, values in props.items():
                distinct = sorted(set(v for _, v in values))
                if len(distinct) > 1 and not k.startswith('--'):
                    notes.append('%s %s 的 %s 写了不同的值：%s（最后一条生效）' % ('，'.join(p for p, _ in values), selector[:40], k, ' / '.join(distinct)[:80]))
    for style in re.findall(r'style="([^"]*)"', html):
        for k, v in ruler.decls_of(htmlib.unescape(style)):
            if k.startswith('--'):
                defined[k] = '行内'
            for name_ in re.findall(r'var\(\s*(--[\w-]+)', v):
                used[name_] += 1
    for script in re.findall(r'<script[^>]*>(.*?)</script>', html, flags=re.S | re.I):
        for name_ in re.findall(r'--[a-z][\w-]*', script):
            defined.setdefault(name_, '脚本')
    for name_ in sorted(set(used) - set(defined)):
        problems.append('变量 %s 用了 %d 次，整页没有定义' % (name_, used[name_]))
    return problems, notes


def jsonld_problems(html):
    out = []
    for m in re.finditer(r'<script\b([^>]*)>(.*?)</script>', html, flags=re.S | re.I):
        if not re.search(r'type\s*=\s*["\']application/ld\+json', m.group(1)):
            continue
        try:
            json.loads(m.group(2))
        except ValueError as err:
            out.append('第 %d 行的 JSON-LD 不是合法的 JSON：%s' % (html.count('\n', 0, m.start()) + 1, str(err)[:60]))
    return out


def markup_hints(html):
    hints = []
    for_id = set(re.findall(r'<label\b[^>]*\bfor\s*=\s*["\']?([^\s"\'>/]+)', html, flags=re.I))

    class P(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.labels = 0
            self.unnamed_button = None

        def handle_starttag(self, tag, attrs):
            a = dict(attrs)
            line = self.getpos()[0]
            named = 'aria-label' in a or 'aria-labelledby' in a or 'title' in a
            if tag == 'label':
                self.labels += 1
            elif tag == 'html':
                if not a.get('lang'):
                    hints.append('第 %d 行的 <html> 没有 lang' % line)
            elif tag == 'img':
                if 'alt' not in a and 'aria-label' not in a and 'aria-labelledby' not in a and a.get('role') != 'presentation':
                    hints.append('第 %d 行的 <img> 没有 alt，装饰图写 alt=""' % line)
                if self.unnamed_button is not None and (a.get('alt') or '').strip():
                    self.unnamed_button = None
            elif tag == 'button':
                if not named:
                    self.unnamed_button = line
            elif tag == 'input':
                kind = (a.get('type') or 'text').lower()
                if kind == 'hidden':
                    return
                if kind in ('submit', 'button', 'reset', 'image'):
                    if not (a.get('value') or a.get('alt') or '').strip() and not named:
                        hints.append('第 %d 行的 <input type="%s"> 没有可读的名字' % (line, kind))
                elif not (self.labels or named or a.get('id') in for_id):
                    hints.append('第 %d 行的 <input> 没有标签，给它一个 label 或 aria-label' % line)

        def handle_endtag(self, tag):
            if tag == 'label' and self.labels:
                self.labels -= 1
            elif tag == 'button' and self.unnamed_button is not None:
                hints.append('第 %d 行的 <button> 没有可读的名字，加文字或 aria-label' % self.unnamed_button)
                self.unnamed_button = None

        def handle_data(self, data):
            if self.unnamed_button is not None and data.strip():
                self.unnamed_button = None

    p = P()
    p.feed(html)
    for m in re.finditer(r'<!--(.*?)-->', html, flags=re.S):
        if TODO_WORDS.search(m.group(1)):
            hints.append('第 %d 行的 HTML 注释里有待办字样：%s' % (html.count('\n', 0, m.start()) + 1, re.sub(r'\s+', ' ', m.group(1).strip())[:40]))
    return hints


def js_problems(html):
    node = shutil.which('node')
    if not node:
        return ['没有找到 node，内联脚本的语法没有检查']
    problems = []
    for m in re.finditer(r'<script([^>]*)>(.*?)</script>', html, flags=re.S | re.I):
        attrs = m.group(1)
        if re.search(r'\bsrc\s*=', attrs):
            continue
        kind = re.search(r'\btype\s*=\s*["\']?([\w/.+-]+)', attrs)
        if kind and kind.group(1).lower() not in JS_TYPES:
            continue
        if not m.group(2).strip():
            continue
        handle, path = tempfile.mkstemp(suffix='.js')
        with os.fdopen(handle, 'w', encoding='utf-8') as f:
            f.write(m.group(2))
        try:
            done = subprocess.run([node, '--check', path], stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
            if done.returncode != 0:
                first = [x for x in done.stderr.split('\n') if x.strip()][:5]
                problems.append('第 %d 行开始的内联脚本语法错误：%s' % (html.count('\n', 0, m.start()) + 1, ' / '.join(x.strip() for x in first)))
        finally:
            os.remove(path)
    return problems


def check(path, opts):
    try:
        html, files, missing = ruler.load_css(path, opts['css'], opts['root'])
    except IOError as err:
        print('读不到 %s：%s' % (path, err.strerror), file=sys.stderr)
        return None
    print('== %s' % path)
    for href in missing:
        print('   注意 外链样式表没读到：%s（用 --css 或 --root 指过去，否则里面的变量会被当成没定义）' % href)
    if re.search(r'\{%|\{\{', html):
        print('   注意 页面里还有模板语法，检查的应该是渲染之后的页面')
    css, notes = css_problems(html, files)
    groups = [('标签闭合', tag_problems(html)), ('样式表', css), ('结构化数据', jsonld_problems(html)), ('内联脚本', js_problems(html))]
    total = 0
    for name, problems in groups:
        if problems:
            print('   %s' % name)
            for x in problems:
                print('      ' + x)
        total += len(problems)
    hints = notes + markup_hints(html)
    for x in hints:
        print('   提示 ' + x)
    print('== %s  问题 %d，提示 %d' % (path, total, len(hints)))
    return total


def options(argv):
    opts = {'css': [], 'root': None}
    pages = []
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg in ('-h', '--help'):
            print(HELP)
            sys.exit(0)
        elif arg == '--css' and i + 1 < len(argv):
            opts['css'].append(argv[i + 1])
            i += 1
        elif arg == '--root' and i + 1 < len(argv):
            opts['root'] = argv[i + 1]
            i += 1
        elif arg.startswith('-'):
            sys.stderr.write('check_page.py: 不认识的参数 %s\n\n%s\n' % (arg, HELP))
            sys.exit(2)
        else:
            pages.append(arg)
        i += 1
    return opts, pages


def main(argv):
    opts, pages = options(argv)
    if not pages:
        sys.stderr.write(HELP + '\n退出码 2：没有给页面\n')
        sys.exit(2)
    bad = 0
    unreadable = 0
    for path in pages:
        found = check(path, opts)
        if found is None:
            unreadable += 1
        else:
            bad += found
    sys.exit(3 if unreadable else (1 if bad else 0))


if __name__ == '__main__':
    main(sys.argv[1:])
