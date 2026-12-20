# render.py spec format

One JSON file describes the diagram. `render.py` turns it into SVG, draw.io, PNG, JPG and PDF
with the Salesforce header, card and connector styling. Start from the nearest file in
`assets/examples/`.

```jsonc
{
  "name": "retail-landscape",          // output file stem (default: slug of title)
  "title": "Retail System Landscape",
  "description": "One or two sentences: purpose, scope, message.",
  "logo": "Acme Corp",                 // optional author/logo text, top left
  "width": 1800,                       // optional minimum canvas width (px)
  "header": true,                      // false to omit the header (rarely)
  "key": [ ...key items... ],
  "elements": [ ...nodes... ],
  "connectors": [ ...connectors... ]
}
```

Coordinates are pixels. Top-level `x`/`y` are relative to the body area below the header (0,0 =
top-left of the body). Elements without `x`/`y` are stacked vertically.

## Nodes

### card (default `type`)
```json
{"id": "svc", "title": "Service Cloud", "icon": {"label": "SV", "color": "magenta"},
 "attributes": ["Cases", "Knowledge"], "footer": "Customer Service",
 "footerIcons": [{"label": "AI", "color": "navy"}],
 "x": 900, "y": 0, "w": 300, "h": 240,
 "external": false, "fill": "#FFFFFF", "border": "solid", "stroke": "#000000"}
```
- Only `title` is needed. `w` defaults to 300; `h` is computed from content (a larger `h`
  stretches the card and keeps the footer at the bottom).
- `external: true` gives the grey-blue external-system fill.
- `border`: `solid` | `dashed` | `dotted` | `none`.
- `icon` / `footerIcons` items: `{"label": "AF", "color": "navy"}` or just `"AF"`.
  Colours: `navy blue purple violet teal green orange red magenta grey dark` or any hex.

### container (`"type": "container"`)
A card with `children` (cards, containers, text). Children without `x`/`y` are auto-placed:
- `"layout": "row"` (default) — left to right, equal heights. If the container also has
  `attributes`, they form a column on the left (`attributesWidth`, default 240).
- `"layout": "column"` — top to bottom, equal widths.
- `"layout": "grid", "cols": 3` — grid of equal cells.
Container `w`/`h` grow to fit children; set `w` to make sibling tiers the same width.
Child `x`/`y`, when given, are relative to the container.

### entity (`"type": "entity"`) — ERD
```json
{"type": "entity", "id": "case", "title": "Case", "apiName": "Case", "cloud": "service",
 "variant": "cloud", "attributes": ["# Case Number", "• Status"], "w": 280,
 "children": [{"title": "Complaint", "apiName": "RT: Complaint", "variant": "recordtype"}]}
```
`variant`: `cloud | related | extended | external | recordtype | conceptual`;
`cloud`: `sales | service | platform | industries | marketing | commerce | default`.
`children` are nested subtypes (inherit the cloud).

### timeline (`"type": "timeline"`) — roadmaps
```json
{"type": "timeline", "periods": ["Q1", "Q2", "Q3", "Q4"], "lanes": ["Sales", "Service"],
 "periodWidth": 300, "laneHeaderWidth": 150,
 "items": [{"id": "cpq", "lane": "Sales", "start": 1, "end": 2.7, "title": "CPQ",
            "attributes": ["Apr 15 – Aug 30", "Dependencies: none"],
            "footerIcons": [{"label": "€", "color": "purple"}]}]}
```
`start`/`end` are in period units (0 = start of the first period; 1.5 = halfway through the
second). Overlapping items in a lane stack automatically. Item `id`s can be used by
connectors (dependency arrows).

### text (`"type": "text"`) and icon (`"type": "icon"`)
`{"type": "text", "text": "Line 1\nLine 2", "fontSize": 16, "bold": true, "align": "middle", "w": 200}`
`{"type": "icon", "label": "SL", "color": "purple", "size": 48}`

## Connectors
```json
{"from": "mule", "to": "svc", "arrow": "end", "style": "solid", "label": "Cases\nREST",
 "step": 3, "fromSide": "right", "toSide": "left", "fromOffset": 0.3, "toOffset": 0.5,
 "color": "#000000"}
```
- `arrow`: `end` (default) | `start` | `both` | `none`.
- `style`: `solid` | `dashed` | `dotted` — explain in the key.
- `label` draws a pill on the longest segment (`\n` for a second line); `step` adds the step
  number (alone in a circle, or at the start of the pill).
- Sides are chosen automatically (right→left when the target is to the right, else
  bottom→top / top→bottom). Override with `fromSide`/`toSide`: `left right top bottom`.
- Several connectors on one side are spread out automatically; `fromOffset`/`toOffset`
  (0–1 along the side) pin a position. Connected cards whose vertical (or horizontal) spans
  overlap get a straight line automatically.
- ERD ends: `fromEnd`/`toEnd` (`many zero_or_many one_or_many one zero_or_one
  one_and_only_one parent`) replace arrowheads; `fromLabel`/`toLabel` add relationship end
  names. `from` = `to` draws a recursive loop.

## Key items
```json
{"icon": {"label": "D", "color": "dark"}, "text": "Data 360"}
{"swatch": {"fill": "#D8DDE6", "stroke": "#000000", "border": "dashed"}, "text": "External system"}
{"line": "dashed", "arrow": "end", "text": "Subscribe"}
{"step": 1, "text": "Step order"}
```

## Layout tips

- Sketch the grid first: columns at x = 0, 440, 880… (card 300–360 wide + 80–140 gap for
  pills); rows at y = 0, 300, 600…
- Put connected cards on the same row/column so lines run straight; leave ≥ 100 px between
  cards that have a pill between them.
- Stack external systems in a left column container, Salesforce clouds in a right column
  container, middleware/data platforms in the middle.
- Give sibling tiers of a capability map the same `w` so their edges line up.
- After rendering, read the PNG and adjust coordinates, offsets or sides where lines cross
  cards or labels collide. Two or three passes is normal.
