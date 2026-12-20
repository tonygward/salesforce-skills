# Standard components

The Salesforce diagram kit is deliberately small: a header, cards, containers, icons,
connectors and pills. Using only these keeps every diagram recognisable and lets readers
move between diagrams without relearning anything.

## Header

Present on every diagram, across the full width, at least ~10% of the diagram's height.

- **Title** — short and immediately understandable ("Retail System Landscape").
- **Description** — one or two sentences covering purpose, scope and message. Write it last,
  once you know what the diagram actually says. The description font is at least half the
  title size.
- **Logo / author** (optional) — company name or logo, top left.
- **Key** (optional but usually needed) — on the right side of the header. Explains every
  icon, colour, line style, arrow meaning and card fill used. Lay key entries out in even
  rows.

Visual style: light grey band with a white curved panel on the left holding the title and
description, and a white rounded panel on the right holding the key. `render.py` draws this.

## Cards

Every property on a diagram — system, product, capability, entity, role, milestone — is a
card. Only the title is required; add the other sections as the use case needs them.

| Section | Use |
|---|---|
| **Card icon** | Circle at top left representing the property (product, system type) |
| **Title** | Short name the reader recognises; underlined by a light separator |
| **Attributes** | A short list of details: key objects, features, capabilities, dates |
| **Footer** | Grey band with one extra characteristic: package/API name, owner, role |
| **Footer icons** | Row of small icons for channels, shared services, capabilities, value — must be in the key |

Variants built from those sections:
- *Collapsed card* — title only (business drivers, business units, list items).
- *Collapsed card with icon* — title + icon (products in a key-like row).
- *Detailed card* — icon + title + attributes (most landscape/architecture cards).
- *Detailed card with footer* — adds footer text and/or footer icons (platform containers).

Size and fill can vary to distinguish kinds of card, as long as the key explains the
difference. Common convention: white = Salesforce, light grey-blue (`#D8DDE6`) = external.

## Containers

A card can contain other cards to show grouping or hierarchy: "External Systems" holding
data lake, warehouse, storage and on-premise cards; "Salesforce Platform" holding the clouds;
an event bus holding a message queue holding an event. Containers can carry their own
attributes (shared qualities) and footer (shared services).

## Icons

Product logos and generic icons identify properties quickly, but an icon alone is not a
label: every icon must also appear in the key or sit next to a text title. Salesforce
publishes a basic set of product logos in its Lucid/draw.io shape libraries; the Lightning
Design System icon set covers generic concepts. `render.py` uses coloured circles with a
1–3 character label instead; suggested conventions:

| Label | Meaning | Colour |
|---|---|---|
| `AF` / `AI` | Agentforce | navy |
| `S` | Sales Cloud | teal |
| `SV` | Service Cloud | magenta |
| `MC` | Marketing Cloud | orange |
| `CO` | Commerce Cloud | green/teal |
| `D` | Data 360 | dark |
| `M` | MuleSoft | blue |
| `T` | Tableau | navy |
| `SL` | Slack | purple |
| `SF` | Salesforce Platform | blue |
| `EXP` | Experience Cloud | blue |

## Connectors

- **Elbow lines**, kept straight wherever possible — align the cards instead of bending the
  line.
- A connector means one of: **integration** (data moves), **process step** (this happens
  next), or **relationship** (ERD).
- **Line style** distinguishes connection types (e.g. solid vs dashed) and must be in the
  key.
- **End points**: arrowheads show direction for integration and process connectors; ERD
  connectors use cardinality/optionality marks instead of arrowheads.
- Use arrowheads deliberately; a line with no arrowhead is fine when you only claim that two
  things are related.

## Pills

Rounded labels sitting on a connector, describing the connection: what flows (records,
events, files), the mechanism (REST, Bulk API, Platform Event, CDC, zero-copy), or both.
Keep pill text to a few words; multi-line pills are fine for a short list. Dashed pills on
dashed connectors keep the style consistent. In flows, a step number goes at the start of
the pill (or alone in a small circle when no label is needed).

## Colour and accessibility

- **Contrast** — text needs at least 4.5:1 contrast with its background (WCAG AA). With the
  Salesforce colour system (each shade numbered 0–100, higher = lighter), keep text and
  background at least 50 points apart: background 90 → text 40 or darker. Apply the same
  rule to borders.
- **Greys used by the kit** — 90 `#E5E5E5` (separators, footer bands, header band), 80
  `#C9C9C9` (grid lines), 50 `#747474` (muted borders).
- **Never colour-only** — pair every colour with a label in the key; diagrams get printed in
  greyscale and read by people with colour-vision deficiency.
- **PDF for sharing** — PDFs keep text as text, so screen readers can read the diagram;
  export to PDF when distributing.
