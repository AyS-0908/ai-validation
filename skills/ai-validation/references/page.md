# The page - what it shows of the questions file

Read when explaining the page to the owner or maintaining it; before a later round, its § Kept and asked again. What the writer of `questions.md` follows is `grammar.md` (items: `items.md`, `planning.md`, `diagram.md`; comments: `comments.md`).

## Kept and asked again

- The browser keeps answers per validation (its folder's `validation.id`), not per file: a moved folder keeps them on that device; another browser or PC starts empty. Only the pasted text, or on Claude the artifact's database, travels.
- Rebuilding a changed `questions.md` with no answer yet keeps given answers while their question is the same; what is asked again: § 1 below; `VALIDÉ`: `SKILL.md` § 4.
- A `questions.md` holding answers (a later round) builds from them (an item's `à corriger` only on an unchanged file); browser-kept ones count only if kept for that very validation and round.
- A planning's label changed (`Pour information` put or taken away), then `build`, the data untouched: his stamp (`VALIDÉ` or `ENVOYÉ`) goes with no line saying so and the button waits for him: a stamp covers only what the page asked when he pressed it. In a round whose file holds no answer yet, his answers and comments stay, except that planning's own « Corriger » and its words, off the page and its text while it is look-only (back with the verdict; lost on Claude's database read from another device); in a later round: the bullet above.
- A text item marked « changed » that should not be: remove its copy in `seen\`, never edit it.

## Labels in French and English

The labels below are the French page's. A `questions.md` written in the English words (`grammar.md` § 1) builds the same page in English: these labels as the table says, its other texts in the same plain English, a decimal point (0:05.3, 0.25×), its copied text in the English words of `grammar.md` § 1.

| French | English |
|---|---|
| Valider | Validate |
| Annuler la validation | Undo validation |
| Copier vos réponses | Copy your answers |
| Voir le texte que l’IA lira | See the text the AI will read |
| ✅ Validation | ✅ Validation |
| Ce qui reste | What remains |
| Cartes pas encore ouvertes | Cards not opened yet |
| Mes commentaires (n) | My comments (n) |
| voir / modifier / supprimer | view / edit / delete |
| Autres remarques | Other remarks |
| ☑️ Décisions IA | ☑️ AI decisions |
| 💬 Commenter | 💬 Comment |
| Contexte | Context |
| Suivant : <the next tab> | Next: <the next tab> |
| Carte suivante | Next card |
| Statut actuel | Current status |
| Ce qu'on a vu | What we saw |
| À considérer | To consider |
| Mon conseil | My advice |
| conseillé | advised |
| Votre décision | Your decision |
| Votre décision : plusieurs réponses possibles | Your decision: you may pick several |
| Autre réponse | Other answer |
| Pas clair | Unclear |
| Commentaires (optionnel) | Comments (optional) |
| Votre réponse précédente | Your previous answer |
| Reprendre cette réponse | Use this answer again |
| à traiter | to deal with |
| pas clair | unclear |
| sans objet (Q1-02 ≠ A) | not applicable (Q1-02 ≠ A) |
| rouverte : à revoir | reopened: review again |
| nouvelle : à voir | new: to review |
| Ok / Corriger | Ok / Fix |
| à corriger | to fix |
| À vérifier | To check |
| Votre avis : bon pour moi | Your verdict: approved |
| Votre avis précédent | Your previous verdict |
| ✏️ Modifié depuis votre dernière lecture | ✏️ Changed since you last read it |
| Commenter ce passage | Comment on this passage |
| Commentaire n | Comment n |
| Nouveau texte | New text |
| Commentaires - Questions | Comments - Questions |
| C'est une question (rien à modifier) | It's a question (nothing to change) |
| Enregistrer / Annuler / Supprimer | Save / Cancel / Delete |
| Lecture / Pause / Plein écran | Play / Pause / Full screen |
| Quitter le plein écran | Exit full screen |
| Vitesse | Speed |
| Commenter à ce moment | Comment at this moment |
| Commentaires / Test | Comments / Test |
| Ordinateur / Téléphone | Computer / Phone |

### The words of a diagram

`{…}`: what the page fills in. The same strings as the page's code (`scripts\page_template.html`): change them together. The words inside the frame are the editor's own (`scripts\diagram_kit.js`).

| French | English | Where |
|---|---|---|
| « Ok » approuve le schéma tel que vous le laissez. | “Ok” approves the diagram as you leave it. | over the diagram |
| Cliquez dans le schéma pour le modifier | Click in the diagram to edit it | on the diagram, before his first click in it |
| Annuler mes modifications | Undo my changes | the button, once he changed something |
| Rétablir mes modifications | Restore my changes | the same button, after his press on it |
| Vos modifications ({n}) | Your changes ({n}) | under the diagram, over the lines below |
| boîte renommée : « {a} » devient « {b} » | box renamed: “{a}” becomes “{b}” | a change |
| boîte ajoutée : « {a} » | box added: “{a}” | a change |
| boîte supprimée : « {a} » | box removed: “{a}” | a change |
| flèche supprimée : « {a} » vers « {b} » | arrow removed: “{a}” to “{b}” | a change |
| flèche ajoutée : « {a} » vers « {b} » | arrow added: “{a}” to “{b}” | a change |
| texte de flèche : « {a} » devient « {b} » | arrow text: “{a}” becomes “{b}” | a change |
| note : « {a} » | note: “{a}” | a text he wrote beside the boxes |
| boîtes déplacées, rien d'autre ne change | boxes moved, nothing else changes | alone: places or sizes only |
| Schéma vide : vos modifications ne seront pas transmises. « Annuler mes modifications » rétablit le schéma de départ ; pour tout refaire, choisissez « Corriger » et dites pourquoi. | Empty diagram: your changes will not be sent. “Undo my changes” brings back the starting diagram; to start over, choose “Fix” and say why. | in red: no box left with a text |
| Schéma trop grand (200 boîtes et 400 flèches au plus) : vos modifications ne seront pas transmises. | Diagram too large (200 boxes and 400 arrows at most): your changes will not be sent. | in red |
| Une boîte n'a pas de texte : elle ne sera pas transmise, ni ses flèches. | A box has no text: it will not be sent, nor its arrows. | in red |
| Un texte dépasse {n} caractères : la suite ne sera pas transmise. | A text is over {n} characters: the rest will not be sent. | in red: a box's (500), an arrow's (100) |
| Une flèche part d'une boîte et y revient : elle ne sera pas transmise. | An arrow starts from a box and comes back to it: it will not be sent. | in red |
| Deux flèches relient les mêmes boîtes dans le même sens : une seule sera transmise. | Two arrows join the same boxes the same way: only one will be sent. | in red: two arrows from one box to another, the first kept, with its text or else the second's |
| Une flèche n'est reliée qu'à une boîte : elle ne sera pas transmise. | An arrow is tied to one box only: it will not be sent. | an arrow with a loose end |
| Le schéma ne s'ouvre pas : vos modifications ne seront pas transmises. Rechargez la page pour les retrouver. | The diagram does not open: your changes will not be sent. Reload the page to find them again. | in red, under the list: the editor failed while he had changes |

### The words of a planning, and of a page with nothing to validate

`{…}`: what the page fills in; « … » before « : » or “:”: the line goes on from the one before it. The same strings as the page's code (`scripts\page_template.html`, `PAGE_TEXT` of `scripts\validation.py`): change them together.

A planning:

| French | English | Where |
|---|---|---|
| une entrée du planning | an entry of the planning | the hint under the title, « … ou cliquez sur … » |
| entrée « {x} » | entry “{x}” | where a comment stands |
| cette entrée. | this entry. | the refusal of a comment with no words, « Écrivez vos mots : ce que vous demandez pour … » |
| Mois | Month | the view |
| Liste | List | the view |
| Mois précédent | Previous month | ‹, read aloud |
| Mois suivant | Next month | ›, read aloud |
| Tous | All | first line of the two menus |
| Statut | Status | the menu of a narrow screen |
| + 1 autre | + 1 more | the fifth entry of a day |
| + {n} autres | + {n} more | the entries of a day past the fourth |
| Sans date ({n}) | No date ({n}) | under the month and the list |
| Sans date | No date | an entry's window |
| Date | Date | an entry's window |
| Aucune entrée. | No entry. | the list of a month with nothing to show |
| Aucune entrée datée. | No dated entry. | the list of a planning with no date at all |
| aujourd'hui | today | beside today's name in the list |
| Fermer | Close | an entry's window |
| 💬 Commenter | 💬 Comment | an entry's window |
| Données lues le {day}/{month}/{year} à {time} | Data read on {year}-{month}-{day} at {time} | over the planning |
| Groupe | Group | the group menu, when the data file names none |
| Lieu | Place | an entry's window, when the data file names none |
| Aucune entrée. | No entry. | a planning with no entry |
| Image absente : {name} | Image missing: {name} | an image not found |
| Image non incluse : page trop lourde | Image not included: page too heavy | an image left out by weight |

A page with nothing to validate (every item `Pour information`): each line on the right takes the place of the one on its left. The lines not listed stay the ordinary ones.

| Ordinary page | Page with nothing to validate | In English | Where |
|---|---|---|---|
| ✅ Validation | 💬 Mes commentaires ({n}) | 💬 My comments ({n}) | the last tab |
| Valider | Envoyer mes commentaires | Send my comments | the button |
| Annuler la validation | Annuler l'envoi | Cancel sending | its undo |
| Copier vos réponses | Copier vos commentaires | Copy your comments | the copy button |
| Vos réponses, en texte | Vos commentaires, en texte | Your comments, as text | the text, read aloud |
| VALIDÉ | ENVOYÉ | SENT | the copied text |
| 💡 Sélectionnez des mots pour les commenter. | Regardez ; pour demander un changement, ouvrez une entrée, puis « Commenter ». | Look; to ask for a change, open an entry, then “Comment”. | the hint under the title |
| « Valider » copie vos réponses : collez-les ensuite dans votre chatbot. | « Envoyer mes commentaires » les copie : collez-les ensuite dans votre chatbot. | “Send my comments” copies them: then paste them into your chatbot. | over the button |
| « Valider » enregistre en ligne et copie vos réponses en secours : écrivez ensuite « fait » dans le chat. | « Envoyer mes commentaires » enregistre en ligne et copie vos commentaires en secours : écrivez ensuite « fait » dans le chat. | “Send my comments” saves online and copies your comments as a backup: then write “done” in the chat. | over the button, on Claude |
| Validez pour envoyer vos réponses au chatbot. Par sécurité, copiez également si le chatbot redemande les réponses. | Envoyez pour transmettre vos commentaires au chatbot. Par sécurité, copiez également si le chatbot redemande les commentaires. | Send to hand your comments to the chatbot. To be safe, also copy them in case the chatbot asks for the comments again. | over the button, in a window |
| Validez avant de quitter cette discussion : vos réponses peuvent sinon être perdues. | Envoyez avant de quitter cette discussion : vos commentaires peuvent sinon être perdus. | Send before you leave this conversation: your comments may be lost otherwise. | top of the page, in a window |
| Gardé sur cet appareil : vous pouvez fermer la page et y revenir, vos réponses restent. | Gardé sur cet appareil : vous pouvez fermer la page et y revenir, vos commentaires restent. | Saved on this device: you can close the page and come back, your comments stay. | under the button |
| Enregistrement impossible sur cet appareil : copiez vos réponses avant de fermer la page. | Enregistrement impossible sur cet appareil : copiez vos commentaires avant de fermer la page. | Saving is not possible on this device: copy your comments before closing the page. | under the button |
| Enregistrement en ligne indisponible : cliquez le bouton copier, puis collez vos réponses dans le chat. | Enregistrement en ligne indisponible : cliquez le bouton copier, puis collez vos commentaires dans le chat. | Online saving unavailable: click the copy button, then paste your comments into the chat. | on Claude |
| Enregistrement en ligne impossible : vos réponses restent sur cet appareil ; copiez-les avant de fermer la page. | Enregistrement en ligne impossible : vos commentaires restent sur cet appareil ; copiez-les avant de fermer la page. | Online saving failed: your comments stay on this device; copy them before closing the page. | on Claude |
| Enregistrement en ligne impossible ni sur cet appareil : copiez vos réponses avant de fermer la page. | Enregistrement en ligne impossible ni sur cet appareil : copiez vos commentaires avant de fermer la page. | Saving failed online and on this device: copy your comments before closing the page. | on Claude |
| Non enregistré en ligne : vos réponses restent sur cet appareil ; copiez-les avant de fermer la page. | Non enregistré en ligne : vos commentaires restent sur cet appareil ; copiez-les avant de fermer la page. | Not saved online: your comments stay on this device; copy them before closing the page. | on Claude |
| Non enregistré en ligne ni sur cet appareil : copiez vos réponses avant de fermer la page. | Non enregistré en ligne ni sur cet appareil : copiez vos commentaires avant de fermer la page. | Not saved online nor on this device: copy your comments before closing the page. | on Claude |
| Validé le {when} | Envoyé le {when} | Sent on {when} | after the click |
| … : réponses copiées, collez-les dans votre chatbot. | … : commentaires copiés, collez-les dans votre chatbot. | …: comments copied, paste them into your chatbot. | after the click |
| … : enregistré en ligne, réponses copiées en secours ; écrivez « fait » dans le chat. | … : enregistré en ligne, commentaires copiés en secours ; écrivez « fait » dans le chat. | …: saved online, comments copied as a backup; write “done” in the chat. | after the click, on Claude |
| … : Valider > Envoyer vos réponses du chat. | … : commentaires transmis au chat. S'il demande de les envoyer, appuyez sur Envoyer. | …: comments handed to the chat. If it asks to send them, press Send. | after the click, in Claude's window |
| … : réponses transmises. Si elles restent dans la zone de message du chat, appuyez sur Envoyer. | … : commentaires transmis. S'ils restent dans la zone de message du chat, appuyez sur Envoyer. | …: comments handed over. If they stay in the chat's message box, press Send. | after the click, in another window |
| … : appuyez sur Envoyer dans le chat. Zone de message vide ? Cliquez le bouton copier, puis collez vos réponses dans le chat. | … : appuyez sur Envoyer dans le chat. Zone de message vide ? Cliquez le bouton copier, puis collez vos commentaires dans le chat. | …: press Send in the chat. Message box empty? Click the copy button, then paste your comments into the chat. | after the click, in Claude's chat |
| … : envoi direct refusé, réponses transmises à l’IA ; écrivez « fait » dans le chat. | … : envoi direct refusé, commentaires transmis à l’IA ; écrivez « fait » dans le chat. | …: direct sending refused, comments handed to the AI; write “done” in the chat. | after the click, in a window |
| Pas de réponse du chat : cliquez le bouton copier, puis collez vos réponses dans le chat. | Pas de réponse du chat : cliquez le bouton copier, puis collez vos commentaires dans le chat. | No answer from the chat: click the copy button, then paste your comments into the chat. | no answer of the chat |
| Réponses copiées | Commentaires copiés | Comments copied | after the copy button |
| Réponses modifiées depuis la validation du {when} : validez à nouveau. | Commentaires modifiés depuis l'envoi du {when} : envoyez à nouveau. | Comments changed since you sent on {when}: send again. | after a change |
| Questions modifiées depuis la validation du {when} : validez à nouveau. | Page modifiée depuis l'envoi du {when} : envoyez à nouveau. | Page changed since you sent on {when}: send again. | after a new build, in the last tab: seen at his next comment |
| Validation du {when} donnée sur une version précédente de la page : validez à nouveau. | Envoi du {when} fait sur une version précédente de la page : envoyez à nouveau. | Sent on {when} from an earlier version of the page: send again. | after a new build |

## 1. What the page shows of this file (from grammar § 8)

### The objective and the bar

- The title, alone (a later round adds its banner, below): what is written before the first chapter is not shown, so context goes in the first chapter.
- Under it, the objective: the first chapter of the introduction (the chapters written before the first chapter that holds a question or an item to validate), « 🎯 » before its text, its heading not shown. Keep it short. Then the one hint, « 💡 Sélectionnez des mots pour les commenter. »; on a page holding an image, a video or a web page item, « 💡 Pour commenter : sélectionnez des mots, ou cliquez sur une image, une vidéo ou une page web. » (only the kinds it holds, in that order). Then the other introduction chapters, if any, in one closed fold « Contexte », each with its title, without its number.
- Then a bar: one tab per chapter holding cards, « <s>. <its heading> » (`<s>` as in the cards' labels; « <s>. Questions » for cards written before any chapter), then « ☑️ Décisions IA » when the file holds an own decision, then « ✅ Validation »; one tab shown at a time, at full width. Each tab is drawn as a button, the one shown filled in blue; the row wraps onto as many lines as it needs, so every tab is on screen with no sideways scrolling. A tab's name is in bordeaux while one of its cards is still to deal with or not opened yet. The bar stays at the top of the screen while it takes at most a third of the window's height; taller (a phone, long names), it scrolls away with the page. A refused online save is said there in red, on every tab.
- The page opens on the first tab holding a card still to deal with or not opened, else on the first tab. A tab or « Suivant » pressed brings the bar to the top of the screen. Printed, every tab is on paper and the bar is not.
- A glossary chapter (`Lexique`, `Glossaire`, `Mots utilisés`, wherever it is written) is not shown (Pass 85, O15): each of its lines `- **<mot> :** <définition>` puts the definition on that word wherever the page's own text holds it (the chapters, a fact, a card's rows, a choice, its effect and reason, an own decision; never a title, an item's text, `code` or the copied text), written as in the line or with a final `s` or `x`, letter case aside, whole words only. The word is underlined in dots; the definition shows in a box under it on hover, on focus (the word takes the keyboard's focus) and on a tap, inside the screen at any width; it goes when the pointer leaves the word, on Escape or on a tap elsewhere. A tap on the word answers, unticks, folds and comments nothing. The page's text is unchanged: a comment over such a word quotes the same words. A question or an item written inside a glossary chapter stays shown, where it stands, counted in the chapter before it; anything else written there is not shown (`build` notes it). The box never shows while a mouse button is held (words being selected) and goes when « Commenter ce passage » is offered.
- In the chapters: paragraphs, `###` sub-headings, lists (one nested level), tables, quotations, fenced blocks, a `---` rule; inside any text `**bold**`, `*emphasis*` and `` `code` ``. Everything else is shown as written: a web address stays text, a link or an image is not rendered, HTML is shown as text.

### The tabs

- A chapter's tab holds what is written from its heading to the next chapter holding cards (a chapter with no question written after the questions stays in the last one), then « Suivant : <the next tab> »; its heading is not shown on screen, the tab names it (printed or with no script, in capitals, blue on a light-blue band). « ☑️ Décisions IA » holds the own decisions, then « Suivant : ✅ Validation ».
- A chapter's first paragraph (or quotation, or `###` sub-heading) is shown in bold as its fact; a paragraph written right after a question is the next fact.
- Each card carries a label (Pass 85, O15): `Q<s>-<nn>` a question, `V<s>-<nn>` an item to validate, `<s>` its chapter's place among the chapters holding cards (cards written before any chapter count as one), `<nn>` its place among its kind there (`Q1-01`, `Q1-02`, `V2-01`); written by `build`, so a viewer with no script shows it too. These labels are what the owner sees and names, wherever the page names a card; the ids `Qnn`, `Vnn` and `Dnn` stay those of the file and of the copied text.
- A card is still to deal with only while it has no answer at all (`Mon conseil : aucun` and nothing chosen): a pre-selected advice is an answer; an item never is.
- A card not opened yet has its title in bordeaux (owner, Pass 69): a question or an item whose fold was never open on this device (by its title or a link), neither an earlier round's folded card nor « sans objet ». Once opened, its title is plain for good; this is kept with the answers on this device only, never in the copied text nor the database: a page built before Pass 69, another device, or one that keeps nothing (a frame of no origin) starts with every such card not opened, and so does a card whose title, choices or file changed since.
- The next card opens by itself: a tab shown with no card open opens its first card to deal with (with no answer, « pas clair », or not opened yet; never an earlier round's decision nor « sans objet »); a choice clicked on a question (not one marked `Plusieurs réponses`), or « Ok » or « Corriger » pressed on an item, opens the next one of its tab, the page held still. « Carte suivante » ends each card: it closes it and opens the next one to deal with, its title at the top; none left in the tab, it does what « Suivant » does. No answer changes. A card the page opens counts as opened only once its title is on screen or he clicks in it.
- Under a dark system setting the page shows its own dark colours, every text at least 4.5:1 on its fill; an item keeps its own look (a web page, an image, a video); printed, it stays light.

### A question's card

- Each question is a card, closed: its label, « ❗ » before its title when it is marked `Clé` (the reason of `Clé` shown on it as a glossary word's definition is), its title and, at the right, a state word (« à traiter », « pas clair », « sans objet (Q1-02 ≠ A) » with the label of the card it waits on…).
- Opened: its context as labelled rows, « Statut actuel » (the `Aujourd'hui`), « Ce qu'on a vu », « À considérer » (the `Enjeu`), and « Mon conseil » with its reason when it is `aucun` (then nothing is pre-selected); then the choices, each with its effort and, on the line under it, its effect; the advised choice carries « conseillé » and, under its effect, the reason of `Mon conseil`, and is pre-selected.
- Under the choices: « Autre réponse », « Pas clair », and a closed « Commentaires (optionnel) », the owner's words on his answer (« Qu'est-ce qui n'est pas clair ? » after « Pas clair »).
- A question marked `Plusieurs réponses` (`grammar.md` § 3): its card says once « Votre décision : plusieurs réponses possibles », and its choices are boxes to tick, every advised one « conseillé » and pre-ticked, the reason under the first. A ticked letter unticks « Autre réponse » and « Pas clair »; either of these, ticked, unticks the letters (each stays one answer). Every box unticked: no answer, the card « à traiter », never the advice. « Reprendre cette réponse » ticks every letter of the earlier answer.
- A question with `Dépend de` cannot be answered (its choices disabled, its closed card saying « sans objet ») until the question it names gets that letter.
- A device keeps his answers per validation, the folder's `validation.id` (Pass 80; the page's `data-job`): never shared by two folders, even holding the same questions or shown at one address (a window); kept when the folder moves.
- A page rebuilt for the same validation asks again a question whose title or choices (a letter, its text, its effort or its effect) changed since the owner answered it on this device: his kept answer and words go, and its card says « choix modifiés : à revoir » (“choices changed: review again”) until he answers it; its context, its `Dépend de` line and `Mon conseil` with its reason are not counted (a general title keeps its answer after its context changed). Words he typed with no click keep the letter the page advised then, while it is still a choice, not a moved `Mon conseil`. An own decision whose text changed is ticked again, his words on it gone.

### The own decisions

- `## Ce que je décide seul` becomes the tab « ☑️ Décisions IA », with no heading in it: a pre-ticked checklist; unticking a decision opens a field for why.
- Beside each decision, outside its box, « 💬 Commenter » (Pass 85, O15) opens the comment window on the decision's whole text, as selecting all its words would (its place the `Dnn`), and leaves the box as it was; selecting some of its words comments them, the box unchanged too.
- A section with no decision: no tab for it, « Suivant : ✅ Validation » ends the last chapter's tab (a viewer with no script still shows the fold, holding « Rien n'a été décidé sans vous. »). The register is not shown.

### An item's card

- Each item to validate (`items.md`) is a card too, where its title stands among the questions. Closed: its label, its title and, at the right, « à corriger » in red when so, nothing otherwise.
- Opened: « À vérifier » as a row; the file's text on a white sheet, shown as the chapters are (a heading in it is a sub-heading, never a chapter), or an image, a video, a sound or a web page (below); then two buttons in one group, « Ok » and « Corriger », one pressed: « Ok » filled in a light blue, « Corriger » in the page's blue, white text (« Ok » the lighter, each seen at a glance) (Tab reaches them, Enter, Space or a click presses one); then a closed « Commentaires (optionnel) ».
- His press is its verdict, « Ok » (`bon pour moi`) by default: it stands approved as written unless he presses « Corriger » (`à corriger`). His words in « Commentaires » never change it: `bon pour moi — <words>` is a line. A comment on it that is no « Question » holds « Corriger » pressed while it stands: « Ok » is refused then, one line under the buttons says why; that comment deleted or saved as « Question », his own press comes back.
- Its verdict and words make its copied line (`items.md`), one for every item. His press is kept on the device and in its database document as an answer is.
- A changed item (file or title) is asked again: what the device kept for its earlier version (its verdict, the answer of a question whose `Porte sur` names it, the page's validation) is dropped; a question with no `Porte sur` keeps its answer while its title and choices are the same.

### Comments

- Comments on the text, under the title and in the tabs: words selected inside one piece of the file's text (a paragraph, a list item, a quotation, a table cell, a fact, a row's words, a choice's text, its effect or its reason, an own decision, a piece of an item's text), 3 characters at least, show « Commenter ce passage » under them.
- Nothing is offered across two pieces, on the page's own words (a card's or a chapter's title, a row's title, a label, a state word, the hint), in the bar, in « ✅ Validation », in a window, or over a passage already commented. A drag that selects words never answers, unticks or folds anything.
- The button opens the window « Commentaire n » beside the passage, the page behind it dimmed and closed to clicks: where the passage stands (the card's label, a question's or an item's, the `Dnn` of an own decision, else « texte ») and the passage; « × » at its top right; while the tick below is unticked, « Nouveau texte », holding the passage; « Commentaires - Questions »; then, just above the buttons, one tick, « C'est une question (rien à modifier) », unticked; « Annuler », « Enregistrer ».
- « Enregistrer » writes `question` when the tick is ticked; unticked, `réécrire` when the new text differs from the passage (spaces and line breaks aside; emptied, it is unchanged), else `changer`.
- « Enregistrer » saves nothing, and says why in red: ticked with no words, « Écrivez votre question. »; unticked with no words and the text unchanged, « Écrivez ce qu'il faut modifier, ou changez le texte. » (on an image, a video or a sound, which have no new text: « Écrivez ce qu'il faut modifier. »). Escape, « × » or « Annuler » saves nothing.
- Saved: the passage is marked in pale yellow, its number after it; a number (1, 2… on the page, `C01`, `C02`… in the copied text: `comments.md`) is never given twice on one device.
- A comment on an item's text, image, video, sound or web page that is no question (tick unticked) makes it « à corriger »; an item's « À vérifier » row is read, not commented.
- A click on a marked passage (or its number), or on a comment's pin, opens its window « Commentaire n », beside it, filled: its kind (the tick ticked for `question`, unticked for any other), its new text after `réécrire` (else the passage), its words, and « Supprimer » left of « Annuler » (a saved comment's window only: it deletes the comment as « supprimer » in « Mes commentaires », then closes). The click does nothing else: inside a choice or an own decision it answers nothing, unticks nothing.
- There, « Enregistrer » rewrites the comment under its own number (its passage, place, second or element kept; kind and words as above; one kept as `ajouter` or `supprimer`, saved unticked with its new text unchanged, keeps its word whatever its words, an `ajouter` with no words refused as a `changer` is); with the kind, new text and words as it opened, it writes nothing.
- Comments are kept with the answers, for this page only: a later round, or a page rebuilt on changed questions, starts with none.
- A passage no longer found where it was (its text changed) keeps its comment in the list and the copied text, unmarked; so does an element of a web page no longer found at its path, or saying another text there: no pin.
- On Claude each answer, verdict and comment is one document of the artifact's database (`vNN`, `cNN`…; a comment's document deleted with it): its fields in `bodies` of `page_template.html`, from `items()` (an item's `choice`: `verdict()`, its `press`: his button; a comment's `note`: its record, its passage's place set by `save()`, read back by `adopt()`), read by `read_db` in `validation.py`; each carries the page's `fp`, `seed` and `job` (a document of another validation is not this page's). A page opened on another device takes in this page's comment documents and numbers the next comment above them.

### An image

- An image itself, at its own width but never wider than the card.
- Comments, in its tab: a click on the image marks a point; a press dragged over more than 3 % of its width and of its height, a frame (drawn as it goes). Either opens the same window, saying « V1-01 · image, point (x 32 %, y 40 %) » (the item's label) or « …, zone (x 6–94 %, y 93–98 %) », with no « Nouveau texte »; Escape or « Annuler » saves nothing and leaves no frame; another button pressed during the drag (a right click) gives the frame up, nothing opened.
- The image is never dragged, opened or selected, and its card never folds.
- Saved: a numbered pin at the point, or at the frame's top left corner with the frame drawn, both placed in % of the image so they follow its width; a click on a pin opens its comment's window (above) and draws nothing.

### A video

- A video, at the card's width up to 40rem, with the page's own bar under it (no browser controls): « Lecture » / « Pause » (with its sound; at its end « Lecture » starts again from 0:00), the time « 0:05 / 0:08 » while it plays, with tenths while paused (« 0:05,3 / 0:08 »), a track (a click there moves the video to that time, to the tenth, paused, and comments nothing; Tab reaches it, ← and → move the video 1 s, with Shift 0,1 s). Under them, a row of its own (several on a narrow screen): « −1 s », « −0,1 s », « +0,1 s », « +1 s » (each pauses the video, then moves it, never before 0:00 nor past its end); the speed « 0,25× · 0,5× · 1× · 1,5× · 2× » (1× at each opening); « Plein écran » (the picture, its pins and frames and the bar fill the screen; comments work there; Esc or « Quitter le plein écran » leaves it). A browser with no full screen shows no button; one that refuses it hides the button and says « Plein écran indisponible ici : ouvrez la page dans votre navigateur. » A sound keeps its bar as it is.
- Comments, in its tab: the same gesture on the video. The press pauses it first, then reads its second (the whole seconds of its time, the bar's tenths cut: at « 0:05,3 », « à 0:05 »): the window, the bar, the copied line (`comments.md`) and the comment all say that same second; the window says « V1-01 · vidéo, point à 0:05 (x 32 %, y 40 %) » or « …, zone à 0:02 (x 6–94 %, y 93–98 %) », with no « Nouveau texte ».
- The video never opens, folds its card or selects text; it pauses when its card folds or the tab changes.
- Saved: its pin (and frame) on the picture, shown only while the video stands at that second, and a numbered pin on the track at that second; a click on a track pin moves the video to its second, paused, then opens its comment's window; a click on the picture's pin opens it too.

### A sound

- A sound, with no picture: the same bar and, on its own row, « Commenter à ce moment ».
- Comments, in its tab: « Commenter à ce moment » pauses it first, then reads its second (the whole seconds of its time): the window, the bar, the copied line (`comments.md`), the comment and its pin all say that same second; the window says « V1-01 · son, à 0:05 », with no « Nouveau texte ».
- Saved: a numbered pin on the track at that second; a click on it moves the sound to its second, paused, then opens its comment's window.

### A web page

- A web page, in a frame at the card's width and at the page's own height, measured afresh each time (the frame set to the window's height, then to the height the page takes there: a page sized on the screen, `min-height: 100vh`, shows one screen tall, and what its margins add scrolls inside the frame; after « Téléphone » then « Ordinateur » it gets its first height back).
- The frame stands under a bar: « Commentaires » / « Test » (« Commentaires » first) and « Ordinateur » / « Téléphone » (the frame 390 px wide). The bar follows the scroll: while its card is on screen it stays just under the page's bar, over the frame.
- In « Test » the page works as its own, its script running, a link out of it going nowhere and a `#` link moving inside it, a form's submit running the page's script and sending nothing: a form its script does not handle goes nowhere.
- The frame runs the page's own script and loads nothing from outside it (`items.md`): a page needing other files (its images, styles or scripts beside it) shows without them.
- In a browser with no Navigation API its script does not run and the line « Ce navigateur ne peut pas garder cette page hors ligne : son script ne tourne pas ici (ouvrez la page dans Edge ou Chrome à jour pour l'essayer). » shows under the frame.
- With the Navigation API its script cannot reach the review page, and a page that goes elsewhere (its script, a meta refresh, a form) is loaded again, the line « Cette page a voulu aller ailleurs : elle a été rechargée. » under the frame; after 3 such reloads within 10 seconds, the next one shows it with no script and the line reads « Cette page a voulu aller ailleurs trop souvent : son script est arrêté ici. ».
- The view (the switches, the screen reached) is kept nowhere.
- Comments, in its tab, in « Commentaires »: the element under the pointer is outlined (drawn by the review page over the frame, never written into the page); a click on it (its press and release too) and a form's submit are stopped before the page's listeners on its elements and its document, which never hear them (a page listening on its own window in the capture phase hears them first).
- The click opens the window, saying « V1-01 · page « Voir les créneaux » », « Nouveau texte » included, as on a text; a click with no pointer (Enter in a form's field) opens nothing, nor a click on an element with 255 elements or more above it in the page's body (its comment could not be kept).
- The element's text, in this order: its visible text, spaces folded; a checkbox or a radio, its label's text (a `<label>` around it, or one naming its id), never its value; else its `alt`, `aria-label`, `title`, `placeholder` or `value`; else its nearest parent's, the first with text short of the page's body (a click on the page's background, or on an element with no text up to the body, opens nothing); cut to 120 characters ending `…`, `«` and `»` written `"`.
- It is the text as shown, not as written: its letter case set by its style, its entities decoded (`&amp;` a `&`), its children's texts joined.
- Saved: a numbered pin at the element's top left corner over the frame, shown while the element is shown and still says that text (in either mode), placed again after a click in the page, a resize or a switch; a click on it opens its comment's window, in either mode.

### A planning

- Drawn from its data file (`planning.md` § 1), whose reading's date it says: « Mois » (weeks from Monday, four entries a day, then « + n autres », which opens the list at that day) or « Liste » (the shown month's days holding an entry); entries with no date under both, « Sans date (n) ». « ‹ » and « › » stop at the first and the last month holding an entry; it opens on today's month when it stands between them, else on the nearer of the two.
- Filters: a menu of the groups; a click on a status of the legend hides or shows its entries.
- Under 640 px: « Liste » first, the statuses in a menu, one dot per entry in the month (a tap on a day opens the list there). The view, the month and the filters are kept nowhere.
- A click on an entry opens its window: every field it holds, its images, its link, the comments on it, « 💬 Commenter », which opens the comment's window as on an image, saying « V1-01 · entrée « Devis de la cuisine » ». Saved: « 💬 n » on the entry. No comment by selecting words inside the planning.
- To approve: « Ok » and « Corriger » under it, as on any item. Shown for information: no such button, no comments field, a title that never says « à corriger ».
- Printed, or with no script: every entry, in one list.

### A diagram

- Drawn from its data file (`diagram.md` § 1) in an editor of its own (Excalidraw), in a frame that loads nothing, keeps nothing and hands what he leaves in it to the page. Its words: § The words of a diagram, above.
- On Claude the diagram opens once the artifact's database has answered (10 seconds at most): his saved version is shown first.
- Before his first click a cover lies over the frame: the wheel scrolls the page. That click opens the editor to him: he moves, renames, draws, erases and rewires; Ctrl+Z there undoes his last gesture. A click anywhere else on the page puts the cover back.
- Under it, « Vos modifications (n) »: the changes `read` will print, one for one; over them, what will not be sent. An edit presses neither « Ok » nor « Corriger ».
- « Annuler mes modifications » brings the diagram back as built; « Rétablir mes modifications » takes its place until his next change and brings his version back, but an arrow tied to one box only.
- « Plein écran »: the diagram, its buttons and its lines on the whole screen; where the browser refuses it, in the page's whole window (in a window inside a conversation: no such button).
- His version is kept with his answers and makes a line of its own in the copied text, right after the item's (`diagram.md` § 3). « Valider » and the copy button first ask the editor for his last gesture, one second at most. On Claude: the `diagram` field of the item's document, and « Vnn diagram » among the lines the stamp names. No such line: a diagram as built, with no box left with a text, or too large.
- Kept on the device for one drawing only: the data file changed, a place or a size included, the item is asked again and the page's validation goes.
- An editor that fails, or says nothing for 10 seconds: the diagram as a list in its place (each box, then where its arrows go), no line of his version, a validation that held it gone; his changes stay kept for the page's next opening, and a red line under the list says so.
- No comment by selecting words in it. Printed, or with no script: that same list, the diagram as built.

### A page with nothing to validate

- No question, no own decision, every item shown for information: no « ✅ Validation ». From his first comment to the deletion of the last one, a last tab « 💬 Mes commentaires (n) »: its list, « Autres remarques », « Envoyer mes commentaires » (« Annuler l'envoi »), the copy button and the text. That button does all « Valider » does, `ENVOYÉ` in place of `VALIDÉ`; he may comment and send again as often as he wants. Its words: the last table above § 1.
- A planning's label changed between two builds: § Kept and asked again.

### « ✅ Validation »

- The last tab, « ✅ Validation »: « Ce qui reste » (by the card labels and the `Dnn` ids, the questions with no answer, those marked « pas clair », the advice left untouched (a decision of an earlier round excepted), the own decisions kept, those unticked, and last « Cartes pas encore ouvertes », the cards with a bordeaux title; each label or `Dnn` opening its card or decision in its tab); « Mes commentaires (n) » (below); « Autres remarques »; then the Valider block: the line « « Valider » copie vos réponses : collez-les ensuite dans votre chatbot. » (on Claude while the database saves: « « Valider » enregistre en ligne et copie vos réponses en secours : écrivez ensuite « fait » dans le chat. »), « Valider », beside it a copy button (« Copier vos réponses », owner 2026-12-15) that copies the text as it stands, `VALIDÉ` or not, and says « Réponses copiées » for two seconds (the clipboard refused: « Copie impossible : faites Ctrl+C sur le texte sélectionné ci-dessous. », the fold opened, the text selected), and « Annuler la validation » beside them while validated; where no database saves, also where the answers are saved; and, on every page (owner 2026-11-30), the copied text folded under « Voir le texte que l'IA lira ».
- The copied text's last line, `page-id`, names this page's version: the page's fingerprint, its round's seed, its validation (`job=`) and each item's own fingerprint, which `read` compares with the page `build` would write now and the folder's `validation.id` (another validation's text: refused whole).
- « Mes commentaires (n) », one line per comment: its number, its kind (« modification », followed by ` → « … »` and the new text after a `réécrire`, or « question »; a comment kept as `ajouter` or `supprimer` by a page built before Pass 55 loads, shows that word and copies as before) and the owner's words, where it stands and the passage (long texts cut, ending `…`; on an image « image, point » or « image, zone » and its place; on a video « vidéo, point à 0:05 » or « vidéo, zone à 0:02 » and its place; on a sound « son, à 0:05 »; on a web page « page « … » » and the element's text); or « Aucun commentaire. ».
- Each line offers « voir » (its tab, its card or decision opened, even folded or « sans objet », the mark or the pin on screen; a video or a sound moved to the comment's second first, paused; a web page switched to « Commentaires » first, its pin on screen while its element is shown; not offered for a passage of the text no longer found), « modifier » (its window, by this line, as a click on its mark or pin opens it; also for a passage no longer found) and « supprimer » (its mark, or its pin and frame and its pin on the track, its line and its document go).
- « Valider » validates in one click, no window: it writes the `VALIDÉ` line and copies the text, on every page (owner 2026-11-30). Where no database saves (a local file; on Claude, an online save refused, said in red), it says « Validé le <date> à <heure> : réponses copiées, collez-les dans votre chatbot. » (the clipboard and the browser's own copy command both refused: « … : copie impossible, faites Ctrl+C sur le texte sélectionné ci-dessous. », the fold opened, the text selected). On Claude while the database saves, the copy is a backup: « Validé le <date> à <heure> : enregistré en ligne, réponses copiées en secours ; écrivez « fait » dans le chat. » (the clipboard refused: « … : enregistré en ligne, écrivez « fait » dans le chat ; copie de secours : texte sélectionné ci-dessous. », as above), and no saving line in the block. These words follow the saving as it changes. A reload shows « Validé le … » alone. « Annuler la validation » removes the stamp as a changed answer does, with no red line (on Claude the `valide` document written empty), and copies the text again, without `VALIDÉ`.
- On Claude, an answer changed after it removes the stamp from the database before that answer is written there, so an export taken meanwhile holds the earlier approval or no stamp, unless that removal is refused: said in red, the answer is then written beside the old stamp.
- The stamp names the lines it approved, so `read --db` reads an export whose answers differ from them as a draft (`validated: no`); a stamp whose lines differ from the answers once the database's are taken in (the page opened again over such a store, « Valider » clicked before the database answered) is dropped; one saved by a page built before Pass 52 (no lines) is said « Validation du … donnée sur une version précédente de la page ».
- A window inside a conversation: when the script that embeds the page sets `window.aivChannel = { host, send }` before the page's script runs (`host` the app's name, `send` a function of the text returning a Promise), the page reads it once at start and saves to no database. « Valider » validates as above, then hands the copied text, its `VALIDÉ` line in it, to `send` in place of the clipboard; « Annuler la validation » hands it again without `VALIDÉ`; the same text is never handed twice in a row (in a drawing it is, a double click apart: he may have emptied his message box), and an answer changed after « Valider » hands nothing (the red « validez à nouveau » line). The one line over « Valider », whatever the host (owner 2026-12-15): « Validez pour envoyer vos réponses au chatbot. Par sécurité, copiez également si le chatbot redemande les réponses. »; no saving line there: at the page's top, from its opening and until he validates, « Validez avant de quitter cette discussion : vos réponses peuvent sinon être perdues. ». Under « Valider »: « Envoi en cours… » while `send` runs (no time limit: a `send` that never answers leaves it there); resolved, « Validé le <date> à <heure> : Valider > Envoyer vos réponses du chat. » when `host` holds « claude »; « Validé le <date> à <heure> : appuyez sur Envoyer dans le chat. Zone de message vide ? Cliquez le bouton copier, puis collez vos réponses dans le chat. » when it is `chat` (the page drawn in the Claude chat, `claude-chat.md`); else « Validé le <date> à <heure> : réponses transmises. Si elles restent dans la zone de message du chat, appuyez sur Envoyer. »; resolved with `"context"`, in red, « Validé le <date> à <heure> : envoi direct refusé, réponses transmises à l’IA ; écrivez « fait » dans le chat. »; rejected, the clipboard as on a local file (its lines; refused, the fold opened, the text selected). A channel with a `ready` function has it called once the page is painted. With no `window.aivChannel`, nothing here applies.
- A silence of 10 seconds is said in red: on Claude, the database not answering since the page opened, « Enregistrement en ligne indisponible : cliquez le bouton copier, puis collez vos réponses dans le chat. », the page then a local one until it answers; in a window, `send` not answering since « Valider », « Pas de réponse du chat : cliquez le bouton copier, puis collez vos réponses dans le chat. » in place of « Envoi en cours… », « Valider » sending again when pressed. A late answer is taken in as any other.

### A later round

- A later round (the file holds answers written by `read`, `grammar.md` § 9): each card starts from its `Votre décision`. A decided card (a letter, `par défaut X`, `autre`) stays closed, its decision written under its title (« Votre décision : B — … »); that line is not shown while the card is « sans objet », and goes once the owner gives the card another answer.
- `pas clair` is shown with its words; `sans objet` is computed again from the question it depends on. A card whose `Votre réponse précédente` holds a value quotes that answer and offers « Reprendre cette réponse ».
- A question whose register row still reads `pending` is new. A reopened or a new card says so in its state word (« rouverte : à revoir », « nouvelle : à voir ») until the owner touches it; with no advice it is « à traiter », as any card with no answer at all.
- The `VALIDÉ` line after the title becomes a line under it: « Tour précédent validé le … ; questions rouvertes : n, nouvelles : m. ». An own decision carrying `décoché` is shown unticked with its words. The page's own validation starts empty, and so do its comments.
- An item whose `Votre verdict` holds `bon pour moi` starts closed, « Ok » pressed, its verdict under its title (« Votre avis : bon pour moi », with its words), until « Corriger » is pressed, a change asked on it or its words changed. Not when its `Empreinte` (`grammar.md` § 9) names another version of the item (its file or title changed): it is judged as a new item, « bon pour moi, sur une version d'avant » quoted under « Votre avis précédent ».
- `à corriger` whose `Empreinte` names this very version of the item (a draft read, the file unchanged) is taken: the card opens on « Corriger » pressed, his words (none: « Ma demande de modification d'avant tient toujours. ») in its « Commentaires », until he presses « Ok ». Else (the writer corrected the file, or no `Empreinte`) it is not taken: the card is judged as a new item, the earlier one quoted under « Votre avis précédent ».
- A text item whose file differs from its copy in `seen\` (`read` keeps one per text item): the passages changed or added since are marked (a bar on the left, a light tint, « ✏️ »), under one line « ✏️ <n> passage(s) modifié(s) ou ajouté(s) depuis votre dernière lecture », with « , <m> supprimé(s) » when some were removed. Another item whose `Empreinte` names another version of its file: « ✏️ Modifié depuis votre dernière lecture » on its card.

### A viewer with no script

- A viewer that runs no script (the Claude desktop app's file preview) shows the whole page in one column (the introduction, no glossary, the questions with their labels, « ❗ », rows and effects, the items with their text, image, video or web page, a video with no bar, a sound as an empty box (no bar: it cannot be heard there), a web page with no switch, where a link clicked inside it leaves the page in its frame: no script stops it there), under one line: open the file in Edge or Chrome to answer.
