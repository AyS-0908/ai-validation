# A planning on the page

Read before writing an item that shows a planning: entries with a date (appointments, tasks, deliveries, menus…). The page shows them as a month and a list, with a window for each entry. The other kinds of item: `references/items.md`. You write one data file beside `questions.md` (`.json`, UTF-8, at most 2 MB, named as `Fichier` asks: a name, never a path), then one item naming it, for one of two usages: he **approves** the planning (a verdict, as on any item), or he only **looks** at it (no verdict). In both he may comment one entry; the comment comes back with that entry's id.

## 1. The data file

| Key | Required | Holds |
|---|---|---|
| `type` | yes | `"planning"` |
| `read_at` | yes | when you read the source, `YYYY-MM-DD HH:MM`, his local time: the page says it. Never the time of `build` |
| `labels` | no | what the two criteria are called: `group` and `place`, each 1 to 24 characters. Absent: « Groupe », « Lieu » (“Group”, “Place” on an English page) |
| `statuses` | no | each status name with its colour: `green`, `blue`, `amber`, `red`, `violet`, `grey` or `dim` (pale and struck through: an entry that no longer counts). Its order is the legend's |
| `entries` | yes | an array of entries, in any order; may be empty |

| Key of an entry | Required | Holds |
|---|---|---|
| `title` | yes | one line, at most 200 characters |
| `id` | no, but give it | your own reference for the entry, unique in the file: 1 to 64 characters, none of `(` `)` `«` `»`, no space at its ends, not opening on `#`; or a whole number, 0 or more. Absent: `#<n>`, its rank in the file |
| `date` | no | `YYYY-MM-DD`. Absent: shown under « Sans date » |
| `time` | no | `HH:MM`, 00:00 to 23:59 |
| `group`, `place` | no | the two criteria, one line each, at most 60 characters: the page filters on `group` |
| `status` | no | one line, at most 60 characters: the page filters on it |
| `text` | no | plain text, its line breaks kept, shown as written (no Markdown, no HTML) |
| `images` | no | an array of file names in the same folder: `.png`, `.jpg`, `.jpeg`, `.webp` or `.gif`, 2 MB each at most: give light copies |
| `link` | no | one address starting `http://` or `https://` |

An optional key holding `null`, `""` or spaces is read as absent; an absent field takes no room on the page. A status with no colour gets one, by its first entry in the file: blue, green, amber, violet, red, then grey.

```json
{
  "type": "planning", "read_at": "2027-01-12 08:30",
  "labels": {"group": "Intervenant", "place": "Lieu"}, "statuses": {"Confirmé": "green", "À confirmer": "amber"},
  "entries": [
    {"id": "r3", "title": "Devis de la cuisine", "date": "2027-01-12", "time": "09:30", "group": "Camille", "place": "Visio",
     "status": "À confirmer", "text": "À préparer :\n- le plan de la cuisine ;\n- deux prix.", "images": ["plan-cuisine.png"]},
    {"id": "r4", "title": "Livraison des meubles", "date": "2027-01-12", "time": "14:00", "group": "Sacha", "status": "Confirmé"},
    {"title": "Visite de fin de chantier", "group": "Camille", "link": "https://exemple.test/chantier"}
  ]
}
```

## 2. The item in `questions.md`

To approve, as any item (`À vérifier` optional; to write it this file is enough, `references/items.md` is not needed; a file with no question keeps both end sections, empty, as below):

```markdown
> **V01 — Les rendez-vous de janvier**
> - **Fichier :** planning.json
> - **À vérifier :** personne n'a deux rendez-vous à la même heure.
> - **Votre verdict :**
```

To look at only: `Pour information : oui` in place of `Votre verdict` (`For information: yes` in an English file), on a planning only, never both labels. With nothing else to validate, the objective opens on « Voir … » (“See …”) and both end sections stay, empty:

```markdown
# Rénovation : rendez-vous de janvier

## 1. Objectif

Voir les rendez-vous prévus en janvier et ceux déjà tenus.

## 2. Planning

Trois rendez-vous ; un n'a pas encore de date.

> **V01 — Les rendez-vous de janvier**
> - **Fichier :** planning.json
> - **Pour information :** oui

## Ce que je décide seul

## Registre des décisions
```

## 3. What `route` and `build` print

- `FAIL` on the `Fichier` line: a mistake in the data file, naming the key and the entry (its rank, its id); `note` on that line: an unknown key, a status missing from `statuses`, a status no entry uses. Fix the file.
- `planning Vnn: …`: an image not shown (he reads « Image absente : <name> » in its place), images left out because the page would pass 16 MB, no entry, over 300 entries, statuses sharing grey. Not a mistake: go on, the page still opens; tell him only what he would miss.
- `<k> item(s) shown for information`: the items to look at only. They always go to the page, never to the chat.

## 4. What to do with his answers

- A comment names one entry by its id: `C01: change V01 (entrée r3) — <words>`. Apply it to that entry in your own source (your spreadsheet, your file), never in the page; `question`: answer in the chat. A change that costs or cannot be undone: confirm it in the chat first.
- To approve: `V01: ok`, or `V01: fix`: correct the data file and submit the item again in a later round, always on the page.
- To look at only, he says he looked and commented nothing: nothing to read, go on (the page shows a button only after a first comment).
- To look at only, he sent comments: the last line is `sent: <date> <time>` (he sent his comments: nothing is approved) or `sent: no` (ask him a plain yes in the chat first). Nothing is written into `questions.md`: the same folder can be shown and sent again. So `read --clipboard` with no `--stamp` cannot tell a text already read from a new send: the same time as the last `sent:` → ask him to paste his text. A later send carries every comment still on the page and his remark, those already sent with the same `Cnn` and words: apply only what you have not applied yet.
- Rewrite the data file only for a new `build`: comments written on an earlier version of the planning are refused, and he comments the new page. The source read again for the same subject: same folder, `build` again. The same data, whatever `read_at`, keeps his verdict and his unsent comments; changed data starts afresh. The label changed (`Pour information` put or taken away) on a page he already validated or sent: that stamp is gone with no line on the page: tell him to press the button again.

## 5. What it cannot do

No week or day view, duration, end date, repeat or time zone; no change made on the page, nothing written into a spreadsheet; no video nor sound in an entry (a link, or an item of its own); all the page's files under 16 MB; a page never refreshes itself. Where it shows: his Edge or Chrome, and Claude's link (a phone too), whole; the window inside ChatGPT or Antigravity, whole, the list first when narrow, a link may not open; drawn inside the Claude chat, only with no image and at most 30,000 characters, never on a phone; an app's own browser pane or text in the chat, never.
