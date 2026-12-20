#!/usr/bin/env python3
"""Render a Salesforce-style diagram spec (JSON) to SVG, draw.io, PNG, JPG and PDF.

Usage:
    python3 render.py spec.json [--out DIR] [--formats svg,drawio,png,jpg,pdf] [--scale 2]

Only the Python standard library is needed for SVG and draw.io. PNG, JPG and PDF
are produced with a headless Chrome/Chromium/Edge (set CHROME=/path/to/browser
if it is not found automatically). See references/spec-format.md for the spec.
"""
import argparse, base64, html, json, math, os, re, shutil, subprocess, sys, tempfile

# ---------------------------------------------------------------- palette
FONT = "'Salesforce Sans', 'Segoe UI', 'Helvetica Neue', Arial, sans-serif"
INK = "#181818"          # body text
TITLE_INK = "#032D60"    # header title / description
GREY_90 = "#E5E5E5"      # separators, footer band, header band
GREY_50 = "#747474"      # muted borders
EXTERNAL_FILL = "#D8DDE6"  # default fill for non-Salesforce systems
ICON_COLORS = {
    "navy": "#032D60", "blue": "#0176D3", "purple": "#5A1BA9", "violet": "#3E3E7A",
    "teal": "#0B827C", "green": "#2E844A", "orange": "#DD7A01", "red": "#BA0517",
    "magenta": "#9C0E5D", "grey": "#5C5C5C", "dark": "#1A1B41",
}
CLOUD = {  # ERD cloud colour schemes: border/text, fill
    "default": ("#0B5CAB", "#EAF5FE"), "sales": ("#1D6B63", "#D3F5F0"),
    "service": ("#A8456A", "#F8DDE6"), "platform": ("#3E3E7A", "#E0E1F2"),
    "industries": ("#7A4A8C", "#F0E8F3"), "marketing": ("#B65C00", "#FDEBD6"),
    "commerce": ("#2E6B2E", "#E3F3E3"),
}
DASH = {"solid": None, "dashed": "10 6", "dotted": "2 5"}

GAP, PAD = 24, 20


def color(c, default=ICON_COLORS["navy"]):
    if not c:
        return default
    return ICON_COLORS.get(c, c)


def esc(s):
    return html.escape(str(s), quote=True)


def text_w(s, fs, bold=False):
    return len(str(s)) * fs * (0.58 if bold else 0.53)


def wrap(s, fs, width, bold=False):
    words, lines, cur = str(s).split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if cur and text_w(t, fs, bold) > width:
            lines.append(cur)
            cur = w
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines or [""]


# ---------------------------------------------------------------- scene model
class Scene:
    """Collects primitives once, then serialises them to SVG and draw.io."""

    def __init__(self):
        self.prims = []      # dicts with kind=rect/text/line/circle/path
        self.cells = []      # draw.io cells
        self.nid = 2

    def new_id(self):
        self.nid += 1
        return f"c{self.nid}"

    def add(self, **p):
        self.prims.append(p)


def node_sizes(n):
    """Compute w/h for a node (recursively), positioning auto-flowed children."""
    t = n.get("type", "card")
    if t == "entity":
        return size_entity(n)
    if t == "timeline":
        return size_timeline(n)
    if t == "text":
        fs = n.get("fontSize", 16)
        n.setdefault("w", max(text_w(l, fs, n.get("bold")) for l in str(n["text"]).split("\n")) + 4)
        n.setdefault("h", fs * 1.35 * len(str(n["text"]).split("\n")))
        return
    if t == "icon":
        n.setdefault("w", n.get("size", 48)); n.setdefault("h", n.get("size", 48))
        return
    size_card(n)


def card_layout(n):
    """Return the vertical metrics of a card/container's own chrome."""
    w = n["w"]
    has_icon = bool(n.get("icon"))
    tx = 92 if has_icon else 20
    tfs = n.get("titleSize", 20 if n.get("type") == "container" or n.get("attributes") or has_icon else 18)
    title_lines = wrap(n.get("title", ""), tfs, w - tx - 16, True) if n.get("title") else []
    top = 22
    title_h = len(title_lines) * tfs * 1.25
    if has_icon:
        title_h = max(title_h, 40)
        top = 30
    sep_y = top + title_h + 8 if title_lines else 0
    afs = n.get("attributeSize", 15)
    attrs = n.get("attributes", [])
    attr_x = tx
    attr_lines = []
    for a in attrs:
        attr_lines += wrap(a, afs, (n.get("attributesWidth") or (w - attr_x - 16)) - 0)
    attr_y = sep_y + 26 if attrs else sep_y
    attr_h = len(attr_lines) * afs * 1.45
    return dict(tx=tx, tfs=tfs, title_lines=title_lines, top=top, sep_y=sep_y, afs=afs,
                attr_lines=attr_lines, attr_y=attr_y, attr_h=attr_h, attr_x=attr_x)


def size_card(n):
    kids = n.get("children", [])
    for k in kids:
        node_sizes(k)
    n.setdefault("w", 300 if not kids else 0)
    layout = n.get("layout", "row")
    side_attrs = kids and n.get("attributes") and layout == "row"
    if kids and not n["w"]:
        # width from children
        if layout == "row":
            inner = sum(k["w"] for k in kids) + GAP * (len(kids) - 1)
            if side_attrs:
                inner += n.get("attributesWidth", 240) + GAP
            n["w"] = inner + 2 * PAD
        elif layout == "column":
            n["w"] = max(k["w"] for k in kids) + 2 * PAD
        else:  # grid
            cols = n.get("cols", 3)
            cw = max(k["w"] for k in kids)
            n["w"] = cols * cw + (cols - 1) * GAP + 2 * PAD
    if side_attrs:
        n.setdefault("attributesWidth", 240)
    m = card_layout(n)
    base = (m["sep_y"] or m["top"]) + 12
    if not side_attrs and m["attr_lines"]:
        base = m["attr_y"] + m["attr_h"]
    content_top = base + (8 if kids else 0)
    # place children
    if kids:
        x0 = PAD + ((n["attributesWidth"] + GAP) if side_attrs else 0)
        if side_attrs:
            content_top = (m["sep_y"] or m["top"]) + 20
        if layout == "row":
            x = x0
            hmax = max(k["h"] for k in kids)
            for k in kids:
                if n.get("equalHeights", True) and k.get("type", "card") in ("card", "container"):
                    k["h"] = hmax
                k.setdefault("x", x); k.setdefault("y", content_top)
                x += k["w"] + GAP
            kids_bottom = content_top + hmax
            if side_attrs:
                kids_bottom = max(kids_bottom, m["attr_y"] + m["attr_h"])
        elif layout == "column":
            y = content_top
            wmax = max(k["w"] for k in kids)
            for k in kids:
                if k.get("type", "card") in ("card", "container"):
                    k["w"] = max(k["w"], wmax)
                k.setdefault("x", x0); k.setdefault("y", y)
                y += k["h"] + GAP
            kids_bottom = y - GAP
        else:
            cols = n.get("cols", 3)
            cw = max(k["w"] for k in kids)
            rh = max(k["h"] for k in kids)
            for i, k in enumerate(kids):
                k["w"] = cw
                k["h"] = rh
                k.setdefault("x", x0 + (i % cols) * (cw + GAP))
                k.setdefault("y", content_top + (i // cols) * (rh + GAP))
            rows = math.ceil(len(kids) / cols)
            kids_bottom = content_top + rows * rh + (rows - 1) * GAP
        if n["w"] < max(k["x"] + k["w"] for k in kids) + PAD:
            n["w"] = max(k["x"] + k["w"] for k in kids) + PAD
        body_bottom = kids_bottom + PAD
    else:
        body_bottom = base + 14
    if n.get("footer") or n.get("footerIcons"):
        body_bottom += 6
    n["_footer_y"] = body_bottom
    if n.get("footer"):
        body_bottom += 38
    if n.get("footerIcons"):
        body_bottom += 56
    auto_h = body_bottom + (6 if n.get("footerIcons") else 16 if n.get("footer") else 0)
    if "h" in n and n["h"] > auto_h:
        # stretch: keep footer docked to the bottom
        extra = n["h"] - auto_h
        n["_footer_y"] += extra
    else:
        n["h"] = auto_h
    n["_m"] = card_layout(n)


def size_entity(n):
    fs = 16
    w = n.get("w", 240)
    lines = 1 + (1 if n.get("apiName") else 0)
    title_lines = wrap(n.get("title", ""), fs + 2, w - 28, True)
    n["_title_lines"] = title_lines
    h = 18 + len(title_lines) * 22 + (20 if n.get("apiName") else 0) + 10 + len(n.get("attributes", [])) * 20 + 14
    kids = n.get("children", [])  # subtypes
    y = h
    for k in kids:
        k["type"] = "entity"
        k.setdefault("w", w - 36)
        size_entity(k)
        k.setdefault("x", 18); k.setdefault("y", y)
        y += k["h"] + 14
    if kids:
        h = y + 4
    n["w"] = w
    n["h"] = max(n.get("h", 0), h)


def size_timeline(n):
    periods, lanes = n["periods"], n["lanes"]
    lane_w = n.get("laneHeaderWidth", 150)
    pw = n.get("periodWidth", 300)
    head_h = 64
    item_h = n.get("itemHeight", 0)
    for it in n.get("items", []):
        probe = dict(type="card", title=it.get("title"), attributes=it.get("attributes", []),
                     footerIcons=it.get("footerIcons"), icon=it.get("icon"),
                     w=(it["end"] - it["start"]) * pw - 20)
        size_card(probe)
        item_h = max(item_h, probe["h"])
    rows_per_lane = {}
    for it in n.get("items", []):
        lane = it["lane"]
        rows = rows_per_lane.setdefault(lane, [])
        s, e = it["start"], it["end"]
        for r, occupied in enumerate(rows):
            if all(e <= a or s >= b for a, b in occupied):
                occupied.append((s, e)); it["_row"] = r; break
        else:
            rows.append([(s, e)]); it["_row"] = len(rows) - 1
    lane_heights = {}
    for ln in lanes:
        r = len(rows_per_lane.get(ln, [])) or 1
        lane_heights[ln] = r * (item_h + 20) + 20
    n["_geom"] = dict(lane_w=lane_w, pw=pw, head_h=head_h, item_h=item_h, lane_heights=lane_heights)
    n["w"] = lane_w + pw * len(periods)
    n["h"] = head_h + sum(lane_heights.values())


# ---------------------------------------------------------------- drawing
def icon_prims(sc, cx, cy, r, icon, parent_cell=None):
    if isinstance(icon, str):
        icon = {"label": icon}
    fill = color(icon.get("color"))
    sc.add(kind="circle", cx=cx, cy=cy, r=r, fill=fill, stroke="none")
    lab = icon.get("label", "")
    if lab:
        fs = r * (0.9 if len(lab) <= 2 else 0.62)
        sc.add(kind="text", x=cx, y=cy + fs * 0.35, text=lab, fs=fs, fill="#FFFFFF", bold=True, anchor="middle")


def draw_card(sc, n, ax, ay, dio_parent):
    w, h, m = n["w"], n["h"], n["_m"]
    fill = n.get("fill") or (EXTERNAL_FILL if n.get("external") else "#FFFFFF")
    border = n.get("border", "solid")
    sw = n.get("strokeWidth", 3 if n.get("type") != "container" else 3)
    stroke = "none" if border == "none" else color(n.get("stroke"), "#000000")
    sc.add(kind="rect", x=ax, y=ay, w=w, h=h, rx=18, fill=fill, stroke="none")
    cid = sc.new_id()
    n["_cell"] = cid
    n["_abs"] = (ax, ay)
    style = (f"rounded=1;arcSize=8;absoluteArcSize=1;whiteSpace=wrap;html=1;container=1;collapsible=0;"
             f"fillColor={fill};strokeColor={'none' if stroke == 'none' else stroke};strokeWidth={sw};"
             f"{'dashed=1;dashPattern=' + DASH[border].replace(' ', ' ') + ';' if DASH.get(border) else ''}"
             f"verticalAlign=top;align=left;spacingLeft={m['tx']};spacingTop={m['top'] - 8};fontFamily=Helvetica;fontColor={INK};")
    label = ""
    if m["title_lines"]:
        label += f"<b style='font-size:{m['tfs']}px'>{esc(' '.join(m['title_lines']))}</b>"
    sc.cells.append(dict(id=cid, parent=dio_parent, vertex=True, value=label, style=style,
                         geo=(ax, ay, w, h), abs=True))
    # icon
    if n.get("icon"):
        icon_prims(sc, ax + 50, ay + 50, 32, n["icon"])
        add_dio_icon(sc, cid, ax, ay, ax + 18, ay + 18, 64, n["icon"])
    # title
    ty = ay + m["top"] + m["tfs"]
    if n.get("icon"):
        ty = ay + 50 + m["tfs"] * 0.35 - (len(m["title_lines"]) - 1) * m["tfs"] * 0.62
    for i, line in enumerate(m["title_lines"]):
        sc.add(kind="text", x=ax + m["tx"], y=ty + i * m["tfs"] * 1.25, text=line, fs=m["tfs"], fill=INK, bold=True)
    if m["sep_y"]:
        sy = ay + m["sep_y"]
        sc.add(kind="line", x1=ax + m["tx"], y1=sy, x2=ax + w - 2, y2=sy, stroke=GREY_90, sw=2)
        sc.cells.append(dict(id=sc.new_id(), parent=cid, vertex=True, value="",
                             style=f"line;strokeWidth=2;strokeColor={GREY_90};html=1;",
                             geo=(ax + m["tx"], sy - 2, w - m["tx"] - 2, 4), abs=True))
    # attributes
    if m["attr_lines"]:
        y = ay + m["attr_y"]
        for line in m["attr_lines"]:
            sc.add(kind="text", x=ax + m["attr_x"], y=y, text=line, fs=m["afs"], fill=INK)
            y += m["afs"] * 1.45
        aw = n.get("attributesWidth") or (w - m["attr_x"] - 16)
        sc.cells.append(dict(id=sc.new_id(), parent=cid, vertex=True,
                             value="<br>".join(esc(a) for a in n["attributes"]),
                             style=f"text;html=1;align=left;verticalAlign=top;whiteSpace=wrap;fontSize={m['afs']};fontColor={INK};spacing=0;",
                             geo=(ax + m["attr_x"], ay + m["attr_y"] - m["afs"], aw, m["attr_h"] + 4), abs=True))
    # footer
    fy = ay + n["_footer_y"]
    if n.get("footer"):
        sc.add(kind="rect", x=ax + sw / 2, y=fy, w=w - sw, h=38, rx=0, fill=GREY_90, stroke="none")
        sc.add(kind="text", x=ax + w / 2, y=fy + 25, text=n["footer"], fs=15, fill=INK, anchor="middle")
        sc.cells.append(dict(id=sc.new_id(), parent=cid, vertex=True, value=esc(n["footer"]),
                             style=f"rounded=0;html=1;fillColor={GREY_90};strokeColor=none;fontSize=15;fontColor={INK};",
                             geo=(ax + sw / 2, fy, w - sw, 38), abs=True))
        fy += 38
    if n.get("footerIcons"):
        icons = n["footerIcons"]
        step = 50
        x0 = ax + w / 2 - (len(icons) - 1) * step / 2
        for i, ic in enumerate(icons):
            icon_prims(sc, x0 + i * step, fy + 30, 20, ic)
            add_dio_icon(sc, cid, ax, ay, x0 + i * step - 20, fy + 10, 40, ic)
    # border last so the footer band never covers the rounded corners
    sc.add(kind="rect", x=ax, y=ay, w=w, h=h, rx=18, fill="none", stroke=stroke, sw=sw, dash=DASH.get(border))
    # children
    for k in n.get("children", []):
        draw_node(sc, k, ax + k["x"], ay + k["y"], cid)


def add_dio_icon(sc, parent, pax, pay, x, y, size, icon):
    if isinstance(icon, str):
        icon = {"label": icon}
    fill = color(icon.get("color"))
    lab = icon.get("label", "")
    fs = int(size * (0.42 if len(lab) <= 2 else 0.3))
    sc.cells.append(dict(id=sc.new_id(), parent=parent, vertex=True, value=esc(lab),
                         style=f"ellipse;html=1;fillColor={fill};strokeColor=none;fontColor=#FFFFFF;fontStyle=1;fontSize={fs};",
                         geo=(x, y, size, size), abs=True))


def draw_entity(sc, n, ax, ay, dio_parent):
    cloud = n.get("cloud", "default")
    ink, tint = CLOUD.get(cloud, CLOUD["default"])
    variant = n.get("variant", "cloud")
    fill, stroke, tcol, dash = tint, ink, ink, None
    if variant == "related":
        fill, stroke, tcol = "#FFFFFF", "#000000", "#000000"
    elif variant == "extended":
        fill, stroke, tcol = "#F3F3F3", "#000000", "#000000"
    elif variant == "external":
        stroke = "none"
    elif variant == "recordtype":
        dash = "10 6"
    elif variant == "conceptual":
        dash = "2 5"
    w, h = n["w"], n["h"]
    sc.add(kind="rect", x=ax, y=ay, w=w, h=h, rx=14, fill=fill, stroke=stroke, sw=3, dash=dash)
    cid = sc.new_id(); n["_cell"] = cid; n["_abs"] = (ax, ay)
    y = ay + 30
    parts = []
    for line in n["_title_lines"]:
        sc.add(kind="text", x=ax + 14, y=y, text=line, fs=18, fill=tcol, bold=True)
        y += 22
    parts.append(f"<b style='font-size:18px'>{esc(n.get('title', ''))}</b>")
    if n.get("apiName"):
        sc.add(kind="text", x=ax + 14, y=y - 2, text=n["apiName"], fs=15, fill=tcol, bold=True, italic=True)
        parts.append(f"<b><i>{esc(n['apiName'])}</i></b>")
        y += 20
    y += 10
    attrs = n.get("attributes", [])
    for a in attrs:
        sc.add(kind="text", x=ax + 14, y=y, text=a, fs=15, fill=tcol)
        y += 20
    if attrs:
        parts.append("<br>" + "<br>".join(esc(a) for a in attrs))
    style = (f"rounded=1;arcSize=8;absoluteArcSize=1;html=1;whiteSpace=wrap;container=1;collapsible=0;"
             f"verticalAlign=top;align=left;spacingLeft=12;spacingTop=4;fillColor={fill};"
             f"strokeColor={stroke};strokeWidth=3;fontColor={tcol};"
             + (f"dashed=1;dashPattern={'10 6' if variant == 'recordtype' else '2 5'};" if dash else ""))
    sc.cells.append(dict(id=cid, parent=dio_parent, vertex=True, value="<br>".join(parts), style=style,
                         geo=(ax, ay, w, h), abs=True))
    for k in n.get("children", []):
        k.setdefault("cloud", cloud)
        draw_entity(sc, k, ax + k["x"], ay + k["y"], cid)


def draw_timeline(sc, n, ax, ay, dio_parent):
    g = n["_geom"]
    periods, lanes = n["periods"], n["lanes"]
    total_h = n["h"]
    cid = sc.new_id(); n["_cell"] = cid; n["_abs"] = (ax, ay)
    sc.cells.append(dict(id=cid, parent=dio_parent, vertex=True, value="",
                         style="rounded=0;html=1;fillColor=none;strokeColor=#C9C9C9;container=1;collapsible=0;",
                         geo=(ax, ay, n["w"], total_h), abs=True))
    for i, p in enumerate(periods):
        x = ax + g["lane_w"] + i * g["pw"]
        shade = "#F3F5F7" if i % 2 else "#FFFFFF"
        sc.add(kind="rect", x=x, y=ay, w=g["pw"], h=total_h, rx=0, fill=shade, stroke="#C9C9C9", sw=1)
        sc.add(kind="text", x=x + g["pw"] / 2, y=ay + 40, text=p, fs=18, fill=INK, bold=True, anchor="middle")
        sc.cells.append(dict(id=sc.new_id(), parent=cid, vertex=True, value=f"<b>{esc(p)}</b>",
                             style=f"rounded=0;html=1;fillColor={shade};strokeColor=#C9C9C9;verticalAlign=top;spacingTop=16;fontSize=18;fontColor={INK};",
                             geo=(x, ay, g["pw"], total_h), abs=True))
    y = ay + g["head_h"]
    lane_top = {}
    for ln in lanes:
        lh = g["lane_heights"][ln]
        lane_top[ln] = y
        sc.add(kind="line", x1=ax, y1=y, x2=ax + n["w"], y2=y, stroke="#C9C9C9", sw=1)
        sc.add(kind="text", x=ax + g["lane_w"] / 2, y=y + lh / 2 + 6, text=ln, fs=18, fill="#444444", bold=True, anchor="middle")
        sc.cells.append(dict(id=sc.new_id(), parent=cid, vertex=True, value=f"<b>{esc(ln)}</b>",
                             style="rounded=0;html=1;fillColor=none;strokeColor=#C9C9C9;fontSize=18;fontColor=#444444;",
                             geo=(ax, y, n["w"], lh), abs=True))
        y += lh
    for it in n.get("items", []):
        x = ax + g["lane_w"] + it["start"] * g["pw"] + 10
        wv = (it["end"] - it["start"]) * g["pw"] - 20
        yv = lane_top[it["lane"]] + 20 + it["_row"] * (g["item_h"] + 20)
        card = dict(type="card", title=it.get("title"), attributes=it.get("attributes", []),
                    footerIcons=it.get("footerIcons"), icon=it.get("icon"), fill=it.get("fill"),
                    w=wv, h=g["item_h"], id=it.get("id"))
        size_card(card)
        card["h"] = max(card["h"], g["item_h"])
        size_card(card)
        draw_card(sc, card, x, yv, cid)
        if it.get("id"):
            sc.index[it["id"]] = card


def draw_text(sc, n, ax, ay, dio_parent):
    fs = n.get("fontSize", 16)
    lines = str(n["text"]).split("\n")
    anchor = n.get("align", "start")
    tx = ax + (n["w"] / 2 if anchor == "middle" else 0)
    for i, line in enumerate(lines):
        sc.add(kind="text", x=tx, y=ay + fs + i * fs * 1.35, text=line, fs=fs, fill=color(n.get("color"), INK),
               bold=n.get("bold"), anchor=anchor)
    cid = sc.new_id(); n["_cell"] = cid; n["_abs"] = (ax, ay)
    sc.cells.append(dict(id=cid, parent=dio_parent, vertex=True, value="<br>".join(esc(l) for l in lines),
                         style=f"text;html=1;align={'center' if anchor == 'middle' else 'left'};verticalAlign=top;fontSize={fs};"
                               f"fontColor={color(n.get('color'), INK)};{'fontStyle=1;' if n.get('bold') else ''}",
                         geo=(ax, ay, n["w"], n["h"]), abs=True))


def draw_node(sc, n, ax, ay, dio_parent="1"):
    t = n.get("type", "card")
    if t == "entity":
        draw_entity(sc, n, ax, ay, dio_parent)
    elif t == "timeline":
        draw_timeline(sc, n, ax, ay, dio_parent)
    elif t == "text":
        draw_text(sc, n, ax, ay, dio_parent)
    elif t == "icon":
        icon_prims(sc, ax + n["w"] / 2, ay + n["h"] / 2, n["w"] / 2, n)
        cid = sc.new_id(); n["_cell"] = cid; n["_abs"] = (ax, ay)
        add_dio_icon(sc, dio_parent, 0, 0, ax, ay, n["w"], n)
        sc.cells[-1]["id"] = cid
    else:
        draw_card(sc, n, ax, ay, dio_parent)
    if n.get("id"):
        sc.index[n["id"]] = n


# ---------------------------------------------------------------- header + key
def key_item_w(it):
    return 46 + text_w(it.get("text", ""), 15) + 24


def draw_header(sc, spec, W):
    title, desc = spec.get("title", "Untitled diagram"), spec.get("description", "")
    key = spec.get("key", [])
    left_w = max(W * 0.45, 520)
    desc_lines = wrap(desc, 17, left_w - 110)
    title_lines = wrap(title, 34, left_w - 90)
    key_w = W - left_w - 60
    cols = max(1, min(4, int(key_w // max([key_item_w(k) for k in key] + [180]))))
    key_rows = math.ceil(len(key) / cols) if key else 0
    hh = max(220, 110 + len(title_lines) * 42 + len(desc_lines) * 24 + (40 if spec.get("logo") else 0), 70 + key_rows * 52 + 40)
    sc.add(kind="rect", x=0, y=0, w=W, h=hh, rx=0, fill=GREY_90, stroke="none")
    sc.add(kind="path", d=f"M0 0 H{left_w - 60} C{left_w + 40} {hh * 0.3} {left_w + 40} {hh * 0.7} {left_w - 60} {hh} H0 Z",
           fill="#FFFFFF", stroke="none")
    y = 56
    if spec.get("logo"):
        lw = text_w(spec["logo"], 15) + 40
        sc.add(kind="rect", x=40, y=24, w=lw, h=34, rx=0, fill="#E3E3E3", stroke="none")
        sc.add(kind="text", x=40 + lw / 2, y=47, text=spec["logo"], fs=15, fill=INK, anchor="middle")
        y += 40
    for i, line in enumerate(title_lines):
        sc.add(kind="text", x=40, y=y + 22 + i * 42, text=line, fs=34, fill=TITLE_INK)
    dy = y + 66 + (len(title_lines) - 1) * 42
    for i, line in enumerate(desc_lines):
        sc.add(kind="text", x=40, y=dy + i * 24, text=line, fs=17, fill=TITLE_INK)
    # draw.io header cells
    sc.cells.append(dict(id=sc.new_id(), parent="1", vertex=True, value="",
                         style=f"rounded=0;html=1;fillColor={GREY_90};strokeColor=none;", geo=(0, 0, W, hh), abs=True))
    sc.cells.append(dict(id=sc.new_id(), parent="1", vertex=True, value="",
                         style="shape=delay;html=1;fillColor=#FFFFFF;strokeColor=none;",
                         geo=(0, 0, left_w + 20, hh), abs=True))
    sc.cells.append(dict(id=sc.new_id(), parent="1", vertex=True,
                         value=f"<font style='font-size:34px'>{esc(title)}</font><br><br><font style='font-size:17px'>{esc(desc)}</font>",
                         style=f"text;html=1;whiteSpace=wrap;align=left;verticalAlign=top;fontColor={TITLE_INK};",
                         geo=(40, y - 10, left_w - 110, hh - y), abs=True))
    if key:
        kx, ky = left_w + 60, 30
        kw, kh = W - kx - 30, hh - 60
        sc.add(kind="rect", x=kx, y=ky, w=kw, h=kh, rx=14, fill="#FFFFFF", stroke="none")
        kid = sc.new_id()
        sc.cells.append(dict(id=kid, parent="1", vertex=True, value="",
                             style="rounded=1;arcSize=6;absoluteArcSize=1;html=1;fillColor=#FFFFFF;strokeColor=none;container=1;collapsible=0;",
                             geo=(kx, ky, kw, kh), abs=True))
        cw = kw / cols
        for i, it in enumerate(key):
            cx = kx + 20 + (i % cols) * cw
            cy = ky + 38 + (i // cols) * 52
            draw_key_item(sc, it, cx, cy, kid)
    return hh


def draw_key_item(sc, it, x, y, parent):
    txt = it.get("text", "")
    if "icon" in it:
        icon_prims(sc, x + 18, y, 18, it["icon"])
        add_dio_icon(sc, parent, 0, 0, x, y - 18, 36, it["icon"])
    elif "line" in it:
        st = it.get("line", "solid")
        sc.add(kind="line", x1=x - 4, y1=y, x2=x + 40, y2=y, stroke="#000000", sw=2, dash=DASH.get(st),
               end=it.get("arrow", "none") in ("end", "both"), start=it.get("arrow", "none") in ("start", "both"))
        sc.cells.append(dict(id=sc.new_id(), parent=parent, edge=True, value="",
                             style=edge_style(dict(style=st, arrow=it.get("arrow", "none"))),
                             src_pt=(x, y), dst_pt=(x + 36, y)))
    elif "swatch" in it:
        s = it["swatch"] if isinstance(it["swatch"], dict) else {"fill": it["swatch"]}
        sc.add(kind="rect", x=x, y=y - 13, w=36, h=26, rx=6, fill=s.get("fill", "#FFFFFF"),
               stroke=s.get("stroke", "#000000"), sw=2, dash=DASH.get(s.get("border", "solid")))
        sc.cells.append(dict(id=sc.new_id(), parent=parent, vertex=True, value="",
                             style=f"rounded=1;html=1;fillColor={s.get('fill', '#FFFFFF')};strokeColor={s.get('stroke', '#000000')};strokeWidth=2;"
                                   + ("dashed=1;" if s.get("border") in ("dashed", "dotted") else ""),
                             geo=(x, y - 13, 36, 26), abs=True))
    elif "step" in it:
        pill(sc, x + 18, y, str(it["step"]), circle=True)
    sc.add(kind="text", x=x + 46, y=y + 5, text=txt, fs=15, fill=TITLE_INK)
    sc.cells.append(dict(id=sc.new_id(), parent=parent, vertex=True, value=esc(txt),
                         style=f"text;html=1;align=left;verticalAlign=middle;fontSize=15;fontColor={TITLE_INK};",
                         geo=(x + 44, y - 14, text_w(txt, 15) + 20, 28), abs=True))


# ---------------------------------------------------------------- connectors
def side_point(n, side, frac):
    ax, ay = n["_abs"]
    w, h = n["w"], n["h"]
    return {"left": (ax, ay + h * frac), "right": (ax + w, ay + h * frac),
            "top": (ax + w * frac, ay), "bottom": (ax + w * frac, ay + h)}[side]


def choose_sides(a, b):
    ax, ay = a["_abs"]; bx, by = b["_abs"]
    acx, acy = ax + a["w"] / 2, ay + a["h"] / 2
    bcx, bcy = bx + b["w"] / 2, by + b["h"] / 2
    if bx >= ax + a["w"] - 1:
        return "right", "left"
    if bx + b["w"] <= ax + 1:
        return "left", "right"
    return ("bottom", "top") if bcy > acy else ("top", "bottom")


CHANNELS = []  # (orientation, coordinate, lo, hi) of elbow segments already placed


def free_channel(orient, c, lo, hi, lo_lim, hi_lim):
    """Shift an elbow's middle segment sideways until it no longer overlaps another one."""
    for k in range(0, 12):
        for cand in ([c] if k == 0 else [c + 18 * k, c - 18 * k]):
            if not (lo_lim + 10 < cand < hi_lim - 10):
                continue
            if all(not (o == orient and abs(cc - cand) < 14 and min(h2, hi) - max(l2, lo) > -6)
                   for o, cc, l2, h2 in CHANNELS):
                CHANNELS.append((orient, cand, lo, hi))
                return cand
    CHANNELS.append((orient, c, lo, hi))
    return c


def route(p1, s1, p2, s2):
    (x1, y1), (x2, y2) = p1, p2
    horiz = lambda s: s in ("left", "right")
    if horiz(s1) and horiz(s2):
        if abs(y1 - y2) < 1:
            return [p1, p2]
        mx = free_channel("v", (x1 + x2) / 2, min(y1, y2), max(y1, y2), min(x1, x2), max(x1, x2))
        return [p1, (mx, y1), (mx, y2), p2]
    if not horiz(s1) and not horiz(s2):
        if abs(x1 - x2) < 1:
            return [p1, p2]
        my = free_channel("h", (y1 + y2) / 2, min(x1, x2), max(x1, x2), min(y1, y2), max(y1, y2))
        return [p1, (x1, my), (x2, my), p2]
    if horiz(s1):
        return [p1, (x2, y1), p2]
    return [p1, (x1, y2), p2]


def pill(sc, cx, cy, label, circle=False, dashed=False, step=None):
    fs = 14
    if circle:
        sc.add(kind="circle", cx=cx, cy=cy, r=14, fill="#FFFFFF", stroke="#000000", sw=2)
        sc.add(kind="text", x=cx, y=cy + 5, text=label, fs=15, fill=INK, bold=True, anchor="middle")
        return
    lines = str(label).split("\n")
    lead = 30 if step is not None else 0
    w = max(text_w(l, fs, True) for l in lines) + 30 + lead
    h = max(len(lines) * fs * 1.3 + 12, 30)
    sc.add(kind="rect", x=cx - w / 2, y=cy - h / 2, w=w, h=h, rx=h / 2 if len(lines) == 1 else 18,
           fill="#FFFFFF", stroke="#000000", sw=2, dash="6 4" if dashed else None)
    if step is not None:
        pill(sc, cx - w / 2 + 15, cy, str(step), circle=True)
    tx = cx + lead / 2
    for i, l in enumerate(lines):
        sc.add(kind="text", x=tx, y=cy - h / 2 + 6 + fs + i * fs * 1.3 - 2, text=l, fs=fs, fill=INK, bold=True, anchor="middle")


ER_DIO = {"many": "ERmany", "zero_or_many": "ERzeroToMany", "one": "ERone", "one_and_only_one": "ERmandOne",
          "zero_or_one": "ERzeroToOne", "parent": "diamondThin", "one_or_many": "ERoneToMany"}


def edge_style(c):
    st = c.get("style", "solid")
    arrow = c.get("arrow", "end")
    s = ("edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;html=1;strokeWidth=2;"
         f"strokeColor={color(c.get('color'), '#000000')};fontSize=14;fontStyle=1;labelBackgroundColor=#FFFFFF;"
         "labelBorderColor=#000000;spacing=6;")
    if DASH.get(st):
        s += f"dashed=1;dashPattern={DASH[st]};"
    if c.get("fromEnd") or c.get("toEnd"):
        fe, te = c.get("fromEnd"), c.get("toEnd")
        s += f"startArrow={ER_DIO.get(fe, 'none')};endArrow={ER_DIO.get(te, 'none')};startFill=0;endFill=0;startSize=14;endSize=14;"
    else:
        s += f"startArrow={'block' if arrow in ('start', 'both') else 'none'};endArrow={'block' if arrow in ('end', 'both') else 'none'};startFill=1;endFill=1;"
    return s


def er_marker(sc, pt, prev, kind, stroke):
    """Draw a crow's-foot style end marker at pt, with prev the next point along the line."""
    (x, y), (px, py) = pt, prev
    L = math.hypot(px - x, py - y) or 1
    ux, uy = (px - x) / L, (py - y) / L   # unit vector pointing away from the entity
    vx, vy = -uy, ux                      # perpendicular
    at = lambda d: (x + ux * d, y + uy * d)
    def bar(d):
        cx, cy = at(d)
        sc.add(kind="line", x1=cx + vx * 9, y1=cy + vy * 9, x2=cx - vx * 9, y2=cy - vy * 9, stroke=stroke, sw=2)
    def ring(d):
        cx, cy = at(d)
        sc.add(kind="circle", cx=cx, cy=cy, r=6, fill="#FFFFFF", stroke=stroke, sw=2)
    def crow():
        cx, cy = at(16)
        for k in (-1, 0, 1):
            sc.add(kind="line", x1=cx, y1=cy, x2=x + vx * 10 * k, y2=y + vy * 10 * k, stroke=stroke, sw=2)
    if kind == "many":
        crow()
    elif kind == "zero_or_many":
        crow(); ring(24)
    elif kind == "one_or_many":
        crow(); bar(22)
    elif kind == "one":
        bar(12)
    elif kind == "one_and_only_one":
        bar(10); bar(17)
    elif kind == "zero_or_one":
        bar(10); ring(22)
    elif kind == "parent":
        a, b, c = at(9), at(18), (x, y)
        sc.add(kind="path", d=f"M{c[0]} {c[1]} L{a[0] + vx * 6} {a[1] + vy * 6} L{b[0]} {b[1]} L{a[0] - vx * 6} {a[1] - vy * 6} Z",
               fill="#FFFFFF", stroke=stroke, sw=2)


def draw_connectors(sc, conns):
    # spread several connectors that share a side of the same node
    usage = {}
    plans = []
    for c in conns:
        a, b = sc.index.get(c["from"]), sc.index.get(c["to"])
        if a is None or b is None:
            sys.exit(f"connector refers to unknown id: {c['from']} -> {c['to']}")
        s1, s2 = choose_sides(a, b)
        s1, s2 = c.get("fromSide", s1), c.get("toSide", s2)
        plans.append((c, a, b, s1, s2))
        usage.setdefault((c["from"], s1), []).append(len(plans) - 1)
        usage.setdefault((c["to"], s2), []).append(len(plans) - 1)
    frac = {}
    for (nid, side), idxs in usage.items():
        k = len(idxs)
        for j, i in enumerate(idxs):
            frac[(i, nid, side)] = (j + 1) / (k + 1)
    for i, (c, a, b, s1, s2) in enumerate(plans):
        if c["from"] == c["to"]:
            draw_self_loop(sc, c, a)
            continue
        p1 = side_point(a, s1, c.get("fromOffset", frac[(i, c["from"], s1)]))
        p2 = side_point(b, s2, c.get("toOffset", frac[(i, c["to"], s2)]))
        # straighten when the shared span allows it
        if s1 in ("left", "right") and s2 in ("left", "right") and "fromOffset" not in c and "toOffset" not in c:
            lo = max(a["_abs"][1], b["_abs"][1]) + 16; hi = min(a["_abs"][1] + a["h"], b["_abs"][1] + b["h"]) - 16
            if lo < hi and not (lo <= p1[1] <= hi and abs(p1[1] - p2[1]) < 1):
                y = min(max((p1[1] + p2[1]) / 2, lo), hi)
                p1, p2 = (p1[0], y), (p2[0], y)
        if s1 in ("top", "bottom") and s2 in ("top", "bottom") and "fromOffset" not in c and "toOffset" not in c:
            lo = max(a["_abs"][0], b["_abs"][0]) + 16; hi = min(a["_abs"][0] + a["w"], b["_abs"][0] + b["w"]) - 16
            if lo < hi:
                x = min(max((p1[0] + p2[0]) / 2, lo), hi)
                p1, p2 = (x, p1[1]), (x, p2[1])
        pts = route(p1, s1, p2, s2)
        st = c.get("style", "solid")
        stroke = color(c.get("color"), "#000000")
        er = c.get("fromEnd") or c.get("toEnd")
        arrow = c.get("arrow", "end")
        sc.add(kind="poly", pts=pts, stroke=stroke, sw=2, dash=DASH.get(st),
               end=(not er) and arrow in ("end", "both"), start=(not er) and arrow in ("start", "both"))
        if er:
            if c.get("fromEnd"):
                er_marker(sc, pts[0], pts[1], c["fromEnd"], stroke)
            if c.get("toEnd"):
                er_marker(sc, pts[-1], pts[-2], c["toEnd"], stroke)
            for key, (pt, nxt) in (("fromLabel", (pts[0], pts[1])), ("toLabel", (pts[-1], pts[-2]))):
                if c.get(key):
                    dx, dy = nxt[0] - pt[0], nxt[1] - pt[1]
                    L = math.hypot(dx, dy) or 1
                    lx, ly = pt[0] + dx / L * 40, pt[1] + dy / L * 40
                    off = (0, -10) if abs(dx) > abs(dy) else (10, 0)
                    sc.add(kind="text", x=lx + off[0], y=ly + off[1], text=c[key], fs=13, fill=INK, italic=True,
                           anchor="middle" if abs(dx) > abs(dy) else "start")
        # pill / step label on the longest segment
        if c.get("label") or c.get("step") is not None:
            segs = list(zip(pts, pts[1:]))
            (sx, sy), (ex, ey) = max(segs, key=lambda s: math.hypot(s[1][0] - s[0][0], s[1][1] - s[0][1]))
            mx, my = (sx + ex) / 2, (sy + ey) / 2
            if c.get("step") is not None and c.get("label"):
                pill(sc, mx, my, c["label"], dashed=st != "solid", step=c["step"])
            elif c.get("step") is not None:
                pill(sc, mx, my, str(c["step"]), circle=True)
            else:
                pill(sc, mx, my, c["label"], dashed=st != "solid")
        # draw.io edge
        label = c.get("label", "")
        if c.get("step") is not None:
            label = f"{c['step']}" + (f". {label}" if label else "")
        cell = dict(id=sc.new_id(), parent="1", edge=True, value=esc(label).replace("\n", "<br>"),
                    style=edge_style(c) + exit_entry(s1, s2, c, frac[(i, c["from"], s1)], frac[(i, c["to"], s2)]),
                    source=a["_cell"], target=b["_cell"])
        if er:
            cell["value"] = ""
            for key, pos in (("fromLabel", -0.7), ("toLabel", 0.7)):
                if c.get(key):
                    sc.cells.append(dict(id=sc.new_id(), parent=cell["id"], vertex=True, connectable=False,
                                         value=esc(c[key]), style="edgeLabel;html=1;fontStyle=2;fontSize=13;labelBackgroundColor=none;labelBorderColor=none;",
                                         rel=pos))
        sc.cells.insert(len(sc.cells), cell)
        # move ER labels after the edge so their parent exists
        if er:
            lbls = [x for x in sc.cells if x.get("parent") == cell["id"]]
            for x in lbls:
                sc.cells.remove(x)
            sc.cells.extend(lbls)


def exit_entry(s1, s2, c, f1, f2):
    pos = {"left": (0, None), "right": (1, None), "top": (None, 0), "bottom": (None, 1)}
    def spec(prefix, side, f):
        x, y = pos[side]
        x = f if x is None else x
        y = f if y is None else y
        return f"{prefix}X={x:.3f};{prefix}Y={y:.3f};{prefix}Dx=0;{prefix}Dy=0;"
    return spec("exit", s1, c.get("fromOffset", f1)) + spec("entry", s2, c.get("toOffset", f2))


def draw_self_loop(sc, c, n):
    ax, ay = n["_abs"]
    x1, y1 = ax + n["w"] - 70, ay            # leaves the top edge
    x2, y2 = ax + n["w"], ay + 60            # returns on the right edge
    d = f"M{x1} {y1} L{x1} {y1 - 50} L{x2 + 50} {y1 - 50} L{x2 + 50} {y2} L{x2} {y2}"
    stroke = color(c.get("color"), "#000000")
    sc.add(kind="path", d=d, fill="none", stroke=stroke, sw=2)
    if c.get("fromEnd"):
        er_marker(sc, (x1, y1), (x1, y1 - 40), c["fromEnd"], stroke)
    if c.get("toEnd"):
        er_marker(sc, (x2, y2), (x2 + 40, y2), c["toEnd"], stroke)
    if c.get("label"):
        sc.add(kind="text", x=x2 + 58, y=y1 - 20, text=c["label"], fs=13, fill=INK, italic=True)
    sc.cells.append(dict(id=sc.new_id(), parent="1", edge=True, value=esc(c.get("label", "")),
                         style=edge_style(c) + f"exitX={(n['w'] - 70) / n['w']:.3f};exitY=0;entryX=1;entryY={60 / n['h']:.3f};",
                         source=n["_cell"], target=n["_cell"]))


# ---------------------------------------------------------------- serialisers
def to_svg(sc, W, H):
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{H:.0f}" viewBox="0 0 {W:.0f} {H:.0f}" '
           f'font-family="{esc(FONT)}" role="img">',
           "<defs>"
           '<marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="13" markerHeight="13" markerUnits="userSpaceOnUse" orient="auto-start-reverse">'
           '<path d="M0 0 L10 5 L0 10 z" fill="context-stroke"/></marker>'
           "</defs>",
           f'<rect x="0" y="0" width="{W:.0f}" height="{H:.0f}" fill="#FFFFFF"/>']
    if sc.title:
        out.insert(1, f"<title>{esc(sc.title)}</title><desc>{esc(sc.desc)}</desc>")
    for p in sc.prims:
        k = p["kind"]
        dash = f' stroke-dasharray="{p["dash"]}"' if p.get("dash") else ""
        if k == "rect":
            out.append(f'<rect x="{p["x"]:.1f}" y="{p["y"]:.1f}" width="{p["w"]:.1f}" height="{p["h"]:.1f}" rx="{p.get("rx", 0)}" '
                       f'fill="{p["fill"]}" stroke="{p["stroke"]}" stroke-width="{p.get("sw", 1)}"{dash}/>')
        elif k == "circle":
            out.append(f'<circle cx="{p["cx"]:.1f}" cy="{p["cy"]:.1f}" r="{p["r"]}" fill="{p["fill"]}" '
                       f'stroke="{p.get("stroke", "none")}" stroke-width="{p.get("sw", 1)}"/>')
        elif k == "line":
            mk = (' marker-end="url(#arr)"' if p.get("end") else "") + (' marker-start="url(#arr)"' if p.get("start") else "")
            out.append(f'<line x1="{p["x1"]:.1f}" y1="{p["y1"]:.1f}" x2="{p["x2"]:.1f}" y2="{p["y2"]:.1f}" '
                       f'stroke="{p["stroke"]}" stroke-width="{p.get("sw", 1)}"{dash}{mk}/>')
        elif k == "poly":
            pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in p["pts"])
            mk = (' marker-end="url(#arr)"' if p.get("end") else "") + (' marker-start="url(#arr)"' if p.get("start") else "")
            out.append(f'<polyline points="{pts}" fill="none" stroke="{p["stroke"]}" stroke-width="{p.get("sw", 2)}"{dash}{mk}/>')
        elif k == "path":
            out.append(f'<path d="{p["d"]}" fill="{p.get("fill", "none")}" stroke="{p.get("stroke", "none")}" stroke-width="{p.get("sw", 1)}"/>')
        elif k == "text":
            attrs = f'font-size="{p["fs"]:.1f}" fill="{p["fill"]}"'
            if p.get("bold"):
                attrs += ' font-weight="700"'
            if p.get("italic"):
                attrs += ' font-style="italic"'
            if p.get("anchor") and p["anchor"] != "start":
                attrs += f' text-anchor="{p["anchor"]}"'
            out.append(f'<text x="{p["x"]:.1f}" y="{p["y"]:.1f}" {attrs}>{esc(p["text"])}</text>')
    out.append("</svg>")
    return "\n".join(out)


def to_drawio(sc, W, H, name):
    cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
    absmap = {}
    for c in sc.cells:
        if c.get("vertex") and "geo" in c:
            absmap[c["id"]] = c["geo"]
    for c in sc.cells:
        attrs = f'id="{c["id"]}" value="{esc(c.get("value", ""))}" style="{esc(c["style"])}" parent="{c["parent"]}"'
        if c.get("vertex"):
            attrs += ' vertex="1"'
            if c.get("connectable") is False:
                attrs += ' connectable="0"'
            if "rel" in c:
                cells.append(f'<mxCell {attrs}><mxGeometry x="{c["rel"]}" relative="1" as="geometry"><mxPoint as="offset"/></mxGeometry></mxCell>')
                continue
            x, y, w, h = c["geo"]
            if c["parent"] in absmap:
                px, py = absmap[c["parent"]][:2]
                x, y = x - px, y - py
            cells.append(f'<mxCell {attrs}><mxGeometry x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" as="geometry"/></mxCell>')
        else:
            attrs += ' edge="1"'
            if c.get("source"):
                attrs += f' source="{c["source"]}" target="{c["target"]}"'
            geo = '<mxGeometry relative="1" as="geometry">'
            if c.get("src_pt"):
                (sx, sy), (tx, ty) = c["src_pt"], c["dst_pt"]
                if c["parent"] in absmap:
                    px, py = absmap[c["parent"]][:2]
                    sx, sy, tx, ty = sx - px, sy - py, tx - px, ty - py
                geo += f'<mxPoint x="{sx:.1f}" y="{sy:.1f}" as="sourcePoint"/><mxPoint x="{tx:.1f}" y="{ty:.1f}" as="targetPoint"/>'
            geo += "</mxGeometry>"
            cells.append(f"<mxCell {attrs}>{geo}</mxCell>")
    return (f'<mxfile host="salesforce-diagrams"><diagram name="{esc(name)}" id="d1">'
            f'<mxGraphModel dx="{W:.0f}" dy="{H:.0f}" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" '
            f'fold="1" page="1" pageScale="1" pageWidth="{W:.0f}" pageHeight="{H:.0f}" math="0" shadow="0"><root>'
            + "".join(cells) + "</root></mxGraphModel></diagram></mxfile>")


# ---------------------------------------------------------------- export via Chrome
def find_chrome():
    cands = [os.environ.get("CHROME"), "google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
             "microsoft-edge", "msedge", "chrome",
             "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
             "/Applications/Chromium.app/Contents/MacOS/Chromium",
             "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"]
    for c in cands:
        if c and (shutil.which(c) or os.path.exists(c)):
            return shutil.which(c) or c
    return None


def chrome(args, timeout=120):
    exe = find_chrome()
    if not exe:
        raise RuntimeError("No Chrome/Chromium/Edge found: set CHROME=/path/to/browser to export PNG/JPG/PDF")
    base = [exe, "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars", "--allow-file-access-from-files",
            "--no-first-run", "--no-default-browser-check", f"--user-data-dir={tempfile.mkdtemp(prefix='sfdiag-')}"]
    r = subprocess.run(base + args, capture_output=True, text=True, timeout=timeout)
    return r


def export_raster(svg, W, H, path, fmt, scale):
    data = base64.b64encode(svg.encode()).decode()
    mime = "image/png" if fmt == "png" else "image/jpeg"
    page = f"""<!doctype html><html><body><pre id="out">pending</pre><script>
const img = new Image();
img.onload = () => {{
  const c = document.createElement('canvas');
  c.width = {W * scale:.0f}; c.height = {H * scale:.0f};
  const g = c.getContext('2d');
  g.fillStyle = '#FFFFFF'; g.fillRect(0, 0, c.width, c.height);
  g.drawImage(img, 0, 0, c.width, c.height);
  document.getElementById('out').textContent = c.toDataURL('{mime}', 0.92);
}};
img.onerror = () => {{ document.getElementById('out').textContent = 'error'; }};
img.src = 'data:image/svg+xml;base64,{data}';
</script></body></html>"""
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False) as f:
        f.write(page)
    r = chrome(["--virtual-time-budget=10000", "--dump-dom", "file://" + f.name])
    m = re.search(r"data:image/[a-z]+;base64,([A-Za-z0-9+/=]+)", r.stdout)
    if not m:
        raise RuntimeError(f"{fmt} export failed: {r.stderr[-500:]}")
    with open(path, "wb") as fh:
        fh.write(base64.b64decode(m.group(1)))


def export_pdf(svg_path, W, H, path):
    page = (f"<!doctype html><html><head><style>@page {{ size: {W:.0f}px {H:.0f}px; margin: 0 }} "
            f"html,body {{ margin:0; padding:0; overflow:hidden; height:{H:.0f}px }} svg {{ display:block; width:{W:.0f}px; height:{H:.0f}px }}</style></head>"
            f"<body>{open(svg_path).read()}</body></html>")
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False) as f:
        f.write(page)
    r = chrome(["--no-pdf-header-footer", "--print-to-pdf-no-header", f"--print-to-pdf={os.path.abspath(path)}", "file://" + f.name])
    if not os.path.exists(path):
        raise RuntimeError(f"pdf export failed: {r.stderr[-500:]}")


# ---------------------------------------------------------------- main
def render(spec, out_dir, formats, scale):
    sc = Scene()
    sc.index = {}
    sc.title, sc.desc = spec.get("title", ""), spec.get("description", "")
    elements = spec.get("elements", [])
    for n in elements:
        node_sizes(n)
    margin = 40
    # auto-place top-level elements without coordinates in rows (spec "rows" optional)
    y_cursor = 0
    for n in elements:
        if "x" not in n or "y" not in n:
            n.setdefault("x", 0)
            n.setdefault("y", y_cursor)
        y_cursor = max(y_cursor, n["y"] + n["h"] + 40)
    body_w = max([n["x"] + n["w"] for n in elements] + [0])
    body_h = max([n["y"] + n["h"] for n in elements] + [0])
    W = max(spec.get("width", 0), body_w + 2 * margin, 1200)
    hh = draw_header(sc, spec, W) if spec.get("header", True) else 0
    top = hh + 80
    for n in elements:
        draw_node(sc, n, margin + n["x"], top + n["y"])
    draw_connectors(sc, spec.get("connectors", []))
    H = top + body_h + margin + 20
    os.makedirs(out_dir, exist_ok=True)
    stem = spec.get("name") or re.sub(r"[^a-z0-9]+", "-", spec.get("title", "diagram").lower()).strip("-")
    written = []
    svg = to_svg(sc, W, H)
    svg_path = os.path.join(out_dir, stem + ".svg")
    with open(svg_path, "w") as f:
        f.write(svg)
    if "svg" in formats:
        written.append(svg_path)
    if "drawio" in formats:
        p = os.path.join(out_dir, stem + ".drawio")
        with open(p, "w") as f:
            f.write(to_drawio(sc, W, H, spec.get("title", "Diagram")))
        written.append(p)
    for fmt in ("png", "jpg"):
        if fmt in formats:
            p = os.path.join(out_dir, f"{stem}.{fmt}")
            try:
                export_raster(svg, W, H, p, fmt, scale)
                written.append(p)
            except Exception as e:
                print(f"warning: {e}", file=sys.stderr)
    if "pdf" in formats:
        p = os.path.join(out_dir, stem + ".pdf")
        try:
            export_pdf(svg_path, W, H, p)
            written.append(p)
        except Exception as e:
            print(f"warning: {e}", file=sys.stderr)
    if "svg" not in formats:
        os.remove(svg_path)
    return written


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec")
    ap.add_argument("--out", default=".")
    ap.add_argument("--formats", default="svg,drawio,png,pdf")
    ap.add_argument("--scale", type=float, default=2.0, help="pixel ratio for PNG/JPG (default 2)")
    a = ap.parse_args()
    spec = json.load(open(a.spec))
    for p in render(spec, a.out, {f.strip().lower().replace("jpeg", "jpg") for f in a.formats.split(",")}, a.scale):
        print(p)


if __name__ == "__main__":
    main()
