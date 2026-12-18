import json, sys
from html.parser import HTMLParser
html = open(sys.argv[1], encoding='utf-8').read()
html = html[html.index('<body'):]
VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr', 'path', 'circle', 'rect', 'line', 'polyline', 'polygon', 'ellipse', 'use', 'stop'}
class P(HTMLParser):
    def __init__(s):
        super().__init__(convert_charrefs=True); s.root = ['body', {}, []]; s.stack = [s.root]; s.skip = 0
    def handle_starttag(s, t, attrs):
        a = {}
        for k, v in attrs:
            a[k] = '' if v is None else v
        if t in VOID:
            s.stack[-1][2].append([t, a, []]); return
        node = [t, a, []]; s.stack[-1][2].append(node); s.stack.append(node)
        if t in ('script', 'style'): s.skip += 1
    def handle_startendtag(s, t, attrs):
        a = {}
        for k, v in attrs:
            a[k] = '' if v is None else v
        s.stack[-1][2].append([t, a, []])
    def handle_endtag(s, t):
        if t in VOID: return
        if t in ('script', 'style') and s.skip: s.skip -= 1
        for i in range(len(s.stack) - 1, 0, -1):
            if s.stack[i][0] == t:
                del s.stack[i:]; return
    def handle_data(s, d):
        if not s.skip and d.strip(): s.stack[-1][2].append(d)
p = P(); p.feed(html)
json.dump(p.root, open(sys.argv[2], 'w'), ensure_ascii=False)
print('nodes', sum(1 for _ in json.dumps(p.root)), 'root children', len(p.root[2]))
