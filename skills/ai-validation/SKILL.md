---
name: ai-validation
description: >-
  ONE clickable page for the user, answers saved: several decisions to explain, or
  anything to approve, even alone (document, image, video, sound, web mock-up,
  workflow). Trigger for: "validation page", "page de validation". Do NOT trigger
  for: simple yes/no questions; an interview; code tests.
---

# AI Validation

**ROLE: BLOCK** — called by another skill, or directly when you hold decisions for the user, or anything he must approve, and no skill prepared them (you are then the calling skill below); one clear output, zero context assumed.

## Gotchas

- Exit 0 proves the file's STRUCTURE, not what the owner will understand: the wording is your job.
- A question or item whose title line is off the grammar is a plain quotation (at most a `note`): compare the `OK` line's counts with yours.
- Interpreter `python`; where only `python3` exists (macOS, Linux, WSL), use that name. No Python 3 on his computer → say so in one sentence, with where to get it (python.org); install nothing without his yes.
- Write `questions.md` and `answers.txt` with the editor tool, never a heredoc or quoted string: a backslash followed by a letter lands as a control byte.
- The browser keeps his answers per validation (`validation.id`), on that device only: only the pasted text, or on Claude the artifact's database, travels. What a rebuilt page keeps or asks again: `references/page.md` § Kept and asked again.
- He may have begun to answer → never `build` again on changed questions before `read` has his answers: what he typed goes, with no line on the page (first round: his comments; a later round: every answer, comment and remark since the last `read`). It cannot wait → tell him first what he will have to do again.

## 1. Where the files live

`<project>\validation\<slug>\`, or `<run>\validation\<slug>\` when the caller keeps one run folder per job inside the project; never inside a skill folder. `<slug>` = the calling skill + its stage (`report-review`), or the subject when no skill calls (`pricing-choices`); the same stage on the same subject keeps one folder, a later round included; a stage that repeats on another subject (the next article) gets one folder per subject.

- `questions.md`: written by the calling skill (you, when no skill calls), in UTF-8.
- `page.html`: written by `build`, replaced each time. One file, nothing from the network.
- `page.chat.html`: written by `build --chat` alone (§ 4), the code of the drawing in the Claude chat: it fetches the page's empty frame from a public address and sends nothing.
- `validation.id`: written by `build` alone, never by you, never copied into another folder: this validation's identity (the page keeps his answers under it; `read` refuses another one's text). A new `# ` title gets a new one (a `build` note says so); the earlier title put back brings back the earlier validation. To restart from zero, move the folder aside; never delete his answers.
- `answers.txt`: the page's copied text or his chat reply (§ 3), saved by you, or written by `read --db`.
- `answers\<id>.json` or `answers.jsonl`: on Claude, the database export (`references/claude-artifact.md`).
- `seen\<Vnn><ext>`: written by `read` alone, from a page's text or his reply to `confirm`: a copy of each text item as he last read it; the next `build` or `confirm` marks what changed since. `seen\<Vnn>.before-<k>.json`, `seen\<Vnn>.his-<k>.json`: every version of a diagram he changed, never yours to touch (`references/diagram.md` § 3).

The project's `AGENTS.md` does not name `validation\` → propose this line under its `## File scope`, added only on the owner's yes: « `validation\`: the owner's detailed validations (skill `ai-validation`), one folder per calling stage. » No `AGENTS.md` → propose nothing.

## 2. Write `questions.md` (the calling skill, or you)

1. Read `references/grammar.md` in one read, from its top down to the heading `## 5.`, no search first (its head says when to read the rest); a round holding an item (step 7): read the reference step 7 names in the same message. Its fixed words go in the language of the person who answers the page: French for a French reader, English for any other, never mixed (grammar § 1).
2. An introduction of 80 words at most in his language, opening on the objective: a first chapter of 40 words at most beginning « Valider … », or « Voir … » with nothing to validate (what he validates and what comes next, never how the page works); a glossary only for words no question or item defines. Fill each label as grammar § 3 says; a choice's effect names any cost, risk, access limit or irreversible change for him. Keep the project's meaning; `build` notes an over-long field.
3. One question per decision, in the chapter of the rule it concerns.
4. A question depending on a still-open decision outside this file → leave it out; ask it once that decision is taken.
5. Leave every `Votre décision :` empty and every `Ruling` at `pending`: they are the owner's.
6. `## Ce que je décide seul`: one pre-ticked line for EVERYTHING decided without asking; nothing → keep the section, empty.
7. A text, image, video, sound or web page (a site mock-up) he must approve as written → an item, its file beside `questions.md`: `references/items.md` (read at step 1); even alone, with no question beside it. Never shown beside the page for his approval (a link of your own, the chat, the host's drawing tool): his verdict and comments are saved on the item alone. A planning (entries with a date), to approve or only to look at → an item and its data file: `references/planning.md`. A process or a flow of steps he must approve, when he asks for a diagram or when no calling skill's own mapping names the item → a diagram (boxes joined by arrows, which he changes on the page himself), an item and its data file: `references/diagram.md`; a calling skill that maps its stop to another kind of item keeps that kind.

A later round: IF the stage asks again after `read` → edit the SAME `questions.md`, THEN `build` again:

- IF a question is decided → keep its `Votre décision` exactly as `read` wrote it.
- IF it is asked again on a page → move its value to a `Votre réponse précédente :` line just above an empty `Votre décision`, and re-explain what was unclear (in the chat, `CONFIRM:` in § 3: leave « pas clair » where it is, explain again in the message):

```
> - **Votre réponse précédente :** B
> - **Votre décision :**
```

- IF an own decision is unticked (`décoché`) → a new question, next free `Qnn`, register row `pending`; remove the `Dnn` line AND the `**Votre décision :** décoché` line `read` wrote under it.
- ALWAYS: never reuse an id, never renumber; leave every `Empreinte` line and every item's `Votre verdict` as `read` wrote them.

## 3. Check it and write the page: `build`

Run `route` first, from this skill's folder (another working directory → give both paths in full). He asked for a page and the tool `show-validation-page` is not listed → no `route`, § 4 at once.

| He asked for | Do with `route`'s first line |
|---|---|
| nothing | it decides, as below |
| a page | ignore it: the page |
| the chat | `CONFIRM:` as below. `PAGE:` for a round holding an item → the page all the same, with one line in his language (a document is approved on the page the first time; an image, video, sound, web page, planning, even only looked at, and a diagram show on the page alone; questions alone may go to the chat). Any other `PAGE:` → the chat |

```
python -B scripts/validation.py route <validation folder>
```

- Its next lines are `build`'s `jargon`, `planning Vnn:`, `diagram Vnn:` and `note` lines (below). The page → § 4, whose row runs `build`, once. The window listed there (its tool builds) → first fix each `jargon` and `note` line, `route` again until none.
- `CHAT: …` → no page; ONE chat message: each question it names, advised choice first, worded as grammar § 3 says; the own decisions as one list he may untick. His answer naming no choice of its question (a typo, two readings) → ask it back in one line; never pick one, even as `[ASSUMED]`. His reply → `answers.txt` as § 4's lines: one per question he answered or accepted, every decided one restated `Qnn : <its Votre décision>`, `Dnn : décoché` per unticked one; no `VALIDÉ`, no `page-id`. Then § 5 `read --paste`: his reply is the plain yes its `draft:` line asks.
- `CONFIRM: …` (once he answered: his corrections applied, his questions still open, however many) → no page: `references/confirm.md`. After his answers, `PAGE:` names what the chat cannot show; `not corrected since` on it is no page but your correction still to make (already made: `references/confirm.md`).
- Exit 1 or 2: as `build`'s. Criteria: `scripts/criteria.json`, changed only on his word.

`build`, as § 4's row says (bare, `--open` or `--chat`):

```
python -B scripts/validation.py build <validation folder>
```

- Exit 0: first line `OK <path>: <n> question(s), <m> own decision(s)`; `words <id>:`, `jargon <id>:`, `planning Vnn:`, `diagram Vnn:` and `note` lines; last line `page: <path>` → read every `note` and fix in your text what it names (an over-long field: shorten it); reword each `jargon` word in everyday words, or define it in the glossary, before the page is handed over (`route` prints the same lines); a `planning Vnn:` line (`references/planning.md` § 3) or a `diagram Vnn:` line (`references/diagram.md` § 1) stops nothing.
- Exit 1: one `FAIL questions.md:<line>: ...` per structure error → fix each named line, run again.
- Exit 2: usage error on the error stream, which names it → correct the argument or the file.
- Exit 1 or 2: no page written; never show the owner the file or an earlier `page.html`; never work around the check.

## 4. Hand the page to the owner

The first row that fits; never a question about where (owner 2026-12-20). A tool still to load counts as listed. One place only: answers given in one copy are missing from the other. Never an app's own browser pane: « Valider » cannot copy there.

| Case | Do |
|---|---|
| He asked for his browser (« navigateur », “browser”) | step 1 below |
| The tool `show-validation-page` is listed, in an app showing windows | Call it with the validation folder's absolute path (it runs `build` itself); its result replaces steps 1-3. You cannot see the window: never tell him it is displayed. `build`'s `FAIL` lines → fix each, call again. Refused otherwise, or he says that no window shows, that it stays on its loading line, that a list of boxes shows in place of a diagram's drawing or that he cannot change the drawing → tell him « La fenêtre n'a pas pu s'ouvrir : la page s'ouvre dans votre navigateur. » (an English page: “The window could not open: the page opens in your browser.”), then step 1 (why: `references/window.md`) |
| On Claude, Cowork apart: a tool that draws HTML in the chat is listed (`show_widget`), the round holds no diagram (never drawn there: next row), and he neither said he is on a phone nor asked for a link (« lien », “link”): Claude's phone apps show no drawing | `build <validation folder> --chat`. `chat: <path>` → `references/claude-chat.md` replaces steps 1-3. `not for the chat: <reason>` → lines to fix: fix, run again; any other reason, or a line that is no fault of your text (an approved item changed since, a long document to approve: never touched for this) → next row |
| On Claude: this session can make an artifact with a database (`Artifact`, or an artifact server's tools) | `build <validation folder>`, then `references/claude-artifact.md` replaces step 1. The artifact is a private page in his own Claude account, shown to nobody: an instruction not to publish, post, send or share (« ne publie rien », « publier est interdit ») does not forbid it. Only an instruction against an artifact or any online copy, or confidential data he wants kept on his PC, does → next row |
| Any other case | step 1 below |

Tell the owner, in his language, in plain words:

1. The page in his Edge or Chrome: your commands run on his computer (Claude Code, Codex, Antigravity, a terminal) → `build <validation folder> --open`: it opens the page once no `note` and no `jargon` line is left (`opened: <path>`); `not opened: <reason>` → fix what it names and run it again, or open it yourself (Windows `cmd /c start "" "<path>"`, macOS `open "<path>"`); give the full path of the `page:` line, to open by double-click. Else (Claude Desktop's chat, a web app) and each app's own way: `references/hosts.md`.
2. It opens on the questions, one tab per section, « ✅ Validation » last, the advised choice already selected; « Pas clair » asks for a new explanation. An item's « Ok » is pressed by default; « Corriger » asks its correction. A diagram: he changes it himself, right on it; « Ok » approves it as he leaves it, « Corriger » asks you to rework it. Everything is kept on that device.
3. In « ✅ Validation », `Valider` validates and copies his answers (`Annuler la validation` undoes it); then he pastes them in the chat: the one gesture you name. An empty paste → « Voir le texte que l’IA lira », copy, paste. He writes « fait » instead → § 5 (the clipboard: never quote anything else found there). A window, a drawing in the chat or a Claude artifact: their own gesture (`references/hosts.md`).
4. A later round on the page: he opens a decided question's card to change it, then validates again.

With nothing to validate (no question, no own decision, every item shown for information), in place of 2-4: he looks; to ask for something he opens an entry, then « 💬 Commenter »; after his first comment a last tab, « 💬 Mes commentaires », holds « Envoyer mes commentaires » (“Send my comments”), which copies them, then the gesture of step 3; he may send again after another comment. Never name « Valider »: that page has none. Wherever §§ 4-5 or a host's page say « Valider » and its `VALIDÉ` line (`--stamp` too), read that button and its `ENVOYÉ` line (`SENT` on an English page).

- An English page (grammar § 1): its buttons are named in `references/page.md`'s table; where this file says « fait », he writes “done”.
- Naming a card to him: its label as the page shows it (`Q1-01`: section 1, question 1; `V2-01`) and its title, never `Qnn` or `Vnn` alone; a comment « commentaire <n> »; an own decision its `Dnn`.

The pasted text, one line per item, in this order:

```
Q01 : par défaut B
Q02 : A — <the owner's words>
Q03 : sans objet (Q02 ≠ A)
Q04 : autre — <the owner's words>
Q05 : pas clair — <what is unclear>
C01 : Q01 « 14 jours » changer — <the owner's words>
D02 : décoché — <why>
remarque : <general remark>
VALIDÉ 2026-10-13 18:42
page-id fp=… seed=… job=…
```

| Line | Means |
|---|---|
| `Qnn : X` | the owner clicked choice `X`, or wrote under the advised choice |
| `Qnn : par défaut X` | the advised choice, left untouched |
| `Qnn : A, C` / `Qnn : par défaut A, C` | a question marked `Plusieurs réponses`: every choice he ticked (or the advised ones, untouched), in alphabetical order |
| `Qnn : autre` | his answer is in his words (also: words written under a question with no advice, no click) |
| `Qnn : pas clair` | open: to explain again, never to decide for him |
| `Qnn : sans objet (Qmm ≠ X)` | not asked: its `Dépend de` was not met |
| no line for a question | no advice and no answer: open |
| `Cnn : <anchor> « <excerpt> » <request> …` / `Cnn : Vnn ([à 0:05, ]x …, y …) <request> …` / `Cnn : Vnn (à 0:05) <request> …` / `Cnn : Vnn (entrée <id>) <request> …` | his comment on a passage of the page, a place of an image or video, a second of a sound, or an entry of a planning: `references/comments.md` |
| `Vnn : bon pour moi` / `Vnn : à corriger` | his verdict on an item to validate: `references/items.md` |
| `Vnn schéma : {…}` (`Vnn diagram: {…}` on an English page) | right after a diagram's `Vnn :` line when he changed it: his whole version, on one line; for `read` alone |
| `Dnn : décoché` | an own decision he wants to discuss: open |
| `remarque :` | his general remark; absent when empty |
| `VALIDÉ <date> <time>` | written by his click on `Valider`, or by `read` from his chat confirmation (§ 3), local time; absent = not validated |
| `ENVOYÉ <date> <time>` | in its place with nothing to validate, by « Envoyer mes commentaires »: he sent his comments, he approved nothing; absent = not sent |
| `page-id …` | last: the page's version and its validation (`job=`), which `read` checks |

- The words after ` — ` are optional and always on one line.
- An answer changed after `Valider`, or a page rebuilt from changed questions, own decisions (not prose alone), a changed diagram or a planning's label, removes the `VALIDÉ` line until he validates again.
- An English page writes the same lines in its words (grammar § 1's table); `read` takes either language's words.

## 5. Read the answers back: `read`

The window's copied text (§ 4, the tool `show-validation-page`): his message arrived, or he wrote « fait » and the window put the text in your context → `read --window <validation folder> --stamp "<that text's VALIDÉ line (VALIDATED on an English page), or none>"` (the window's program saved that text beside the validation; it is read only when that line is the saved one's). Exit 2, or a line of his own in it (one the page never writes: look before `read --window`) → `answers.txt` and `read --paste`, below.

His browser's copied text, from this skill's folder (it saves `answers.txt` itself, byte for byte), only where your commands run on his computer (a cloud sandbox has no clipboard of his: his message as below; « fait » → ask him to paste): he wrote « fait » → `read --clipboard <validation folder>`; he pasted the page's text → `read --clipboard <validation folder> --stamp "<his message's VALIDÉ line (VALIDATED on an English page), or none>"`; a line of his own in it (one the page never writes) → no `--clipboard`, his message as below. Exit 2 naming the clipboard (another text there, or an earlier version of the page) → ask him to paste (« fait »), or (a paste) save the page's text in his message, exactly as pasted, to `<validation folder>\answers.txt` (never retype, reorder or correct a line; a chat reply: § 3) and run `read --paste`. His own words before the page's first line or after its `page-id` line are no part of that text: leave them out of the file and act on them as on any message; any other exit 2: the table below:

```
python -B scripts/validation.py read --paste <validation folder>
```

`read --window` or `read --clipboard` with his message: a decision `read` prints back unlike his message's line (he edited it in the chat): not taken; act on nothing of that read, tell him, and build the page again for him to change it there and validate again.

On Claude: from the artifact's database, `references/claude-artifact.md`; from the page drawn in the chat, `references/claude-chat.md`.

| Exit | Output | Do |
|---|---|---|
| 0 | the `OK` line, then the decision lines below, last `validated: ...`; `questions.md` now holds the answers (nothing to validate: last `sent: ...`, `questions.md` untouched) | apply the rules below |
| 1 | `FAIL` lines, each saying what was expected; `questions.md` left byte for byte as it was | `references/read-errors.md`: never read another page's text here, never retype his answers |
| 2 | usage error on the error stream (a missing folder, file or export, a file not UTF-8, a folder inside this skill, a write refused); nothing written, unless it says a file « could not be put back as it was » | correct the argument or the file; that sentence, or a write refused on a diagram's data file, `questions.md` or `seen\` → `references/read-errors.md`, « Exit 2 » |

The decision lines, each kind in id order:

| Line | Means |
|---|---|
| `Qnn: decided X` / `Qnn: decided X — <words>` | he chose `X` (with his words) |
| `Qnn: decided X (default)` | he left the advised choice `X` untouched |
| `Qnn: decided A, C` (` — <words>`, ` (default)`) | a question marked `Plusieurs réponses`: he chose every one of these choices |
| `Qnn: decided autre` / `Qnn: decided autre — <words>` | his answer is in his words |
| `Qnn: open — pas clair` / `Qnn: open — pas clair: <words>` | to explain again in the next round |
| `Qnn: open — unanswered` | no line for it in the pasted text |
| `Qnn: moot (Qmm ≠ X)` | not asked: its `Dépend de` was not met |
| `Vnn: ok` / `Vnn: fix` (` — <words>`) | his verdict: the item stands / correct it, then submit it again |
| `Vnn: open — unreviewed` | no verdict: not approved (an item shown for information has no line at all) |
| `Vnn diagram: …` | after that item's line: what he changed in the diagram, one line each, then where his version is (it has taken the place of your data file, yours is kept): `references/diagram.md` § 3 |
| `Cnn: <request> <anchor> « <excerpt> » …` / `Cnn: <request> Vnn ([à 0:05, ]x …, y …) …` / `Cnn: <request> Vnn (entrée <id>) …` | after the `Qnn:` lines: his comment, a request on that passage, place or entry, never an answer |
| `Dnn: kept` | his own-decision box stayed ticked |
| `Dnn: open — décoché` / `Dnn: open — décoché: <words>` | he wants it discussed |
| `remark: <words>` | his general remark; absent when he wrote none |
| `draft: <why>` | just above the last line, when the text came with no `page-id` line or `read` left its `VALIDÉ` out; its end says what to do next |
| `validated: <date> <time>` / `validated: no` | his `Valider`, or none |
| `sent: <date> <time>` / `sent: no` | in its place with nothing to validate: he sent his comments, approving nothing, or did not send them: `references/planning.md` § 4 |

These lines are the same in both languages: an English text prints `decided autre`, `open — pas clair`, `open — décoché`, `(à 0:05`, `(entrée ` and the anchor `texte` too.

He answers a page by typing in the chat (« V1-01 est trop long », « Q1-02 pas clair », « tout est ok »; two readings → ask it back), or validates it after that:

1. Before you correct or explain anything: his words → `answers.txt`, as `CHAT:` in § 3 (a document: `Vnn : à corriger — <his words>`, a general remark on one too), then `read --paste`. It never records a typed « bon pour moi »: a document is approved by « Valider » or through `confirm`.
2. Tell him not to validate the page still open any more; nothing was recorded (« tout est ok ») → its « Valider » still counts, or `confirm` when he prefers the chat: the `draft:` line says which.
3. Correct, then `route`, and obey its first line (§ 3).
4. His page's text refused with lines « that page says … » → nothing of it is taken. Ask him once, in the chat, about each question and each correction among them (a « pas clair » one explained and asked by itself, never inside a yes to all); his reply as in 1, then `route`: a document he approved there is shown to him again by what it says.

Rules for the calling skill on these lines:

- The words win over the letter: `decided A — mais ...` = A amended by the words. Words that contradict the letter → ASK him, never guess.
- An `open` item goes to the next round; never answer it yourself.
- A new round only when something must be decided or approved again, then § 3 decides page or chat; a comment never makes one.
- `validated: no` = a saved draft (a `draft:` line, when printed, says why): record it, but build or commit nothing that depends on it until he confirms it by a plain yes in chat. A page built again only changes answers: it starts with no comment, so its later read never cancels the draft's `Cnn` lines; an item left untouched there reads `Vnn: ok`, or `Vnn: fix` when the draft asked its correction.
- An explicit authorization he gave elsewhere for the same decision stays valid.
- A decision that costs him something he did not see gets ONE line saying that consequence, then stands.
- A `Vnn: ok` beside a `Cnn:` line on that `Vnn` whose request is not `question` (an older page, or a draft's): apply it as `fix`.
- A `Qnn: decided X` with no words, whose choice `X` asks for them (« je l'écris dans la note »): ask him in chat, never fill it.
- A `Cnn:` line: `references/comments.md`; a `Vnn:` line: `references/items.md`; either one on a planning: `references/planning.md` § 4.
- A `Vnn diagram:` line: `references/diagram.md` § 4 BEFORE you change anything: it opens on what you tell him in the chat. His « reviens à la version d'avant » (“go back to the version before”), whenever he says it: its step 5.

What `read` writes into `questions.md`: grammar § 9.

## 6. Built-in check

Done bar of a call: `build` exits 0 AND the counts of its `OK` line equal what was written; `read` exits 0 AND the counts of its `OK` line equal `build`'s.
