import html as htmlmod
import json
import os
import re
import sys
from collections import Counter

HELP = '''usage: measure_page.py [--json] [--css FILE]... [--root DIR] [--words FILE] PAGE.html [PAGE.html ...]
       measure_page.py contrast '#foreground' '#background' [...]

量页面的刻度和 AI 味指标。每个页面一份明细，最后一行列出超出参考底线的项。
检查的对象是渲染之后的页面。外链样式表放在页面旁边会自动读入，找不到的用 --css 或 --root 指过去。
传 .md 或 .txt 时只量文案：代码块，链接地址和表格竖线不计，每个表格单元格算一行。

  --json       输出 JSON
  --css FILE   额外读入的样式表，可以重复
  --root DIR   以斜杠开头的样式表地址从这个目录找
  --words FILE 自定义词表，一行一个，命中的记在“自定义词”里

退出码：0 正常，2 参数错误，1 有页面读不到
'''

SLOGANS = re.compile(r'一站式|极致|赋能|轻松搞定|完美|强大|随心|尽在|开启.*之旅|让.*更简单|重新定义|unlock|seamless|effortless|supercharge|next[- ]level|revolutioniz|empower|unleash|cutting[- ]edge|game[- ]changing|elevate|superior|state[- ]of[- ]the[- ]art', re.I)
BUZZ_EN = re.compile(r'(?<![\w-])(additionally|best[- ]in[- ]class|built for the modern|cutting[- ]edge|delv(?:e|es|ing)|elevat(?:e|es|ing)|empower(?:s|ed|ing)?|effortless(?:ly)?|future[- ]proof|game[- ]chang(?:er|ing)|in today\'s|industry[- ]leading|intricate|it\'s not just|leverag(?:e|es|ing)|look no further|meticulous(?:ly)?|mission[- ]critical|multifaceted|next[- ]generation|pivot(?:al|osity)?|prioriti[sz](?:e|es|ing)|reimagine|robust(?:ness)?|say goodbye to|seamless(?:ly)?|showcas(?:e|es|ing)|state[- ]of[- ]the[- ]art|streamlin(?:e|es|ing)|supercharg(?:e|es|ing)|tapestr(?:y|ies)|testament|transform(?:s|ing|ed)?|underscor(?:e|es|ing)|unleash(?:es|ed|ing)?|unlock(?:s|ed|ing)?|vibrant(?:ly)?|whether you\'re|world[- ]class)(?![\w-])', re.I)
BUZZ_ZH = re.compile(r'赋能|抓手|闭环|颗粒度|底层逻辑|护城河|心智|彰显|凸显|诠释|勾勒|擘画|助力|深耕|夯实|持续发力|保驾护航|注入新的活力|奠定坚实基础|坐拥|底蕴深厚|美轮美奂|匠心独运|独具匠心|尽显|尽展|至关重要|综上所述|不难发现|众所周知|毋庸置疑|不言而喻|未来可期|挑战与机遇并存|日新月异|突飞猛进|蓬勃发展|欣欣向荣|波澜壮阔|砥砺前行|行稳致远|乘风破浪|扬帆起航|降本增效|打造|引领|无缝|全方位|智能化|新时代|量身定制|应运而生|不二之选|新篇章|新征程')
ORNAMENTS = '✦✧✨🚀💫⭐✅❌⚡🔥💡🎯🌟✓✕❯›'
EMOJI = re.compile('[\U0001F000-\U0001FAFF\u2600-\u26FF\u2700-\u2712\u2719-\u27B0\u2B00-\u2BFF]')
STRONG_EYEBROW = re.compile(r'(^|[\s_-])(kicker|eyebrow|pretitle|overline)(?=$|[\s_-])')
ANY_EYEBROW = re.compile(r'(^|[\s_-])(kicker|eyebrow|label|tag|subtitle|badge|pill|chip)(?=$|[\s_-])')
CAPS = re.compile(r'^[A-Z][A-Z0-9 .&/-]{3,40}$')
ORDINAL = re.compile(r'(?<![\d/.])\d{1,2}\s*/\s*(?:\d{1,2}|[A-Z]{2,12})(?![\d.])')
ANTITHESIS = re.compile(r'不是.{1,14}(?:而是|，是|，只是|，而在)|并非.{1,14}(?:而是|，是)|不只是.{1,14}(?:而是|，是)|与其说.{1,20}不如说|看似.{1,14}实则|没有.{1,12}只有|不在.{1,14}而在|源于.{1,8}始于')
SOLID_BRACKETS = '【】『』〔〕〖〗'
COMMA_CHAIN = re.compile(r'(比如|例如|像是)?((?:[^\d，。；：,「」“”()（）\s][^，。；：,「」“”()（）\s]{0,9}，){3,}[^\d，。；：,「」“”()（）\s][^，。；：,「」“”()（）\s]{0,9})')
CONNECTIVE = re.compile(r'和|以及|或者|与|及|还有|还是')
SERIF = re.compile(r'(?<![A-Za-z-])serif|宋|Song|Georgia|Palatino|Times|Baskerville|Garamond|Noto Serif|Source Han Serif')
MATH_LETTERS = re.compile('[\U0001D400-\U0001D7FF]')
BOLD_LABEL = re.compile(r'<(?:strong|b)>([^<]{1,30})[：:]\s*</(?:strong|b)>|<(?:strong|b)>([^<：:]{1,30})</(?:strong|b)>\s*[：:]')
TEXT_TYPES = ('.md', '.markdown', '.txt')
SPACING = re.compile(r'^(margin|padding|gap|row-gap|column-gap|inset)(-(top|right|bottom|left))?$')
LIFT = re.compile(r'translateY\(-|translate3d\(\s*[\d.]+px\s*,\s*-|translate\(\s*[\d.]+px\s*,\s*-')
TIMING_DEFAULT = re.compile(r'(?<![\w-])ease(?![\w-])')
DURATION = re.compile(r'(\d*\.?\d+)(m?s)')
UTIL_PALETTE = re.compile(r'^(?:bg|text|border|border-[trblxy]{1,2}|from|to|via|ring|ring-offset|fill|stroke|outline|divide|placeholder|caret|accent|shadow|decoration)-(slate|gray|zinc|neutral|stone|red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose)(?:-\d{2,3})?(?:/[\d.]+)?$')
PURPLE = ('violet', 'purple', 'fuchsia', 'indigo')
UTIL_GRADIENT = re.compile(r'^(?:bg-gradient-to-|bg-linear-to-|bg-radial-|bg-conic-)')
UTIL_STOP = re.compile(r'^(?:from|via|to)-')
UTIL_SHADOW = re.compile(r'^shadow(?:-[\w.\[\]/-]+)?$')
UTIL_ROUNDED = re.compile(r'^rounded(?:-[\w.\[\]/-]+)?$')
UTIL_ANIMATE = re.compile(r'^animate-([\w-]+)$')
UTIL_SIZE = re.compile(r'^text-(?:xs|sm|base|lg|\dxl)$')
UTIL_WEIGHT = re.compile(r'^font-(?:thin|extralight|light|normal|medium|semibold|bold|extrabold|black)$')
THRESHOLDS = [
    ('字号种数', lambda m: m['font_size_kinds'], 8),
    ('小于 13px 的字号处数', lambda m: m['font_size_below_13'], 0),
    ('字重种数', lambda m: m['font_weight_kinds'], 3),
    ('行高种数', lambda m: m['line_height_kinds'], 4),
    ('间距取值种数', lambda m: m['spacing_kinds'], 12),
    ('散落的硬编码色值种数', lambda m: m['hex_scattered'], 12),
    ('圆角种数', lambda m: m['radius_kinds'], 4),
    ('阴影条数', lambda m: m['shadows'], 2),
    ('用默认缓动的过渡', lambda m: m['transitions_default_ease'], 0),
    ('循环动画', lambda m: m['infinite'], 0),
    ('悬停上浮', lambda m: m['hover_lift'], 0),
    ('悬停有而按压没有', lambda m: 1 if m['hover_rules'] and not m['active_rules'] else 0, 0),
    ('眉题元素', lambda m: m['eyebrow_elements'], 0),
    ('序号', lambda m: m['ordinals'], 0),
    ('全大写短标签', lambda m: m['caps_labels'], 0),
    ('链接尾箭头', lambda m: m['arrow_chars'], 0),
    ('营销套话', lambda m: m['slogan_lines'], 0),
    ('间隔号', lambda m: m['middots'], 0),
    ('同一个地址多个叫法', lambda m: m['href_aliasing'], 0),
    ('可见文字里的表情', lambda m: m['emoji'], 0),
    ('破折号', lambda m: m['em_dashes'], 0),
    ('方头括号', lambda m: m['corner_brackets'], 0),
    ('实心方头括号', lambda m: m['solid_brackets'], 0),
    ('紫系调色板的类', lambda m: m['util_purple'], 0),
    ('工具类循环动画', lambda m: m['util_loop'], 0),
    ('工具类悬停上浮', lambda m: m['util_hover_lift'], 0),
    ('自定义词', lambda m: sum(m['own_words'].values()), 0),
    ('奶油底加衬线加土色', lambda m: m['named_look'], 0),
]


def strip_comments(css):
    return re.sub(r'/\*.*?\*/', lambda m: '\n' * m.group(0).count('\n'), css, flags=re.S)


def parse_rules(css):
    rules = []
    stack = []
    buf = ''
    line = 1
    i = 0
    n = len(css)
    while i < n:
        c = css[i]
        if c in '"\'':
            j = i + 1
            while j < n and css[j] != c:
                if css[j] == '\\':
                    j += 1
                j += 1
            line += css.count('\n', i, min(j + 1, n))
            buf += css[i:min(j + 1, n)]
            i = j + 1
        elif c == '{':
            stack.append((buf.strip(), line))
            buf = ''
            i += 1
        elif c == '}':
            if stack:
                head, at = stack.pop()
                rules.append((list(stack), head, buf.strip(), at))
            buf = ''
            i += 1
        elif c == ';' and not stack:
            buf = ''
            i += 1
        else:
            if c == '\n':
                line += 1
            buf += c
            i += 1
    return rules


def decls_of(body):
    out = []
    for part in re.split(r';(?![^(]*\))', body):
        if ':' in part:
            k, v = part.split(':', 1)
            out.append((k.strip().lower(), re.sub(r'\s+', ' ', v.strip())))
    return out


def px(value):
    m = re.fullmatch(r'\s*(-?\d*\.?\d+)(px|rem)\s*', value)
    if not m:
        m = re.search(r'clamp\(\s*[\w.()-]*?\s*,\s*(-?\d*\.?\d+)(px|rem)', value)
    if not m:
        return None
    return float(m.group(1)) * (16 if m.group(2) == 'rem' else 1)


def read_page(path):
    return open(path, encoding='utf-8', errors='replace').read()


def load_css(path, extra, root):
    html = read_page(path)
    base = os.path.dirname(os.path.abspath(path))
    files = list(extra)
    missing = []
    for tag in re.findall(r'<link\b[^>]*>', html, flags=re.I):
        if not re.search(r'rel\s*=\s*["\'][^"\']*stylesheet', tag, flags=re.I):
            continue
        href = re.search(r'href\s*=\s*["\']([^"\']+)', tag)
        if not href:
            continue
        href = href.group(1).split('?')[0].split('#')[0]
        if re.match(r'^(?:[a-z]+:)?//|^data:', href, flags=re.I):
            continue
        target = os.path.join(root, href.lstrip('/')) if href.startswith('/') and root else os.path.normpath(os.path.join(base, href))
        if os.path.isfile(target):
            if target not in files:
                files.append(target)
        else:
            missing.append(href)
    return html, files, missing


def text_to_html(text):
    if text.startswith('---\n'):
        end = text.find('\n---', 4)
        text = text[end + 4:] if end >= 0 else text
    rows = []
    fence = False
    for line in text.split('\n'):
        if line.strip().startswith('```'):
            fence = not fence
            continue
        if fence:
            continue
        line = re.sub(r'`[^`]*`', '', line)
        line = re.sub(r'!\[[^\]]*\]\([^)]*\)', '', line)
        line = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', line)
        line = re.sub(r'^\s*(?:#+\s+|[-*+]\s+|\d+\.\s+|>\s*)', '', line)
        for cell in line.split('|') if '|' in line else [line]:
            cell = htmlmod.escape(cell.strip())
            rows.append(re.sub(r'\*\*([^*]*)\*\*', r'<strong>\1</strong>', cell))
    return '<html><body>' + ''.join('<p>' + x + '</p>' for x in rows if x and not re.fullmatch(r'[-:\s]+', x)) + '</body></html>'


def visible_lines(html):
    body = html[html.index('<body'):] if '<body' in html else html
    body = re.sub(r'<script.*?</script>|<style.*?</style>|<template.*?</template>|<svg.*?</svg>|<!--.*?-->', ' ', body, flags=re.S | re.I)
    text = htmlmod.unescape(re.sub(r'<[^>]+>', '\n', body))
    return [x.strip() for x in text.split('\n') if x.strip()]


def tag_stats(html):
    body = html[html.index('<body'):] if '<body' in html else html
    body = re.sub(r'<script.*?</script>|<style.*?</style>|<!--.*?-->', ' ', body, flags=re.S | re.I)
    eyebrow = 0
    caps_eyebrow = 0
    for m in re.finditer(r'<([a-zA-Z][\w-]*)([^>]*?)(/?)>', body):
        attrs = m.group(2)
        cls = re.search(r'class="([^"]*)"', attrs)
        if not cls:
            continue
        text = re.match(r'\s*([^<]*)', body[m.end():])
        lead = htmlmod.unescape(text.group(1)).strip() if text else ''
        if STRONG_EYEBROW.search(cls.group(1)):
            eyebrow += 1
        elif ANY_EYEBROW.search(cls.group(1)) and CAPS.match(lead):
            caps_eyebrow += 1
    ids = Counter(re.findall(r'\sid="([^"]+)"', html))
    hrefs = {}
    for m in re.finditer(r'<a\b([^>]*)>(.*?)</a>', body, flags=re.S | re.I):
        href = re.search(r'href="([^"]*)"', m.group(1))
        if not href:
            continue
        text = re.sub(r'\s+', ' ', htmlmod.unescape(re.sub(r'<[^>]+>', ' ', m.group(2)))).strip()
        if text:
            hrefs.setdefault(href.group(1), set()).add(text)
    aliasing = sorted((h, t) for h, t in hrefs.items() if len(t) > 1)
    anchors = re.findall(r'<a\b[^>]*\shref="([^"]*)"', html)
    return {
        'eyebrow_elements': eyebrow + caps_eyebrow,
        'caps_eyebrows': caps_eyebrow,
        'duplicate_ids': sum(1 for c in ids.values() if c > 1),
        'images': len(re.findall(r'<img\b', html, flags=re.I)),
        'inline_svgs': len(re.findall(r'<svg\b', html, flags=re.I)),
        'links': len(anchors),
        'hash_only_links': sum(1 for h in anchors if h.strip() in ('#', '')),
        'href_aliasing': len(aliasing),
        'href_alias_samples': [(h, sorted(t)[:3]) for h, t in aliasing[:4]],
    }


def utility_stats(html):
    body = html[html.index('<body'):] if '<body' in html else html
    body = re.sub(r'<script.*?</script>|<!--.*?-->', ' ', body, flags=re.S | re.I)
    tokens = []
    for cls in re.findall(r'class="([^"]*)"', body) + re.findall(r"class='([^']*)'", body):
        tokens += re.findall(r'[^\s]+', cls)
    out = {
        'util_classes': len(tokens),
        'util_eyebrow': 0,
        'utility_page': 0,
        'util_gradient': 0,
        'util_stops': 0,
        'util_backdrop': 0,
        'util_blur': 0,
        'util_shadow': 0,
        'util_shadow_kinds': 0,
        'util_rounded': 0,
        'util_radius_kinds': 0,
        'util_loop': 0,
        'util_hover_lift': 0,
        'util_palette': 0,
        'util_purple': 0,
        'util_palette_top': [],
        'util_text_sizes': 0,
        'util_weights': 0,
        'util_uppercase': 0,
        'util_mono': 0,
        'util_tracking': 0,
        'util_transition_all': 0,
    }
    shadows = set()
    radii = set()
    sizes = set()
    weights = set()
    palette = Counter()
    for token in tokens:
        parts = token.split(':')
        core = parts[-1]
        hover = any('hover' in part for part in parts[:-1])
        if UTIL_GRADIENT.match(core):
            out['util_gradient'] += 1
        elif UTIL_STOP.match(core):
            out['util_stops'] += 1
        elif core.startswith('backdrop-blur'):
            out['util_backdrop'] += 1
        elif core.startswith('blur-'):
            out['util_blur'] += 1
        elif UTIL_SHADOW.match(core):
            out['util_shadow'] += 1
            shadows.add(core)
        elif UTIL_ROUNDED.match(core):
            out['util_rounded'] += 1
            radii.add(core)
        found = UTIL_ANIMATE.match(core)
        if found and (found.group(1) in ('pulse', 'ping', 'spin', 'bounce') or 'infinite' in found.group(1)):
            out['util_loop'] += 1
        if hover and (core.startswith('-translate-y') or re.match(r'^scale-(?:1\d\d|\[1\.)', core)):
            out['util_hover_lift'] += 1
        found = UTIL_PALETTE.match(core)
        if found:
            out['util_palette'] += 1
            palette[core] += 1
            if found.group(1) in PURPLE:
                out['util_purple'] += 1
        if UTIL_SIZE.match(core):
            sizes.add(core)
        elif UTIL_WEIGHT.match(core):
            weights.add(core)
        elif core == 'uppercase':
            out['util_uppercase'] += 1
        elif core == 'font-mono':
            out['util_mono'] += 1
        elif core.startswith('tracking-'):
            out['util_tracking'] += 1
        elif core == 'transition-all':
            out['util_transition_all'] += 1
    for m in re.finditer(r'<([a-zA-Z][\w-]*)\b[^>]*\bclass="[^"]*\buppercase\b[^"]*"[^>]*>[^<]*</\1>', body):
        if re.match(r'\s*<h[1-3]\b', body[m.end():]):
            out['util_eyebrow'] += 1
    out['utility_page'] = 1 if any(out[k] for k in ('util_gradient', 'util_stops', 'util_backdrop', 'util_blur', 'util_shadow', 'util_rounded', 'util_loop', 'util_hover_lift', 'util_palette', 'util_text_sizes', 'util_weights', 'util_uppercase', 'util_mono', 'util_tracking', 'util_transition_all')) else 0
    out['util_shadow_kinds'] = len(shadows)
    out['util_radius_kinds'] = len(radii)
    out['util_text_sizes'] = len(sizes)
    out['util_weights'] = len(weights)
    out['util_palette_top'] = palette.most_common(5)
    return out


def word_stats(html, words):
    lines = visible_lines(html)
    joined = '\n'.join(lines)
    en = Counter(x.group(0).lower() for x in BUZZ_EN.finditer(joined))
    zh = Counter(BUZZ_ZH.findall(joined))
    own = Counter()
    for word in words:
        hits = len(re.findall(re.escape(word), joined, flags=re.I))
        if hits:
            own[word] = hits
    body = html[html.index('<body'):] if '<body' in html else html
    body = re.sub(r'<script.*?</script>|<style.*?</style>|<!--.*?-->', ' ', body, flags=re.S | re.I)
    in_headings = 0
    for m in re.finditer(r'<(h[1-6]|button)\b[^>]*>(.*?)</\1>', body, flags=re.S | re.I):
        in_headings += len(EMOJI.findall(htmlmod.unescape(re.sub(r'<[^>]+>', ' ', m.group(2)))))
    return {
        'buzz_en': sum(en.values()),
        'buzz_en_top': en.most_common(6),
        'buzz_zh': sum(zh.values()),
        'buzz_zh_top': zh.most_common(6),
        'own_words': dict(own),
        'emoji': len(EMOJI.findall(joined)),
        'emoji_in_headings': in_headings,
    }


def shell_hints(html, chars):
    hints = []
    if re.search(r'\{\{|\{%|<%[=_]?', html):
        hints.append('页面里还有模板语法，量渲染之后的页面')
    if chars < 400 and re.search(r'<script\b[^>]*\btype\s*=\s*["\']module["\']|<div\b[^>]*\bid\s*=\s*["\'](?:root|app|__next|__nuxt|q-app)["\']|<script\b[^>]*\bsrc\s*=\s*["\'][^"\']*(?:bundle|chunk|app|main|index)[^"\']*\.js', html, flags=re.I):
        hints.append('可见文字只有 %d 字，多半是脚本渲染的壳，要量渲染之后的 DOM' % chars)
    return hints


def measure(path, extra_css=(), root=None, words=()):
    if path.lower().endswith(TEXT_TYPES):
        html = text_to_html(read_page(path))
        files = []
        missing = []
    else:
        html, files, missing = load_css(path, extra_css, root)
    blocks = re.findall(r'<style[^>]*>(.*?)</style>', html, flags=re.S | re.I)
    texts = blocks + [read_page(f) for f in files]
    css = strip_comments('\n'.join(texts))
    body = html[html.index('<body'):] if '<body' in html else html
    body_nocode = re.sub(r'<script.*?</script>|<style.*?</style>', ' ', body, flags=re.S | re.I)
    inline = ' '.join(re.findall(r'style="([^"]*)"', body_nocode))
    allcss = css + '\n' + inline
    rules = parse_rules(css) + parse_rules(inline)
    parsed = [(stack, selector, decls_of(body_text), at) for stack, selector, body_text, at in rules]
    custom = dict((k, v) for _, _, decls, _ in parsed for k, v in decls if k.startswith('--'))

    def resolve(value):
        m = re.fullmatch(r'var\(\s*(--[\w-]+)\s*\)', value)
        return custom.get(m.group(1), value) if m else value
    font_sizes = Counter()
    weights = Counter()
    heights = Counter()
    spacing_vals = []
    spacing_decls = 0
    radii = Counter()
    shadows = 0
    gradients = 0
    blobs = 0
    transitions = 0
    default_ease = 0
    long_motion = 0
    infinite = 0
    hover_rules = 0
    hover_lift = 0
    active_rules = 0
    focus_rules = 0
    focus_visible_rules = 0
    z = []
    equal_cards = 0
    defined = set()
    used = Counter()
    reduced_motion = False
    scattered = set()
    for stack, selector, decls, _ in parsed:
        body_text = ';'.join(k + ': ' + v for k, v in decls)
        for k, v in decls:
            if not k.startswith('--'):
                scattered.update(x.lower() for x in re.findall(r'#[0-9a-fA-F]{3,8}\b', v))
        sel = selector.lower()
        context = ' '.join(s for s, _ in stack).lower()
        if 'prefers-reduced-motion' in context:
            reduced_motion = True
        if ':hover' in sel:
            hover_rules += 1
        if ':active' in sel:
            active_rules += 1
        if ':focus-visible' in sel:
            focus_visible_rules += 1
        elif ':focus' in sel:
            focus_rules += 1
        for k, v in decls:
            if k.startswith('--'):
                defined.add(k)
            for name in re.findall(r'var\(\s*(--[\w-]+)', v):
                used[name] += 1
            if k == 'font-size':
                font_sizes[v] += 1
            elif k == 'font-weight':
                weights[v] += 1
            elif k == 'line-height':
                heights[v] += 1
            elif k == 'border-radius':
                radii[v] += 1
            elif SPACING.match(k):
                found = re.findall(r'(-?\d*\.?\d+)px', resolve(v))
                if found:
                    spacing_decls += 1
                    spacing_vals += [float(x) for x in found]
            elif k in ('box-shadow', 'text-shadow') and v != 'none':
                shadows += 1
            elif k.startswith('transition') or k.startswith('animation'):
                transitions += 1
                if TIMING_DEFAULT.search(v):
                    default_ease += 1
                if 'infinite' in v:
                    infinite += 1
                for num, unit in DURATION.findall(v):
                    seconds = float(num) / (1000 if unit == 'ms' else 1)
                    if seconds > 0.3:
                        long_motion += 1
            elif k == 'z-index' and v.strip().lstrip('-').isdigit():
                z.append(int(v))
        if 'gradient(' in body_text:
            gradients += len(re.findall(r'[\w-]*gradient\(', body_text))
        blobs += sum(1 for num in re.findall(r'blur\(\s*(\d+(?:\.\d+)?)px', body_text) if float(num) >= 60)
        if ':hover' in sel and LIFT.search(body_text):
            hover_lift += 1
    equal_cards = len(re.findall(r'repeat\(\s*[2-6]\s*,\s*(?:minmax\(0\s*,\s*1fr\)|1fr)\s*\)', allcss))
    sizes_px = [px(resolve(v)) for v in font_sizes.elements()]
    sizes_px = [x for x in sizes_px if x is not None]
    nonzero = [x for x in spacing_vals if x > 0]
    lines = visible_lines(html)
    joined = '\n'.join(lines)
    tags = tag_stats(html)
    chars = len(re.sub(r'\s', '', joined))
    m = {
        'font_size_decls': sum(font_sizes.values()),
        'font_size_kinds': len(font_sizes),
        'font_size_min': min(sizes_px) if sizes_px else None,
        'font_size_below_16': sum(1 for x in sizes_px if x < 16),
        'font_size_below_13': sum(1 for x in sizes_px if x < 13),
        'font_size_below_12': sum(1 for x in sizes_px if x < 12),
        'font_size_top': font_sizes.most_common(8),
        'font_weight_kinds': len(weights),
        'font_weights': sorted(weights),
        'line_height_kinds': len(heights),
        'line_heights': heights.most_common(6),
        'spacing_decls': spacing_decls,
        'spacing_kinds': len(set(spacing_vals)),
        'spacing_off_grid': round(100.0 * sum(1 for x in nonzero if x % 4 != 0) / len(nonzero)) if nonzero else 0,
        'hex_uses': len(re.findall(r'#[0-9a-fA-F]{3,8}\b', allcss)),
        'hex_kinds': len(set(x.lower() for x in re.findall(r'#[0-9a-fA-F]{3,8}\b', allcss))),
        'hex_scattered': len(scattered),
        'rgb_uses': len(re.findall(r'rgba?\(', allcss)),
        'variables_defined': len(defined),
        'variables_undefined': sorted(set(used) - defined)[:12],
        'radius_kinds': len(radii),
        'radii': radii.most_common(6),
        'shadows': shadows,
        'gradients': gradients,
        'blur_blobs': blobs,
        'transitions': transitions,
        'transitions_default_ease': default_ease,
        'motion_over_300ms': long_motion,
        'infinite': infinite,
        'reduced_motion': reduced_motion,
        'hover_rules': hover_rules,
        'hover_lift': hover_lift,
        'active_rules': active_rules,
        'focus_rules': focus_rules,
        'focus_visible_rules': focus_visible_rules,
        'z_index_kinds': len(set(z)),
        'z_index_max': max(z) if z else None,
        'equal_card_grids': equal_cards,
        'text_lines': len(lines),
        'text_chars': chars,
        'caps_labels': sum(1 for x in lines if CAPS.match(x) and len(re.findall(r'[A-Z]', x)) >= 3),
        'ordinals': len(ORDINAL.findall(joined)),
        'arrow_chars': sum(joined.count(c) for c in '→›←⤷'),
        'ornament_chars': sum(joined.count(c) for c in ORNAMENTS),
        'middots': joined.count('·') + joined.count('・'),
        'em_dashes': joined.count('——'),
        'corner_brackets': sum(joined.count(c) for c in '「」'),
        'solid_brackets': sum(joined.count(c) for c in SOLID_BRACKETS),
        'math_letters': len(MATH_LETTERS.findall(joined)),
        'bold_label_leads': len(BOLD_LABEL.findall(re.sub(r'<script.*?</script>|<style.*?</style>', ' ', body, flags=re.S | re.I))),
        'enumeration_commas': joined.count('、'),
        'slogan_lines': sum(1 for x in lines if SLOGANS.search(x)),
        'antithesis_lines': sum(1 for x in lines if ANTITHESIS.search(x)),
        'comma_chains': sum(1 for x in lines for m in COMMA_CHAIN.finditer(x) if not m.group(1) and not CONNECTIVE.search(m.group(2))),
        'digit_commas': len(re.findall(r'\d，\d', joined)),
        'short_lines_ending_with_period': sum(1 for x in lines if len(x) <= 40 and x.endswith('。')),
        'named_look': named_look(parsed, css),
        'css_files': [os.path.basename(f) for f in files],
        'css_missing': missing,
        'hints': [],
    }
    m.update(tags)
    m.update(utility_stats(html))
    m['eyebrow_elements'] = tags['eyebrow_elements'] + m['util_eyebrow']
    m.update(word_stats(html, words))
    m['hints'] = shell_hints(html, chars)
    return m


def rgb_of(value):
    m = re.fullmatch(r'\s*(#[0-9a-fA-F]{3,8})\s*', value or '')
    if not m:
        return None
    h = m.group(1)[1:]
    if len(h) == 3:
        h = ''.join(c * 2 for c in h)
    if len(h) < 6:
        return None
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


def earthy(value):
    rgb = rgb_of(value)
    if not rgb:
        return False
    r, g, b = [x / 255.0 for x in rgb]
    top, low = max(r, g, b), min(r, g, b)
    if top == low:
        return False
    d = top - low
    if top == r:
        hue = 60 * ((g - b) / d) % 360
    elif top == g:
        hue = 60 * ((b - r) / d + 2)
    else:
        hue = 60 * ((r - g) / d + 4)
    return 8 <= hue <= 45 and d / top >= 0.25 and top >= 0.35


def named_look(parsed, css):
    paper = None
    accents = []
    for stack, selector, decls, _ in parsed:
        sel = selector.lower().strip()
        for k, v in decls:
            if sel in ('body', 'html') and k in ('background', 'background-color'):
                paper = v
            if k.startswith('--') and 'accent' in k:
                accents.append(v)
    if paper is None:
        return 0
    custom = dict((k, v) for _, _, decls, _ in parsed for k, v in decls if k.startswith('--'))
    for _ in range(3):
        m = re.fullmatch(r'var\(\s*(--[\w-]+)\s*\)', paper.strip())
        if not m or m.group(1) not in custom:
            break
        paper = custom[m.group(1)]
    found = re.search(r'#[0-9a-fA-F]{3,8}\b', paper)
    rgb = rgb_of(found.group(0)) if found else None
    warm = bool(rgb) and rgb[0] >= rgb[2] + 4 and rgb[0] >= rgb[1] >= rgb[2] and min(rgb) >= 216
    return 1 if warm and SERIF.search(css) and any(earthy(x) for x in accents) else 0


def contrast(fg, bg):
    def lum(h):
        h = h.lstrip('#')
        if len(h) == 3:
            h = ''.join(c * 2 for c in h)
        out = []
        for i in (0, 2, 4):
            c = int(h[i:i + 2], 16) / 255
            out.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
        return 0.2126 * out[0] + 0.7152 * out[1] + 0.0722 * out[2]
    a, b = lum(fg), lum(bg)
    if a < b:
        a, b = b, a
    return (a + 0.05) / (b + 0.05)


def top(pairs):
    return '，'.join('%s %d' % (k, n) for k, n in pairs) or '无'


def show(name, m):
    print('== %s' % name)
    print('   文字   %d 行 %d 字 | 全大写短标签 %d | 序号 %d | 眉题元素 %d | 链接尾箭头 %d | 装饰符号 %d（含表情 %d，标题和按钮里 %d）' % (m['text_lines'], m['text_chars'], m['caps_labels'], m['ordinals'], m['eyebrow_elements'], m['arrow_chars'], m['ornament_chars'], m['emoji'], m['emoji_in_headings']))
    print('   符号   间隔号 %d | 破折号 %d | 方头括号「」 %d | 实心方头括号【】 %d | 数学体字母 %d | 顿号 %d | 短文案句尾句号 %d' % (m['middots'], m['em_dashes'], m['corner_brackets'], m['solid_brackets'], m['math_letters'], m['enumeration_commas'], m['short_lines_ending_with_period']))
    print('   句式   营销套话 %d | 否定排比 %d | 逗号串 %d | 数字间逗号 %d | 加粗小标题加冒号 %d' % (m['slogan_lines'], m['antithesis_lines'], m['comma_chains'], m['digit_commas'], m['bold_label_leads']))
    print('   词表   英文套话 %d 处（%s）| 中文套话 %d 处（%s）| 自定义词 %d 处（%s）' % (m['buzz_en'], top(m['buzz_en_top']), m['buzz_zh'], top(m['buzz_zh_top']), sum(m['own_words'].values()), top(sorted(m['own_words'].items()))))
    print('   字体   字号 %d 处 %d 种，最小 %s，小于 16px %d 处，其中小于 13px %d 处 | 字重 %d 种 %s | 行高 %d 种' % (m['font_size_decls'], m['font_size_kinds'], m['font_size_min'], m['font_size_below_16'], m['font_size_below_13'], m['font_weight_kinds'], m['font_weights'], m['line_height_kinds']))
    print('   刻度   间距 %d 处 %d 种，不在 4 的倍数上 %d%% | 圆角 %d 种 | z-index %d 级' % (m['spacing_decls'], m['spacing_kinds'], m['spacing_off_grid'], m['radius_kinds'], m['z_index_kinds']))
    print('   颜色   硬编码色值 %d 处 %d 种，散落在规则里的 %d 种 | rgb %d 处 | 自定义属性 %d 个 | 用了没定义 %s | 奶油底加衬线加土色 %d' % (m['hex_uses'], m['hex_kinds'], m['hex_scattered'], m['rgb_uses'], m['variables_defined'], m['variables_undefined'] or '无', m['named_look']))
    print('   层次   阴影 %d | 渐变 %d | 大面积模糊 %d | 等宽卡片阵列 %d' % (m['shadows'], m['gradients'], m['blur_blobs'], m['equal_card_grids']))
    print('   动效   过渡与动画 %d 条，默认缓动 %d，超过 300ms %d，循环 %d | 减少动效降级 %s' % (m['transitions'], m['transitions_default_ease'], m['motion_over_300ms'], m['infinite'], '有' if m['reduced_motion'] else '无'))
    print('   状态   悬停规则 %d，上浮 %d | 按压 %d | 焦点 %d（其中 focus-visible %d）' % (m['hover_rules'], m['hover_lift'], m['active_rules'], m['focus_rules'] + m['focus_visible_rules'], m['focus_visible_rules']))
    print('   结构   链接 %d，只有井号的 %d，一址多名 %d | 图片 %d，内联 svg %d | 重复 id %d' % (m['links'], m['hash_only_links'], m['href_aliasing'], m['images'], m['inline_svgs'], m['duplicate_ids']))
    for h, t in m['href_alias_samples']:
        print('          %s -> %s' % (h, ' | '.join(t)))
    if m['utility_page']:
        print('   工具类 类名 %d 个 | 眉题 %d | 渐变 %d，色标 %d | 毛玻璃 %d，模糊 %d | 阴影 %d（%d 种）| 圆角 %d（%d 种）| 循环动画 %d | 悬停上浮 %d | 调色板色类 %d，其中紫系 %d（%s）| 字号类 %d 种，字重类 %d 种 | 全大写 %d，等宽 %d，字距 %d，transition-all %d' % (m['util_classes'], m['util_eyebrow'], m['util_gradient'], m['util_stops'], m['util_backdrop'], m['util_blur'], m['util_shadow'], m['util_shadow_kinds'], m['util_rounded'], m['util_radius_kinds'], m['util_loop'], m['util_hover_lift'], m['util_palette'], m['util_purple'], top(m['util_palette_top']), m['util_text_sizes'], m['util_weights'], m['util_uppercase'], m['util_mono'], m['util_tracking'], m['util_transition_all']))
    if m['css_files'] or m['css_missing']:
        print('   样式表 外链已读 %s%s' % ('，'.join(m['css_files']) or '无', '；没读到 ' + '，'.join(m['css_missing']) + '（用 --css 或 --root 指过去）' if m['css_missing'] else ''))
    over = [(label, get(m), limit) for label, get, limit in THRESHOLDS if get(m) > limit]
    print('   底线提示 ' + ('；'.join('%s %d（参考上限 %d）' % (label, value, limit) for label, value, limit in over) if over else '全部在参考底线内'))
    for hint in m['hints']:
        print('   注意 ' + hint)


def table(results):
    keys = [('font_size_kinds', '字号种', None), ('font_weight_kinds', '字重', None), ('line_height_kinds', '行高', None), ('spacing_kinds', '间距种', None), ('hex_kinds', '色值', None), ('radius_kinds', '圆角', None), ('shadows', '阴影', 'util_shadow'), ('gradients', '渐变', 'util_gradient'), ('infinite', '循环动', 'util_loop'), ('hover_lift', '上浮', 'util_hover_lift'), ('eyebrow_elements', '眉题', None), ('ordinals', '序号', None), ('caps_labels', '大写', None), ('arrow_chars', '箭头', None), ('slogan_lines', '套话', None)]
    print('%-14s' % '页面' + ''.join('%6s' % label for _, label, _ in keys))
    for name, m in results:
        print('%-14s' % name[:14] + ''.join('%6d' % (m[k] + (m[extra] if extra else 0)) for k, _, extra in keys))


def options(argv):
    opts = {'json': False, 'css': [], 'root': None, 'words': None}
    pages = []
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg in ('-h', '--help'):
            print(HELP)
            sys.exit(0)
        elif arg == '--json':
            opts['json'] = True
        elif arg == '--css' and i + 1 < len(argv):
            opts['css'].append(argv[i + 1])
            i += 1
        elif arg == '--root' and i + 1 < len(argv):
            opts['root'] = argv[i + 1]
            i += 1
        elif arg == '--words' and i + 1 < len(argv):
            opts['words'] = argv[i + 1]
            i += 1
        elif arg.startswith('-'):
            sys.stderr.write('measure_page.py: 不认识的参数 %s\n\n%s\n' % (arg, HELP))
            sys.exit(2)
        else:
            pages.append(arg)
        i += 1
    return opts, pages


def main(argv):
    if argv and argv[0] == 'contrast':
        if len(argv) < 3 or len(argv) % 2 == 0:
            sys.stderr.write('usage: measure_page.py contrast FOREGROUND BACKGROUND [FOREGROUND BACKGROUND ...]\n')
            sys.exit(2)
        for i in range(1, len(argv), 2):
            ratio = contrast(argv[i], argv[i + 1])
            print('%s on %s  %.2f  正文 %s  大字与图标 %s' % (argv[i], argv[i + 1], ratio, '过' if ratio >= 4.5 else '不过', '过' if ratio >= 3 else '不过'))
        return
    opts, pages = options(argv)
    if not pages:
        sys.stderr.write(HELP + '\n退出码 2：没有给页面\n')
        sys.exit(2)
    words = []
    if opts['words']:
        words = [x.strip() for x in read_page(opts['words']).split('\n') if x.strip() and not x.startswith('#')]
    results = []
    failed = 0
    for path in pages:
        try:
            m = measure(path, opts['css'], opts['root'], words)
        except IOError as err:
            print('读不到 %s：%s' % (path, err.strerror), file=sys.stderr)
            failed += 1
            continue
        results.append((path.split('/')[-1], m))
        if not opts['json']:
            show(path, m)
    if opts['json']:
        print(json.dumps(dict(results), ensure_ascii=False, indent=1))
    elif len(results) > 1:
        table(results)
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main(sys.argv[1:])
