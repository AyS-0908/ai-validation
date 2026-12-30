# Questions file - grammar

Read §§ 1-4 in one read, from the top down to the heading `## 5.` (no search first), before writing `<project>\validation\<slug>\questions.md`; § 5 or § 6 when `build` prints a `FAIL` or a `note` line; § 9 to know what `read` writes. An item to validate: `references/items.md` (a planning: `references/planning.md`; a diagram: `references/diagram.md`); a comment line: `references/comments.md`. Checked by `build` (`SKILL.md` § 3); the owner's answers are written into it by `read` (§ 9).

## 1. Shape of the file

In this order:

0. One line `# Title`: it names the owner's page in about six words, its subject (`# Atelier vélo : page de réservation`), never what he does with it nor what this file is (the page says both). Without it the page is named after its folder. From the second round, the line right after it may hold `VALIDÉ <YYYY-MM-DD> <HH:MM>` (written by `read`, § 9). Anywhere else, or in another shape, that line is ordinary text.
1. Chapters `## n. Title`: plain explanation, in the owner's language. The first is the objective: at most 40 words, opening on « Valider … »: what he validates and what comes next (nothing to validate, every item shown for information: « Voir … », “See …” in an English file: what he looks at); a chapter states its rule or fact, never counts or sums up its questions (the page does). A chapter holding questions or items names its tab: its title is 3 words at most, small words (« le », « de », « à »…) aside, as a software tab names its screen (`## 2. Paiement`, `## 3. Les rappels`); the explanation goes in its text. A question chapter's text never repeats its heading (the page shows it above): one short sentence, or a bulleted list for several points. No chapter says how the page works (the advice already ticked, how to comment or to answer): the page says it. A glossary chapter when tool words appear: one line `- **<mot> :** <définition>` per word.
2. Questions: each one inside the chapter of the rule it concerns, as a quote block (lines starting with `> `).
3. `## Ce que je décide seul`: always present, may be empty.
4. `## Registre des décisions`: the last section.

- The page hides text before the first chapter (context goes in chapter 1); it shows each question chapter's heading, then its first paragraph as the fact.
  A glossary is titled `Lexique`, `Glossaire` or `Mots utilisés`; the page does not show it: each definition shows on its word where the page's text holds it (written as in the line, or with a final `s` or `x`).
  Chapters show paragraphs, `###`, lists, tables, quotations, fences, `---`, bold, emphasis, code; a link or an image is not rendered, HTML shows as text: `references/page.md` § 1.

The words in bold (`Aujourd'hui`, `Choix A`, `Mon conseil`...), the two section titles and the other fixed words of the table below are identifiers read by the script; what follows them is free text. Write them in the language of the person who answers the page: French for a French reader, English for any other (a third language included), never mixed in one file. The file's language is read from its two section titles (`## What I decide alone` and `## Decision register`: English; `## Ce que je décide seul` and `## Registre des décisions`: French): English when it holds more of the English ones, else French; its page, its copied text and what `read` writes follow it; a fixed word of the other language is read as an unknown one (§§ 5-6). This grammar writes the French words: an English file writes the English column wherever they stand, every shape kept (`**Qnn — …**`, `[effort: …]`, ` — `, a pasted line's ` : `, `« … »`, `→`), a label's colon with no space before it (`**Today:**`).

| French | English |
|---|---|
| `## Ce que je décide seul` | `## What I decide alone` |
| `## Registre des décisions` | `## Decision register` |
| `Lexique`, `Glossaire`, `Mots utilisés` (a glossary's title) | `Glossary` |
| `- **<mot> :** <définition>` (a glossary's line) | `- **<word>:** <definition>` |
| `Valider …` (the objective's opening) | `Validate …` |
| `Clé` | `Key` |
| `Aujourd'hui` | `Today` |
| `Ce qu'on a vu` | `What we saw` |
| `Plusieurs réponses : oui` | `Several answers: yes` |
| `Choix A` | `Choice A` |
| `aucun`, `petite correction`, `gros chantier`, `irréversible` (an effort tag's words) | `none`, `small fix`, `major work`, `irreversible` |
| `Enjeu` | `At stake` |
| `Mon conseil`, `Mon conseil : aucun` | `My advice`, `My advice: none` |
| `Dépend de` | `Depends on` |
| `Porte sur` | `About` |
| `Votre réponse précédente` | `Your previous answer` |
| `Votre décision` | `Your decision` |
| `Fichier` | `File` |
| `À vérifier` | `To check` |
| `Votre verdict` | `Your verdict` |
| `Pour information : oui` (a planning only looked at) | `For information: yes` |
| `Empreinte` | `Fingerprint` |
| `VALIDÉ` | `VALIDATED` |
| `ENVOYÉ` (nothing to validate) | `SENT` |
| `decided autre` (a register cell) | `decided other` |
| `par défaut` | `default` |
| `autre` | `other` |
| `pas clair` | `unclear` |
| `sans objet (Qnn ≠ X)` | `not applicable (Qnn ≠ X)` |
| `bon pour moi` | `approved` |
| `à corriger` | `to fix` |
| `décoché` | `unticked` |
| `remarque :` | `remark :` |
| `changer`, `ajouter`, `supprimer`, `question`, `réécrire` (a comment's request) | `change`, `add`, `remove`, `question`, `rewrite` |
| `texte` (a comment's anchor) | `text` |
| `(à 0:05` (a comment's second) | `(at 0:05` |
| `(entrée <id>)` (a comment's entry of a planning) | `(entry <id>)` |
| `schéma` (the line of a diagram he changed) | `diagram` |

From `par défaut` down, with `VALIDÉ` and `ENVOYÉ`: the words of the pasted text (`SKILL.md` § 4). `read` takes them in either column, and writes this file's words (§ 9).

## 2. A complete small file

```markdown
# Inscription en ligne

## 1. L'inscription

Valider la confirmation des inscriptions, expliquée en mots simples.

> **Q01 — Faut-il confirmer l'inscription par courriel ?**
> - **Clé :** une adresse mal saisie coupe tout contact avec l'inscrit.
> - **Aujourd'hui :** aucune confirmation n'est envoyée.
> - **Ce qu'on a vu :** trois adresses sur cent sont mal saisies.
> - **Choix A :** non, rien ne change [effort: aucun] — les adresses fausses restent dans le fichier.
> - **Choix B :** oui, un courriel avec un lien [effort: petite correction] — les adresses fausses sont écartées ; l'inscrit fait une étape de plus.
> - **Choix C :** oui, et les inscrits actuels sont effacés [effort: gros chantier, irréversible] — chaque inscrit actuel doit s'inscrire à nouveau.
> - **Enjeu :** la règle vaut pour chaque nouvel inscrit, dès sa première visite.
> - **Mon conseil :** B — le gain est net pour une étape courte.
> - **Votre décision :**

> **Q02 — Quel ton faut-il donner à ce courriel ?**
> - **Aujourd'hui :** sans objet, le courriel n'existe pas.
> - **Choix A :** sobre [effort: aucun]
> - **Choix B :** chaleureux [effort: aucun]
> - **Enjeu :** c'est une question d'image, sans effet sur le fonctionnement.
> - **Mon conseil :** aucun — c'est une affaire de goût.
> - **Dépend de :** Q01=B
> - **Votre décision :**

## Ce que je décide seul

- [x] **D01 —** Le lien de confirmation reste valable sept jours : c'est l'usage courant.

## Registre des décisions

| Q | Item | Reco | Ruling |
|---|---|---|---|
| Q01 | Confirmation par courriel | B | pending |
| Q02 | Ton du courriel | aucun | pending |
```

## 3. One question

- Title line: `> **Qnn — <title written as a question>**`: one question, never how to answer it (the page says it). It opens the question. A quote block with no such line is a quotation and is left alone.
- Wording, for a reader who neither codes nor knows the tools: each question understood alone, in everyday words, short. The title, `Clé`, `Aujourd'hui`, `Ce qu'on a vu`, `Enjeu`, each effect and the reason of `Mon conseil` are complete sentences; the title a whole question with its verb (« Quel ton faut-il donner à ce courriel ? », not « Quel ton pour ce courriel ? »); a choice names its option in a few plain words. No jargon: no code, file, tool or skill name, no English term or acronym he would not say himself; a word that must stay goes in the glossary (§ 1), defined in plain words.
- Then the labels, one per line, in this fixed order (evidence before advice):

| Label | Required | Holds |
|---|---|---|
| `Clé` | no: only on a question the owner must not skim, 5 at most per file | one line of at most 20 words: why he must not skim it (shown on the « ❗ » before its title) |
| `Aujourd'hui` | yes | what is true now, in at most 40 words |
| `Ce qu'on a vu` | no: leave the whole line out when there is no evidence | the evidence, in at most 40 words |
| `Plusieurs réponses` | no: only when the owner may tick several choices | `oui` |
| `Choix A` to `Choix D` | 2 to 4 lines | one option, then its effort tag, then optionally ` — ` and its effect (at most 25 words) |
| `Enjeu` | yes | what holds whatever the choice (what one choice changes goes in its effect), in at most 40 words |
| `Mon conseil` | yes | a choice letter or `aucun`, then ` — ` and a one-line reason |
| `Dépend de` | no | `Qnn=X`: the question is moot unless question `Qnn` is answered `X` |
| `Porte sur` | no | `Vnn`: the item (§ 11) the choices are about: its change asks the question again until `read` has taken the answer; after it, ask it again yourself (`SKILL.md` § 2, a later round) |
| `Votre réponse précédente` | no: a later round only | the owner's earlier answer, moved here from `Votre décision` to ask the question again (`SKILL.md` § 2, a later round) |
| `Votre décision` | yes | nothing: the writer leaves it empty (after `read`: the owner's answer, § 9) |

- Choices: 2 to 4. A 5th choice means two questions. Never write `Autre` or `Pas clair` as a choice: the page adds both to every question.
- A question whose every choice leads to the same work is not asked: an own decision (§ 4), or nothing.
- Effort tag: the last thing of the choice, `[effort: <level>]` or `[effort: <level>, irréversible]`. `<level>` = the effort to rework the subject with this option: `aucun`, `petite correction` or `gros chantier`. Add `irréversible` when the option cannot be undone.
- Effect: right after the effort tag, a dash (`—`, `–` or `-`), then one line saying what this choice changes for the owner. Give one to every choice of the question, or to none. Any other text after the tag is not an effect (§ 6); a dash written before the tag is part of the choice's text.
- `Mon conseil : aucun`: a question of taste. No advice is given.
- `Plusieurs réponses : oui`: the owner may tick several choices (several days, several channels). `Mon conseil` may then name several letters in alphabetical order, joined by `, ` (`A, C — <reason>`); every answer of § 9 may too (`A, C`, `par défaut A, C`). Without this line, one answer.
- `Dépend de`: one dependency per question, on a question of the SAME file; on a question marked `Plusieurs réponses`, `Qnn=X` is met when `X` is among its letters.
- A field may run over several `> ` lines: a line that starts with no label continues the field above it.

## 4. Own decisions and register

- `## Ce que je décide seul`: one line per decision taken without asking, `- [x] **Dnn —** <decision> : <one-line reason>`.
- `## Registre des décisions`: a table `Q | Item | Reco | Ruling`, one row per question, every `Ruling` = `pending`.
- Ids: `Q01`, `Q02`... for questions, `D01`, `D02`... for own decisions. An id is stable and never reused: a new item takes the next free number.

## 5. What `build` refuses (exit 1, the line named)

1. A required label is missing.
2. A label is written out of the fixed order.
3. Fewer than 2 choices, or more than 4.
4. `Mon conseil` names no choice of its question (neither one of its letters nor `aucun`).
5. `Dépend de` names a question that is not in the file.
6. `Dépend de` names a letter that is no choice of the question it names.
7. An id (`Qnn` or `Dnn`) is used twice.
8. An effort tag holds a word outside `aucun` / `petite correction` / `gros chantier` / `irréversible`.
9. The section `## Ce que je décide seul` is missing.
10. The section `## Registre des décisions` is missing.
11. A question depends on itself, or the dependencies form a cycle: none of those questions could ever be answered.
12. Two choices of one question are written with the same letter (`Choix B` twice, in any letter case): the page and the pasted answers name a choice by its letter.
13. `Votre réponse précédente` and `Votre décision` both hold a value: the page cannot tell a decided question from a reopened one.
14. A `Clé` holds no words: its « ❗ » would show no reason.
15. `Porte sur` names an item that is not in the file.
16. `Plusieurs réponses` holds anything but `oui`; on such a question, `Mon conseil` names a letter twice.
17. A chapter holding questions or items whose title holds more than 3 words, small words aside: its tab's name (§ 1), on its heading.

The named line is the 1-based line of `questions.md`, counted on LF, CRLF or CR line ends; a cycle is reported once.

`read --paste` refuses the same list but 17 (answers given on a page built before are read back), and writes nothing.

## 6. What `build` only reports (`note` lines, exit 0)

- a choice with no effort tag; an effort tag that is not the last thing of the choice and is not followed by a dash and an effect (read as plain text); an effort tag without exactly one level;
- more than 5 questions marked `Clé` (on the `Clé` line of the 6th); a `Clé` over 20 words; an effect over 25 words; an `Aujourd'hui`, `Ce qu'on a vu` or `Enjeu` over 40 words; a question where some choices carry an effect and others none (on the first choice with none);
- a `Dépend de` (or `Porte sur`) empty or not written `Qnn=X` (`Vnn`): read as none; followed by more text: that text ignored;
- question labels in a quote block with no title line above them (not read as a question);
- a label the grammar does not know; a label written twice (the first is read); choice letters that are not A, B, C... in order;
- a line of `## Ce que je décide seul` that is not a decision line nor the `Votre décision` line under one (not shown on the page), or a decision line written outside that section (neither is counted);
- a question title holding more than one `?` (§ 3);
- a card he could not answer: a question with an empty title, an empty `Aujourd'hui`, `Enjeu` or choice; an own decision with no words after its id, or written `- [ ]` (read as `- [x]`: the page shows it ticked);
- a chapter's first line of text (a paragraph or a list item) opening on the chapter's own title, its number, bold, emphasis and letter case aside, then `:` or nothing: the page shows that heading right above it (§ 1); not the first introduction chapter, whose heading the page does not show, nor a glossary;
- an objective (the first introduction chapter, which the page shows under its title) over 40 words, its text whole, counted as Python `split()` counts (on its heading; § 1);
- a line of a glossary not written `- **<mot> :** <définition>` (a quotation, a fenced block, a `###` there: on its first line; none is shown); a glossary word the page's text never holds (its chapters, questions and own decisions; never a title, an item's text or `code`);
- a question with no register row; a register row whose id is no question and no own decision; the register written before the own decisions;
- a file with no question and no item;
- prose (the title, the chapters, the questions' titles, fields, choices and advice, the own decisions) written in the other language than the fixed words (§ 1): at least 10 everyday words of the other language (« the », « you »… or « vous », « pour »…) and 3 times as many as of its own; the page would show its buttons in the language of its fixed words (on the own-decisions title; `route` prints it too); the fixed words follow the reader (§ 1), never the prose: a French reader of English material keeps the French ones;
- a `Votre décision` holding none of the answers the page writes (`X`, `X — <words>`, `par défaut X`, `autre`, `pas clair`, `sans objet (Qnn ≠ X)`, each as § 9 writes it; on a question marked `Plusieurs réponses`, `X` may be several letters): the page shows the question open, as if empty;
- an own decision still carrying `décoché` (§ 9) in a file that holds a `VALIDÉ` line after the title or a `Votre réponse précédente` with a value: a later round that forgot to turn it into a question (`SKILL.md` § 2, a later round).

After the `words <id>:` lines (`route`: after its first line, these lines and then every `note` line, as `build` prints them), one line `jargon <id>: <label> « <token> »` per word of § 3's jargon in what he reads (the objective, `<id>` `objectif`; a question's title, rows, choices, effects and reason; an own decision): an inline code span, a file name, a path, a `snake_case` or `camelCase` identifier, or a tool word (`api`, `commit`, `fallback`…); never a word the glossary defines. Information only, never a `note`, never counted.

## 7. Spellings `build` accepts

- line ends LF or CRLF; a UTF-8 byte-order mark at the top of the file;
- before the colon of a label: a space, a no-break space, or nothing; the colon inside or just after the bold;
- after an id: `—`, `–` or `-`;
- a straight or a typographic apostrophe; any letter case and missing accents in a label, a section title or an effort word;
- spaces around the `=` of `Dépend de`; section titles numbered (`## 6. Ce que je décide seul`);
- text inside a fenced code block is never read: an example pasted there is not a question, and a section title there is not the section.

## 8. The page

This file as the page shows it: `references/page.md`, read when explaining or maintaining the page.

## 9. What `read` writes

`read --paste` (`SKILL.md` § 5) writes the owner's answers into this file, and nothing else but the last bullet's files (nothing under an item shown for information; nothing at all in a file with nothing to validate):

- `> - **Votre décision :** <answer>` under each question: the line's quote mark, bullet and label are kept as written; `<answer>` is what follows `Qnn : ` in the pasted text (`B — <words>`, `par défaut A`, `pas clair — <words>`, `sans objet (Q02 ≠ A)`...); left empty when the text has no line for the question. On a question marked `Plusieurs réponses`, `X` may be several letters in alphabetical order, joined by `, ` (`A, C — <words>`, `par défaut A, C`); `read` refuses a list on any other question, and a letter written twice or out of order.
- A reopened question that gets an answer: its `Votre réponse précédente` is emptied (its label line stays, the lines its value ran on to go, as for any value `read` replaces), or the file would break rule 13. With no line for it, the earlier answer stays: the question is still open.
- The register: the `Ruling` cell (the last one, or the one under the header's `Ruling` when a column of yours stands after it) of each row of a question becomes `decided X`, `decided X (default)`, `decided autre`, `open` or `moot` (`X`: every letter, `decided A, C`); of each row of an own decision, `kept` or `open`. The other cells and the rows of unknown ids are left as written.
- Under each unticked own decision, one line, two spaces then `**Votre décision :** décoché` or `**Votre décision :** décoché — <words>`. The decision line itself is left as written.
- `VALIDÉ <YYYY-MM-DD> <HH:MM>` alone on the line after the first `# ` title (on line 1 when the file has no title), when the pasted text holds it and its `page-id` line, or when it ends on the `chat-id` line `confirm` prints (`read` writes the time of the reading).
- `CHAT <date> <time>` in that same place, in both languages, never written by you: words he typed in the chat changed an answer once his page was built. A page built before it is never taken again; the next text of a page or of `confirm` removes it.
- After words typed in the chat (no `page-id` nor `chat-id` line): an item they do not name, or name `bon pour moi`, keeps its lines below; words that change no answer (a remark alone) write nothing at all.
- `> - **Votre verdict :** <verdict>` under each item to validate (§ 11), as `Votre décision` is written: `<verdict>` is what follows `Vnn : ` in the pasted text (`bon pour moi` only with its `page-id` or `chat-id` line); left empty when the text has no line for the item.
- Right under a `Votre verdict` it fills, `> - **Empreinte :** <16 hexadecimal digits>` (the verdict line's own quote mark and bullet): the item's own fingerprint (§ 11), so that a later `build` takes `bon pour moi` only for that version of the item. The verdict line itself stays whole.
- A diagram he changed on the page: with its `Votre verdict`, his version in the place of its data file; the file as it was and his version are first kept in `seen\`, as `<Vnn>.before-<k>.json` and `<Vnn>.his-<k>.json`.

Each `read` first removes what an earlier one wrote (those values and cells, the `**Votre décision :**` lines right under the own decisions, a `VALIDÉ` or `CHAT` line right after the title, every `Empreinte` line of an item), then writes again: never stacked. An earlier answer it emptied is not restored. Every other line keeps its bytes and its own line end; an added line takes the file's first line end; a byte-order mark stays. A text copied again from the page that was read is then refused when it would change the file (`SKILL.md` § 5), but for a diagram he changed again there, his other answers the same, while its data file is still the version his last text left; a page built after `read` starts from the answers written in the file (`references/page.md`).

## 10. Comment lines

`references/comments.md`: read when the owner's answers hold a `Cnn` line.

## 11. Items to validate

`references/items.md`: read before writing an item (a text, image, video, sound or web page he approves as written). A planning, to approve or only to look at: `references/planning.md`. A diagram: `references/diagram.md`.
