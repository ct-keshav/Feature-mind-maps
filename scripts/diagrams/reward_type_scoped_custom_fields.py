"""UC57 diagram: E2E column per request + relational model.
Run: python3 scripts/diagrams/reward_type_scoped_custom_fields.py [out.svg]
"""
import os

exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mindmap_svg.py')).read())
OUT = OUT or os.path.join(ROOT, 'features', 'RewardTypeScopedCustomFields', 'diagram.svg')


MIN_HALF = 340


class Par:
    """Parallel sub-flows side by side (e.g. Node fans out to two BE APIs)."""

    def __init__(self, *children):
        self.children = [(lab, c if isinstance(c, Seq) else Seq(c)) for lab, c in children]
        for _, c in self.children:
            c.left = max(c.left, MIN_HALF)
            c.right = max(c.right, MIN_HALF)
        widths = [c.left + c.right for _, c in self.children]
        total = sum(widths) + GAPX * 2 * (len(widths) - 1)
        self.left = self.right = total / 2
        self.H = max(c.H for _, c in self.children)

    def place(self, cx, y):
        cur = cx - self.left
        for _, c in self.children:
            c.place(cur + c.left, y)
            cur += c.left + c.right + GAPX * 2

    def firsts(self):
        return [(lab, c.first()) for lab, c in self.children]

    def first(self):
        return self.children[0][1].first()

    def exits(self):
        return [e for _, c in self.children for e in c.exits()]

    def nodes(self):
        return [n for _, c in self.children for n in c.nodes()]

    def edges(self):
        for _, c in self.children:
            c.edges()


B = lambda t, **k: N(t, **k)
D = lambda q, *c: Br(q, *c)
E = lambda t: N(t, 'ellipse', terminal=True, wrapw=40)


def spec_check(save_text):
    return Seq(
        D('Any SPECIFIC CF / RC key sent',
          ('false', B('Skip MAP query', wrapw=20)),
          ('true', Seq(B('One MAP lookup per request\n(all SPECIFIC CF + RC keys,\nall languages, de-duplicated)\n(FIELD_TYPE, FIELD_ID) IN ids\nAND REDEMPTION_TYPE = T', wrapw=34),
                       D('All SPECIFIC ids returned',
                         ('false', Seq(D('Out-of-scope key is an RC entry with isEnabled = false',
                                         ('true', B('Drop entry\nno error', wrapw=20)),
                                         ('false', E('Return 3038\n"Field/s (x) not applicable\nfor redemption type T"'))))),
                         ('true', B('In scope', wrapw=20)))))),
        B(save_text, wrapw=40),
    )


# ------------------------------------------------------------------ request columns: (label, ui, node, be, db links)
COLS = []

# 1. CF / RC CREATE
COLS.append(dict(
    label='CF / RC CREATE',
    ui=Seq(
        B('Create Custom Field / Rich Content drawer\n\nDrawer order:\nName -> Scope -> Reward types -> Data type\n-> Mandatory -> Default value', wrapw=48),
        D('scope === REWARD (RC always)',
          ('false', B('Reward-type section hidden.\nPayload omits both attributes.', wrapw=34)),
          ('true', Seq(D('Reward types radio (default ALL)',
                         ('ALL', B('1. Mandatory switch enabled.\n2. Mandatory ON -> default must be\nDEFINED else disable save CTA.\n'
                                   '3. Payload: redemptionTypeScope = ALL', wrapw=38)),
                         ('SPECIFIC', B('1. Type multi-select (14 options).\nCoupon -> INTOUCH_REWARD + VOUCHER;\nVENDOR_INTOUCH_REWARD hidden.\n'
                                        '2. Mandatory OFF + disabled.\n3. No type -> disable save CTA.\n'
                                        '4. Payload: SPECIFIC +\nuniq(expand(selected))', wrapw=40)))))),
        B('Click "Save" -> send save call to node', wrapw=50)),
    down='POST',
    node=Seq(
        B('POST /settings/custom-fields (CF)\nPOST /settings/custom-fields/rich-content (RC)\n\nNew Fields:\n'
          '1. redemptionTypeScope -> "ALL" | "SPECIFIC"\n2. applicableRedemptionTypes -> String[]', wrapw=50),
        D('Joi valid',
          ('false', E('Return 400\nJoi validation message')),
          ('true', B('Controller -> Service\npasses both attributes to BE', wrapw=34)))),
    be=Seq(
        B('POST /v1/brand/customfield\nPOST /v1/brand/richContentMeta\n\nnull scope -> ALL; de-dup list;\nnames -> ordinals', wrapw=40),
        D('Valid: V1, V2, V5, V6, V7, V12',
          ('false', E('Return error\nCF: 3032-3040 / 3021 (HTTP 200)\nRC: HTTP 400')),
          ('true', B('@JdbcTransactional\nINSERT field row\n(REDEMPTION_TYPE_SCOPE)', wrapw=30))),
        D('redemptionTypeScope',
          ('SPECIFIC', B('INSERT one MAP row\nper type (ordinal)', wrapw=26)),
          ('ALL', B('No MAP rows', wrapw=20))),
        B('Returns RO: scope + list\n-> node -> UI', wrapw=34)),
    db=[('WRITE', 'rewards_utf8_db', 'TBL_CUSTOM_FIELDS | TBL_RICH_CONTENT_META'), ('WRITE', 'rewards_utf8_db', 'REF_FIELD_REDEMPTION_TYPE_MAPPING')],
))

# 2. CF / RC UPDATE
COLS.append(dict(
    label='CF / RC UPDATE',
    ui=Seq(
        B('Edit Custom Field / Rich Content drawer\n\n1. Load saved redemptionTypeScope +\napplicableRedemptionTypes.\n2. Radio locked (no ALL <-> SPECIFIC).', wrapw=44),
        D('redemptionTypeScope',
          ('ALL', B('1. Mandatory switch enabled.\n2. Mandatory ON -> default must be\nDEFINED else disable save CTA.', wrapw=38)),
          ('SPECIFIC', B('1. Saved types locked; new types\naddable; append-only note.\n2. One coupon type stored -> Coupon\nlocked; only that type sent back.\n'
                         '3. Mandatory OFF + disabled.\n4. Payload: uniq([...saved,\n...expand(newlySelected)])', wrapw=40))),
        B('Click "Save" -> send save call to node', wrapw=50)),
    down='PUT',
    node=Seq(
        B('PUT /settings/custom-fields/:customFieldId (CF)\nPUT /settings/custom-fields/rich-content/\n:richContentId (RC)\n\n'
          'Undefined attributes omitted ->\nstored values kept', wrapw=50),
        D('Joi valid',
          ('false', E('Return 400\nJoi validation message')),
          ('true', B('Controller -> Service\npasses attributes to BE', wrapw=34)))),
    be=Seq(
        B('PUT /v1/brand/customfield/{id}\nPUT /v1/brand/richContentMeta/{id}', wrapw=40),
        B('Load stored field row + MAP rows\n\nFinal = request ?? stored\nnew types = request - stored', wrapw=36),
        D('Valid: V1-V7, V12',
          ('false', E('Return error\nV3 scope change, V4 type\nremoved, V7 SPECIFIC +\nmandatory, ...')),
          ('true', B('UPDATE field row\n(today\'s SQL;\nREDEMPTION_TYPE_SCOPE\nnever written)', wrapw=26))),
        D('New types present',
          ('true', B('INSERT MAP rows\nON DUPLICATE KEY\nUPDATE ID = ID', wrapw=22)),
          ('false', B('No MAP write', wrapw=20))),
        B('Returns RO: final scope +\nfull list -> node -> UI', wrapw=34)),
    db=[('READ / WRITE', 'rewards_utf8_db', 'TBL_CUSTOM_FIELDS | TBL_RICH_CONTENT_META'), ('READ / WRITE', 'rewards_utf8_db', 'REF_FIELD_REDEMPTION_TYPE_MAPPING')],
))

# 3. SETTINGS LISTING (GET)
be_cf_get = Seq(
    D('Valid filter (V8)',
      ('false', E('Return 3036\nInvalid redemptionType filter')),
      ('true', B('Q1 (existing)\nactive CFs [AND SCOPE]', wrapw=26))),
    D('Any SPECIFIC fields',
      ('true', B('Q2: MAP rows\nWHERE FIELD_ID IN\n(:specificFieldIds)', wrapw=22)),
      ('false', B('Skip Q2\nlists = []', wrapw=16))),
    B('Group by FIELD_ID\nredemptionType set -> keep\nREWARD fields that are ALL\nor overlap. Sort unchanged.', wrapw=30))
be_rc_get = Seq(
    D('Valid filter (V8)',
      ('false', E('Return 400\nInvalid redemptionType filter')),
      ('true', B('Page query\norg [, isActive] AND\n(SCOPE = \'ALL\' OR EXISTS\nMAP row type IN (...))\nCOUNT(*) same WHERE', wrapw=28))),
    B('MAP rows WHERE FIELD_ID IN\n(:specificRcIdsOnPage)', wrapw=30),
    B('Returns page + lists\n+ pagingDto', wrapw=26))
COLS.append(dict(
    label='SETTINGS LISTING (GET)',
    ui=Seq(
        B('Custom Fields Listing\n\nFetch on mount and on every\nscope / reward type filter change', wrapw=40),
        D('Scope filter is ISSUE_REWARD or CATALOGUE_PROMOTION',
          ('true', B('Reward type filter\ndisabled + cleared (V8)', wrapw=26)),
          ('false', B('Reward type filter enabled\nCoupon -> INTOUCH_REWARD,\nVOUCHER', wrapw=30))),
        B('GET unified-cf-rc?scope=&redemptionType=\n(only set filters are sent)\n\nOn response: only search\nstays client-side', wrapw=44)),
    down='GET',
    node=Seq(
        B('GET /settings/custom-fields/unified-cf-rc\n\nNew Fields:\n1. redemptionType -> String (comma list)\n\nExisting: scope, status, page, size', wrapw=46),
        D('scope sent and not REWARD',
          ('true', B('CF GET only\n(RC is REWARD-only)', wrapw=24)),
          ('false', B('CF GET + RC GET', wrapw=24))),
        B('getAllCustomFieldsAndRichContent\nmerges CF + RC lists -> UI', wrapw=36)),
    be=Par(('GET /v1/brand/customfield ?scope&redemptionType', be_cf_get),
           ('GET /v1/brand/richContentMeta ?redemptionType', be_rc_get)),
    db=[[('READ', 'rewards_utf8_db', 'TBL_CUSTOM_FIELDS'), ('READ', 'rewards_utf8_db', 'REF_FIELD_REDEMPTION_TYPE_MAPPING')],
        [('READ', 'rewards_utf8_db', 'TBL_RICH_CONTENT_META'), ('READ', 'rewards_utf8_db', 'REF_FIELD_REDEMPTION_TYPE_MAPPING')]],
))

# 4. REWARD CREATE / DUPLICATE
COLS.append(dict(
    label='REWARD CREATE / DUPLICATE',
    ui=Seq(
        B('Create / Duplicate Reward\n\n1. Load REWARD CF + RC definitions\n(unified-cf-rc).\n2. T = getRedemptionType(type, issuedBy).\n'
          '3. Render only fields where\napplies(field, T).', wrapw=44),
        D('Type / Issued-by changed',
          ('true', Seq(D('Out-of-scope field has a value',
                         ('true', B('Existing type-change modal\nOK -> remove those CF / RC keys\nfrom all languages (saved + draft)\n'
                                    'Cancel -> revert type and Issued-by', wrapw=38)),
                         ('false', B('Re-render fields\nsilently', wrapw=20))))),
          ('false', B('Render fields\nfor current T', wrapw=20))),
        B('Click "Save" -> send save call to node', wrapw=50)),
    down='POST',
    node=Seq(B('POST /v1/reward/create\n\nNo change: body passes through to BE', wrapw=44)),
    be=Seq(
        B('POST /v1/reward/create\n\nT = request redemptionType\nMerge root customFields into default\nlanguage; existing 3014 check', wrapw=40),
        spec_check('Create as today\nCF value rows + Mongo richContent\n-> node -> UI')),
    db=[('READ', 'rewards_utf8_db', 'REF_FIELD_REDEMPTION_TYPE_MAPPING'), ('WRITE', 'rewards_utf8_db', 'TBL_CUSTOM_FIELD_MAPPING (CF values)'), ('WRITE', 'mongo', 'richContent (RC values)')],
))

# 5. REWARD EDIT
COLS.append(dict(
    label='REWARD EDIT',
    ui=Seq(
        B('Edit Reward\n\n1. Reward-type select + Coupon Issued-by\nradio disabled with tooltip (D6).\n'
          '2. Fields rendered for the stored type.', wrapw=44),
        B('Click "Save" -> send save call to node', wrapw=50)),
    down='PUT',
    node=Seq(B('PUT /v1/reward/{id}/brand/{brandId}\n\nNo change: body passes through to BE', wrapw=44)),
    be=Seq(
        B('PUT /v1/reward/{id}/brand/{brandId}\nPUT /v1/reward/{rewardIdentifier}\n(integrations call BE directly)', wrapw=40),
        D('redemptionType != stored',
          ('true', E('Return 400 (V11)\n"Redemption type cannot\nbe changed"')),
          ('false', B('T = stored type\nmerge root customFields;\n3014 check', wrapw=28))),
        spec_check('Update as today\nCF value rows + Mongo richContent\n-> node -> UI')),
    db=[('READ', 'rewards_utf8_db', 'REF_FIELD_REDEMPTION_TYPE_MAPPING'), ('WRITE', 'rewards_utf8_db', 'TBL_CUSTOM_FIELD_MAPPING (CF values)'), ('WRITE', 'mongo', 'richContent (RC values)')],
))

# ------------------------------------------------------------------ column geometry
COL_GAP = 220
for c in COLS:
    segs = [c['ui'], c['node'], c['be']]
    c['left'] = max(s.left for s in segs)
    c['right'] = max([s.right for s in segs] + [MIN_HALF])
    c['left'] = max(c['left'], MIN_HALF)

PAD = 90
inner_w = sum(c['left'] + c['right'] for c in COLS) + COL_GAP * (len(COLS) - 1)
BAND_W = inner_w + 2 * PAD
HEADER_H = 80
TRUNK = 60 + 26 * 2


def band_seg_top(top):
    return top + 60 + HEADER_H + TRUNK + 70


BAR_H, BAR_GAP = 3 * 20 * LH + 22, 14


def stack_h(n):
    return n * BAR_H + (n - 1) * BAR_GAP


def col_stacks(c):
    return c['db'] if isinstance(c['db'][0], list) else [c['db']]


MAX_STACK = max(stack_h(len(st)) for c in COLS for st in col_stacks(c))


# ------------------------------------------------------------------ top: title, notes, aliasing
X0, TOP = 80, 80


alias_lines = [
    'Aliasing', '',
    'CF -> Custom field (TBL_CUSTOM_FIELDS). RC -> Rich content field (TBL_RICH_CONTENT_META)',
    'T -> the reward\'s redemptionType (create: from request; update: stored)',
    'ALL / SPECIFIC -> redemptionTypeScope. ALL also covers types added later',
    'MAP -> REF_FIELD_REDEMPTION_TYPE_MAPPING: one row per SPECIFIC field x type; REDEMPTION_TYPE = enum ordinal',
    'applies(field, T) -> field is ALL, or MAP has (ORG_ID, FIELD_TYPE, FIELD_ID, T)',
    'Coupon (UI) -> INTOUCH_REWARD + VOUCHER. VENDOR_INTOUCH_REWARD is API only',
    'DEFINED -> should not be undefined, null, empty or blank',
]
valid_lines = [
    'Validations', '',
    'V1 3037 attributes only on REWARD-scope CF        V2 3034 invalid type name',
    'V3 3039 scope cannot change        V4 3035 stored types cannot be removed',
    'V5 3032 SPECIFIC needs a type        V6 3033 ALL cannot carry a list',
    'V7 3040 SPECIFIC cannot be mandatory        V8 3036 bad redemptionType filter',
    'V9 / V10 3038 field not applicable for T        V11 400 type cannot change',
    'V12 3021 / 400 blank default on a mandatory field',
    'CF errors: HTTP 200 (MarvelException). RC errors: HTTP 400',
]
ay = TOP + 210
aw, ah = text_w(alias_lines, 22) + 40, text_h(alias_lines, 22) + 30
vw, vh = text_w(valid_lines, 22) + 40, text_h(valid_lines, 22) + 30
rrect(X0, ay, aw, ah, ALIAS_FILL, stroke=ALIAS_STROKE, r=16, layer=bg)
put_text(X0 + 14, ay + 14, alias_lines, 22, anchor='start', layer=bg)
rrect(X0 + aw + 80, ay, vw, vh, ALIAS_FILL, stroke=ALIAS_STROKE, r=16, layer=bg)
put_text(X0 + aw + 94, ay + 14, valid_lines, 22, anchor='start', layer=bg)

# ------------------------------------------------------------------ bands
BANDS = [
    ('ui', 'Rewards Catalog UI ({webHost}/rewards-catalog/ui)', '#2f9e44', '#b2f2bb'),
    ('node', 'Incentives Node REST APIs ({serviceHost}/incentives/api/v1/rewards/)', '#1971c2', '#a5d8ff'),
    ('be', 'sol-rewards-core REST APIs ({serviceHost}/rewards/core/v1)  +  rewards_utf8_db / mongo', '#f08c00', '#ffd8a8'),
]
BAND_GAP = 300
y = ay + max(ah, vh) + 180
band_geo = {}
col_cx = []
cur = X0 + PAD
for c in COLS:
    col_cx.append(cur + c['left'])
    cur += c['left'] + c['right'] + COL_GAP

for key, title, stroke, fill in BANDS:
    seg_top = band_seg_top(y)
    segs_h = max(c[key].H for c in COLS)
    h = (seg_top - y) + segs_h + 110
    if key == 'be':
        h += 170 + MAX_STACK + 40
    band_geo[key] = (X0, y, BAND_W, h, seg_top)
    rrect(X0, y, BAND_W, h, 'none', stroke=stroke, sw=2, r=24, layer=bg)
    hx, hy = X0 + 60, y + 60
    rrect(hx, hy, BAND_W - 120, HEADER_H, fill, r=16, layer=bg)
    put_text(X0 + BAND_W / 2, hy + HEADER_H / 2 - 36 * LH / 2, [title], 36, layer=bg)
    tx, ty = X0 + BAND_W / 2, hy + HEADER_H
    branches = []
    for i, c in enumerate(COLS):
        seg = c[key]
        seg.place(col_cx[i], seg_top)
        firsts = seg.firsts() if isinstance(seg, Par) else [(c['label'], seg.first())]
        branches += [(lab, f) for lab, f in firsts]
    for side in (-1, 1):
        group = [b for b in branches if (b[1].cx - tx) * side > 1]
        group.sort(key=lambda b: -abs(b[1].cx - tx))
        for rank, (lab, f) in enumerate(group):
            by = ty + 40 + rank * 30
            arrow([(tx, ty), (tx, by), (f.cx, by), (f.cx, f.y)], lab, seg=1)
    for lab, f in branches:
        if abs(f.cx - tx) <= 1:
            arrow([(tx, ty), (f.cx, f.y)], lab)
    for c in COLS:
        c[key].edges()
        for n in c[key].nodes():
            n.draw()
    y += h + BAND_GAP

# ------------------------------------------------------------------ Fetch/Save pairs per column between bands
for upper, lower in (('ui', 'node'), ('node', 'be')):
    _, uy, _, uh, _ = band_geo[upper]
    _, ly, _, _, _ = band_geo[lower]
    for i, c in enumerate(COLS):
        x = col_cx[i] - 90
        call = c['down'] if upper == 'ui' else ('GET' if c['down'] == 'GET' else c['down'])
        arrow([(x, uy + uh), (x, ly)], f'Fetch/Save\n({call})', tail_bar=True)
        arrow([(x + 180, ly), (x + 180, uy + uh)], 'Success/Failure', tail_bar=True)

# ------------------------------------------------------------------ per-request DB stacks


def last_node(x):
    while not isinstance(x, N):
        x = x.items[-1]
    return x


_, be_y, _, be_h, be_seg_top = band_geo['be']
segs_bottom = be_seg_top + max(c['be'].H for c in COLS)
stack_top = segs_bottom + 170
for c in COLS:
    seg = c['be']
    srcs = [last_node(ch) for _, ch in seg.children] if isinstance(seg, Par) else [last_node(seg)]
    for src, stack in zip(srcs, col_stacks(c)):
        lines_all = [[f'DB  ({op})', f'{db} ->', table] for op, db, table in stack]
        bw = max(text_w(l, 20) for l in lines_all) + 60
        ops = []
        for op, _, _ in stack:
            if op not in ops:
                ops.append(op)
        arrow([(src.cx, src.y + src.h), (src.cx, stack_top)], ' + '.join(ops))
        yy = stack_top
        for lines in lines_all:
            rrect(src.cx - bw / 2, yy, bw, BAR_H, DB_FILL, r=14)
            put_text(src.cx, yy + 11, lines, 20)
            yy += BAR_H + BAR_GAP

# ------------------------------------------------------------------ relational model band
ER_TOP = y
ER_STROKE, ER_HEAD = '#f59f00', '#fff3bf'


class TBox:
    def __init__(self, title, cols, fill=DB_FILL):
        self.title, self.cols, self.fill = title, cols, fill
        self.w = max(line_w(title, 24), text_w(cols, 20)) + 60
        self.h = 24 * LH + 14 + text_h(cols, 20) + 40

    def at(self, cx, y):
        self.x, self.y = cx - self.w / 2, y
        return self

    @property
    def cx(self):
        return self.x + self.w / 2

    @property
    def cy(self):
        return self.y + self.h / 2

    def draw(self):
        rrect(self.x, self.y, self.w, self.h, self.fill, r=14)
        put_text(self.cx, self.y + 16, [self.title], 24)
        ly = self.y + 16 + 24 * LH + 8
        shapes.append(f'<path d="M{self.x:.1f} {ly:.1f} L{self.x + self.w:.1f} {ly:.1f}" fill="none" stroke="{INK}" stroke-width="1.5"/>')
        put_text(self.x + 24, ly + 10, self.cols, 20, anchor='start')


T_CF = TBox('TBL_CUSTOM_FIELDS', ['ID, ORG_ID  (PK)', 'NAME, SCOPE, DATA_TYPE', 'IS_MANDATORY, DEFAULT_VALUE, IS_ACTIVE',
                                   '+ REDEMPTION_TYPE_SCOPE  (new)', '   enum(ALL, SPECIFIC) DEFAULT ALL'])
T_RC = TBox('TBL_RICH_CONTENT_META', ['ID, ORG_ID  (PK)', 'NAME, SCOPE (REWARD)', 'IS_MANDATORY, IS_ACTIVE',
                                      '+ REDEMPTION_TYPE_SCOPE  (new)', '   enum(ALL, SPECIFIC) DEFAULT ALL'])
T_MAP = TBox('REF_FIELD_REDEMPTION_TYPE_MAPPING  (new)', ['ID, ORG_ID  (PK)', 'FIELD_TYPE  enum(CUSTOM_FIELD, RICH_CONTENT)', 'FIELD_ID',
                                                         'REDEMPTION_TYPE  int (enum ordinal)', 'CREATED_*, LAST_UPDATED_*',
                                                         'UNIQUE (ORG_ID, FIELD_TYPE, FIELD_ID,', '        REDEMPTION_TYPE)',
                                                         'Insert-only; rows only for SPECIFIC'], fill='#a5d8ff')
T_TYPES = TBox('TBL_REWARD_REDEMPTION_TYPES  (seed)', ['ID (1-16), NAME', 'IDENTIFIER (0-15) = enum ordinal'])
T_REWARD = TBox('TBL_REWARD', ['ID, ORG_ID  (PK)', 'REDEMPTION_TYPE  int (enum ordinal)', '... (unchanged)'])
T_CFM = TBox('TBL_CUSTOM_FIELD_MAPPING  (CF values)', ['ID, ORG_ID  (PK)', 'CUSTOM_FIELD_ID, SCOPE, ENTITY_ID', 'LANGUAGE_CODE, CUSTOM_FIELD_VALUE', '(unchanged)'])
T_MONGO = TBox('mongo -> richContent  (RC values)', ['orgId, richContentId', 'entityId, languageCode', 'content, isDefault', '(unchanged)'])

ER_GAP_X, ER_GAP_Y = 760, 260
col_l = max(T_CF.w, T_CFM.w)
col_c = max(T_MAP.w, T_TYPES.w, T_REWARD.w)
col_r = max(T_RC.w, T_MONGO.w)
er_w = col_l + col_c + col_r + 2 * ER_GAP_X
ex0 = X0 + (BAND_W - er_w) / 2
cx_l, cx_c, cx_r = ex0 + col_l / 2, ex0 + col_l + ER_GAP_X + col_c / 2, ex0 + col_l + ER_GAP_X + col_c + ER_GAP_X + col_r / 2
r1 = band_seg_top(ER_TOP) - 40
row1_h = max(T_CF.h, T_MAP.h, T_RC.h)
T_CF.at(cx_l, r1 + (row1_h - T_CF.h) / 2)
T_MAP.at(cx_c, r1)
T_RC.at(cx_r, r1 + (row1_h - T_RC.h) / 2)
r2 = r1 + row1_h + ER_GAP_Y
row2_h = max(T_CFM.h, T_TYPES.h, T_MONGO.h)
T_CFM.at(cx_l, r2)
T_TYPES.at(cx_c, r2 + (row2_h - T_TYPES.h) / 2)
T_MONGO.at(cx_r, r2)
r3 = r2 + row2_h + ER_GAP_Y
T_REWARD.at(cx_c, r3)
for t in (T_CF, T_RC, T_MAP, T_TYPES, T_REWARD, T_CFM, T_MONGO):
    t.draw()

# relationships (parent -> child), routed on the grid so no two lines cross
arrow([(T_CF.x + T_CF.w, T_CF.cy), (T_MAP.x, T_CF.cy)],
      "ORG_ID + FIELD_TYPE = 'CUSTOM_FIELD'\n+ FIELD_ID = ID\n1 : 0..N  (SPECIFIC only)")
arrow([(T_RC.x, T_RC.cy), (T_MAP.x + T_MAP.w, T_RC.cy)],
      "ORG_ID + FIELD_TYPE = 'RICH_CONTENT'\n+ FIELD_ID = ID\n1 : 0..N  (SPECIFIC only)")
arrow([(T_TYPES.cx, T_TYPES.y), (T_MAP.cx, T_MAP.y + T_MAP.h)], 'IDENTIFIER = REDEMPTION_TYPE\n(ordinal, not ID)   1 : 0..N')
arrow([(T_TYPES.cx, T_TYPES.y + T_TYPES.h), (T_REWARD.cx, T_REWARD.y)], 'IDENTIFIER = REDEMPTION_TYPE\n1 : 0..N')
arrow([(T_CF.cx, T_CF.y + T_CF.h), (T_CFM.cx, T_CFM.y)], 'ORG_ID + CUSTOM_FIELD_ID = ID\n1 : 0..N')
arrow([(T_RC.cx, T_RC.y + T_RC.h), (T_MONGO.cx, T_MONGO.y)], 'orgId + richContentId = ID\n1 : 0..N')
arrow([(T_REWARD.x, T_REWARD.cy + 20), (T_CFM.cx, T_REWARD.cy + 20), (T_CFM.cx, T_CFM.y + T_CFM.h)],
      "ORG_ID + ENTITY_ID = ID\nSCOPE = 'REWARD'   1 : 0..N", seg=0)
arrow([(T_REWARD.x + T_REWARD.w, T_REWARD.cy + 20), (T_MONGO.cx, T_REWARD.cy + 20), (T_MONGO.cx, T_MONGO.y + T_MONGO.h)],
      'orgId + entityId = ID\n1 : 0..N', seg=0)
xa = T_TYPES.x + T_TYPES.w + 340
ya = T_REWARD.y + 30
ma = T_MAP.y + T_MAP.h + 70
arrow([(T_REWARD.x + T_REWARD.w, ya), (xa, ya), (xa, ma), (T_MAP.x + T_MAP.w - 60, ma), (T_MAP.x + T_MAP.w - 60, T_MAP.y + T_MAP.h)],
      'applies(field, T): TBL_REWARD.REDEMPTION_TYPE\n= MAP.REDEMPTION_TYPE  (V9 / V10, filters)', seg=1, dash='10 8')

# interaction matrix
mt = r3 + T_REWARD.h + 220
put_text(X0 + BAND_W / 2, mt, ['How each request uses the tables'], 28)
mt += 28 * LH + 30
HDR = ['Request', 'TBL_CUSTOM_FIELDS /\nTBL_RICH_CONTENT_META', 'REF_FIELD_REDEMPTION_\nTYPE_MAPPING',
       'TBL_REWARD', 'TBL_CUSTOM_FIELD_MAPPING /\nmongo richContent']
ROWS = [
    ['CF / RC CREATE', 'INSERT row with\nREDEMPTION_TYPE_SCOPE', 'INSERT one row per type\n(SPECIFIC only), same transaction', '-', '-'],
    ['CF / RC UPDATE', 'SELECT stored row; UPDATE\n(scope never written)', 'SELECT stored types; INSERT new\ntypes (ON DUPLICATE KEY no-op)', '-', '-'],
    ['SETTINGS LISTING (GET)', 'SELECT active CFs [scope];\nRC page query + COUNT(*)', 'SELECT FIELD_ID IN (SPECIFIC ids);\nRC: EXISTS type IN (...)', '-', '-'],
    ['REWARD CREATE / DUPLICATE', 'SELECT metas for sent keys\n(existing 3014 check)', 'One SELECT for all SPECIFIC\nCF + RC ids AND REDEMPTION_TYPE = T', 'INSERT (REDEMPTION_TYPE\n= ordinal)', 'INSERT CF values /\nRC Mongo docs'],
    ['REWARD EDIT', 'SELECT metas for sent keys\n(existing 3014 check)', 'Same single lookup,\nT = stored type', 'SELECT stored type (V11);\nUPDATE', 'UPDATE CF values /\nRC Mongo docs'],
    ['REWARD GETs (unchanged)', 'Read; defaults injected only\nfor mandatory (= ALL) fields', 'Not read', 'Read', 'Read'],
]
cells = [HDR] + ROWS
colw = []
for ci in range(len(HDR)):
    colw.append(max(text_w(r[ci].split('\n'), 20) for r in cells) + 50)
tw_total = sum(colw)
tx0 = X0 + (BAND_W - tw_total) / 2
yy = mt
for ri, r in enumerate(cells):
    rh = max(text_h(c.split('\n'), 20) for c in r) + 30
    xx = tx0
    for ci, c in enumerate(r):
        fill = ER_HEAD if ri == 0 else ('#fff9db' if ci == 0 else WHITE)
        shapes.append(f'<path d="M{xx:.1f} {yy:.1f} h{colw[ci]:.1f} v{rh:.1f} h{-colw[ci]:.1f} Z" fill="{fill}" '
                      f'stroke="{INK}" stroke-width="1.5"/>')
        lines = c.split('\n')
        put_text(xx + colw[ci] / 2, yy + (rh - text_h(lines, 20)) / 2, lines, 20)
        xx += colw[ci]
    yy += rh
er_bottom = yy + 110
er_h = er_bottom - ER_TOP
rrect(X0, ER_TOP, BAND_W, er_h, 'none', stroke=ER_STROKE, sw=2, r=24, layer=bg)
rrect(X0 + 60, ER_TOP + 60, BAND_W - 120, HEADER_H, ER_HEAD, r=16, layer=bg)
put_text(X0 + BAND_W / 2, ER_TOP + 60 + HEADER_H / 2 - 36 * LH / 2,
         ['Relational model: rewards_utf8_db + mongo (no FKs; joins on ORG_ID + ID)'], 36, layer=bg)

be_bottom = band_geo['be'][1] + band_geo['be'][3]
cxm = X0 + BAND_W / 2
arrow([(cxm - 170, be_bottom), (cxm - 170, ER_TOP)], 'Writes (JDBC,\n@JdbcTransactional)', tail_bar=True)
arrow([(cxm + 170, ER_TOP), (cxm + 170, be_bottom)], 'Reads (JPA)', tail_bar=True)
y = er_bottom + BAND_GAP

# ------------------------------------------------------------------ title + output
W = X0 + BAND_W + 80
H = y - BAND_GAP + 120
put_text(W / 2, TOP, ['Reward Type Scoped Custom Fields (UC57): E2E flow per request'], 40)

font_css = re.findall(r'@font-face\s*\{[^}]*\}', open(PM_SVG).read())[0]
svg = [f'<svg version="1.1" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {H:.0f}" '
       f'width="{W * 2:.0f}" height="{H * 2:.0f}">',
       f'<defs><style class="style-fonts">{font_css}</style></defs>',
       f'<rect x="0" y="0" width="{W:.0f}" height="{H:.0f}" fill="#ffffff"/>']
svg += bg + shapes + arrows + texts
svg.append('</svg>')
open(OUT, 'w').write('\n'.join(svg))
print(f'wrote {OUT}: {W:.0f} x {H:.0f}')
