const fs = require('fs');
const tree = JSON.parse(fs.readFileSync(process.env.TREE, 'utf8'));
const script = fs.readFileSync(process.env.SCRIPT, 'utf8');
const stub = JSON.parse(fs.readFileSync(process.env.STUB, 'utf8'));
let all = [];
class Element {
  constructor(tag, attrs, parent) {
    this.tagName = tag; this.attrs = attrs; this.parentNode = parent; this.children = []; this._l = {}; this._style = {};
    this.scrollTop = 0; this.offsetWidth = 0; this.offsetHeight = 0; this.tabIndex = 0; this.open = false; this.paused = tag === 'audio'; this.raw = ''; this.naturalWidth = 0; this.complete = false;
    all.push(this);
    const self = this;
    this.classList = {
      add: (...c) => c.forEach((x) => { const s = new Set((self.attrs.class || '').split(/\s+/).filter(Boolean)); s.add(x); self.attrs.class = [...s].join(' '); }),
      remove: (...c) => c.forEach((x) => { self.attrs.class = (self.attrs.class || '').split(/\s+/).filter((y) => y && y !== x).join(' '); }),
      toggle: (x, f) => { const has = self.classList.contains(x); const want = f === undefined ? !has : f; if (want) self.classList.add(x); else self.classList.remove(x); return want; },
      contains: (x) => (self.attrs.class || '').split(/\s+/).includes(x)
    };
    this.dataset = {};
    Object.keys(attrs).forEach((k) => { if (k.startsWith('data-')) { const v = attrs[k]; let parsed = v === '' ? '' : /^\d+$/.test(v) ? Number(v) : v; Object.defineProperty(this.dataset, k.slice(5).replace(/-([a-z])/g, (m, c) => c.toUpperCase()), { get: () => parsed, set: (x) => { parsed = String(x); self.attrs[k] = String(x); }, enumerable: true }); } });
    this.style = { setProperty: (k, v) => { this._style[k] = v; }, removeProperty: (k) => { delete this._style[k]; } };
  }
  get className() { return this.attrs.class || ''; }
  set className(v) { this.attrs.class = v; }
  get id() { return this.attrs.id || ''; }
  set id(v) { this.attrs.id = v; }
  get href() { return this.attrs.href || ''; }
  get value() { return this._value !== undefined ? this._value : this.attrs.value !== undefined ? this.attrs.value : this.tagName === 'textarea' || this.tagName === 'select' ? this.textContent : ''; }
  set value(v) { this._value = String(v); if (this.tagName === 'textarea') { this.textContent = this._value; delete this._value; } }
  get checked() { return 'checked' in this.attrs; }
  set checked(v) { if (v) this.attrs.checked = ''; else delete this.attrs.checked; }
  get placeholder() { return this.attrs.placeholder || ''; }
  set placeholder(v) { this.attrs.placeholder = String(v); }
  get title() { return this.attrs.title || ''; }
  set title(v) { this.attrs.title = String(v); }
  dispatchEvent() { return true; }
  set href(v) { this.attrs.href = v; }
  get hidden() { return 'hidden' in this.attrs; }
  get disabled() { return 'disabled' in this.attrs; }
  set disabled(v) { if (v) this.attrs.disabled = ''; else delete this.attrs.disabled; }
  set hidden(v) { if (v) this.attrs.hidden = ''; else delete this.attrs.hidden; }
  get textContent() { return this.children.map((c) => (typeof c === 'string' ? c : c.textContent)).join(''); }
  set textContent(v) { this.children = [String(v)]; this.raw = ''; }
  get innerHTML() { return this.raw + this.children.map((c) => (typeof c === 'string' ? c : c.outer())).join(''); }
  set innerHTML(v) { this.children = []; this.raw = String(v); }
  outer() { return '<' + this.tagName + Object.keys(this.attrs).map((k) => ' ' + k + '="' + String(this.attrs[k]).replace(/"/g, '&quot;') + '"').join('') + '>' + this.innerHTML + '</' + this.tagName + '>'; }
  getAttribute(k) { return k in this.attrs ? this.attrs[k] : null; }
  setAttribute(k, v) { this.attrs[k] = String(v); }
  removeAttribute(k) { delete this.attrs[k]; }
  hasAttribute(k) { return k in this.attrs; }
  get parentElement() { return this.parentNode; }
  addEventListener(t, fn) { (this._l[t] = this._l[t] || []).push(fn); }
  removeEventListener(t, fn) { this._l[t] = (this._l[t] || []).filter((f) => f !== fn); }
  focus() { document.activeElement = this; }
  select() {}
  blur() { if (document.activeElement === this) document.activeElement = null; }
  click() { this.fire('click', { target: this, currentTarget: this }); }
  dispatchEvent(ev) { if (!ev || !ev.type) return true; if (!ev.target) ev.target = this; ev.currentTarget = this; (this._l[ev.type] || []).slice().forEach((fn) => fn.call(this, ev)); return !(ev.cancelable && ev.defaultPrevented); }
  fire(t, extra) { const ev = Object.assign({ type: t, target: this, defaultPrevented: false, preventDefault() { this.defaultPrevented = true; }, stopPropagation() {} }, extra || {}); (this._l[t] || []).slice().forEach((fn) => fn.call(this, ev)); if (t === 'click' && this.tagName === 'summary' && !ev.defaultPrevented && this.parentNode && this.parentNode.tagName === 'details') this.parentNode.open = !this.parentNode.open; }
  scrollIntoView() {}
  appendChild(n) { this.append(n); return n; }
  append(...nodes) { nodes.forEach((n) => { if (n instanceof Element) { if (n.tagName === '#fragment') { this.append(...n.children.slice()); n.children = []; return; } n.remove(); n.parentNode = this; } this.children.push(n); }); }
  prepend(...nodes) { nodes.forEach((n) => { if (n instanceof Element) { n.remove(); n.parentNode = this; } }); this.children = nodes.concat(this.children); }
  replaceChildren(...nodes) { this.children = []; this.raw = ''; this.append(...nodes); }
  insertBefore(n, ref) { if (n instanceof Element) { n.remove(); n.parentNode = this; } const i = this.children.indexOf(ref); if (i < 0) this.children.push(n); else this.children.splice(i, 0, n); return n; }
  remove() { if (this.parentNode) this.parentNode.children = this.parentNode.children.filter((c) => c !== this); this.parentNode = null; }
  removeChild(n) { if (this.children.includes(n)) this.children = this.children.filter((c) => c !== n); n.parentNode = null; return n; }
  contains(n) { let e = n; while (e instanceof Element) { if (e === this) return true; e = e.parentNode; } return false; }
  getBoundingClientRect() { return { left: 0, top: 0, right: 0, bottom: 0, width: 0, height: 0, x: 0, y: 0 }; }
  showModal() { this.open = true; }
  close() { this.open = false; }
  play() { this.paused = false; (this._l.play || []).slice().forEach((fn) => fn({ type: 'play', target: this })); return Promise.resolve(); }
  pause() { this.paused = true; (this._l.pause || []).slice().forEach((fn) => fn({ type: 'pause', target: this })); }
  closest(sel) { let e = this; while (e instanceof Element) { if (e.matches(sel)) return e; e = e.parentNode; } return null; }
  matches(sel) { return parseList(sel).some((p) => matchPath(this, p)); }
  querySelectorAll(sel) { const ps = parseList(sel); return all.filter((e) => inSub(this, e) && ps.some((p) => matchPath(e, p))); }
  querySelector(sel) { return this.querySelectorAll(sel)[0] || null; }
}
function inSub(root, e) { let p = e; while (p) { if (p === root) return true; p = p.parentNode; } return false; }
function splitSel(sel) {
  let out = ''; let depth = 0; let q = '';
  for (const ch of sel) {
    if (q) { out += ch; if (ch === q) q = ''; }
    else if (ch === '"' || ch === "'") { q = ch; out += ch; }
    else if (ch === '[' || ch === '(') { depth++; out += ch; }
    else if (ch === ']' || ch === ')') { depth--; out += ch; }
    else if (!depth && /\s/.test(ch)) out += '\x00';
    else if (!depth && ch === '>') out += '\x01';
    else out += ch;
  }
  return out.split(/[\x00\x01]+/).filter(Boolean);
}
function parse(sel) {
  return splitSel(sel).map((c) => {
    const o = { attrs: [] };
    let s = c; let m;
    if ((m = s.match(/^[a-zA-Z][\w-]*/))) { o.tag = m[0].toLowerCase(); s = s.slice(m[0].length); }
    while (s.length) {
      if ((m = s.match(/^#([\w-]+)/))) { o.id = m[1]; }
      else if ((m = s.match(/^\.([\w-]+)/))) { (o.classes = o.classes || []).push(m[1]); }
      else if ((m = s.match(/^\[([\w-]+)(?:([\^$*~|]?=)"?([^"\]]*)"?)?\]/))) { o.attrs.push([m[1].toLowerCase(), m[2], m[3]]); }
      else if ((m = s.match(/^:not\(([^)]*)\)/))) { o.not = parse(m[1])[0]; }
      else if ((m = s.match(/^:{1,2}[\w-]+(\([^)]*\))?/))) { }
      else throw new Error('bad selector ' + c);
      s = s.slice(m[0].length);
    }
    return o;
  });
}
function parseList(sel) {
  const parts = []; let depth = 0; let cur = '';
  for (const ch of sel) {
    if (ch === '(' || ch === '[') depth++;
    else if (ch === ')' || ch === ']') depth--;
    if (ch === ',' && depth === 0) { parts.push(cur); cur = ''; } else cur += ch;
  }
  parts.push(cur);
  return parts.filter((x) => x.trim()).map(parse);
}
function matchPath(e, parts) { if (!cmp(e, parts[parts.length - 1])) return false; let i = parts.length - 2; let p = e.parentNode; const child = parts.child; while (i >= 0) { let found = false; while (p instanceof Element) { if (cmp(p, parts[i])) { found = true; break; } p = p.parentNode; } if (!found) return false; i--; p = p.parentNode; } return true; }
function cmp(e, c) { if (c.not && cmp(e, c.not)) return false; if (c.tag && e.tagName !== c.tag) return false; if (c.id && e.id !== c.id) return false; if (c.classes && !c.classes.every((x) => e.classList.contains(x))) return false; return !(c.attrs || []).some(([k, op, v]) => { const has = k in e.attrs; if (!op) return !has; const a = e.attrs[k]; if (op === '=') return a !== v; if (op === '^=') return !a.startsWith(v); return false; }); }
function build(node, parent) { const e = new Element(node[0], node[1], parent); node[2].forEach((c) => { if (typeof c === 'string') e.children.push(c); else e.children.push(build(c, e)); }); return e; }
const body = build(tree, null);
const textNode = (parent, i) => ({ nodeType: 3, parentNode: parent, _v: parent.children[i], get nodeValue() { return this._v; }, set nodeValue(v) { this._v = String(v); parent.children[i] = String(v); }, get textContent() { return this._v; }, set textContent(v) { this.nodeValue = v; } });
Object.defineProperty(Element.prototype, 'childNodes', { get() { return this.children.map((c, i) => (typeof c === 'string' ? textNode(this, i) : c)); } });
Object.defineProperty(Element.prototype, 'firstChild', { get() { return this.childNodes[0] || null; } });
global.NodeFilter = { SHOW_TEXT: 4 };
const listeners = {};
const document = { documentElement: { classList: body.classList }, querySelector: (s) => body.querySelector(s), querySelectorAll: (s) => body.querySelectorAll(s), getElementById: (id) => all.find((e) => e.id === id) || null, addEventListener: (t, fn) => { (listeners[t] = listeners[t] || []).push(fn); }, createElement: (tag) => new Element(tag, {}, null), createElementNS: (ns, tag) => new Element(tag, {}, null), createTextNode: (t) => String(t), createDocumentFragment: () => new Element('#fragment', {}, null),
  createTreeWalker: (root) => { const nodes = []; (function walk(e) { e.children.forEach((c, i) => { if (typeof c === 'string') { if (c.trim()) nodes.push(textNode(e, i)); } else if (c.tagName !== 'script' && c.tagName !== 'style') walk(c); }); })(root); let at = -1; return { nextNode() { at += 1; return at < nodes.length ? nodes[at] : null; } }; },
  head: null, body };
const calls = [];
const winListeners = {};
const window = { matchMedia: (q) => ({ matches: !!(stub.media && stub.media[q]) }), addEventListener(t, fn) { (winListeners[t] = winListeners[t] || []).push(fn); } };
const store = Object.assign({}, stub.storage || {});
const localStorage = { getItem: (k) => (Object.prototype.hasOwnProperty.call(store, k) ? store[k] : null), setItem: (k, v) => { store[k] = String(v); }, removeItem: (k) => { delete store[k]; } };
global.localStorage = localStorage; window.localStorage = localStorage;
['setTimeout', 'clearTimeout', 'setInterval', 'clearInterval'].forEach((name) => { window[name] = global[name]; });
window.document = document; window.navigator = global.navigator; window.scrollTo = () => {}; window.scrollY = 0; window.devicePixelRatio = 1;
if (stub.en) { window.__EN = true; window.L = window.L || ((zh, en) => en); }
Object.keys(stub.globals || {}).forEach((k) => { global[k] = stub.globals[k]; window[k] = stub.globals[k]; });
global.navigator = { language: stub.lang || 'zh-CN', userAgent: stub.ua || '' };
global.Element = Element;
document.documentElement = { lang: 'zh-CN', attrs: {}, classList: body.classList, setAttribute(k, v) { this.attrs[k] = String(v); }, removeAttribute(k) { delete this.attrs[k]; }, getAttribute(k) { return Object.prototype.hasOwnProperty.call(this.attrs, k) ? this.attrs[k] : null; } };
document.title = 'zh'; document.readyState = stub.readyState || 'complete'; document.activeElement = null; document.hidden = false;
global.document = document; global.window = window;
global.fetch = (url, opts) => { calls.push(url); const data = stub.fetch && stub.fetch[url]; return data ? Promise.resolve({ json: () => Promise.resolve(data) }) : Promise.reject(new Error('offline')); };
global.performance = { now: () => Date.now() };
global.requestAnimationFrame = (fn) => setTimeout(fn, 0);
global.matchMedia = window.matchMedia;
window.innerWidth = stub.width || 1280; window.innerHeight = stub.height || 800; global.innerWidth = window.innerWidth; global.innerHeight = window.innerHeight;
window.getComputedStyle = () => ({ getPropertyValue: () => '' }); global.getComputedStyle = window.getComputedStyle;
global.location = { href: stub.url || 'http://localhost/', reload() { calls.push('location.reload'); } }; window.location = global.location;
global.Event = class { constructor(type, opts) { this.type = type; this.bubbles = !!(opts && opts.bubbles); this.cancelable = !!(opts && opts.cancelable); this.defaultPrevented = false; this.target = null; } preventDefault() { this.defaultPrevented = true; } stopPropagation() {} };
global.CustomEvent = class extends global.Event { constructor(type, opts) { super(type, opts); this.detail = opts && opts.detail; } };
if (stub.images) {
  const made = [];
  global.Image = class { constructor() { this.className = ''; this.alt = ''; this._l = {}; this.classList = body.classList && { add: (x) => { this.className = (this.className + ' ' + x).trim(); }, remove: (x) => { this.className = this.className.split(/\s+/).filter((y) => y && y !== x).join(' '); }, contains: (x) => this.className.split(/\s+/).includes(x) }; made.push(this); } addEventListener(t, fn) { (this._l[t] = this._l[t] || []).push(fn); } get src() { return this._src; } set src(v) { this._src = v; (global.__imgSrc || (global.__imgSrc = [])).push(v); } };
  global.__imgMade = made;
}
const observers = [];
const clips = [];
const spoken = [];
if (stub.gate) {
  global.Audio = class { constructor(src) { this.src = src; this.currentTime = 0; this.paused = true; clips.push(this); } play() { this.paused = false; calls.push('play ' + this.src); return Promise.resolve(); } pause() { this.paused = true; } };
  global.SpeechSynthesisUtterance = class { constructor(text) { this.text = text; spoken.push(this); } };
  window.speechSynthesis = { speak(utter) { calls.push('speak ' + utter.text.slice(0, 8)); }, cancel() { calls.push('cancel speech'); } };
  global.history = { back() { calls.push('history.back'); } };
}
if (stub.io) {
  const IO = class { constructor(fn) { this.fn = fn; this.targets = []; observers.push(this); } observe(t) { this.targets.push(t); } unobserve(t) { this.targets = this.targets.filter((x) => x !== t); } };
  window.IntersectionObserver = IO;
  global.IntersectionObserver = IO;
}
['L'].forEach((name) => Object.defineProperty(global, name, { configurable: true, get: () => window[name], set: (v) => { window[name] = v; } }));
new Function(script)();
const click = (el) => { if (!el) throw new Error('click target missing'); el.fire('click'); };
module.exports = { document, click, calls, all, Element, store, window, images: global.__imgSrc || [], load: (i, w, h) => { const img = (global.__imgMade || [])[i]; if (!img) return; img.naturalWidth = w; img.naturalHeight = h; (img._l.load || []).slice().forEach((fn) => fn({ type: 'load', target: img })); }, fireWindow: (t) => (winListeners[t] || []).slice().forEach((fn) => fn({ type: t })), winListeners, observers, clips, spoken, fireDocument: (t, extra) => (listeners[t] || []).slice().forEach((fn) => fn(Object.assign({ type: t, target: document, defaultPrevented: false, preventDefault() { this.defaultPrevented = true; }, stopPropagation() {} }, extra || {}))) };
