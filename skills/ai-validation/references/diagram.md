# A diagram on the page

Read before writing an item that shows a diagram: boxes joined by arrows, such as the steps of a process. The other kinds of item: `references/items.md`; a planning, a `.json` file too: `references/planning.md`. He can change it on the page: his version then replaces your data file (§§ 3-4). You write one data file beside `questions.md` (`.json`, UTF-8, at most 2 MB), then one item naming it: its plain name on the `Fichier` line, never a path.

## 1. The data file

| Key | Required | Holds |
|---|---|---|
| `type` | yes | `"diagram"` |
| `boxes` | yes | an array of 1 to 200 boxes |
| `arrows` | no | an array of 0 to 400 arrows |

| Key of a box | Required | Holds |
|---|---|---|
| `id` | yes | 1 to 32 characters among `A`-`Z`, `a`-`z`, `0`-`9`, `_` and `-`, unique in the file |
| `text` | yes | 1 to 500 characters, line breaks allowed, shown as written (no Markdown, no HTML) |
| `shape` | no | `step` (a rounded rectangle: the default), `choice` (a diamond) or `end` (an ellipse: where the process starts or ends) |
| `colour` | no | `blue`, `green`, `amber`, `red`, `violet` or `grey`. Absent: no fill |
| `x`, `y` | no | the box's top left corner, whole numbers from -1000000 to 1000000: on every box, or on none |
| `w`, `h` | no | its width and its height, whole numbers from 40 to 800. Absent: 220 by 80 (`step`), 220 by 120 (`choice`), 160 by 70 (`end`) |

| Key of an arrow | Required | Holds |
|---|---|---|
| `from`, `to` | yes | the ids of two different boxes; one arrow at most from one box to another (one each way is allowed) |
| `text` | no | one line, at most 100 characters |

An optional key holding `null`, `""` or only characters that show nothing (spaces, line breaks, zero-width spaces) is read as absent. A box always needs its `text`, with at least one character that shows.

- Give no `x` nor `y`: the boxes are then laid out from left to right, in the order of the arrows, none over another whatever their `w` and `h` (the largest box sets the distance between them all). A diagram too long to be read in one row (over five columns of boxes of the default width, fewer when its arrows carry texts) goes on as a second row under the first, read from right to left, then a third from left to right, unless rows would put more arrows across boxes. A box an arrow would be drawn across moves down or up, out of its way, two places at most; a crowded diagram can keep such an arrow, or stay small: `x` and `y` on every box place them as you want. Two boxes side by side joined by an arrow that has a text of 7 characters or more stand farther apart: keep that text short all the same (under 20 characters stay on one line). Positions on some boxes only are not used.
- A text too long for its box makes it grow on the page, over its neighbour. Under 60 characters fit a `step` as it is; a `choice` or an `end` holds about 20. Longer, up to 60 → `"w": 340, "h": 180` on that `choice`, `"w": 260, "h": 110` on that `end`.
- A larger box that surrounds others needs `x` and `y` on every box. List it before them: listed after them, it hides them when it has a `colour`.

`build` refuses any value outside these tables, on the `Fichier` line, naming the key and the box or the arrow (its rank, its id): fix the file. `note` on that line: a key the format does not know, or positions on some boxes only. `diagram Vnn: <n> boxes (a large diagram)`, over 30 boxes, is no mistake: go on.

```json
{
  "type": "diagram",
  "boxes": [
    {"id": "b1", "text": "Le salarié dépose sa demande"},
    {"id": "b2", "text": "Le manager accepte ?", "shape": "choice"},
    {"id": "b3", "text": "Les RH enregistrent le congé", "colour": "green"},
    {"id": "b4", "text": "La paie est mise à jour"},
    {"id": "b5", "text": "Le salarié est prévenu du refus", "colour": "red"}
  ],
  "arrows": [
    {"from": "b1", "to": "b2"},
    {"from": "b2", "to": "b3", "text": "oui"},
    {"from": "b3", "to": "b4"},
    {"from": "b2", "to": "b5", "text": "non"}
  ]
}
```

## 2. The item in `questions.md`

As any item to validate (`À vérifier` optional; to write it this file is enough, `references/items.md` is not needed), never with `Pour information`: a diagram is always to approve. An item takes no row in the last section of `questions.md`, `## Registre des décisions` (English page: `## Decision register`): on a page that asks no question, that section holds its table's header alone, `| Q | Item | Reco | Ruling |` and the line of dashes under it.

```markdown
> **V01 — Le parcours d'une demande de congé**
> - **Fichier :** parcours.json
> - **À vérifier :** chaque étape revient à la bonne personne.
> - **Votre verdict :**
```

A diagram he has not approved always goes to the page, never to the chat: `route` says so (`Vnn: a diagram`).

At the next round, `build` compares your data file with the one he judged:

- `bon pour moi` stands while the title, the texts, the shapes, the colours and the arrows are the same: one of them changed, the page asks him again. A box moved or resized changes nothing.
- `à corriger` stands on the drawing too. Any change, a place or a size included: the page shows the diagram as changed since his last reading, and asks him again. No change: his verdict and his words come back as he left them. With `x` and `y` written, the order of the boxes alone is no change.

One item per data file, or `build` refuses the second: two diagrams that start alike take two copies of it, each under its own name.

## 3. What `read` prints when he changed it

On the page he moves, renames, adds, removes and rewires, then answers. After the item's own line (`V01: ok`, `V01: fix — <words>`), one line per change, then where his version is; no such line: he changed nothing. For the data file of § 1:

```text
V01 diagram: box b3 text « Les RH enregistrent le congé » → « Les RH valident le solde »
V01 diagram: box added n1 « Contrôle du solde » (step)
V01 diagram: box removed b5 « Le salarié est prévenu du refus »
V01 diagram: arrow removed b2 → b5 « non »
V01 diagram: arrow added b2 → n1 « oui »
V01 diagram: arrow b2 → b3 text « oui » → « accepté »
V01 diagram: 1 arrow(s) with a loose end, left out
V01 diagram: note « à revoir avec la paie »
V01 diagram: his version is now in parcours.json; yours is kept as seen\V01.before-1.json
```

| After `Vnn diagram: ` | Means |
|---|---|
| `box <id> shape <shape> → <shape>` | he gave that box another shape |
| `box added n<k> …` | a box he drew: `n<k>` is its id in the file from now on |
| `<n> arrow(s) with a loose end, left out` | arrows he tied to one box or to none: the file cannot hold them |
| `note « … »` | words he wrote beside the boxes, cut at 500 characters; the file does not hold them: § 4, step 4 |
| `<n> more note(s), not shown` | he wrote over 50 of them: the others are on his line of `answers.txt` (after a `read --db` that refuses, `answers.txt` is an earlier one or absent: read the `diagram` field of the item's document) |
| `<n> box(es) with no text, left out` · `box <id> text cut at 500 characters` · `arrow <id> → <id> text cut at 100 characters` · `<n> arrow(s) from a box to itself, left out` · `arrow <id> → <id> drawn twice, one kept` | what passes the limits of § 1 was brought back to them; a box left out takes its arrows with it |
| `his version is now in <file>; yours is kept as <copy>` | the data file is his version from now on; `<copy>` is the file as it was just before |
| `boxes moved only; his layout is now in <file>; yours is kept as <copy>` | the same: his boxes and arrows are yours, only their places or sizes changed |
| `his version is already in <file>` | nothing had to be written: his boxes and arrows were read before. A `note` or a loose arrow above this line may be new, added on the page still open: one you have not acted on yet → § 4, step 4 |

In these lines a line break is a space and `«`, `»` inside a text are `"`: take his exact words from the data file.

- `read` replaces the data file whenever it writes his verdict, « Ok » or « Corriger », validated or not. It then holds his boxes and arrows, his places and sizes, your colours.
- Two files are kept first in `seen\`, each time `read` replaces the data file: `V01.before-1.json`, the file as it was, and `V01.his-1.json`, his version, both byte for byte; then `V01.before-2.json` and `V01.his-2.json` at the next change. Never write, rename, change or delete one: the next reading relies on them.
- `read` refuses his version when you changed the data file after he got the page: `references/read-errors.md`. What he had changed is then on his line of the copied text alone, `Vnn schéma : {"b": …, "a": …, "l": …, "t": …}` (`Vnn diagram: {…}` on an English page): `b` = his boxes, each `[id, text, shape, x, y, w, h]` (an id starting `~`: a box he drew); `a` = his arrows, `[from, to, text]`; `l` = how many arrows have a loose end; `t` = the words beside the boxes, `[text, x, y]`.
- He may come back to the page still open, change the diagram again and validate again. `read` takes that text too while the data file is exactly as his last text left it and his other answers are the same: the lines then say what changed since that last text, and « yours » is what it had left. He took all his changes back there instead: that text is refused, `references/read-errors.md`.

## 4. What to do with his version

`validated: no` (a draft: `SKILL.md` § 5) → step 1 at once, but bring nothing into line, correct nothing and build nothing from his version before his plain yes in the chat.

1. FIRST, before you change anything else: tell him his changes in the chat, in plain words, one line each (the boxes by their texts, never their ids), whatever was left out or cut, and that « reviens à la version d'avant » (“go back to the version before”) undoes them.
2. `Vnn: ok` → his version is the approved one, as he left it: never correct it nor show it again to have it confirmed. Bring your other documents into line with it.
3. `Vnn: fix` → start from the data file as it is now (his version), change what his words ask, keep the ids and the places, then `build`: the page asks him again. A box you add takes its own `x` and `y`, clear of the others: his version has them on every box. Never take them off the others: as soon as one box lacks them, `build` says so in a `note` and lays every box out again, his layout lost. What he had drawn stays in `seen\Vnn.his-<k>.json`, with the `<k>` of the copy `yours is kept as` named.
4. A `note`, or an arrow with a loose end → he meant something the file does not hold. Beside `Vnn: fix`: do what the note asks, or ask him one short question. Beside `Vnn: ok`: an arrow, or a note that asks for a change → ask him in the chat, never change an approved diagram unseen (he wants it changed → step 3); a note that asks for nothing stands as a remark.
5. He says « reviens à la version d'avant » → copy over the data file the kept one that `yours is kept as <copy>` named when `read` took the version he gives up, leave the kept one where it is, then `build`: the page shows that version and asks him again (after `boxes moved only`, his « Ok » stands: a place changes no approval). Undo what you had brought into line. Never read his earlier text again: `read` refuses it.

A later change of yours starts from the data file as it is, never from a copy of your own: what he changed is only there.
