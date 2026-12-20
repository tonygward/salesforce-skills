# Data model (ERD) notation

Salesforce ERDs are logical models: entities usually map to objects, drawn from the
perspective of one cloud (Sales, Service, an industry cloud…). The notation below matches the
Salesforce data model gallery, so diagrams you draw read the same way as the official ones.

## Entities

A rounded box with:
- **Logical name** in bold (usually the object's singular label, not always).
- **API name** in bold italics below it (`Case`, `CaseComment`, `Order_Status__e`). For
  managed-package objects, drop the namespace unless several packages are involved. The
  suffix tells the object kind: `__c` custom object/setting, `__mdt` custom metadata,
  `__x` external object, `__e` platform event. For record-type subtypes write `RT: Name`.
- **Attributes** (a few representative ones, not every field): `# Name` marks part of the
  logical unique key, `• Name` a non-key attribute.

### Entity formatting — what the fill and border mean

| Variant (`variant`) | Look | Meaning |
|---|---|---|
| `cloud` | Fill and border in the focus cloud's colour | Comes with the licence of the cloud in focus |
| `related` | White fill, black border | Different licence, not extended by the focus cloud (e.g. Account/Contact on a Sales ERD — platform objects) |
| `extended` | Light grey fill, black border | Different licence, but the focus cloud adds fields, relationships or record types to it |
| `external` | No border | Exists in the logical model but not as a Salesforce object — reached via API or Salesforce Connect |
| `recordtype` | Dashed border | Subtype implemented as a record type |
| `conceptual` | Dotted border | Subtype that exists only conceptually — no record type, no separate object |

Colour schemes by cloud (`cloud`): `sales` (teal), `service` (rose), `platform` (indigo),
`industries` (purple — shared by all industry clouds), `marketing` (orange), `commerce`
(green), `default` (blue).

### Supertypes and subtypes

Nest subtype entities inside the supertype (`children` in the spec). The supertype holds
common attributes and relationships; subtypes hold what is specific to them. Subtypes are
mutually exclusive — a record is exactly one subtype — and can nest further. The subtype's
border says how it is implemented: **solid** = a real separate object tracks it (e.g. a
Contact that is an External User also has a User record), **dashed** = record type,
**dotted** = conceptual only.

## Relationships

A named association between two entities. Read the marks at each end.

### Cardinality (crow's foot)
A crow's foot at an end means *many* occurrences on that end relate to one on the other end.
No crow's foot means *at most one*.

### Optionality (circle / bar)
Marked next to the cardinality, describing the entity at the *other* end:
- **Circle on the many side** — zero-to-many (almost always the case).
- **Circle + bar on the one side** (`zero_or_one`) — optional: each child may have zero or one
  parent.
- **Double bar on the one side** (`one_and_only_one`) — required: each child must have exactly
  one parent.

Logical optionality can differ from the physical field: `Contact.AccountId` is optional in the
database but drawn as required because, ignoring private contacts, every contact belongs to
an account. Use the required mark sparingly and deliberately.

### Master-detail vs lookup
Salesforce has lookup and master-detail (parent-child) relationship fields. Master-detail is
like a required lookup plus tighter coupling: details are cascade-deleted with the master,
and their visibility follows the master's sharing. Mark it with a **diamond on the master
(one) side** (`parent`); the detail is "contained" by the master.

### Relationship names
End names state what the relationship means, so the line can be read as a sentence:

> Each ‹entity A› (may | must) be ‹end name› (one and only one | one or more) ‹entity B›.

E.g. Contact —"primarily a contact for" / "primarily represented by"— Account: *Each Contact
must be primarily a contact for one and only one Account; each Account may be primarily
represented by one or more Contacts.* In the spec use `fromLabel` / `toLabel`.

### Colour of relationship lines
Relationships added by the focus cloud are drawn in the cloud colour; relationships that come
with another licence are black (set `color` on the connector).

### Recursive relationships
An entity related to itself (Case → parent Case, Account → parent Account) is drawn as a
loop. In the spec, set `from` and `to` to the same id.

### Mutually exclusive relationships
When only one of several relationships applies to any record (e.g. an asset owned by *either*
an Account *or* a Contact), an arc crosses the participating lines. `render.py` has no arc
shape: label the relationships ("owner: Account OR Contact") and mention it in the key, or add
the arc in draw.io afterwards. A line that passes through the arc unbroken is not part of it.

## Spec end values

| Spec value | Mark | Read as |
|---|---|---|
| `many` | crow's foot | many |
| `zero_or_many` | crow's foot + circle | zero or more |
| `one_or_many` | crow's foot + bar | one or more |
| `one` | single bar | one |
| `zero_or_one` | bar + circle | optional single parent |
| `one_and_only_one` | double bar | required single parent |
| `parent` | diamond | master in a master-detail |

Typical lookup: child end `zero_or_many`, parent end `zero_or_one` (optional) or
`one_and_only_one` (required). Typical master-detail: child end `zero_or_many`, parent end
`parent`.

## Layout conventions

- Relationship lines are straight, horizontal or vertical; diagonal only when unavoidable.
- Resize entities (taller or wider) so relationship lines can land straight. Entities with many
  relationships end up larger, which signals their importance.
- Keep crow's feet on a consistent side across the whole diagram: either always on the
  left/top (children above/left of parents — the "upside-down" style used by Salesforce's
  gallery, which puts the most specific entities top-left) or always on the right/bottom
  (parents above/left of children — conventional, puts common objects like Account top-left).
  Don't mix.
- Show one cloud's perspective per diagram; colour only what that cloud licenses.
