# Items to validate (grammar § 11)

Read before writing an item in `questions.md`. The file's other rules: `references/grammar.md`.

A deliverable the owner must approve as written (a message, a page's text, an extract of a document, an image, a short video, a sound, a web page or a clickable mock-up): its text, image, video, sound or page goes into a file beside `questions.md`, and `questions.md` gets one item for it. The page shows it as a card among the questions (`references/page.md`).

The item, in a chapter among the questions, is a quote block:

```markdown
> **V01 — Le message de rappel**
> - **Fichier :** rappel.md
> - **À vérifier :** il se lit d'un coup d'œil et dit comment annuler.
> - **Votre verdict :**
```

- Title line: `> **Vnn — <title>**` opens the item, wherever a `Qnn` title opens a question (grammar § 3), inside a question's quote block too. Ids `V01`, `V02`…, never reused (grammar § 4); `Q01` and `V01` are two ids.
- Then its labels, in this order: `Fichier` (required): the file's name, in the folder of `questions.md`: a text, `.md` or `.txt`, in UTF-8 (a byte-order mark, LF or CR LF allowed), holding text; or an image, `.png`, `.jpg`, `.jpeg`, `.webp` or `.gif` (never `.svg`: an SVG can carry a script), at most 2 MB (2,097,152 bytes: the page carries it inside itself), its bytes the kind its name says (PNG, JPEG, WebP, GIF); or a video, `.mp4` or `.webm` (never `.mov`, `.avi`, `.mkv`: Edge or Chrome may not play them; nor a QuickTime movie under `.mp4`), at most 10 MB (10,485,760 bytes), its bytes the kind its name says (MP4: `ftyp` at byte 4, not the brand `qt  `, nor a still image or a sound: `heic`, `heix`, `mif1`, `msf1`, `avif`, `avis`, `M4A `, `M4B `, `M4P `; WebM: `1A 45 DF A3` at byte 0); or a sound, `.mp3` or `.wav` (never `.ogg`, `.m4a`, `.aac`, `.flac`), at most 10 MB (10,485,760 bytes), its bytes the kind its name says (MP3: `ID3` at byte 0, or the header of an MPEG audio Layer III frame, byte 0 `FF` and byte 1 `FB`, `FA`, `F3`, `F2`, `E3` or `E2` (never `FF FE`, a UTF-16 text, nor `FF F1` / `FF F9`, an AAC stream); WAV: `RIFF` at byte 0 and `WAVE` at byte 8); or a web page, `.html` or `.htm` (a mock-up, a site page), in UTF-8 (a byte-order mark allowed), at most 2 MB (2,097,152 bytes), holding `<html`, `<body` or `<!doctype html` (any letter case): the page shows it in a frame where it runs its own script and loads nothing from outside itself, so it is one self-contained file; its script cannot reach the review page and gets no storage (`localStorage`, cookies: refused); a script, a meta refresh or a form that takes the frame elsewhere gets the page loaded again; hand a page the calling skill or the owner wrote, never one from elsewhere; `À vérifier` (optional): what the owner should look at in the item, never how to comment it (the page says it); `Votre verdict` (required): left empty by the writer (after `read`: the owner's verdict, grammar § 9). `Empreinte` is written by `read` alone (grammar § 9), in no order: leave it as it is.
- No register row: the verdict is written under the item.

`build` refuses (exit 1, the line named; `read` refuses the same, writing nothing): a missing `Fichier` or `Votre verdict` (on the title line); a label out of this order; a `Fichier` naming no file, a path (a `/`, a `\`, a `:`, or a name starting `..`), a file of another kind, `questions.md`, `answers.txt`, `page.html`, `page.chat.html` or `validation.id` (files `build` and `read` write: the page's fingerprint would move after each `read`), a file not in this folder (or a link out of it), a file unreadable, not UTF-8, or holding no text; an image empty, over 2 MB, or whose bytes are not the kind its name says (another image kind, text, markup, an SVG); a `.mov`, `.avi` or `.mkv` video; a video empty, over 10 MB, or whose bytes are not the kind its name says (a QuickTime movie, a still image or a sound, another video kind, an image, text); an `.ogg`, `.m4a`, `.aac` or `.flac` sound; a sound empty, over 10 MB, or whose bytes are not the kind its name says (the other sound kind, an image, a video, markup, text); a web page empty, over 2 MB, not UTF-8, holding none of those tags, or whose bytes are an image, a video or a sound; `build` only (`read` writes no page): a page that would weigh more than 16 MB (16,000,000 bytes, the limit of a Claude artifact page: its images, videos, sounds and web pages are inside it), on the `Fichier` line of the item at which it goes over, naming each image, video, sound and web page with its size: make the files lighter, or leave `Vnn` and the items after it for a later round (`SKILL.md` § 1: a stage keeps one folder); a `Vnn` used twice (the line names the second); a `Votre verdict` holding anything but nothing or a verdict as copied below.

`note` lines (exit 0): a text over 2,000 words, on the `Fichier` line; a label an item does not know; a label written twice (the first is read); on the `Empreinte` line, a value that is no 16 hexadecimal digits (the verdict read as written), or a `bon pour moi` given on another version of the item (its file or title changed since: the page asks it again). With items, the `OK` line of `build` and `read` ends `, <k> item(s) to validate`.

The page's fingerprint counts each item by its id, its title and its file's text (line ends and byte-order mark aside) or an image's, a video's, a sound's or a web page's raw bytes; each item also has its own (its id, title and file), which `read` writes as `Empreinte` (grammar § 9). A changed item (file or title) is asked again (`references/page.md` § 1). `read --db` refuses documents written before the change. A file with no item keeps its fingerprint.

The copied line (`SKILL.md` § 4), after the question lines and before the comment lines: `Vnn : bon pour moi[ — <words>]` or `Vnn : à corriger[ — <words>]`, in lower case. No line for an item: not reviewed. A later round where only his corrections were applied is confirmed in the chat instead (`SKILL.md` § 3, `CONFIRM:`): the same lines, from the skeleton `confirm` prints, ending on its `chat-id` line. On Claude, one document `vNN` (`q` = `Vnn`). A comment on the item's text, or on a point or a frame of its image, or of its video at a second, or on a second of its sound, or on an element of its web page, is a comment line anchored `Vnn` (`references/comments.md`).

Example: `V01 : à corriger — trop long pour un SMS`

What `read` refuses of a verdict line (exit 1, the line named, nothing written): `references/page.md`.

The decision line (`SKILL.md` § 5), in id order, after the `Qnn:` lines and before the `Cnn:` lines: `Vnn: ok[ — <words>]` (for `bon pour moi`), `Vnn: fix[ — <words>]` (for `à corriger`), or `Vnn: open — unreviewed` (no line). `read` writes the verdict as pasted after `Votre verdict :` (grammar § 9).

What the calling skill does with it:

- `ok`: the item stands as written.
- `fix`: apply its words and the comments anchored on it (`references/comments.md`) to the file, then submit it again in a later round: the corrected file, its `Votre verdict` kept as `read` wrote it (the page shows a changed file afresh; emptied, the round never goes to the chat: `SKILL.md` § 3 `CONFIRM:`).
- `open — unreviewed`: not approved; ask again in the next round, never take it as approved.
- `validated: no` holds a verdict as any other line (`SKILL.md` § 5).
