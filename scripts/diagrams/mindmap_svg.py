"""Shared drawing primitives for FeatureMindMaps diagrams (see CLAUDE.md). Exec'd by a per-feature script."""
import html
import os
import math
import re
import sys
import textwrap

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PM_SVG = os.path.join(ROOT, 'features', 'PluggableModuleIntegrationInCoupons', 'diagram.svg')  # Excalifont @font-face source
OUT = sys.argv[1] if len(sys.argv) > 1 else None

FONT = 'Excalifont, Xiaolai, sans-serif, Segoe UI Emoji'
INK = '#1e1e1e'
LH = 1.25
SIZE = 20
VGAP = 90
BR_GAP = 110
GAPX = 70
FLOW_GAP = 150

WHITE = '#ffffff'
DB_FILL = '#ffec99'
ALIAS_FILL, ALIAS_STROKE = '#a5d8ff', '#1971c2'

bg, shapes, arrows, texts = [], [], [], []


def esc(s):
    return html.escape(s, quote=False)


def char_w(c):
    if c.isupper():
        return 0.68
    if c.islower():
        return 0.5 if c not in 'ilj' else 0.28
    if c.isdigit():
        return 0.56
    if c == ' ':
        return 0.32
    if c in ".,:;|!'":
        return 0.28
    if c in '()[]{}':
        return 0.36
    return 0.55


def line_w(line, size=SIZE):
    return sum(char_w(c) for c in line) * size * 1.08


def text_w(lines, size=SIZE):
    return max((line_w(l, size) for l in lines), default=0)


def text_h(lines, size=SIZE):
    return len(lines) * size * LH


def wrap(text, width):
    out = []
    for para in text.split('\n'):
        if not para.strip():
            out.append('')
            continue
        out += textwrap.wrap(para, width, break_long_words=True, break_on_hyphens=False) or ['']
    return out


def put_text(x, y, lines, size=SIZE, anchor='middle', layer=None):
    layer = texts if layer is None else layer
    for i, ln in enumerate(lines):
        if not ln.strip():
            continue
        base = y + size * 0.9 + i * size * LH
        layer.append(f'<text x="{x:.1f}" y="{base:.1f}" font-family="{FONT}" font-size="{size}px" fill="{INK}" '
                     f'text-anchor="{anchor}" style="white-space: pre;">{esc(ln)}</text>')


def rrect(x, y, w, h, fill, stroke=INK, sw=2, r=16, layer=None):
    layer = shapes if layer is None else layer
    r = min(r, w / 4, h / 4)
    d = (f'M{x + r:.1f} {y:.1f} L{x + w - r:.1f} {y:.1f} Q{x + w:.1f} {y:.1f} {x + w:.1f} {y + r:.1f} '
         f'L{x + w:.1f} {y + h - r:.1f} Q{x + w:.1f} {y + h:.1f} {x + w - r:.1f} {y + h:.1f} '
         f'L{x + r:.1f} {y + h:.1f} Q{x:.1f} {y + h:.1f} {x:.1f} {y + h - r:.1f} '
         f'L{x:.1f} {y + r:.1f} Q{x:.1f} {y:.1f} {x + r:.1f} {y:.1f} Z')
    layer.append(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" '
                 f'stroke-linecap="round" stroke-linejoin="round"/>')


def label_at(mx, my, text):
    lines = text.split('\n')
    w, h = text_w(lines, 18) + 14, text_h(lines, 18) + 6
    texts.append(f'<path d="M{mx - w / 2:.1f} {my - h / 2:.1f} h{w:.1f} v{h:.1f} h{-w:.1f} Z" fill="#ffffff" stroke="none"/>')
    put_text(mx, my - h / 2 + 3, lines, 18)


def arrow(pts, label=None, seg=None, dash=None, tail_bar=False, head=True):
    d = 'M' + ' L'.join(f'{x:.1f} {y:.1f}' for x, y in pts)
    extra = f' stroke-dasharray="{dash}"' if dash else ''
    arrows.append(f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="2" stroke-linecap="round" '
                  f'stroke-linejoin="round"{extra}/>')
    if head:
        (x1, y1), (x2, y2) = pts[-2], pts[-1]
        a = math.atan2(y2 - y1, x2 - x1)
        p1 = (x2 - 18 * math.cos(a + 0.4), y2 - 18 * math.sin(a + 0.4))
        p2 = (x2 - 18 * math.cos(a - 0.4), y2 - 18 * math.sin(a - 0.4))
        arrows.append(f'<path d="M{p1[0]:.1f} {p1[1]:.1f} L{x2:.1f} {y2:.1f} L{p2[0]:.1f} {p2[1]:.1f} Z" '
                      f'fill="{INK}" stroke="{INK}" stroke-width="2" stroke-linejoin="round"/>')
    if tail_bar:
        (x1, y1), (x2, y2) = pts[0], pts[1]
        a = math.atan2(y2 - y1, x2 - x1) + math.pi / 2
        arrows.append(f'<path d="M{x1 - 12 * math.cos(a):.1f} {y1 - 12 * math.sin(a):.1f} '
                      f'L{x1 + 12 * math.cos(a):.1f} {y1 + 12 * math.sin(a):.1f}" fill="none" stroke="{INK}" '
                      f'stroke-width="2" stroke-linecap="round"/>')
    if label:
        i = (len(pts) - 1) // 2 if seg is None else seg
        (ax, ay), (bx, by) = pts[i], pts[i + 1]
        label_at((ax + bx) / 2, (ay + by) / 2, label)


# ------------------------------------------------------------------ layout primitives

class N:
    """Leaf: box | diamond | ellipse."""

    def __init__(self, text, kind='box', wrapw=50, terminal=False, fill=WHITE):
        self.kind, self.terminal, self.fill = kind, terminal, fill
        dw = max([16] + [len(w) for w in text.split()])
        self.lines = wrap(text, wrapw if kind != 'diamond' else dw)
        tw, th = text_w(self.lines), text_h(self.lines)
        if kind == 'diamond':
            self.w, self.h = max(tw * 2 + 50, 220), max(th * 2 + 40, 120)
        elif kind == 'ellipse':
            self.w, self.h = tw * 1.32 + 60, th * 1.55 + 46
        else:
            self.w, self.h = max(tw + 56, 200), th + 44
        self.left = self.right = self.w / 2
        self.H = self.h
        self.x = self.y = 0

    @property
    def cx(self):
        return self.x + self.w / 2

    @property
    def cy(self):
        return self.y + self.h / 2

    def place(self, cx, y):
        self.x, self.y = cx - self.w / 2, y

    def first(self):
        return self

    def exits(self):
        return [] if self.terminal else [self]

    def nodes(self):
        return [self]

    def edges(self):
        pass

    def draw(self):
        cx, cy, w, h = self.cx, self.cy, self.w, self.h
        if self.kind == 'diamond':
            shapes.append(f'<path d="M{cx:.1f} {cy - h / 2:.1f} Q{cx + 6:.1f} {cy - h / 2 + 4:.1f} {cx + w / 2:.1f} {cy:.1f} '
                          f'Q{cx + 6:.1f} {cy + h / 2 - 4:.1f} {cx:.1f} {cy + h / 2:.1f} '
                          f'Q{cx - 6:.1f} {cy + h / 2 - 4:.1f} {cx - w / 2:.1f} {cy:.1f} '
                          f'Q{cx - 6:.1f} {cy - h / 2 + 4:.1f} {cx:.1f} {cy - h / 2:.1f} Z" fill="{self.fill}" '
                          f'stroke="{INK}" stroke-width="2" stroke-linejoin="round"/>')
        elif self.kind == 'ellipse':
            rx, ry = w / 2, h / 2
            shapes.append(f'<path d="M{cx - rx:.1f} {cy:.1f} A{rx:.1f} {ry:.1f} 0 1 0 {cx + rx:.1f} {cy:.1f} '
                          f'A{rx:.1f} {ry:.1f} 0 1 0 {cx - rx:.1f} {cy:.1f} Z" fill="{self.fill}" stroke="{INK}" '
                          f'stroke-width="2"/>')
        else:
            rrect(self.x, self.y, w, h, self.fill)
        put_text(cx, cy - text_h(self.lines) / 2, self.lines)


class Br:
    """Decision diamond with labelled children (each a Seq)."""

    def __init__(self, question, *children):
        self.d = N(question, 'diamond')
        self.children = [(lab, c if isinstance(c, Seq) else Seq(c)) for lab, c in children]
        n = len(self.children)
        cws = [(c.left, c.right) for _, c in self.children]
        half = self.d.w / 2 + 60
        if n == 1:
            self.offs = [0]
        elif n == 2:
            lo = max(cws[0][1] + GAPX / 2, half)
            ro = max(cws[1][0] + GAPX / 2, half)
            self.offs = [-lo, ro]
        else:
            lo = max(cws[1][0] + cws[0][1] + GAPX, half)
            ro = max(cws[1][1] + cws[2][0] + GAPX, half)
            self.offs = [-lo, 0, ro]
        self.left = max([self.d.w / 2] + [-o + c[0] for o, c in zip(self.offs, cws)])
        self.right = max([self.d.w / 2] + [o + c[1] for o, c in zip(self.offs, cws)])
        self.H = self.d.h + BR_GAP + max(c.H for _, c in self.children)

    def place(self, cx, y):
        self.d.place(cx, y)
        for o, (_, c) in zip(self.offs, self.children):
            c.place(cx + o, y + self.d.h + BR_GAP)

    def first(self):
        return self.d

    def exits(self):
        return [e for _, c in self.children for e in c.exits()]

    def nodes(self):
        return [self.d] + [n for _, c in self.children for n in c.nodes()]

    def edges(self):
        d = self.d
        n = len(self.children)
        for i, (lab, c) in enumerate(self.children):
            f = c.first()
            if n == 1 or (n == 3 and i == 1):
                arrow([(d.cx, d.y + d.h), (f.cx, f.y)], lab)
            else:
                vx = d.x if self.offs[i] < 0 else d.x + d.w
                arrow([(vx, d.cy), (f.cx, d.cy), (f.cx, f.y)], lab, seg=0)
            c.edges()


class Seq:
    def __init__(self, *items):
        self.items = list(items)
        self.left = max(i.left for i in self.items)
        self.right = max(i.right for i in self.items)
        self.H = sum(i.H for i in self.items) + VGAP * (len(self.items) - 1)

    def place(self, cx, y):
        for it in self.items:
            it.place(cx, y)
            y += it.H + VGAP

    def first(self):
        return self.items[0].first()

    def exits(self):
        return self.items[-1].exits()

    def nodes(self):
        return [n for it in self.items for n in it.nodes()]

    def last(self):
        return self.items[-1]

    def edges(self):
        for a, b in zip(self.items, self.items[1:]):
            nxt = b.first()
            for e in a.exits():
                ex, ey = e.cx, e.y + e.h
                if abs(ex - nxt.cx) < 1:
                    arrow([(ex, ey), (nxt.cx, nxt.y)])
                else:
                    my = nxt.y - 40
                    arrow([(ex, ey), (ex, my), (nxt.cx, my), (nxt.cx, nxt.y)])
        for it in self.items:
            it.edges()


