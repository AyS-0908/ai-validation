# Comment lines (grammar § 10)

Read when the owner's answers hold a `Cnn` line, or before explaining comments to him. The file's other rules: `references/grammar.md`.

The owner may comment a passage of the page's text: where it stands, what he asks of it, his words. Each comment is one line of the copied text (`SKILL.md` § 4) and one document of the artifact (`q` = its `Cnn`); `read` hands the calling skill one decision line for it (`SKILL.md` § 5) and writes nothing into `questions.md`.

The copied line, after the question lines and before the own decisions (`read` checks no order between kinds of line): `Cnn : <anchor> « <excerpt> » <request>[ → « <new text> »][ — <words>]`

- `Cnn`: `C01`, `C02`…, `C100`…, one id per comment, used once.
- `<anchor>`: where the passage stands: `Qnn` (a question's card), `Vnn` (an item's text, or an element of its web page, `references/items.md`), `Dnn` (an own decision), `texte` (any other text of the page); a `Qnn`, `Vnn` or `Dnn` of `questions.md`.
- `<excerpt>`: the passage as the page shows it, on one line, not empty, with no `«` or `»` (the page writes them `"`), between `« ` and ` »`: one plain space on each side. A passage over 120 characters is cut to 120, the last one `…`.
- `<request>`, in lower case: `changer` (change it), `ajouter` (add to it), `supprimer` (remove it), `question` (ask about it), `réécrire` (replace it).
- ` → « <new text> »`: after `réécrire` only, and always there: the words that replace the passage, written as an excerpt is, and not equal to it.
- ` — <words>`: the owner's words, last, on one line; they may hold anything, `«`, `»`, ` — ` and `→` included. Required after `changer`, `ajouter` and `question`; optional after `supprimer` and `réécrire`.

Example: `C01 : Q01 « 14 jours » changer — plutôt 21 jours`

On an image (an item whose `Fichier` is an image, `references/items.md`) a comment names a place instead of a passage: `Cnn : Vnn (x <a> %, y <b> %) <request>[ — <words>]` (a point) or `Cnn : Vnn (x <a>–<c> %, y <b>–<d> %) <request>[ — <words>]` (a frame, `a` to `c` across, `b` to `d` down).

- The numbers: whole numbers 0 to 100, in % of the image's width (`x`) and height (`y`) from its top left corner; a frame's two numbers joined by an en dash `–`, the smaller first, never equal; one space after `x` and `y` and before `%`, `, ` between the two parts.
- `<request>`: `changer`, `ajouter`, `supprimer` or `question`, never `réécrire` (a place holds no text to replace); the words as above.
- Only after an image's `Vnn`; an image takes no excerpt.

Example on an image: `C02 : V01 (x 6–94 %, y 93–98 %) question — faut-il l'adresse ?`

On a video (an item whose `Fichier` is a video, `references/items.md`) the place opens on its second: `Cnn : Vnn (à <m>:<ss>, x <a> %, y <b> %) <request>[ — <words>]` (a point at that second) or `Cnn : Vnn (à <m>:<ss>, x <a>–<c> %, y <b>–<d> %) <request>[ — <words>]` (a frame at that second).

- The second: `à `, then the minutes with no leading zero (`0`, `12`), `:`, the seconds in two digits `00` to `59`, then `, ` before the x part; whole seconds, as the page writes them (`read` does not check them against the video's length). The rest as on an image.
- Only after a video's `Vnn`: a video takes no excerpt, and its place always holds a second.

Example on a video: `C01 : V01 (à 0:05, x 32 %, y 40 %) changer — plus grand`

On a sound (an item whose `Fichier` is a sound, `references/items.md`) the place is its second alone: `Cnn : Vnn (à <m>:<ss>) <request>[ — <words>]`.

- The second as on a video, then `)` right after it: no `x`, no `y` (a sound has no picture). The request and the words as on an image (never `réécrire`).
- Only after a sound's `Vnn`: a sound takes no excerpt; `(à <m>:<ss>)` alone after any other anchor is refused.

Example on a sound: `C01 : V01 (à 0:05) changer — plus doux`

On a web page (an item whose `Fichier` is a web page, `references/items.md`) a comment quotes an element's text in the shape of a passage: `Cnn : Vnn « <text> » <request>[ → « <new text> »][ — <words>]`, `réécrire` included.

- `<text>`: the element's text as the page quotes it (`references/page.md` § 1), written as an excerpt is: one line, `«` and `»` written `"`, cut to 120 characters ending `…`.
- A web page takes no place: `(x …` or `(à …` after its `Vnn` is refused.

Example on a web page: `C02 : V01 « Voir les créneaux » réécrire → « Choisir un créneau »`

On a planning (an item whose `Fichier` is a planning, `references/planning.md`) the place is one entry: `Cnn : Vnn (entrée <id>) <request>[ — <words>]` (`(entry <id>)` on an English page).

- `<id>`: the entry's `id` in the data file, else `#<n>`, its rank there. The request (never `réécrire`) and the words: as on an image.
- Only after a planning's `Vnn`; a planning takes no excerpt.
- It holds for the version of the planning he commented alone: with the data changed since, or in a text with no `page-id` line, it is refused (`references/read-errors.md`).

Example on a planning: `C01 : V01 (entrée r3) changer — plutôt le 14, le client est absent le 12`

The decision line, in id order, after the `Qnn:` and `Vnn:` lines and before the `Dnn:` lines: `Cnn: <request> <anchor> « <excerpt> »[ → « <new text> »][ — <words>]`, the request written `change`, `add`, `remove`, `question` or `rewrite` (for `changer`, `ajouter`, `supprimer`, `question`, `réécrire`), the rest as pasted. Decision line on an image: `Cnn: <request> Vnn (x …, y …)[ — <words>]`, the place as pasted. Decision line on a video: `Cnn: <request> Vnn (à 0:05, x …, y …)[ — <words>]`, the place as pasted. Decision line on a sound: `Cnn: <request> Vnn (à 0:05)[ — <words>]`. Decision line on a web page: as on a text. Decision line on a planning: `Cnn: <request> Vnn (entrée <id>)[ — <words>]`, `entrée` on an English page too.

What the calling skill does with it:

- A comment is a request on the quoted passage, never an answer to a question: each question keeps its own line.
- Apply it where that passage comes from (the text the calling skill wrote it from), at that place only. `rewrite`: the new text replaces the passage word for word. `question`: answer it in the chat right after `read`, never by a new round; nothing changes. `change`, `add`, `remove`: as the words say; `remove` with no words: the passage goes.
- A place on an image: the request applies to what stands at that point, or inside that frame, of the image (`x` across, `y` down, in % from its top left corner); a point that falls between two things → ask the owner which. On a video: what stands there in the frame shown at that second (from `<m>:<ss>` to the next second). On a sound: what is heard during that second.
- An element of a web page: find the quoted text in the page's file, in its markup or in its script (a demo's script may write it), allowing for what showing it changed (letter case, entities, a text split over several tags), and apply the request there, as on a passage; found nowhere, ask the owner (next line).
- An entry of a planning: `references/planning.md` § 4.
- His request unclear → ask it back in the chat in one line; never turn a comment into a question of a new page.
- The passage found nowhere in its anchor, or twice → ask the owner which; never guess. An excerpt ending `…` is matched on what comes before it. A space is matched on a space of any kind (no-break included).
- `validated: no` (`sent: no`) holds a comment as any other line (`SKILL.md` § 5).
