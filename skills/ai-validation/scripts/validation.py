#!/usr/bin/env python3
"""ai-validation: check the questions file a master skill wrote, then write the owner's page;
read the owner's answers back, pasted or exported from the Claude artifact's database.

Usage:
    python validation.py route <folder>          <folder> holds questions.md
    python validation.py build <folder>          <folder> holds questions.md
    python validation.py read --paste <folder>   <folder> holds questions.md and answers.txt
    python validation.py read --db <folder>      <folder> holds questions.md and answers/<id>.json or answers.jsonl
    python validation.py --selftest

route checks <folder>/questions.md as build does, then says whether the owner's criteria (criteria.json,
beside this file) call for a page; it writes nothing.
    exit 0 = one line: `PAGE: <each criterion met>` or `CHAT: <n> question(s) to answer (<ids>), ...`
    exit 1 = build's own lines on that file (every `FAIL questions.md:<line>:` line names the line)
    exit 2 = usage error, criteria.json included: the message names the file and the key
build reads <folder>/questions.md; when the file is correct it writes <folder>/page.html.
    exit 0 = OK (information lines `note` allowed); last line `page: <path>`
    exit 1 = structure failure: every `FAIL questions.md:<line>:` line names the line; no page
    exit 2 = usage error: the message says what was expected; no page
    --chat: also <folder>/page.chat.html, the page's code for a chat that draws HTML itself (Claude), or the reason why not
read checks questions.md, then reads <folder>/answers.txt (the text the page copied), then
writes the answers into questions.md and prints one contract line per item.
    exit 0 = the `OK` line of build, then the contract; last line `validated: ...`
    exit 1 = every `FAIL questions.md:<line>:` or `FAIL answers.txt:<line>:` line names the line
             (a text with no page-id line, a chat reply, must restate every decided question);
             questions.md is left byte for byte as it was
    exit 2 = usage error: the message says what was expected; nothing written
read --db first checks every document of <folder>/answers, or of <folder>/answers.jsonl (exit 1: each refused document named,
nothing written), writes <folder>/answers.txt from their lines (replacing an earlier one), then
runs read --paste on it; a refused line names its document.
The grammar, the list of failures and what read writes: references/grammar.md.
The page frame (its style and its script): page_template.html, beside this file.
Standard library only. Never asks a question: all input comes by arguments.
"""
import argparse
import base64
import datetime
import difflib
import hashlib
import html
import html.parser
import itertools
import json
import math
import os
import re
import secrets
import stat
import subprocess
import sys
import time
import unicodedata

sys.dont_write_bytecode = True

FILE_NAME = "questions.md"
PAGE_NAME = "page.html"
ANSWERS_NAME = "answers.txt"
# (Pass 80, SPEC T13) one identity per validation, made by `build` alone: 16 random hex digits, then the `# ` title it was
# made for (none: the digits alone). Another title in that folder = another job: a new identity, his kept answers left
# under the old one. The page keeps his answers under it, the copied text and the documents carry it, `read` checks it.
# (Pass 98, SPEC T23) a second line keeps the identity before it, so the earlier title put back brings that job back.
JOB_NAME = "validation.id"
JOB_RE = re.compile(r"^([0-9a-f]{16})(?: (.*))?$")  # one line of it
HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "page_template.html")
# (Pass 67, owner O1) page or chat: a page from that many questions still to answer, items to validate (asked or kept),
# choices tagged `irréversible` on a question still to answer; the values live in this file only, changed on his word
CRITERIA = os.path.join(HERE, "criteria.json")
CRITERIA_KEYS = ("questions", "items", "irreversible")
CRITERIA_TEXT = '{"questions": 5, "items": 1, "irreversible": 1}: each value a whole number, 1 or more'
EFFORT_CLASS = {"aucun": "eff-0", "petite correction": "eff-1", "gros chantier": "eff-2"}
LEVELS = ("aucun", "petite correction", "gros chantier")
IRREVERSIBLE = "irreversible"
# label key -> (rank in the fixed order, label as the grammar writes it); choices share rank 3
LABELS = {
    "cle": (0, "Clé"),
    "aujourd'hui": (1, "Aujourd'hui"),
    "ce qu'on a vu": (2, "Ce qu'on a vu"),
    "plusieurs reponses": (2.5, "Plusieurs réponses"),  # (Pass 84) right before the choices: `oui`, several answers
    "enjeu": (4, "Enjeu"),
    "mon conseil": (5, "Mon conseil"),
    "depend de": (6, "Dépend de"),
    "porte sur": (7, "Porte sur"),
    "votre reponse precedente": (8, "Votre réponse précédente"),
    "votre decision": (9, "Votre décision"),
}
CHOICE_RANK = 3
REQUIRED = ("aujourd'hui", "enjeu", "mon conseil", "votre decision")
ORDER_TEXT = ("Clé (optional), Aujourd'hui, Ce qu'on a vu (optional), Plusieurs réponses (optional), Choix A to D, Enjeu, Mon conseil, "
              "Dépend de (optional), Porte sur (optional), Votre réponse précédente (optional), Votre décision")
# `build` notes a field longer than this, in words (grammar § 6): the owner reads the page, he does not study it
MOST_KEYS, KEY_WORDS, EFFECT_WORDS, CONTEXT_WORDS = 5, 20, 25, 40
# (Pass 69) the introduction's bar (SKILL.md § 2 step 2), its glossary left out; a glossary is known by its chapter's title,
# as the page knows it (page_template.html prepare())
INTRO_WORDS = 80
# (Pass 85, O15) the objective, the introduction's first chapter, its text whole (grammar § 1)
OBJECTIVE_WORDS = 40
# (owner 2026-12-12) a chapter holding cards names its tab (references/page.md § 1): 3 words at most (owner 2026-12-15, audit
# 14 F3: « 2-3 mots max »), as a software tab names its screen (grammar § 1); `build` and `route` refuse a longer one,
# `read` never does (check()); these small words are not counted, letter case aside, nor an elided « l' » or « d' » (« l'IA »
# counts one word, « d'une » none)
TAB_WORDS = 3
SMALL_WORDS = frozenset(("le", "la", "les", "un", "une", "des", "du", "de", "à", "a", "au", "aux", "et", "ou", "en",
                         "the", "an", "of", "to", "and", "or", "in", "on"))
ELIDED_RE = re.compile(r"^[ld]['’]", re.I)
GLOSSARY_TITLES = ("lexique", "glossaire", "mots utilisés")
# (Pass 85, O15, T14 c) a glossary chapter is not shown: each of its lines `- **<mot> :** <définition>` (the colon inside
# or just after the bold, as a label's) puts its definition on that word wherever the page's own text shows it
GLOSS_LINE_RE = re.compile(r"^\s*[-*+]\s+\*\*\s*([^*:]+?)\s*(?::\s*\*\*|\*\*\s*:)\s*(\S.*?)\s*$")
# (Pass 85, O15) a key question's mark before its title; its `Clé` reason shown on it as a glossary word's definition is
KEY_MARK = "❗"
ANSWER_SHAPES = "`X`, `X — <words>`, `par défaut X`, `autre`, `pas clair`, `sans objet (Qnn ≠ X)`"
# (Pass 84) on a question marked « Plusieurs réponses : oui » (grammar § 3) X may be several letters: added to the shapes above
MULTI_SHAPES = "; on a question marked « Plusieurs réponses », X may be several letters in alphabetical order, joined by `, ` (`A, C`)"
MULTI_YES = "oui"
MULTI_LEGEND = "Votre décision : plusieurs réponses possibles"
EFFORT_TEXT = "aucun / petite correction / gros chantier, optionally followed by `, irréversible`"
OWN_SECTION = "ce que je decide seul"
REGISTER_SECTION = "registre des decisions"
# An item to validate (references/grammar.md § 11): label key -> (rank in the fixed order, label as the grammar writes it)
# (planning) `Pour information` in the place of `Votre verdict`: a planning looked at only, no verdict asked (check_item())
ITEM_LABELS = {"fichier": (0, "Fichier"), "a verifier": (1, "À vérifier"), "votre verdict": (2, "Votre verdict"),
               "pour information": (2, "Pour information")}
ITEM_REQUIRED = ("fichier",)
# the label `read` writes under an item's verdict: the item's own fingerprint when it was given (Pass 21, audit A-001)
ITEM_MARK = "empreinte"
MARK_RE = re.compile(r"^[0-9a-f]{16}$")
ITEM_ORDER = "Fichier, À vérifier (optional), Votre verdict (or Pour information, on a planning shown to look at only)"
ITEM_KINDS = (".md", ".txt")
ITEM_WORDS = 2000
# An image to validate (grammar § 11): its extension -> the kind its bytes must be, as the page's `data:` address names it.
# No .svg: an SVG drawing can carry a script.
IMAGE_KINDS = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".gif": "image/gif"}
IMAGE_NAMES = {"image/png": "PNG", "image/jpeg": "JPEG", "image/webp": "WebP", "image/gif": "GIF"}
IMAGE_TEXT = ".png, .jpg, .jpeg, .webp or .gif"
# 2 MB (2 MiB: what Windows Explorer shows as « 2 Mo »), on the bytes read: the page carries each image inside itself, and a
# Claude artifact page stays under 16 MB
IMAGE_BYTES = 2 * 1024 * 1024
# A video to validate (grammar § 11, Pass 17): its extension -> the kind its bytes must be; at most 10 MB (10 MiB), the page
# carrying it inside itself. The kinds Edge and Chrome play as a `data:` address; another video kind is refused by its name.
VIDEO_KINDS = {".mp4": "video/mp4", ".webm": "video/webm"}
VIDEO_NAMES = {"video/mp4": "MP4", "video/webm": "WebM"}
VIDEO_A = {"video/mp4": "an MP4 video", "video/webm": "a WebM video"}
VIDEO_TEXT = ".mp4 or .webm"
VIDEO_OTHER = (".mov", ".avi", ".mkv")
VIDEO_BYTES = 10 * 1024 * 1024
# The brands of an MP4 container that hold no video (Pass 17 T3-1): a still image or a sound under `.mp4` is refused by name
NO_VIDEO_BRANDS = {b"heic": "a HEIC image", b"heix": "a HEIC image", b"mif1": "a HEIF image", b"msf1": "a HEIF image sequence",
                   b"avif": "an AVIF image", b"avis": "an AVIF image sequence", b"M4A ": "an M4A sound", b"M4B ": "an M4B sound",
                   b"M4P ": "an M4P sound"}
# A sound to validate (grammar § 11, Pass 23): its extension -> the kind its bytes must be; at most 10 MB (10 MiB), as a video.
# Another sound kind is refused by its name.
SOUND_KINDS = {".mp3": "audio/mpeg", ".wav": "audio/wav"}
SOUND_NAMES = {"audio/mpeg": "MP3", "audio/wav": "WAV"}
SOUND_A = {"audio/mpeg": "an MP3 sound", "audio/wav": "a WAV sound"}
SOUND_TEXT = ".mp3 or .wav"
SOUND_OTHER = (".ogg", ".m4a", ".aac", ".flac")
SOUND_BYTES = 10 * 1024 * 1024
# A web page to validate (grammar § 11, Pass 18): a mock-up or a site page, one self-contained file in UTF-8, at most 2 MB;
# the page shows it in a frame that runs its own script and loads nothing from outside it (the CSP below)
WEB_KINDS = (".html", ".htm")
WEB_TEXT = ".html or .htm"
WEB_BYTES = 2 * 1024 * 1024
WEB_TAG_RE = re.compile(r"<html|<body|<!doctype html", re.I)
WEB_TAGS = "`<html`, `<body` or `<!doctype html`"
# inline styles and scripts, `data:` images, media and fonts; nothing else (no address of the network or of the disk); a
# form's submit sends nothing (Pass 19: the sandbox lets a form's submit reach the page's own script)
CSP = ("<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; script-src 'unsafe-inline'; "
       "style-src 'unsafe-inline'; img-src data:; media-src data:; font-src data:; form-action 'none'\">")
# The frame as `build` writes it runs none of its page's script (no `allow-scripts`: no meta refresh either, the sandbox's
# automatic features). The review page's script adds `allow-scripts` only in a browser with the Navigation API, where the
# guard below holds the frame on its page, then sets the srcdoc again: a frame's sandbox takes effect at its next navigation,
# and that one is it (page_template.html, the frame setup; Pass 21, audit A-003). A viewer that runs no script keeps it so.
SANDBOX = "allow-same-origin allow-forms"
# The guard (Pass 21, audit A-003), right after the CSP and before anything of the page, so it runs before any script of it:
# the CSP lets the frame's own document go elsewhere (a script's `location`, a meta refresh, a link, a form), so every
# `navigate` event of the browser's Navigation API that would leave the document is cancelled; an address that is the
# frame's base with a fragment (a `#x` reached by script: a srcdoc's base is the review page's own file) becomes a move
# inside the frame (`location.hash`: it scrolls and the page's own `hashchange` runs); a move inside the document
# (`location.hash`, `history.pushState`) passes. With no Navigation API the frame never gets to run it (above).
GUARD = ("""<script>(function () { var n = window.navigation; if (!n) return; """
         """n.addEventListener("navigate", function (e) { var u = e.destination.url, h = u.indexOf("#"); """
         """if (e.destination.sameDocument) return; e.preventDefault(); """
         """if (h >= 0 && u.slice(0, h) === document.baseURI.split("#")[0]) location.hash = u.slice(h); }); })();</script>""")
# The bridge (Pass 41), right after the guard. Where the frame runs its page's script, the review page reads nothing of the
# frame's document: this script does there what the review page's `wire()` and its helpers did (page_template.html, « a web
# page to validate »), and the two talk by messages; it takes messages from the review page (`parent`) only and posts to it
# only. Its listeners are set at the review page's first `mode` message (it brings `STOP`), sent once the frame has loaded,
# when `wire()` ran: a page listening on its own window in the capture phase, with a listener added before, hears first
# (references/page.md § 1). The height and the pins are measured once the frame stands at the height the review page gave
# it (a frame in its own process gets it later; one second at most). It takes its own `<script>` out as it runs: the page's
# document keeps its own scripts after the guard. One closed function, no global left. With no Navigation API, or at the
# frame's first load (no `allow-scripts`), it never runs: the review page reads the document itself there.
BRIDGE = (r"""<script>(function () { var me = document.currentScript, up = window.parent, mode = "c", on = false; """
          r"""if (me) me.remove(); if (up === window) return; """
          r"""function send(m) { m.vb = 1; up.postMessage(m, "*"); } """
          r"""function flat(s) { return String(s == null ? "" : s).replace(/\s+/g, " ").trim(); } """
          # the review page's says() (page_template.html), word for word: the two must stay the same
          r"""function says(el) { """
          r"""if (el.tagName === "INPUT" && (el.type === "checkbox" || el.type === "radio")) return el.labels && el.labels.length ? flat(el.labels[0].innerText) : ""; """
          r"""var t = flat(el.innerText); """
          r"""["alt", "aria-label", "title", "placeholder"].forEach(function (k) { if (!t) t = flat(el.getAttribute(k)); }); """
          r"""if (!t && typeof el.value === "string") t = flat(el.value); """
          r"""return t; } """
          r"""function spoken(node) { var el = node && (node.nodeType === 1 ? node : node.parentElement); """
          r"""for (; el && el !== document.body && el !== document.documentElement; el = el.parentElement) if (says(el)) return el; return null; } """
          r"""function pathOf(el) { var p = []; """
          r"""for (; el && el !== document.body && el.parentElement; el = el.parentElement) p.unshift(Array.prototype.indexOf.call(el.parentElement.children, el)); return p; } """
          r"""function elementOf(p, x) { var el = document.body; for (var i = 0; el && i < p.length; i++) el = el.children[p[i]]; return el && says(el) === x ? el : null; } """
          r"""function box(el) { var r = el.getBoundingClientRect(); return [r.left, r.top, r.width, r.height, r.bottom]; } """
          r"""function when(h, fn) { var i = 0; (function look() { if (Math.abs(innerHeight - h) < 1 || ++i > 50) fn(); else setTimeout(look, 20); })(); } """
          r"""function wire(stop) { """
          r"""stop.forEach(function (k) { addEventListener(k, function (e) { if (mode === "c") { e.preventDefault(); e.stopImmediatePropagation(); } }, true); }); """
          r"""addEventListener("click", function (e) { var a, el; """
          r"""if (mode === "c") { e.preventDefault(); e.stopImmediatePropagation(); """
          r"""if (e.detail) { el = spoken(e.target); send(el ? { t: "pick", x: says(el), p: pathOf(el), r: box(el) } : { t: "pick" }); } return; } """
          r"""a = e.target.closest && e.target.closest("a[href]"); if (a && !/^\s*(#|javascript:)/i.test(a.getAttribute("href"))) e.preventDefault(); """
          r"""send({ t: "later" }); }, true); """
          r"""addEventListener("click", function (e) { var a = mode === "t" && !e.defaultPrevented && e.target.closest && e.target.closest("a[href]"); """
          r"""if (a && /^\s*#/.test(a.getAttribute("href"))) { e.preventDefault(); location.hash = a.hash; } }); """
          r"""addEventListener("mousemove", function (e) { var el; if (mode === "c") { el = spoken(e.target); send({ t: "over", r: el ? box(el) : null }); } }, true); """
          r"""document.documentElement.addEventListener("mouseleave", function () { send({ t: "out" }); }); } """
          r"""addEventListener("message", function (e) { var d = e.data; """
          r"""if (e.source !== up || !d || d.vb !== 1) return; """
          r"""if (d.t === "mode") { mode = d.m; if (!on && document.readyState === "complete") { on = true; wire(d.k); } } """
          r"""else if (d.t === "fit") when(d.h, function () { send({ t: "fit", n: d.n, h: document.documentElement.getBoundingClientRect().height }); }); """
          r"""else if (d.t === "pins") when(d.h, function () { send({ t: "pins", n: d.n, b: d.c.map(function (c) { """
          r"""var el = elementOf(c[0], c[1]), r = el && el.checkVisibility({ visibilityProperty: true }) && el.getBoundingClientRect(); """
          r"""return r ? [r.left, r.top] : null; }) }); }); }); })();</script>""")
# the HTML tokenizer's white space, and the markup a page may open with before its head (Pass 21, audit A-002)
HTML_WS = " \t\n\f\r"
DOCTYPE_RE = re.compile(r"<!doctype[^>]*>", re.I)
# a tag's name ends only at the tokenizer's white space, `/` or `>` (never at Python's wider `\s`: a vertical tab, a no-break
# space; Pass 21 audit A-001)
OPEN_TAG_RE = re.compile(r"<(html|head)(?=[ \t\n\f\r/>])", re.I)
# A planning (references/planning.md): a .json data file of entries with a date, shown as a calendar; at most 2 MB. The colours a
# status may have, those given to a status that has none (then `grey`), and the count of entries from which `build` says it is long
PLAN_KIND = ".json"
PLAN_BYTES = 2 * 1024 * 1024
PLAN_COLOURS = ("green", "blue", "amber", "red", "violet", "grey", "dim")
PLAN_DEFAULTS = ("blue", "green", "amber", "violet", "red")
PLAN_LONG = 300
PLAN_KEYS = ("type", "read_at", "labels", "statuses", "entries")
PLAN_LABELS = ("group", "place")
PLAN_ENTRY = ("title", "id", "date", "time", "group", "place", "status", "text", "images", "link")
PLAN_FAULTS = 20  # the mistakes of one data file (a planning, a diagram) named in one run; the rest is counted
ONE_LINE_RE = re.compile("[^\\n\\r\\v\\f\\x85\\u2028\\u2029]*")
PLAN_ID_RE = re.compile("[^()«»]{1,64}")
PLAN_DATE_RE = re.compile(r"([0-9]{4})-([0-9]{2})-([0-9]{2})")
PLAN_TIME_RE = re.compile(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]")
PLAN_LINK_RE = re.compile(r"https?://\S.*")
# A diagram (references/diagram.md): a .json data file too, told from a planning by its `type` (is_diagram()): boxes joined by
# arrows. Their keys, their bounds (the page's script and `read` hold his version to the same ones), a box's size by its shape when
# the file gives none, the count of boxes from which `build` says it is large, and the script that draws it, which the page carries
DIAG_BOXES, DIAG_ARROWS, DIAG_TEXT, DIAG_ARROW_TEXT, DIAG_LARGE = 200, 400, 500, 100, 30
DIAG_KEYS = ("type", "boxes", "arrows")
DIAG_BOX = ("id", "text", "shape", "colour", "x", "y", "w", "h")
DIAG_ARROW = ("from", "to", "text")
DIAG_SHAPES = ("step", "choice", "end")
DIAG_COLOURS = ("blue", "green", "amber", "red", "violet", "grey")
DIAG_ID_RE = re.compile("[A-Za-z0-9_-]{1,32}")
DIAG_PLACE, DIAG_SIDE = (-1000000, 1000000), (40, 800)  # of `x` and `y`, of `w` and `h`
DIAG_NEW_RE = re.compile("~[A-Za-z0-9_-]{1,64}")  # the id of a box he drew, in the copied line: `read` gives it one of the file's
BREAKS_RE = re.compile("[" + "".join(chr(n) for n in (10, 11, 12, 13, 0x85, 0x2028, 0x2029)) + "]+")  # what ONE_LINE_RE excludes
UNSEEN = frozenset((chr(0x200B), chr(0x2060), chr(0xFEFF)))  # beside str.isspace()'s, what a diagram's text may hold and show nothing
DIAG_SIZES = {"step": (220, 80), "choice": (220, 120), "end": (160, 70)}
DIAG_FRAME = (1168, 420)  # the room a wide page gives a diagram at its own size: its frame less the editor's margins (page_template.html, entry.jsx)
DIAG_APART, DIAG_SEEN, DIAG_CLEAR = 90, 8, 30  # between two columns or two rows of columns; how near a box an arrow counts as crossing it; the room it is then given
DIAG_TYPE_RE = re.compile(rb'"type"\s*:\s*"diagram"')
DIAG_KIT = os.path.join(HERE, "diagram_kit.js")
DIAG_NOTES = 50  # the notes of a diagram `read` prints, each cut at DIAG_TEXT characters; the rest is counted
DIAG_DIGITS = 400  # the longest number read in the copied line: JavaScript writes none of over 309 digits
# the page itself: at most 16,000,000 bytes (a Claude artifact page's limit), weighed before page.html is written
PAGE_BYTES = 16_000_000
KINDS_TEXT = (f"a .md or .txt file, or a {IMAGE_TEXT} image, or a {VIDEO_TEXT} video, or a {SOUND_TEXT} sound, or a {WEB_TEXT} "
              f"web page, or a {PLAN_KIND} planning or diagram")
# the files of a validation folder that `build` and `read` write: never an item's text (its fingerprint would move)
CHAT_NAME = "page.chat.html"  # `build --chat`
OWN_FILES = (FILE_NAME, ANSWERS_NAME, PAGE_NAME, JOB_NAME, CHAT_NAME)
# (real-use 2026-12-18) where `read` keeps a copy of each text item's file as he last read it: seen\<Vnn><ext>
SEEN_DIR = "seen"
# the answers `read` wrote that fold a card on a later round's page (question_html)
FOLDED = ("letter", "default", "autre")

DASH = "[—–-]"  # em dash, en dash, hyphen: all three separate an id from its text
LINE_RE = re.compile(r"\r\n|\n|\r")  # CRLF, LF, CR and nothing else (str.splitlines also cuts on VT, FF, U+2028)
QUOTE_RE = re.compile(r"^ {0,3}>[ \t]?(.*)$")
FENCE_RE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
HEADING_RE = re.compile(r"^ {0,3}#{1,6}\s+(.*?)\s*#*\s*$")
# a heading's leading number, whole (a section's name, a chapter's title): `1. `, `2) `, and a dotted one followed by a
# space, `.` or `)` (`3.1 `, `4.2. `, `1.2.3) `). Stays: a number with no `.` / `)` (`2026 en bref`, `3D`, `24h`), a
# decimal comma (`1,5 jour`), a dotted number glued to a word (`3.1Titre`). Known and accepted: a title opening on a
# decimal point and a space (`2.5 jours de délai`) loses it.
NUMBER_RE = re.compile(r"^(?:[0-9]+(?:\.[0-9]+)+(?:\s*[.)]|(?=\s))|[0-9]+\s*(?:\)|\.(?![0-9])))\s*")
TITLE_RE = re.compile(r"^\*\*\s*([QV][0-9]+)\s*" + DASH + r"\s*(.*?)\s*\*\*\s*$", re.I)  # a question (Qnn) or an item (Vnn)
LABEL_RE = re.compile(r"^(?:[-*+]\s+)?\*\*\s*([^*:]+?)\s*(?::\s*\*\*|\*\*\s*:)\s*(.*)$")
CHOICE_RE = re.compile(r"^choix ([a-z])$")
EFFORT_RE = re.compile(r"\[\s*effort\s*:([^\[\]]*)\]\s*$", re.I)
# the effort tag, then a dash and what the choice changes for the owner (its effect): one line
EFFECT_RE = re.compile(r"\[\s*effort\s*:([^\[\]]*)\]\s*" + DASH + r"\s*(\S.*?)\s*$", re.I)
EFFORT_ANY_RE = re.compile(r"\[\s*effort\s*:", re.I)
# `aucun`, or ONE letter standing alone: nothing after it, or a dash / a punctuation mark (closing
# emphasis marks and spaces in between). A letter that opens a word or a sentence (`c'est...`,
# `A voir`, `A-t-on`) is no advice.
ADVICE_RE = re.compile(r"^(?:choix\s+)?(?:(aucun)(?![\w'’])"
                       r"|([a-z])[*_`\s]*(?:$|[—–:;,.!?()]|-(?!\w)))", re.I)
# (Pass 84) `Mon conseil : A, C — <reason>` on a question marked « Plusieurs réponses »: several letters, then the reason
SEVERAL_RE = re.compile(r"^(?:choix\s+)?([a-z](?:\s*,\s*[a-z])+)[*_`\s]*(?:$|[—–:;.!?()]|-(?!\w))", re.I)
DEPENDS_RE = re.compile(r"^(Q[0-9]+)\s*=\s*([a-z])(?!\w)\s*(.*)$", re.I)
ABOUT_RE = re.compile(r"^(V[0-9]+)(?!\w)\s*(.*)$", re.I)  # `Porte sur : Vnn`, an item id as TITLE_RE reads one
DECISION_RE = re.compile(r"^\s*[-*+]\s+\[([ xX])\]\s*\*\*\s*(D[0-9]+)\s*" + DASH + r"?\s*\*\*\s*"
                         + DASH + r"?\s*(.*)$", re.I)
ROW_ID_RE = re.compile(r"^[QD][0-9]+$", re.I)
CELL_RE = re.compile(r"(?<!\\)\|")  # what parts two cells of a row: a `|`, never an escaped one
ITEM_RE = re.compile(r"^(\s*)(?:[-*+]|([0-9]+)[.)])\s+(.*)$")
RULE_RE = re.compile(r"^\s*([-*_])(?:\s*\1){2,}\s*$")
SEPARATOR_RE = re.compile(r"^:?-+:?$")


class UsageError(Exception):
    """The input cannot be read at all: exit 2, with what was expected."""


def key(s):
    """Fold a label for comparison: accents, letter case, apostrophe shape and spaces
    (no-break ones included) never tell two labels apart."""
    s = s.replace(chr(0x2019), "'").replace(chr(0x02BC), "'")
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return " ".join(s.casefold().split())


def label_key(label, voc=None):
    """-> (key, choice letter): key is None for a label the grammar does not know. (English words, 2026-12-18) `voc`: the
    file's vocabulary (VOCAB, French when none); the key is the internal one (LABELS) whatever the language."""
    voc = voc or VOCAB["fr"]
    k = key(label)
    if k in voc.labels:
        return voc.labels[k], None
    m = voc.choice_re.match(k)
    if m:
        return "choix", m.group(1).upper()
    return None, None


def lang_of(text):
    """(English words, 2026-12-18) -> "en" or "fr": the language of the file's fixed words, read before parse() as parse()
    reads headings (a fenced block skipped, a quote block holding none): each language counts which of its two section
    titles, own decisions and register, appear as a heading of any level (`## What I decide alone`, `## Decision register`;
    `## Ce que je décide seul`, `## Registre des décisions`); "en" when English has more of them, else "fr" (a tie, none
    included). So a French file whose title or a chapter reads « What I decide alone » stays French, and an English file
    with a chapter « Ce que je décide seul » stays English (Codex check, 2026-12-19)."""
    fence, found = None, set()
    for raw in LINE_RE.split(text):
        quote = QUOTE_RE.match(raw)
        if fence and fence[1] and not quote:
            fence = None  # a fenced block opened inside a quote block ends with that block
        content = quote.group(1) if quote else raw
        mark = FENCE_RE.match(content)
        if fence:
            if mark and mark.group(1)[0] == fence[0] and bool(quote) == fence[1]:
                fence = None
            continue
        if mark:
            fence = (mark.group(1)[0], bool(quote))
            continue
        heading = None if quote else HEADING_RE.match(raw)
        if heading:
            name = key(NUMBER_RE.sub("", heading.group(1))).rstrip(" :")
            for lang, voc in VOCAB.items():
                if name in (voc.own_section, voc.register_section):
                    found.add((lang, name))
    return "en" if sum(x[0] == "en" for x in found) > sum(x[0] == "fr" for x in found) else "fr"


def parse(text):
    """Read the file into questions, own decisions and register rows. Judges nothing.

    `flow` keeps what the page shows, in file order, as (kind, value, section) with section
    None, "own" or "register": ("line", text), ("fence", None), ("code", text),
    ("quote", [texts]), ("question", the question) and ("item", the item to validate). `stamp` is
    the `VALIDÉ` line `read` writes right after the `# ` title (that line only, that shape only):
    it leaves the prose. (English words, 2026-12-18) `lang`: lang_of(text); the section titles, the glossary titles, the
    stamp line and the own decision's answer line are read in that language's words only (VOCAB)."""
    lines = LINE_RE.split(text)
    last = len(lines)
    while last > 1 and not lines[last - 1].strip():
        last -= 1
    lang = lang_of(text)
    voc = VOCAB[lang]
    doc = {"questions": [], "items": [], "decisions": [], "rows": [], "rulings": {}, "names": {}, "stray": [], "untitled": [], "bad_bullets": [],
           "outside": [], "own_line": None, "register_line": None, "last_line": last, "title": None,
           "title_line": None, "stamp": None, "typed": None, "flow": [], "heads": [], "leads": {}, "glossary": [], "gloss_bad": [],
           "lang": lang, "ruling_col": None}
    block = []      # the quote block being read: (line number, text, inside a fenced block)
    fence = None    # (marker character, opened inside a quote block)
    section = None
    lead = None     # (Pass 83) the heading whose first line of text is awaited: lint() checks it does not repeat the heading

    def close():
        if block:
            read_block(doc, block, section)
            block.clear()

    for n, raw in enumerate(lines, 1):
        stamp = voc.stamp_re.match(raw.rstrip()) if n - 1 == (doc["title_line"] or 0) else None  # line 1 with no title: write_back()
        if stamp:
            doc["stamp"] = stamp.group(1)
            continue
        typed = TYPED_RE.match(raw.rstrip()) if n - 1 == (doc["title_line"] or 0) else None  # (O34) in the place of the stamp
        if typed:
            doc["typed"] = typed.group(1)
            continue
        quote = QUOTE_RE.match(raw)
        if fence and fence[1] and not quote:
            fence = None  # a fenced block opened inside a quote block ends with that block
        content = quote.group(1) if quote else raw
        mark = FENCE_RE.match(content)
        if quote or mark or fence:
            lead = None  # a quote block or a fenced block comes first: no first line of text to read
        if fence:
            closing = bool(mark) and mark.group(1)[0] == fence[0] and bool(quote) == fence[1]
            if fence[1]:
                block.append((n, content.strip(), True))
            else:
                doc["flow"].append(("fence", None, section) if closing else ("code", raw, section))
            if closing:
                fence = None
            continue
        if mark:
            fence = (mark.group(1)[0], bool(quote))
            if quote:
                block.append((n, content.strip(), True))
            else:
                close()
                doc["flow"].append(("fence", None, section))
                if section == "glossary":
                    doc["gloss_bad"].append(n)  # (Pass 85) a fenced block in a glossary is not shown: noted on its first line
            continue
        if quote:
            block.append((n, content.strip(), False))
            continue
        close()
        heading = HEADING_RE.match(raw)
        if heading:
            name = key(NUMBER_RE.sub("", heading.group(1))).rstrip(" :")
            chapter = raw.lstrip().startswith(("# ", "## ")) and not (doc["title"] is None and raw.lstrip().startswith("# "))
            # (Pass 85, T14 c) a glossary chapter (any place, its `###` sub-headings included): its prose is a section the
            # page does not show (render() skips it, its heading included); a question or an item written in it is still
            # shown, where it stands; its title as the page knew it (its number, marks and letter case aside)
            if section != "glossary" or chapter:
                section = {voc.own_section: "own", voc.register_section: "register"}.get(name)
                if section is None and chapter and " ".join(
                        re.sub(r"[*_`]", "", NUMBER_RE.sub("", heading.group(1))).split()).casefold() in voc.glossary_titles:
                    section = "glossary"
            if section == "glossary" and not chapter:
                doc["gloss_bad"].append(n)  # (Pass 85) a sub-heading in a glossary is not shown
            if section == "own" and doc["own_line"] is None:
                doc["own_line"] = n
            if section == "register" and doc["register_line"] is None:
                doc["register_line"] = n
            if doc["title"] is None and raw.lstrip().startswith("# "):
                doc["title"] = heading.group(1)   # the first `# ` heading names the page
                doc["title_line"] = n
            else:
                doc["flow"].append(("line", raw, section))
                doc["heads"].append(n)  # (Pass 69) each heading's line, in flow order: intro_words() names one
                lead = n
            continue
        if lead is not None and raw.strip():
            doc["leads"][lead] = (n, raw)  # (Pass 83) the heading's first line of text: (its line, as written)
            lead = None
        doc["flow"].append(("line", raw, section))
        if section == "glossary" and raw.strip():  # (Pass 85) a word and its definition, or a line lint() notes
            g = GLOSS_LINE_RE.match(raw)
            if g:
                doc["glossary"].append((g.group(1), g.group(2), n))
            else:
                doc["gloss_bad"].append(n)
        if section == "own":
            d = DECISION_RE.match(raw)
            answer = voc.own_answer_re.match(raw)
            if d:
                doc["decisions"].append({"id": d.group(2).upper(), "line": n, "text": d.group(3), "end": n, "box": d.group(1),
                                         "answer": None, "answer_line": None, "lang": lang})
            elif answer and doc["decisions"] and doc["decisions"][-1]["end"] == n - 1:
                # the owner's answer `read` wrote right under the decision (grammar § 9)
                d = doc["decisions"][-1]
                d["end"] = n
                if d["answer"] is None:
                    d["answer"], d["answer_line"] = raw[answer.end():].strip(), n
            elif raw.strip():  # (Pass 59, audit h F2) any other line of the section: the page shows decisions only
                doc["bad_bullets"].append(n)
        elif DECISION_RE.match(raw):
            doc["outside"].append(n)
        elif section == "register" and raw.lstrip().startswith("|"):
            cells = raw.strip().strip("|").split("|")
            cell = cells[0].strip(" *`")
            held = CELL_RE.split(raw.strip().strip("|"))
            # (D05) the header: a column stands after `Ruling`; a row of its own id is never the header, whatever its item's name
            if not ROW_ID_RE.match(cell) and "ruling" in [key(c.strip(" *`")) for c in held[:-1]]:
                doc["ruling_col"] = [key(c.strip(" *`")) for c in held].index("ruling")
            if ROW_ID_RE.match(cell):
                doc["rows"].append((cell.upper(), n))
                at = doc["ruling_col"]
                if len(cells) > 1:
                    doc["rulings"].setdefault(cell.upper(), (held[at] if at is not None and at < len(held) else cells[-1]).strip())
                if len(cells) > 2:
                    doc["names"].setdefault(cell.upper(), cells[1].strip())  # the Item cell: a key's short name
    close()
    return doc


def read_block(doc, block, section=None):
    """One quote block. A title line `**Qnn - ...**` opens a question, `**Vnn - ...**` an item to
    validate (grammar § 11), wherever it stands; a block with no title line is a quotation and is
    left alone."""
    current = None
    stray = untitled = False
    quotation = []  # the lines above the first title line: shown by the page as a quotation
    lang = doc.get("lang", "fr")
    voc = VOCAB[lang]
    for n, text, fenced in block:
        title = None if fenced else TITLE_RE.match(text)
        if title:
            if quotation:
                doc["flow"].append(("quote", quotation, section))
                quotation = []
            # (English words, 2026-12-18) each question and item carries its file's language: its checks read its words
            current = {"id": title.group(1).upper(), "line": n, "title": title.group(2), "fields": [], "lang": lang}
            kind = "item" if current["id"].startswith("V") else "question"
            doc["items" if kind == "item" else "questions"].append(current)
            doc["flow"].append((kind, current, section))
            continue
        label = None if fenced else LABEL_RE.match(text)
        if current is None:
            if section == "glossary" and not quotation:
                doc["gloss_bad"].append(n)  # (Pass 85) a quotation in a glossary is not shown: noted on its first line
            quotation.append(text)
            if label and label_key(label.group(1), voc)[0] and not stray:
                doc["stray"].append(n)
                stray = True
            if label and voc.item_labels.get(key(label.group(1))) == "fichier" and not untitled:  # an item's label, no `Vnn` title (Pass 39)
                doc["untitled"].append(n)
                untitled = True
            continue
        if label:
            k, letter = label_key(label.group(1), voc)
            current["fields"].append({"key": k, "letter": letter, "label": label.group(1),
                                      "line": n, "value": label.group(2).strip()})
        elif current["fields"] and text:
            current["fields"][-1]["value"] += " " + text
            current["fields"][-1]["end"] = n  # the last line its value runs on to: write_back() replaces it whole
    if quotation:
        doc["flow"].append(("quote", quotation, section))


def check_question(q, fail, note):
    """Checks that need one question only. Fills q['letters'], q['depends'], q['words'], and
    what the page shows: q['seen'], q['key'] (the reason of `Clé`, empty when none), q['choices']
    (each with its text, effort and effect), q['advice'] (a choice letter or None; Pass 84: several, `A, C`, on a question
    marked « Plusieurs réponses », q['multi']) and q['reason']."""
    qid = q["id"]
    voc = VOCAB[q.get("lang", "fr")]  # (English words, 2026-12-18) every label a message names, as the file writes it
    shown_of = voc.shown
    top, top_label = -1, ""
    seen, choices = {}, []
    q["words"] = []
    for f in q["fields"]:
        k = f["key"]
        if k is None:
            note(f["line"], f"{qid}: label « {f['label']} » is not part of the grammar: ignored")
            continue
        if k == "choix":
            rank, shown = CHOICE_RANK, f"{voc.choice} {f['letter']}"
        else:
            rank, shown = LABELS[k][0], shown_of[k]
        if rank < top:
            fail(f["line"], f"{qid}: « {shown} » is written after « {top_label} » - "
                            f"expected order: {voc.order_text}")
        else:
            top, top_label = rank, shown
        if k == "choix":
            choices.append(f)
        elif k in seen:
            note(f["line"], f"{qid}: « {shown} » is written twice: the first one is read")
            continue
        else:
            seen[k] = f
        f["shown"] = shown

    for k in REQUIRED:
        if k not in seen:
            fail(q["line"], f"{qid}: label « {shown_of[k]} » is missing - "
                            f"expected labels: {voc.order_text}")
    if not q["title"].strip("*_` "):  # (D11) a card he could not answer: noted, never refused
        note(q["line"], f"{qid}: its title is empty - expected the question he answers")
    for k in ("aujourd'hui", "enjeu"):
        if k in seen and not seen[k]["value"].strip("*_` "):
            note(seen[k]["line"], f"{qid}: « {shown_of[k]} » is empty - expected one line, or he answers without it")
    q["prev"] = seen["votre reponse precedente"]["value"] if "votre reponse precedente" in seen else ""
    decided = seen["votre decision"]["value"] if "votre decision" in seen else ""
    prev_label, decision_label = shown_of["votre reponse precedente"], shown_of["votre decision"]
    if q["prev"] and decided:
        fail(q["line"], f"{qid}: « {prev_label} » and « {decision_label} » both hold a value - the page "
                        f"cannot tell a decided question from a reopened one: expected one of them empty (to reopen: "
                        f"the earlier answer in « {prev_label} », « {decision_label} » left empty)")
    if len(choices) < 2:
        fail(q["line"], f"{qid}: {len(choices)} choice(s) - expected 2 to 4 lines « {voc.choice} A », « {voc.choice} B »...")
    elif len(choices) > 4:
        fail(choices[4]["line"], f"{qid}: {len(choices)} choices - expected 2 to 4 "
                                 f"(a 5th choice means two questions)")
    q["seen"], q["choices"] = seen, choices
    q["letters"] = [f["letter"] for f in choices]
    first = {}
    for f in choices:
        if f["letter"] in first:
            fail(f["line"], f"{qid}: « {voc.choice} {f['letter']} » is written twice (first line {first[f['letter']]}) - "
                            f"expected one letter per choice: the page and the pasted answers name a choice by its letter")
        else:
            first[f["letter"]] = f["line"]
    usual = [chr(ord("A") + i) for i in range(len(choices))]
    if choices and q["letters"] != usual:
        note(choices[0]["line"], f"{qid}: choice letters are {', '.join(q['letters'])} - "
                                 f"the grammar writes {', '.join(usual)}")

    for f in choices:
        value = f["value"]
        f["effort"], f["irreversible"], f["effect"] = None, False, ""
        tag = EFFORT_RE.search(value) or EFFECT_RE.search(value)
        if tag:
            if tag.re is EFFECT_RE:
                f["effect"] = tag.group(2)
            written = [p.strip() for p in tag.group(1).split(",")]
            parts = [key(p) for p in written]
            levels = [voc.levels[p] for p in parts if p in voc.levels]  # the internal level (LEVELS) of the file's word
            f["effort"] = levels[0] if len(levels) == 1 else None
            f["irreversible"] = IRREVERSIBLE in parts
            unknown = [w for w, p in zip(written, parts) if p not in voc.levels and p != IRREVERSIBLE]
            if unknown:
                fail(f["line"], f"{qid} {f['shown']}: effort word « {unknown[0] or '(empty)'} » "
                                f"is not known - expected [effort: ...] with {voc.effort_text}")
            elif len(levels) != 1:
                note(f["line"], f"{qid} {f['shown']}: the effort tag does not hold exactly one level "
                                f"({' / '.join(voc.level_words)}): no level can be read")
            value = value[:tag.start()]
        elif EFFORT_ANY_RE.search(value):
            note(f["line"], f"{qid} {f['shown']}: an [effort: ...] tag that is not the last thing "
                            f"of the choice is read as plain text: no effort is read")
        else:
            note(f["line"], f"{qid} {f['shown']}: no [effort: ...] tag")
        f["text"] = value.strip()
        if not f["text"].strip("*_` "):
            note(f["line"], f"{qid}: « {f['shown']} » is empty - expected what he would choose")
        if len(f["effect"].split()) > EFFECT_WORDS:
            note(f["line"], f"{qid} {f['shown']}: its effect holds {len(f['effect'].split())} words - expected one "
                            f"line of at most {EFFECT_WORDS} words: what this choice changes for the owner")
    with_effect = [f["shown"] for f in choices if f["effect"]]
    if with_effect and len(with_effect) < len(choices):
        bare = next(f for f in choices if not f["effect"])
        note(bare["line"], f"{qid} {bare['shown']}: no effect after its effort tag, while {', '.join(with_effect)} "
                           f"carry one - expected an effect on every choice of the question, or on none")

    q["key"] = ""
    key_field = seen.get("cle")
    if key_field:
        q["key"] = key_field["value"]
        count = len(q["key"].split())
        if not q["key"].strip("*_` "):
            fail(key_field["line"], f"{qid}: « {shown_of['cle']} » holds no words - expected one line: why the owner must "
                                    f"not skim this question (or no « {shown_of['cle']} » line)")
        elif count > KEY_WORDS:
            note(key_field["line"], f"{qid}: « {shown_of['cle']} » holds {count} words - expected one line of at most "
                                    f"{KEY_WORDS} words: its « {KEY_MARK} » shows it")
    for k in ("aujourd'hui", "ce qu'on a vu", "enjeu"):
        count = len(seen[k]["value"].split()) if k in seen else 0
        if count > CONTEXT_WORDS:
            note(seen[k]["line"], f"{qid}: « {shown_of[k]} » holds {count} words - expected at most "
                                  f"{CONTEXT_WORDS}: the card shows it as one row")

    # (Pass 84) `Plusieurs réponses : oui` (grammar § 3): the owner may tick several choices; any other value is refused
    q["multi"] = False
    multi = seen.get("plusieurs reponses")
    if multi:
        said = multi["value"].strip("*_` ")
        if key(said) == voc.yes:
            q["multi"] = True
        else:
            fail(multi["line"], f"{qid}: « {shown_of['plusieurs reponses']} » holds « {said or '(nothing)'} » - expected "
                                f"`{voc.yes}` (or no such line: one answer)")

    q["advice"], q["reason"] = None, ""
    advice = seen.get("mon conseil")
    advice_label = shown_of["mon conseil"]
    several = q["multi"] and advice and voc.several_re.match(advice["value"].lstrip("*_` "))
    if several:  # (Pass 84) several advised letters: each a choice, once; kept in alphabetical order, joined as answers are
        value = advice["value"].lstrip("*_` ")
        named = [x.strip().upper() for x in several.group(1).split(",")]
        if [x for x in named if x not in q["letters"]]:
            fail(advice["line"], f"{qid}: « {advice_label} » names no choice of this question - expected "
                                 f"{', '.join(q['letters']) or 'a choice letter'} (several joined by `, `) or `{voc.none}`, then "
                                 f"the reason")
        elif len(set(named)) < len(named):
            fail(advice["line"], f"{qid}: « {advice_label} » names a letter twice - expected each advised letter once")
        else:
            q["advice"] = ", ".join(sorted(named))
            q["reason"] = value[several.end():].lstrip(" " + chr(0x00A0) + chr(0x202F) + "*_`—–-:").strip()
    elif advice:
        value = advice["value"].lstrip("*_` ")
        m = voc.advice_re.match(value)
        named = (m.group(1) or m.group(2)).upper() if m else None
        nothing = voc.none.upper()  # `aucun` / `none`: no advice
        if named != nothing and named not in q["letters"]:
            fail(advice["line"], f"{qid}: « {advice_label} » names no choice of this question - expected "
                                 f"{', '.join(q['letters']) or 'a choice letter'} or `{voc.none}`, then the reason")
        elif named != nothing:
            q["advice"] = named
            q["reason"] = value[m.end():].lstrip("   *_`—–-:").strip()

    q["depends"] = None
    dep = seen.get("depend de")
    if dep:
        value = dep["value"].strip("*_` ")
        m = DEPENDS_RE.match(value)
        if not value:
            note(dep["line"], f"{qid}: « {shown_of['depend de']} » is empty: read as no dependency")
        elif not m:
            note(dep["line"], f"{qid}: « {shown_of['depend de']} » is not written `Qnn=X` "
                              f"(a question id, `=`, a choice letter): read as no dependency")
        else:
            q["depends"] = (m.group(1).upper(), m.group(2).upper(), dep["line"])
            if m.group(3).strip("*_` "):
                note(dep["line"], f"{qid}: the text after `{m.group(1).upper()}={m.group(2).upper()}` "
                                  f"is ignored (one dependency per question)")

    # `Porte sur` (grammar § 3): the item the choices are about; `lint()` checks it is in the file and gives it its fingerprint
    q["about"] = None
    about = seen.get("porte sur")
    if about:
        value = about["value"].strip("*_` ")
        m = ABOUT_RE.match(value)
        if not value:
            note(about["line"], f"{qid}: « {shown_of['porte sur']} » is empty: read as no item")
        elif not m:
            note(about["line"], f"{qid}: « {shown_of['porte sur']} » is not written `Vnn` (the id of an item to validate): "
                                f"read as no item")
        else:
            q["about"] = [m.group(1).upper(), None, about["line"]]
            if m.group(2).strip("*_` "):
                note(about["line"], f"{qid}: the text after `{m.group(1).upper()}` is ignored (one item per question)")

    for k in ("cle", "aujourd'hui", "ce qu'on a vu"):
        if k in seen:
            q["words"].append((shown_of[k], len(seen[k]["value"].split())))
    for f in choices:
        q["words"].append((f["shown"], len(f["text"].split())))
        if f["effect"]:
            q["words"].append((f"{voc.effect} {f['letter']}", len(f["effect"].split())))
    for k in ("enjeu", "mon conseil"):
        if k in seen:
            q["words"].append((shown_of[k], len(seen[k]["value"].split())))

    # a second round: the page starts from the answer `read` wrote (grammar § 9)
    q["seed"] = answer_of(q, decided) if decided else None
    if decided and not q["seed"]:
        note(seen["votre decision"]["line"], f"{qid}: « {decision_label} » holds no answer the page writes "
                                             f"({voc.answer_shapes}{voc.multi_shapes if q['multi'] else ''}): the page "
                                             f"shows the question open, as if empty")


def letters_of(q, said):
    """(Pass 84) The choice letters an answer names, as written: one (`B`), or on a question marked « Plusieurs réponses »
    several, in alphabetical order, joined by `, ` (`A, C`). -> (the named letters still choices of q, each once, in
    alphabetical order, joined as the page writes them: "" when none, when q takes one answer, or when they are not written as
    the page writes them (a letter twice, out of order); why `read` refuses them, "" when it takes them). The one reading of
    the letters: build's seed and « Reprendre » (answer_of(): a letter no longer a choice drops alone), `read` (any fault
    refuses the line, a single letter's as before Pass 84), `Dépend de` (dep_met())."""
    letters = said.split(", ")
    if len(letters) > 1 and not q.get("multi"):
        voc = VOCAB[q.get("lang", "fr")]
        return "", (f"{q['id']} takes one answer (no « {voc.shown['plusieurs reponses']}{voc.colon}{voc.yes} ») - expected "
                    f"one choice letter: {', '.join(q['letters'])}")
    twice = [x for i, x in enumerate(letters) if x in letters[:i]]
    if twice:
        return "", f"{q['id']}: letter {twice[0]} is written twice - expected each ticked letter once, as the page writes them"
    if letters != sorted(letters):
        return "", (f"{q['id']}: letters {said} - expected them in alphabetical order, as the page writes them: "
                    f"{', '.join(sorted(letters))}")
    kept = ", ".join(x for x in letters if x in q["letters"])
    unknown = [x for x in letters if x not in q["letters"]]
    if unknown:
        return kept, f"{q['id']} has no choice {unknown[0]} - expected one of {', '.join(q['letters'])}"
    return kept, ""


def answer_of(q, value):
    """An answer as `read` writes it under a question -> (kind, letter, words), kind = letter,
    default, autre, flou or moot; None when the page writes no such answer for this question. (Pass 84) `letter` holds every
    letter, `A, C` on a question marked « Plusieurs réponses » (letters_of(): one no longer a choice drops alone)."""
    value = unicodedata.normalize("NFC", value)
    voc = VOCAB[q.get("lang", "fr")]  # (English words, 2026-12-18) the answer words of the file's language only
    pick, default, other = PICK_RE.match(value), voc.default_re.match(value), voc.other_re.match(value)
    if voc.moot_re.match(value):
        return "moot", "", ""
    kept = letters_of(q, pick.group(1))[0] if pick else ""
    if kept:
        return "letter", kept, pick.group(2) or ""
    if default and default.group(1) == q["advice"]:
        return "default", q["advice"], ""
    kept = letters_of(q, default.group(1))[0] if default else ""
    if kept:
        return "letter", kept, ""  # the advice changed since: the letter is kept as a choice
    if other:
        return ("autre" if other.group(1) == voc.other else "flou"), "", other.group(2) or ""
    return None


def dep_met(dep, kind, letter):
    """(Pass 75) Whether a `Dépend de Qnn=X` is met by the answer (kind, letter) of Qnn: its letter X, clicked or left as the
    advice. `read` refuses `sans objet` exactly when it is met, and `route` counts a question out when its Qnn is decided and
    it is not: one rule, never a second reading of `Dépend de`. (Pass 84) X among its letters (`A, C`: answer_of())."""
    return kind in ("letter", "default") and dep[1] in letter.split(", ")


def reuse_of(q, value):
    """What « Reprendre cette réponse » sets from an earlier answer -> (choice, words): its letter
    with its words; `autre` with the words of `autre` or `pas clair`; `autre` with the whole text
    when no letter of the question can be read from it."""
    a = answer_of(q, value)
    if a and a[0] in ("letter", "default"):
        return a[1], a[2]
    if a and a[0] in ("autre", "flou"):
        return "autre", a[2]
    return "autre", " ".join(value.split())


PNG_SIGNATURE = bytes((0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A))


def image_kind(data):
    """The kind an image's first bytes say (its signature), as a `data:` address names it; None for any other bytes."""
    if data.startswith(PNG_SIGNATURE):
        return "image/png"
    if data[:3] == bytes((0xFF, 0xD8, 0xFF)):
        return "image/jpeg"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "image/gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


QUICKTIME = "video/quicktime"


def video_kind(data):
    """The kind a video's first bytes say: MP4 (`ftyp` at byte 4), a QuickTime movie (`ftyp` with the brand `qt  `: Edge may
    not play it), WebM (the EBML header 1A 45 DF A3 at byte 0); None for any other bytes, a still image or a sound in an MP4
    container among them (NO_VIDEO_BRANDS: bytes_said names it)."""
    if data[4:8] == b"ftyp":
        return None if data[8:12] in NO_VIDEO_BRANDS else QUICKTIME if data[8:12] == b"qt  " else "video/mp4"
    if data[:4] == bytes((0x1A, 0x45, 0xDF, 0xA3)):
        return "video/webm"
    return None


def sound_kind(data):
    """The kind a sound's first bytes say (Pass 23): MP3 (an ID3 tag `ID3` at byte 0, or the header of an MPEG audio Layer III
    frame: byte 0 FF, byte 1 masked E6 = E2, i.e. FF FB / FA / F3 / F2 / E3 / E2; never a UTF-16 LE byte-order mark FF FE nor
    an AAC stream FF F1 / F9: audit A-001), WAV (`RIFF` at byte 0, `WAVE` at byte 8); None for any other bytes."""
    if data[:3] == b"ID3" or (len(data) > 1 and data[0] == 0xFF and data[1] & 0xE6 == 0xE2):
        return "audio/mpeg"
    if data[:4] == b"RIFF" and data[8:12] == b"WAVE":
        return "audio/wav"
    return None


def bytes_said(data, what="image"):
    """What the bytes of a file under an image, a video or a sound name (`what`) are, said in a refusal: an image, a video
    or a sound of a kind, an SVG drawing, markup, text, or none of them."""
    kind = image_kind(data)
    if kind:
        return f"a {IMAGE_NAMES[kind]} image"
    kind = video_kind(data)
    if kind:
        return "a QuickTime movie (brand `qt  `)" if kind == QUICKTIME else VIDEO_A[kind]
    if data[4:8] == b"ftyp" and data[8:12] in NO_VIDEO_BRANDS:  # Pass 17 T3-1: no video in that container, said by its brand
        return f"{NO_VIDEO_BRANDS[data[8:12]]} (brand `{data[8:12].decode('ascii')}`), no video"
    kind = sound_kind(data)
    if kind:
        return SOUND_A[kind]
    head = data[:1024]
    try:
        text = head.decode("utf-8-sig")
    except UnicodeDecodeError as ex:
        if ex.start < len(head) - 3:  # not a character cut by the 1,024th byte
            return (f"no {what} the page knows (neither "
                    + (" nor ".join(VIDEO_NAMES.values()) if what == "video" else " nor ".join(SOUND_NAMES.values())
                       if what == "sound" else "PNG, JPEG, WebP nor GIF") + ")")
        text = head[:ex.start].decode("utf-8-sig")
    text = text.lstrip()
    if "<svg" in text.casefold():
        return "an SVG drawing (text that can carry a script)"
    return "HTML or another markup text" if text.startswith("<") else "text"


def check_item(v, folder, fail, note):
    """Checks of one item to validate (grammar § 11). Fills v['seen'], v['verdict'] (the value of `Votre
    verdict`), v['text'], the text of its file, line ends folded to LF, v['image'], (its kind, its bytes) for an image,
    v['video'], the same for a video, v['sound'], the same for a sound (Pass 23), and v['page'], (its text, its bytes) for a
    web page (each None when it is not read: no folder given, a refused file, or a file of another kind). (planning) Fills
    v['info'] too: `Pour information` stands in the place of `Votre verdict`, a planning looked at only, which no verdict and
    no `Empreinte` ever follows; and v['planning'], what read_planning() read of a data file, or v['diagram'], what
    read_diagram() read of it."""
    vid = v["id"]
    voc = VOCAB[v.get("lang", "fr")]  # (English words, 2026-12-18) its labels and verdicts in the file's words only
    top, top_label, seen = -1, "", {}
    for f in v["fields"]:
        k = key(f["label"])
        k = ITEM_MARK if k == voc.mark_key else voc.item_labels.get(k)  # None: a label this language does not know
        if k == ITEM_MARK:  # written by `read` (grammar § 9): known, outside the writer's order
            if k in seen:
                note(f["line"], f"{vid}: « {voc.mark} » is written twice: the first one is read")
            else:
                seen[k] = f
            continue
        if k not in ITEM_LABELS:
            note(f["line"], f"{vid}: label « {f['label']} » is not part of an item to validate: ignored")
            continue
        rank, shown = ITEM_LABELS[k][0], voc.item_shown[k]
        if rank < top:
            fail(f["line"], f"{vid}: « {shown} » is written after « {top_label} » - expected order: {voc.item_order}")
        else:
            top, top_label = rank, shown
        if k in seen:
            note(f["line"], f"{vid}: « {shown} » is written twice: the first one is read")
        else:
            seen[k] = f
    for k in ITEM_REQUIRED:
        if k not in seen:
            fail(v["line"], f"{vid}: label « {voc.item_shown[k]} » is missing - expected labels: {voc.item_order}")
    if "votre verdict" not in seen and "pour information" not in seen:
        fail(v["line"], f"{vid}: label « {voc.item_shown['votre verdict']} » is missing - expected labels: {voc.item_order}")
    v["seen"], v["text"], v["image"], v["video"], v["sound"], v["page"], v["file"] = seen, None, None, None, None, None, ""
    v["was"], v["planning"], v["diagram"] = None, None, None
    info = seen.get("pour information")
    v["info"] = bool(info) and "votre verdict" not in seen
    if info:
        shown, said = voc.item_shown["pour information"], info["value"].strip("*_` ")
        if not v["info"]:
            fail(info["line"], f"{vid}: « {shown} » and « {voc.item_shown['votre verdict']} » are both written - expected one: "
                               f"« {voc.item_shown['votre verdict']} » asks his approval, « {shown} » only shows the planning")
        elif key(said) != voc.yes:
            fail(info["line"], f"{vid}: « {shown} » holds « {said or '(nothing)'} » - expected `{voc.yes}` (or the label "
                               f"« {voc.item_shown['votre verdict']} » in its place)")
        if v["info"] and ITEM_MARK in seen:
            note(seen.pop(ITEM_MARK)["line"], f"{vid}: « {voc.mark} » under an item shown for information, where no verdict is "
                                              f"asked: ignored")
    v["verdict"] = seen["votre verdict"]["value"] if "votre verdict" in seen else ""
    if v["verdict"] and not voc.verdict_re.match(unicodedata.normalize("NFC", v["verdict"])):
        fail(seen["votre verdict"]["line"], f"{vid}: « {voc.item_shown['votre verdict']} » holds no verdict the page "
                                            f"writes - expected it empty (the writer leaves it so), or {voc.verdict_text}")
    if "fichier" not in seen:
        return
    line = seen["fichier"]["line"]
    name = v["file"] = seen["fichier"]["value"].strip().strip("`").strip()

    def bad(why):
        fail(line, f"{vid}: « {voc.item_shown['fichier']} » {why}")

    if not name:
        return bad(f"names no file - expected the name of a .md or .txt file, or of a {IMAGE_TEXT} image, or of a "
                   f"{VIDEO_TEXT} video, or of a {SOUND_TEXT} sound, or of a {WEB_TEXT} web page, or of a {PLAN_KIND} "
                   f"planning or diagram, in the folder of {FILE_NAME}")
    if any(c in name for c in ("/", "\\", ":")) or name.startswith(".."):
        return bad(f"« {name} » is a path - expected a file name alone (no slash, backslash, `..` or drive): "
                   f"the file stands in the folder of {FILE_NAME}")
    if name.casefold() in OWN_FILES:
        return bad(f"names « {name} », a file that build or read writes - expected the text to validate in a file of "
                   f"its own (the page's fingerprint would move after every read)")
    ext = os.path.splitext(name)[1].lower()

    def no_planning():  # `Pour information` on another kind of item
        fail(info["line"], f"{vid}: « {voc.item_shown['pour information']} » is written on « {name} », which is no planning - "
                           f"expected « {voc.item_shown['votre verdict']} », or a {PLAN_KIND} planning (references/planning.md)")

    if info and ext != PLAN_KIND:
        no_planning()
    if ext == ".svg":
        return bad(f"names « {name} », an SVG drawing - expected a {IMAGE_TEXT} image (an SVG can carry a script)")
    if ext in VIDEO_OTHER:
        return bad(f"names « {name} », a {ext} video, a kind Edge or Chrome may not play - expected a {VIDEO_TEXT} video")
    if ext in SOUND_OTHER:
        return bad(f"names « {name} », a {ext} sound, a kind this page does not take - expected a {SOUND_TEXT} sound")
    if ext not in ITEM_KINDS and ext not in IMAGE_KINDS and ext not in VIDEO_KINDS and ext not in SOUND_KINDS \
            and ext not in WEB_KINDS and ext != PLAN_KIND:
        return bad(f"names « {name} », a file of another kind - expected {KINDS_TEXT}")
    if folder is None:
        return
    full = os.path.join(folder, name)
    if not os.path.isfile(full):
        return bad(f"names « {name} », which is no file in the folder of {FILE_NAME} - expected the file to "
                   f"validate, beside {FILE_NAME}")
    if os.path.normcase(os.path.dirname(os.path.realpath(full))) != os.path.normcase(os.path.realpath(folder)):
        return bad(f"names « {name} », a link to a file outside the folder of {FILE_NAME} - expected the file itself, "
                   f"in that folder")
    try:
        with open(full, "rb") as f:
            # an image, a video, a sound or a web page: never more than its bar and one byte read (its size, for the refusal,
            # from the file system)
            data = (f.read(IMAGE_BYTES + 1) if ext in IMAGE_KINDS else f.read(VIDEO_BYTES + 1) if ext in VIDEO_KINDS
                    else f.read(SOUND_BYTES + 1) if ext in SOUND_KINDS else f.read(WEB_BYTES + 1) if ext in WEB_KINDS
                    else f.read(PLAN_BYTES + 1) if ext == PLAN_KIND else f.read())
            size = os.fstat(f.fileno()).st_size
    except OSError as ex:
        return bad(f"names « {name} », which cannot be read ({ex.strerror}) - expected a readable "
                   + ("image" if ext in IMAGE_KINDS else "video" if ext in VIDEO_KINDS else "sound" if ext in SOUND_KINDS
                      else "web page" if ext in WEB_KINDS else "planning or diagram" if ext == PLAN_KIND else "text file"))
    if ext == PLAN_KIND:
        drawn = is_diagram(data)
        if info and drawn:  # a diagram is always to approve
            no_planning()
        return (read_diagram if drawn else read_planning)(v, folder, data, size, bad, lambda why: note(line, f"{vid}: « {name} »: {why}"))
    if ext in WEB_KINDS:
        # a web page (Pass 18): its own text in UTF-8, holding a tag only a web page holds; an image or a video under its
        # name said by what its bytes are
        if not data:
            return bad(f"names « {name} », which holds no web page (0 bytes) - expected the web page to validate")
        if len(data) > WEB_BYTES:
            return bad(f"names « {name} », {size:,} bytes - expected a web page of at most 2 MB ({WEB_BYTES:,} bytes): the "
                       f"page carries it inside itself")
        if image_kind(data) or video_kind(data) or (data[4:8] == b"ftyp" and data[8:12] in NO_VIDEO_BRANDS) or sound_kind(data):
            return bad(f"names « {name} », whose bytes are {bytes_said(data)} - expected a web page (UTF-8 text holding "
                       f"{WEB_TAGS}), as its name says")
        try:
            page_text = data.decode("utf-8-sig")
        except UnicodeDecodeError as ex:
            return bad(f"names « {name} », which is not UTF-8 (byte {ex.start}) - expected a web page in UTF-8")
        if not WEB_TAG_RE.search(page_text):
            return bad(f"names « {name} », which holds no {WEB_TAGS} - expected a web page, as its name says (an HTML file)")
        v["page"] = (page_text, data)
        return
    if ext in VIDEO_KINDS:
        want = VIDEO_KINDS[ext]
        if not data:
            return bad(f"names « {name} », which holds no video (0 bytes) - expected the {VIDEO_NAMES[want]} video to validate")
        if len(data) > VIDEO_BYTES:
            return bad(f"names « {name} », {size:,} bytes - expected a video of at most 10 MB ({VIDEO_BYTES:,} bytes): "
                       f"the page carries it inside itself")
        got = video_kind(data)
        if got == QUICKTIME and want == "video/mp4":
            return bad(f"names « {name} », whose bytes are a QuickTime movie (brand `qt  `) - expected an MP4 video: Edge "
                       f"may not play a QuickTime movie (save it again as MP4, H.264)")
        if got != want:
            return bad(f"names « {name} », whose bytes are {bytes_said(data, 'video')} - expected {VIDEO_A[want]}, "
                       f"as its name says")
        v["video"] = (want, data)
        return
    if ext in SOUND_KINDS:
        # a sound (Pass 23): its bytes the kind its name says, at most 10 MB, as a video
        want = SOUND_KINDS[ext]
        if not data:
            return bad(f"names « {name} », which holds no sound (0 bytes) - expected the {SOUND_NAMES[want]} sound to validate")
        if len(data) > SOUND_BYTES:
            return bad(f"names « {name} », {size:,} bytes - expected a sound of at most 10 MB ({SOUND_BYTES:,} bytes): "
                       f"the page carries it inside itself")
        if sound_kind(data) != want:
            return bad(f"names « {name} », whose bytes are {bytes_said(data, 'sound')} - expected {SOUND_A[want]}, "
                       f"as its name says")
        v["sound"] = (want, data)
        return
    if ext in IMAGE_KINDS:
        want = IMAGE_KINDS[ext]
        if not data:
            return bad(f"names « {name} », which holds no image (0 bytes) - expected the {IMAGE_NAMES[want]} image to validate")
        if len(data) > IMAGE_BYTES:
            return bad(f"names « {name} », {size:,} bytes - expected an image of at most 2 MB ({IMAGE_BYTES:,} bytes): "
                       f"the page carries it inside itself")
        if image_kind(data) != want:
            return bad(f"names « {name} », whose bytes are {bytes_said(data)} - expected a {IMAGE_NAMES[want]} image, "
                       f"as its name says")
        v["image"] = (want, data)
        return
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as ex:
        return bad(f"names « {name} », which is not UTF-8 (byte {ex.start}) - expected a UTF-8 text file")
    if not text.strip():
        return bad(f"names « {name} », which holds no text - expected the text to validate")
    v["text"] = LINE_RE.sub("\n", text)
    # (real-use 2026-12-18) the copy `read` kept of this item's file at his last reading (seen\<Vnn><ext>): its changed
    # passages are marked on the page (item_html); unreadable or absent, nothing is marked. Never in a fingerprint
    try:
        with open(os.path.join(folder, SEEN_DIR, vid + ext), "rb") as f:
            v["was"] = LINE_RE.sub("\n", f.read().decode("utf-8-sig"))
    except (OSError, UnicodeDecodeError):
        pass
    count = len(text.split())
    if count > ITEM_WORDS:
        note(line, f"{vid}: « {name} » holds {count} words - expected at most {ITEM_WORDS}: the owner reads it whole")


def said_value(x):
    """A value of a data file as a refusal quotes it: its JSON, one line, cut at 60 characters; one nested too deep for json (how deep
    moves from call to call: data_object() took it) is said in words."""
    try:
        s = json.dumps(x, ensure_ascii=False)
    except RecursionError:
        return "a value nested too deep to be shown"
    return s if len(s) <= 60 else s[:59] + "…"


def blank(x):
    """Whether an optional key of a planning is read as absent: null, "" or spaces."""
    return x is None or isinstance(x, str) and not x.strip()


def shows_nothing(x):
    """Whether an optional key of a diagram is read as absent, a text of it is empty: null, or a text whose every character is a
    space (str.isspace()) or one of UNSEEN. The page's script judges his texts by the same characters."""
    return x is None or isinstance(x, str) and all(c.isspace() or c in UNSEEN for c in x)


def first_of(whos):
    """Who holds a mistake said once: « entry 2 (r1) and 3 other(s) »."""
    return whos[0] + (f" and {len(whos) - 1} other(s)" if len(whos) > 1 else "")


def data_object(v, data, size, bad, kind):
    """The JSON object a data file holds (`kind`: planning, diagram) -> the object, or None, its mistake told by `bad(why)`."""
    what, doc = f"names « {v['file']} »", f"references/{kind}.md"
    if len(data) > PLAN_BYTES:
        return bad(f"{what}, {size:,} bytes - expected a {kind} of at most 2 MB ({PLAN_BYTES:,} bytes)")
    try:
        top = json.loads(data.decode("utf-8-sig"))
        json.dumps(top, ensure_ascii=False).encode("utf-8")
    except UnicodeDecodeError as ex:
        return bad(f"{what}, which is not UTF-8 (byte {ex.start}) - expected a data file in UTF-8")
    except UnicodeEncodeError:
        return bad(f"{what}, which holds half a character (a lone \\ud800-\\udfff code) - expected whole characters")
    except (ValueError, RecursionError) as ex:
        return bad(f"{what}, which is not JSON ({ex}) - expected one JSON object ({doc})")
    if not isinstance(top, dict):
        return bad(f"{what}, which is not one JSON object - expected the data file of {doc}")
    return top


def faults_told(v, faults, bad):
    """Whether a data file holds mistakes: each one told by `bad(why)`, PLAN_FAULTS at most, then their count."""
    what = f"names « {v['file']} »"
    for why in faults[:PLAN_FAULTS]:
        bad(f"{what}: {why}")
    if len(faults) > PLAN_FAULTS:
        bad(f"{what}: {len(faults) - PLAN_FAULTS} more mistake(s) of this file, not listed - fix those above, then run it again")
    return bool(faults)


def real_day(text):
    """Whether a text is a real date, `YYYY-MM-DD`."""
    m = PLAN_DATE_RE.fullmatch(text)
    try:
        return bool(m) and bool(datetime.date(*(int(x) for x in m.groups())))
    except ValueError:
        return False


def plan_image(folder, name):
    """One image a planning names -> (its kind, its bytes, ""), or (None, None, the reason `build` cannot take it): said on
    a `planning Vnn:` line, never a refusal (the calling skill's text cannot fix it)."""
    want = IMAGE_KINDS.get(os.path.splitext(name)[1].lower())
    if not want:
        return None, None, f"a kind the page does not show (expected {IMAGE_TEXT})"
    full = os.path.join(folder, name)
    if not os.path.isfile(full):
        return None, None, f"no file of this name beside {FILE_NAME}"
    if os.path.normcase(os.path.dirname(os.path.realpath(full))) != os.path.normcase(os.path.realpath(folder)):
        return None, None, f"a link to a file outside the folder of {FILE_NAME}"
    try:
        with open(full, "rb") as f:
            data, size = f.read(IMAGE_BYTES + 1), os.fstat(f.fileno()).st_size
    except OSError as ex:
        return None, None, f"cannot be read ({ex.strerror})"
    if not data:
        return None, None, "empty (0 bytes)"
    if len(data) > IMAGE_BYTES:
        return None, None, f"{size:,} bytes, over 2 MB"
    if image_kind(data) != want:
        return None, None, f"its bytes are {bytes_said(data)}, not a {IMAGE_NAMES[want]} image"
    return want, data, ""


def read_planning(v, folder, data, size, bad, note):
    """The data file of a planning (references/planning.md), judged whole: `bad(why)` for each mistake (PLAN_FAULTS at most,
    then their count), `note(why)` for what is ignored. A correct file fills v['planning']: "read_at"; "labels" (the
    defaults given in the page's language); "statuses", the legend [(name, colour)]: the used ones of `statuses` in its
    order, then the others by their first entry in the file, a colour given by default; "entries" in the order shown (by
    date, then by time, none first, then as in the file; no date last), each with every field ("" when absent) and its
    images; "info", the `planning Vnn:` lines (those of the images first: "missed" of them); "hash", its share of the
    item's fingerprint, `read_at` and the unknown keys left out."""
    vid, t = v["id"], PAGE_TEXT[v.get("lang", "fr")]
    top = data_object(v, data, size, bad, "planning")
    if top is None:
        return None
    faults, notes = [], []

    def line_in(at, k, x, most):
        """A one-line text of a key, or "" and its mistake named."""
        if not isinstance(x, str) or not ONE_LINE_RE.fullmatch(x):
            faults.append(f"{at}`{k}` holds {said_value(x)} - expected a text on one line")
        elif len(x) > most:
            faults.append(f"{at}`{k}` holds {len(x)} characters - expected at most {most}")
        else:
            return x
        return ""

    for k, want in (("type", '"planning" or "diagram"'), ("read_at", "when its source was read: a real `YYYY-MM-DD HH:MM`"), ("entries", "an array of entries")):
        if k not in top:
            faults.append(f"`{k}` is missing - expected {want}")
    if "type" in top and top["type"] != "planning":
        faults.append(f"`type` holds {said_value(top['type'])} - expected \"planning\" or \"diagram\"")
    read_at = top.get("read_at")
    day, _, clock = read_at.partition(" ") if isinstance(read_at, str) else ("", "", "")
    if "read_at" in top and not (real_day(day) and PLAN_TIME_RE.fullmatch(clock)):
        faults.append(f"`read_at` holds {said_value(read_at)} - expected when its source was read: a real `YYYY-MM-DD HH:MM`")
    groups = {}
    for k in ("labels", "statuses"):
        groups[k] = None if blank(top.get(k)) else top[k]
        if groups[k] is not None and not isinstance(groups[k], dict):
            faults.append(f"`{k}` holds {said_value(groups[k])} - expected an object")
            groups[k] = None
    labels = {k: line_in("`labels`: ", k, groups["labels"][k], 24) for k in PLAN_LABELS if not blank((groups["labels"] or {}).get(k))}
    for name, colour in (groups["statuses"] or {}).items():
        if colour not in PLAN_COLOURS:
            faults.append(f"`statuses`: {said_value(name)} holds {said_value(colour)} - expected one of {', '.join(PLAN_COLOURS)}")
    entries = top.get("entries", [])
    if not isinstance(entries, list):
        faults.append(f"`entries` holds {said_value(entries)} - expected an array")
        entries = []
    out, canon, ids, unknown = [], [], {}, {}
    for rank, raw in enumerate(entries, 1):
        who = f"entry {rank}"
        if not isinstance(raw, dict):
            faults.append(f"{who}: holds {said_value(raw)} - expected one object")
            continue
        given = {k: raw[k] for k in PLAN_ENTRY if k in raw and (k == "title" or not blank(raw[k]))}
        eid = given.get("id", f"#{rank}")
        if "id" in given:
            eid = str(eid) if type(eid) is int and 0 <= eid < 10 ** 64 else unicodedata.normalize("NFC", eid) if isinstance(eid, str) else ""
            if not PLAN_ID_RE.fullmatch(eid) or eid != eid.strip() or eid.startswith("#") \
                    or any(unicodedata.category(c) in ("Cc", "Zl", "Zp") for c in eid):
                faults.append(f"{who}: `id` holds {said_value(raw['id'])} - expected 1 to 64 characters, none of ( ) « » nor a control "
                              f"character, no space at its ends, not opening on `#`; or a whole number, 0 or more")
            else:
                who += f" ({eid})"
                if eid in ids:
                    faults.append(f"{who}: `id` is already used by entry {ids[eid]} - expected one id per entry")
                ids.setdefault(eid, rank)
        at, e = f"{who}: ", {"id": eid, "rank": rank, "images": []}
        for k in raw:
            if k not in PLAN_ENTRY:
                unknown.setdefault(k, []).append(who)
        if "title" not in given:
            faults.append(f"{at}`title` is missing - expected its title, on one line")
        elif isinstance(given["title"], str) and blank(given["title"]):
            faults.append(f"{at}`title` holds {said_value(given['title'])} - expected its title, on one line")
        for k, most in (("title", 200), ("group", 60), ("place", 60), ("status", 60)):
            e[k] = line_in(at, k, given[k], most) if k in given else ""
        for k, fits, want in (
                ("date", lambda x: isinstance(x, str) and real_day(x), "a real date, `YYYY-MM-DD`"),
                ("time", lambda x: isinstance(x, str) and PLAN_TIME_RE.fullmatch(x), "a time, `HH:MM`, 00:00 to 23:59"),
                ("text", lambda x: isinstance(x, str), "a text"),
                ("link", lambda x: isinstance(x, str) and ONE_LINE_RE.fullmatch(x) and PLAN_LINK_RE.fullmatch(x),
                 "an address starting `http://` or `https://`, on one line")):
            e[k] = given.get(k, "")
            if k in given and not fits(given[k]):
                faults.append(f"{at}`{k}` holds {said_value(given[k])} - expected {want}")
        names = given.get("images", [])
        if not isinstance(names, list):
            faults.append(f"{at}`images` holds {said_value(names)} - expected an array of file names")
            names = []
        for name in names:
            if not isinstance(name, str) or blank(name) or any(unicodedata.category(c) in ("Cc", "Zl", "Zp") for c in name):
                faults.append(f"{at}`images` holds {said_value(name)} - expected the name of a file")
            elif any(c in name for c in ("/", "\\", ":")) or name.startswith(".."):
                faults.append(f"{at}`images` holds {said_value(name)}, a path - expected a file name alone, in the folder of {FILE_NAME}")
            else:
                e["images"].append({"name": name, "kind": None, "data": None, "why": "", "out": False})
        out.append(e)
        canon.append({**given, "id": eid})
    if faults_told(v, faults, bad):
        return None
    for at, held, known in (("", top, PLAN_KEYS), ("`labels`: ", groups["labels"] or {}, PLAN_LABELS)):
        notes += [f"{at}`{said_value(k)[1:-1]}` is a key the format does not know: ignored" for k in held if k not in known]
    notes += [f"{first_of(whos)}: `{said_value(k)[1:-1]}` is a key the format does not know: ignored" for k, whos in unknown.items()]
    using = {}  # each status used -> its entries, by its first one in the file
    for e in out:
        if e["status"]:
            using.setdefault(e["status"], []).append(f"entry {e['rank']}" + ("" if e["id"].startswith("#") else f" ({e['id']})"))
    listed = groups["statuses"] or {}
    notes += [f"status {said_value(s)} of `statuses` is used by no entry" for s in listed if s not in using]
    if groups["statuses"] is not None:
        notes += [f"status {said_value(s)} ({first_of(whos)}) is not in `statuses`: a colour is given to it" for s, whos in using.items() if s not in listed]
    for why in notes:
        note(why)
    bare = [s for s in using if s not in listed]
    colours = {s: listed[s] for s in listed if s in using}
    colours.update((s, (PLAN_DEFAULTS + ("grey",) * len(bare))[n]) for n, s in enumerate(bare))
    held, info = {}, []
    for e in out:
        e["colour"] = colours.get(e["status"], "")
        for i in e["images"]:
            if i["name"] not in held:
                kind, raw, why = plan_image(folder, i["name"])
                held[i["name"]] = kind, raw, why, "absent" if raw is None else hashlib.sha256(raw).hexdigest()
            i["kind"], i["data"], i["why"] = held[i["name"]][:3]
            if i["why"]:
                info.append(f"planning {vid}: image not shown: {e['id']}: {i['name']}: {i['why']}")
    missed = len(info)
    if not out:
        info.append(f"planning {vid}: no entry")
    elif len(out) > PLAN_LONG:
        info.append(f"planning {vid}: {len(out)} entries (a long page)")
    if len(bare) > len(PLAN_DEFAULTS) + 1:
        info.append(f"planning {vid}: {len(bare)} statuses with no colour given: the 6th and the later ones share grey")
    shape = {"labels": {k: groups["labels"][k] for k in labels}, "statuses": [[s, c] for s, c in listed.items()], "entries": canon}
    images = [[i["name"], held[i["name"]][3]] for e in out for i in e["images"]]
    v["planning"] = {
        "read_at": read_at, "labels": {k: labels.get(k) or t["plan_" + k] for k in PLAN_LABELS}, "statuses": list(colours.items()),
        "entries": sorted(out, key=lambda e: (not e["date"], (e["date"], e["time"]) if e["date"] else ("", ""), e["rank"])),
        "info": info, "missed": missed,
        "hash": hashlib.sha256(json.dumps([shape, images], ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()}
    return None


def is_diagram(data):
    """Whether the bytes of a .json data file are a diagram's: its `type` says so. A file that is not one JSON object is told by the
    words `"type": "diagram"` in it, so that its mistake is said of the right kind; any other file is judged as a planning."""
    try:
        top = json.loads(data.decode("utf-8-sig"))
    except (ValueError, RecursionError):
        top = None
    return top.get("type") == "diagram" if isinstance(top, dict) else bool(DIAG_TYPE_RE.search(data))


def diagram_words(x):
    """A text of a diagram as the page keeps it: NFC, its line ends LF, no NUL (D07: no browser keeps one)."""
    return unicodedata.normalize("NFC", LINE_RE.sub("\n", x.replace("\x00", ""))) if isinstance(x, str) else x


def read_diagram(v, folder, data, size, bad, note):
    """The data file of a diagram (references/diagram.md), judged whole: `bad(why)` for each mistake, `note(why)` for what is ignored,
    as read_planning(). A correct file fills v['diagram']: "boxes" and "arrows", in the file's order, every key given (each absent one
    its default, "" for a text or a colour; a text in NFC, its line ends LF); "placed", whether the file gives the positions
    (else diagram_layout()'s); "info", the `diagram Vnn:` line; "hash", its share of the item's fingerprint; "drawing", its share of
    the one his « à corriger » stands on (fingerprint()). v['held']: the file's bytes, those `read` keeps before it replaces them."""
    v["held"] = data
    top = data_object(v, data, size, bad, "diagram")
    if top is None:
        return None
    faults, unknown = [], {(0, k): [] for k in top if k not in DIAG_KEYS}  # (0 the file, 1 a box, 2 an arrow; the key) -> who holds it

    def one_of(who, raw, k, allowed, absent):
        if shows_nothing(raw.get(k)):
            return absent
        if raw[k] not in allowed:
            faults.append(f"{who}: `{k}` holds {said_value(raw[k])} - expected one of {', '.join(allowed)}")
            return absent
        return raw[k]

    def whole(who, raw, k, low, high, absent):
        if shows_nothing(raw.get(k)):
            return absent
        if type(raw[k]) is not int or not low <= raw[k] <= high:
            faults.append(f"{who}: `{k}` holds {said_value(raw[k])} - expected a whole number, {low} to {high}")
            return absent
        return raw[k]

    def objects(k, given):
        """Each object of an array -> (its rank, how a refusal names it, itself); a value that is none: named, passed over."""
        for rank, raw in enumerate(given, 1):
            if isinstance(raw, dict):
                yield rank, f"{k} {rank}", raw
            else:
                faults.append(f"{k} {rank}: holds {said_value(raw)} - expected one object")

    given = top.get("boxes")
    listed = isinstance(given, list)
    if "boxes" not in top:
        faults.append(f"`boxes` is missing - expected an array of 1 to {DIAG_BOXES} boxes")
    elif not listed:
        faults.append(f"`boxes` holds {said_value(given)} - expected an array of 1 to {DIAG_BOXES} boxes")
    elif not 1 <= len(given) <= DIAG_BOXES:
        faults.append(f"`boxes` holds {len(given)} boxes - expected 1 to {DIAG_BOXES}")
    boxes, ids, some = [], {}, 0
    for rank, who, raw in objects("box", given if listed else []):
        bid, said = raw.get("id"), diagram_words(raw.get("text"))
        want = "1 to 32 characters among A-Z, a-z, 0-9, _ and -"
        if "id" not in raw:
            faults.append(f"{who}: `id` is missing - expected {want}")
        elif not isinstance(bid, str) or not DIAG_ID_RE.fullmatch(bid):
            faults.append(f"{who}: `id` holds {said_value(bid)} - expected {want}")
        else:
            who += f" ({bid})"
            if bid in ids:
                faults.append(f"{who}: `id` is already used by box {ids[bid]} - expected one id per box")
        if isinstance(bid, str):
            ids.setdefault(bid, rank)
        if "text" not in raw:
            faults.append(f"{who}: `text` is missing - expected the words of the box")
        elif not isinstance(said, str) or shows_nothing(said):
            faults.append(f"{who}: `text` holds {said_value(raw['text'])} - expected the words of the box, 1 to {DIAG_TEXT} characters")
        elif len(said) > DIAG_TEXT:
            faults.append(f"{who}: `text` holds {len(said)} characters - expected at most {DIAG_TEXT}")
        for k in raw:
            if k not in DIAG_BOX:
                unknown.setdefault((1, k), []).append(who)
        shape = one_of(who, raw, "shape", DIAG_SHAPES, DIAG_SHAPES[0])
        b = {"id": bid, "text": said, "shape": shape, "colour": one_of(who, raw, "colour", DIAG_COLOURS, "")}
        b.update((k, whole(who, raw, k, *DIAG_PLACE, None)) for k in ("x", "y"))
        b.update((k, whole(who, raw, k, *DIAG_SIDE, absent)) for k, absent in zip(("w", "h"), DIAG_SIZES[shape]))
        some += sum(not shows_nothing(raw.get(k)) for k in ("x", "y"))
        boxes.append(b)
    given = [] if shows_nothing(top.get("arrows")) else top["arrows"]
    if not isinstance(given, list):
        faults.append(f"`arrows` holds {said_value(given)} - expected an array of at most {DIAG_ARROWS} arrows")
        given = []
    elif len(given) > DIAG_ARROWS:
        faults.append(f"`arrows` holds {len(given)} arrows - expected at most {DIAG_ARROWS}")
    arrows, pairs = [], {}
    for rank, who, raw in objects("arrow", given):
        ends = []
        for k in ("from", "to"):
            if k not in raw:
                faults.append(f"{who}: `{k}` is missing - expected the id of a box of this file")
            elif not isinstance(raw[k], str) or listed and raw[k] not in ids:  # no `boxes` at all is said once
                faults.append(f"{who}: `{k}` holds {said_value(raw[k])} - expected the id of a box of this file")
            else:
                ends.append(raw[k])
        if len(ends) == 2:
            who += f" ({ends[0]} → {ends[1]})"
            if ends[0] == ends[1]:
                faults.append(f"{who}: `to` is the box the arrow leaves - expected another box")
            elif tuple(ends) in pairs:
                faults.append(f"{who}: `from` and `to` are already those of arrow {pairs[tuple(ends)]} - expected one arrow at most from "
                              f"one box to another")
            pairs.setdefault(tuple(ends), rank)
        said = diagram_words(raw.get("text"))
        said = "" if shows_nothing(said) else said
        if not isinstance(said, str) or not ONE_LINE_RE.fullmatch(said):
            faults.append(f"{who}: `text` holds {said_value(raw['text'])} - expected a text on one line")
        elif len(said) > DIAG_ARROW_TEXT:
            faults.append(f"{who}: `text` holds {len(said)} characters - expected at most {DIAG_ARROW_TEXT}")
        for k in raw:
            if k not in DIAG_ARROW:
                unknown.setdefault((2, k), []).append(who)
        arrows.append({"from": raw.get("from"), "to": raw.get("to"), "text": said})
    if faults_told(v, faults, bad):
        return None
    for (_, k), whos in unknown.items():
        note((f"{first_of(whos)}: " if whos else "") + f"`{said_value(k)[1:-1]}` is a key the format does not know: ignored")
    placed = some == 2 * len(boxes)
    if not placed:
        if some:
            note("`x` and `y` are not written on every box: those written are not used, the boxes are laid out by their arrows - expected "
                 "both on every box, or on none")
        spots = diagram_layout(boxes, arrows)
        for b in boxes:
            b["x"], b["y"] = spots[b["id"]]
    v["diagram"] = {
        "boxes": boxes, "arrows": arrows, "placed": placed, "hash": diagram_hash(boxes, arrows), "drawing": diagram_drawing_hash(boxes, arrows),
        "info": [f"diagram {v['id']}: {len(boxes)} boxes (a large diagram)"] if len(boxes) > DIAG_LARGE else []}
    return None


def diagram_layout(boxes, arrows):
    """Where the boxes of a diagram go when its file gives no positions -> {id: (x, y)}. From left to right, by the arrows: walked
    from each box in the file's order, an arrow that comes back on the way already walked left out; a box stands one column after the
    farthest box that leads to it. In a column, the boxes in the file's order, the shorter columns in the middle of the longest one.
    Every place is as wide as the widest box and as tall as the tallest one, 220 by 120 at least, the box in its middle: whatever the
    sizes the file gives, no box stands on another. Three things more (owner 2026-12-27), several tries compared (one row, and the
    numbers of rows around the one that would show 7 tenths of the diagram's size in the page's frame, DIAG_FRAME), the best kept
    (`worth`), the fewer rows and the boxes left where they stand when as good:
    - columns too many to be read in the frame go on as a second row of columns under the first, from right to left, then a
      third from left to right; a turn is put where the two columns it joins hold one box each, when two columns away at most;
    - an arrow's text gets its room: the columns it joins stand farther apart (the rows of columns, when it joins two);
    - an arrow drawn straight from centre to centre that would cross a third box: that box moves down or up, with the boxes of its
      column in its way, until the arrow is DIAG_CLEAR away; never a box more than two places from where it stood, never for an
      arrow drawn straight down, a bounded number of looks (`tries`). An arrow left across a box counts against the try."""
    leaving = {b["id"]: [] for b in boxes}
    for a in arrows:
        leaving[a["from"]].append(a["to"])
    onward, done, last_first = {}, {}, []

    def walk(at):  # 200 boxes at most: never deep
        done[at], onward[at] = False, []
        for to in leaving[at]:
            if to not in done:
                walk(to)
            if done[to]:  # else still on the way: the arrow comes back
                onward[at].append(to)
        done[at] = True
        last_first.append(at)
    for b in boxes:
        if b["id"] not in done:
            walk(b["id"])
    column = dict.fromkeys(leaving, 0)
    for at in reversed(last_first):
        for to in onward[at]:
            column[to] = max(column[to], column[at] + 1)
    columns = {}
    for b in boxes:
        columns.setdefault(column[b["id"]], []).append(b)
    cols = [columns[n] for n in sorted(columns)]
    wide, tall = max(220, *(b["w"] for b in boxes)), max(120, *(b["h"] for b in boxes))
    step, by_id = tall + 20, {b["id"]: b for b in boxes}
    row = {b["id"]: n for one in cols for n, b in enumerate(one)}

    def words(a, length):
        """The room the text of an arrow of that length takes, as the editor writes it: (width, height); none: (0, 0)."""
        if not a["text"]:
            return 0, 0
        line, long = max(154, int(0.7 * length)), 8 * len(a["text"])  # the editor's own line; 14 px letters, 8 px each
        return min(long, line) + 10, 18 * -(-long // line) + 10

    def shown(k):
        """The share of its own size at which k rows of columns, as equal as can be, would show in the page's frame, 1 at most,
        the room of the arrows' texts and the boxes moved left out: a first guess of the number of rows."""
        base, more = divmod(len(cols), k)
        sizes, at, high = [base + (n < more) for n in range(k)], 0, (k - 1) * DIAG_APART
        for m in sizes:
            high += max(len(one) for one in cols[at:at + m]) * step - 20
            at += m
        return min(1, DIAG_FRAME[0] / (sizes[0] * wide + (sizes[0] - 1) * DIAG_APART), DIAG_FRAME[1] / high)

    def split(k, turn):
        """The columns in k rows of columns -> how many each holds: as equal as can be, the longer rows first. With `turn`, each
        turn is put, two columns away at most, where the column before it and the column after it hold one box each: the arrow
        that goes straight down at a turn would cross the other boxes of those two columns."""
        base, more = divmod(len(cols), k)
        ends, at = [], 0
        for n in range(k - 1):
            at += base + (n < more)
            low, top = (ends[-1] + 1 if ends else 1), len(cols) - (k - 1 - n)
            ends.append(next((c for c in ((at, at - 1, at + 1, at - 2, at + 2) if turn else ())
                              if low <= c <= top and len(cols[c - 1]) == len(cols[c]) == 1), min(max(at, low), top)))
        return [b - a for a, b in zip([0] + ends, ends + [len(cols)])]


    def laid(sizes, moving):
        """The diagram in rows of columns of those sizes, the boxes moved out of the arrows' way or not
        -> ({id: (x, y)}, how many arrows are still drawn across a box)."""
        slot, band, at, s, way = {}, {}, 0, 0, 1
        for n, m in enumerate(sizes):
            for i, one in enumerate(cols[at:at + m]):
                for b in one:
                    slot[b["id"]], band[b["id"]] = s + way * i, n
            s, way, at = s + way * (m - 1), -way, at + m
        first = min(slot.values())  # a second row longer than the first goes on to the left of it
        slot = {bid: s - first for bid, s in slot.items()}
        gap, rise = [DIAG_APART] * max(slot.values()), [DIAG_APART] * len(sizes)
        for a in arrows:
            f, t = a["from"], a["to"]
            if a["text"] and band[f] == band[t] and abs(slot[f] - slot[t]) == 1:
                n = min(slot[f], slot[t])
                gap[n] = max(gap[n], words(a, 0)[0] + 26)
            elif a["text"] and slot[f] == slot[t] and abs(band[f] - band[t]) == 1:
                n = max(band[f], band[t])
                rise[n] = max(rise[n], words(a, 0)[1] + 40)
        left = [40]
        for more in gap:
            left.append(left[-1] + wide + more)
        push = dict.fromkeys(by_id, 0)

        def spots():
            at, base, out = 0, 40, {}
            for n, m in enumerate(sizes):
                part = cols[at:at + m]
                most = max(len(one) for one in part)
                rel = {b["id"]: (most - len(one)) * (step // 2) + row[b["id"]] * step + push[b["id"]] for one in part for b in one}
                base += (rise[n] if n else 0) - min(rel.values())
                for bid, y in rel.items():
                    b = by_id[bid]
                    out[bid] = (left[slot[bid]] + (wide - b["w"]) // 2, base + y + (tall - b["h"]) // 2)
                base += max(rel.values()) + tall
                at += m
            return out

        def across(a, b, at):
            """The moves that take box b out of the way of arrow a: (down, up), both endless for an arrow drawn straight down or
            up (a box of its column never leaves its way: the boxes of a column keep their order); None when it does not cross b."""
            f, t = by_id[a["from"]], by_id[a["to"]]
            (x1, y1), (x2, y2) = ((at[e["id"]][0] + e["w"] / 2, at[e["id"]][1] + e["h"] / 2) for e in (f, t))
            more = words(a, math.hypot(x2 - x1, y2 - y1))[1] // 2
            near, x, y = DIAG_SEEN + more, *at[b["id"]]
            lo, hi = max(min(x1, x2), x - near), min(max(x1, x2), x + b["w"] + near)
            if lo > hi or lo == hi and x1 != x2:
                return None
            ya, yb = (y1, y2) if x1 == x2 else (y1 + (y2 - y1) * (lo - x1) / (x2 - x1), y1 + (y2 - y1) * (hi - x1) / (x2 - x1))
            if max(ya, yb) <= y - near or min(ya, yb) >= y + b["h"] + near:
                return None
            if x1 == x2:
                return math.inf, math.inf
            return math.ceil(max(ya, yb) + DIAG_CLEAR + more - y), math.ceil(y + b["h"] + DIAG_CLEAR + more - min(ya, yb))

        def move(bid, by):
            """Box `bid` by that many pixels down (up when negative), the boxes of its column kept a place apart."""
            one = [b["id"] for b in cols[column[bid]]]
            push[bid] += by
            order = one[row[bid]:] if by > 0 else one[row[bid]::-1]
            for before, after in zip(order, order[1:]):
                short = step - ((row[after] - row[before]) * step + push[after] - push[before]) * (1 if by > 0 else -1)
                if short <= 0:
                    break
                push[after] += short if by > 0 else -short

        tries, moves, moved = 40000, 4 * len(boxes), moving  # the arrow and box pairs looked at, the moves made: each try its own
        while moved and tries > 0 and moves > 0:
            moved, at = False, spots()
            for a in arrows:
                for b in boxes:
                    if b["id"] in (a["from"], a["to"]):
                        continue
                    tries -= 1
                    hit = across(a, b, at)
                    # the nearer way out first; never a box more than two places from where it stood
                    by = next((by for by in sorted((hit[0], -hit[1]), key=abs) if abs(push[b["id"]] + by) <= 2 * step), 0) if hit and moves > 0 else 0
                    if by:
                        move(b["id"], by)
                        moved, moves, at = True, moves - 1, spots()
        at = spots()
        return at, sum(1 for a in arrows if any(b["id"] not in (a["from"], a["to"]) and across(a, b, at) for b in boxes))

    def worth(at, left_across):
        """How good a try is: the tenths of its size at which the page's frame shows it (as the editor counts them), 7 at most
        (larger is no easier to read), less 2 for an arrow left across a box, 4 for two or more; then the fewer such arrows.
        Under a tenth the frame does not show it whole: such a try comes after every other, the larger of two first."""
        xs, ys = ([p[n] + by_id[bid][side] * far for bid, p in at.items() for far in (0, 1)] for n, side in ((0, "w"), (1, "h")))
        share = min(DIAG_FRAME[0] / (max(xs) - min(xs)), DIAG_FRAME[1] / (max(ys) - min(ys)))
        return (min(7, int(share * 10 + 1e-9)) if share >= 0.1 else share - 9) - 2 * min(left_across, 2), -left_across

    rows = next((k for k in range(1, len(cols) + 1) if shown(k) >= 0.7), None) or max(range(1, len(cols) + 1), key=lambda k: (shown(k), -k))
    best, seen = None, set()
    for k in sorted({1, rows - 1, rows, rows + 1} & set(range(1, len(cols) + 1))):  # fewer rows first: kept when as good
        for turn in (False, True):
            sizes = split(k, turn)
            if tuple(sizes) in seen:
                continue
            seen.add(tuple(sizes))
            for moving in (False, True):  # the boxes where they stand first: moved only when that is better
                at, left_across = laid(sizes, moving)
                if best is None or worth(at, left_across) > best[0]:
                    best = worth(at, left_across), at
                if best[0] == (7, 0):
                    return best[1]
    return best[1]


def diagram_hash(boxes, arrows, sides=()):
    """What his approval of a diagram stands on, one hash: its boxes (id, text, shape, colour) and its arrows (from, to, text),
    whatever their order; never a place nor a size (moved, it is still the diagram he approved). `sides`: more keys of a box."""
    def nfc(x):
        return unicodedata.normalize("NFC", x)
    return hashlib.sha256(json.dumps({"boxes": sorted([b["id"], nfc(b["text"]), b["shape"], b["colour"], *(b[k] for k in sides)] for b in boxes),
                                      "arrows": sorted([a["from"], a["to"], nfc(a["text"])] for a in arrows)},
                                     ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def diagram_drawing_hash(boxes, arrows):
    """What his « à corriger » on a diagram stands on, one hash: diagram_hash()'s, and each box's place and size as the page draws it."""
    return diagram_hash(boxes, arrows, ("x", "y", "w", "h"))


# --- his version of a diagram, as `read` takes it (references/diagram.md §§ 3-4) -----------------
DIAG_LINE_TEXT = ('`{"b": [[id, text, shape, x, y, w, h], …], "a": [[from, to, text], …], "l": <arrows with a loose end>, '
                  '"t": [[text, x, y], …]}`')


def diagram_line(raw):
    """One line of a copied text, as it was pasted -> (Vnn, what stands after its colon) when it is the line that carries his version of
    a diagram (`Vnn schéma : <json>`, `Vnn diagram: <json>`: either word in either file), else None. Its JSON is left as pasted: NFC
    would join the `n` of an escaped line break to a combining accent after it."""
    head, colon, said = raw.partition(":")
    m = re.fullmatch(r"(V[0-9]+)\s+(\S+)\s*", unicodedata.normalize("NFC", head)) if colon else None
    return (m.group(1), said.strip()) if m and m.group(2) in [voc.diagram for voc in VOCAB.values()] else None


def drawn_by_him(said):
    """The <json> of that line, judged alone, nothing of it taken on trust -> ({"boxes": [(id, text, shape, x, y, w, h)], "arrows":
    [(from, to, text)], "loose": n, "notes": [text]}, "") or (None, what is wrong). The ids are the line's: no box twice, each end of an
    arrow a box of the line; the numbers whole, of any size; the texts as the page keeps them (diagram_words())."""
    wrong = f"the diagram line is not written as the page writes it - expected {DIAG_LINE_TEXT} on one line"

    def no_number(x):
        raise ValueError(x)

    def number_in(x):  # the interpreter's own limit on digits moves with its version and its settings
        return int(x) if len(x) <= DIAG_DIGITS else no_number(x)

    def text(x):  # half a character has no UTF-8 form: no file could hold it
        return isinstance(x, str) and not any(0xD800 <= ord(c) <= 0xDFFF for c in x)

    def whole(x):
        """A whole number, or a decimal one that is whole (JavaScript has one kind of number); None: anything else."""
        return x if type(x) is int else int(x) if type(x) is float and x.is_integer() else None

    try:
        top = json.loads(said, parse_int=number_in, parse_constant=no_number)
    except (ValueError, RecursionError):
        return None, wrong
    if not isinstance(top, dict) or sorted(top) != ["a", "b", "l", "t"] or not all(isinstance(top[k], list) for k in "abt"):
        return None, wrong
    got, ids = {"boxes": [], "arrows": [], "loose": top["l"], "notes": []}, {}
    for n, row in enumerate(top["b"], 1):
        fits = isinstance(row, list) and len(row) == 7 and isinstance(row[0], str) and row[2] in DIAG_SHAPES
        sides = [whole(x) for x in row[3:]] if fits else [None]
        if not fits or not (DIAG_ID_RE.fullmatch(row[0]) or DIAG_NEW_RE.fullmatch(row[0])) or None in sides or not isinstance(row[1], str):
            return None, f"box {n} of his diagram holds {said_value(row)} - expected [id, text, shape, x, y, w, h], its numbers whole"
        if not text(row[1]):
            return None, f"box {n} of his diagram holds half a character (a lone \\ud800-\\udfff code) - expected whole characters"
        if row[0] in ids:
            return None, f"box {n} of his diagram has the id of box {ids[row[0]]} ({row[0]}) - expected one id per box"
        ids[row[0]] = n
        got["boxes"].append((row[0], diagram_words(row[1]), row[2], *sides))
    for n, row in enumerate(top["a"], 1):
        if not isinstance(row, list) or len(row) != 3 or not all(text(x) for x in row) or row[0] not in ids or row[1] not in ids:
            return None, f"arrow {n} of his diagram holds {said_value(row)} - expected [from, to, text], from and to the ids of two boxes of the line"
        got["arrows"].append((row[0], row[1], diagram_words(row[2])))
    if type(top["l"]) is not int or not 0 <= top["l"] <= DIAG_ARROWS:
        return None, f"`l` holds {said_value(top['l'])} - expected how many arrows have a loose end, 0 to {DIAG_ARROWS}"
    for n, row in enumerate(top["t"], 1):
        if not isinstance(row, list) or len(row) != 3 or not text(row[0]) or None in (whole(row[1]), whole(row[2])):
            return None, f"note {n} of his diagram holds {said_value(row)} - expected [text, x, y]"
        got["notes"].append(diagram_words(row[0]))
    return got, ""


def his_version(said, was, free, drawn=()):
    """His diagram (drawn_by_him()) as the data file will hold it: whatever the editor let him do, a file `build` takes. A box with no
    text goes, with its arrows; a text past its limit is cut at it; an arrow's text on one line; an arrow from a box to itself goes; of
    two arrows from one box to another the first stays, with its text or else the second's; a place or a size goes to its nearest bound.
    A box keeps the colour the diagram `was` gives it. One he drew gets the next id of `free`, but when it is one of `drawn`, the boxes
    he had drawn on that same page before: found by its words and its place, else by its words, else by its place, it keeps its id. ->
    (boxes, arrows, one phrase per thing brought back to a limit)"""
    def within(x, bounds):
        return min(max(x, bounds[0]), bounds[1])
    colours = {b["id"]: b["colour"] for b in was["boxes"]}
    kept, gone, long = [], set(), []
    for bid, text, shape, x, y, w, h in said["boxes"]:
        if shows_nothing(text[:DIAG_TEXT]):
            gone.add(bid)
            continue
        if len(text) > DIAG_TEXT:
            long.append(bid)
        kept.append({"id": bid, "text": text[:DIAG_TEXT], "shape": shape, "colour": colours.get(bid, ""),
                     "x": within(x, DIAG_PLACE), "y": within(y, DIAG_PLACE), "w": within(w, DIAG_SIDE), "h": within(h, DIAG_SIDE)})
    ids, left = {b["id"]: b["id"] for b in kept if not b["id"].startswith("~")}, list(drawn)
    for alike in (("text", "shape", "x", "y"), ("text", "shape"), ("x", "y")):
        for b in kept:
            same = next((d for d in left if all(d[k] == b[k] for k in alike)), None) if b["id"] not in ids else None
            if same:
                ids[b["id"]] = same["id"]
                left.remove(same)
    for b in kept:
        if b["id"] not in ids:
            ids[b["id"]] = next(free, "")
    boxes = [dict(b, id=ids[b["id"]]) for b in kept]
    arrows, twice, loops = {}, {}, 0  # (from, to) -> its text, whole
    for start, end, text in said["arrows"]:
        if start in gone or end in gone:
            continue
        if start == end:
            loops += 1
            continue
        pair, text = (ids[start], ids[end]), BREAKS_RE.sub(" ", text)
        text = "" if shows_nothing(text[:DIAG_ARROW_TEXT]) else text
        if pair in arrows:
            twice[pair] = True
        arrows[pair] = arrows.get(pair) or text
    told = ([f"{len(gone)} box(es) with no text, left out"] if gone else []) + [f"box {ids[x]} text cut at {DIAG_TEXT} characters" for x in long] + [
        f"arrow {a} → {b} text cut at {DIAG_ARROW_TEXT} characters" for (a, b), text in arrows.items() if len(text) > DIAG_ARROW_TEXT] + (
        [f"{loops} arrow(s) from a box to itself, left out"] if loops else []) + [f"arrow {a} → {b} drawn twice, one kept" for a, b in twice]
    return boxes, [{"from": a, "to": b, "text": text[:DIAG_ARROW_TEXT]} for (a, b), text in arrows.items()], told


def in_guillemets(text):
    """A text of a diagram as `read` prints it: `« … »`, on one line, its own guillemets written `"`."""
    text = BREAKS_RE.sub(" ", text).replace("«", '"').replace("»", '"')
    return f"« {text} »" if text else "« »"


def diagram_changes(was, now):
    """What differs in the content of two diagrams, one phrase each: the boxes whose text, then whose shape changed, those added, removed;
    the arrows removed, added, those whose text changed. Nothing for a place, a size nor an order: [] when diagram_hash() is the same."""
    old, new = ({b["id"]: b for b in d["boxes"]} for d in (was, now))
    gone, come = ({(a["from"], a["to"]): a["text"] for a in d["arrows"]} for d in (was, now))
    both = [(b, new[x]) for x, b in old.items() if x in new]

    def tail(text):
        return " " + in_guillemets(text) if text else ""
    return ([f"box {b['id']} text {in_guillemets(b['text'])} → {in_guillemets(n['text'])}" for b, n in both if b["text"] != n["text"]]
            + [f"box {b['id']} shape {b['shape']} → {n['shape']}" for b, n in both if b["shape"] != n["shape"]]
            + [f"box added {x} {in_guillemets(b['text'])} ({b['shape']})" for x, b in new.items() if x not in old]
            + [f"box removed {x} {in_guillemets(b['text'])}" for x, b in old.items() if x not in new]
            + [f"arrow removed {a} → {b}{tail(text)}" for (a, b), text in gone.items() if (a, b) not in come]
            + [f"arrow added {a} → {b}{tail(text)}" for (a, b), text in come.items() if (a, b) not in gone]
            + [f"arrow {a} → {b} text {in_guillemets(text)} → {in_guillemets(come[a, b])}" for (a, b), text in gone.items()
               if come.get((a, b), text) != text])


def diagram_bytes(his):
    """The data file of a diagram as `read` writes it: `type`, the boxes in his order, then the arrows; no key at its default."""
    boxes = [{k: b[k] for k in DIAG_BOX if not (k == "shape" and b[k] == DIAG_SHAPES[0] or k == "colour" and not b[k])} for b in his["boxes"]]
    arrows = [{k: a[k] for k in DIAG_ARROW if k != "text" or a[k]} for a in his["arrows"]]
    return (json.dumps({"type": "diagram", "boxes": boxes, "arrows": arrows}, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def write_diagram(path, his):
    """His version in the place of the data file (owner S2), whole or not at all; save_his_version() alone calls it, both versions kept."""
    write_file(path, diagram_bytes(his))


def copy_name(vid, what, k):
    """The path, from the folder, of a copy of a diagram kept in seen\\: `before`, the data file as his k-th version replaced it; `his`,
    that version, byte for byte as the data file got it."""
    return os.path.join(SEEN_DIR, f"{vid}.{what}-{k}.json")


def copies_of(base, vid):
    """The numbers of the copies of a diagram in seen\\ -> {"before": [k, …], "his": [k, …]}, the last one first."""
    folder, found = os.path.join(base, SEEN_DIR), {"before": [], "his": []}
    try:
        names = os.listdir(folder) if os.path.isdir(folder) else []
    except OSError as ex:
        raise UsageError(f"cannot read {folder}: {ex.strerror} - nothing written") from ex
    for m in (re.fullmatch(re.escape(vid) + r"\.(before|his)-([1-9][0-9]*)\.json", x) for x in names):
        if m:
            found[m.group(1)].append(int(m.group(2)))
    return {what: sorted(ks, reverse=True) for what, ks in found.items()}


def copy_bytes(base, vid, what, k):
    """The bytes of that copy, or None: gone, unreadable, no file."""
    try:
        with open(os.path.join(base, copy_name(vid, what, k)), "rb") as f:
            return f.read(PLAN_BYTES + 1)
    except OSError:
        return None


def ids_kept(base, vid):
    """The ids of every box the copies of a diagram hold: one of them is never given to another box. A copy that is no JSON: none."""
    ids = set()
    for what, ks in copies_of(base, vid).items():
        for k in ks:
            try:
                top = json.loads((copy_bytes(base, vid, what, k) or b"").decode("utf-8-sig"))
            except (ValueError, RecursionError):
                continue
            boxes = top.get("boxes") if isinstance(top, dict) else None
            ids.update(b["id"] for b in (boxes if isinstance(boxes, list) else []) if isinstance(b, dict) and isinstance(b.get("id"), str))
    return ids


def diagram_from(v, base, data, kept=False):
    """An item as it is with these bytes as its data file -> the item, its diagram and its two fingerprints theirs; or what is wrong.
    `kept`: a data file `build` took once, kept in seen\\: as there, what it only notes is no fault. Bytes whose `type` says no diagram
    (a kept copy changed by hand) are none: read_diagram() leaves that to whoever calls it."""
    one, faults = dict(v, diagram=None), []
    if not is_diagram(data):
        return None, "no diagram"
    read_diagram(one, base, data, len(data), faults.append, (lambda why: None) if kept else faults.append)
    if one["diagram"] is None or faults:
        return None, faults[0] if faults else "no diagram"
    one["fp"], one["fix_fp"] = fingerprint(None, one), fingerprint(None, one, drawing=True)
    return one, ""


def as_read_before(v, said):
    """His diagram as a data file that already holds it would: each box he drew has the id of a box of the file his line does not name, in
    their order. -> (boxes, arrows)"""
    named = {b[0] for b in said["boxes"]}
    return his_version(said, v["diagram"], iter([b["id"] for b in v["diagram"]["boxes"] if b["id"] not in named]))[:2]


def diagram_read_before(v, said):
    """Whether the data file already holds the content his line gives: his text was read before."""
    return diagram_hash(*as_read_before(v, said)) == v["diagram"]["hash"]


def diagram_in_file(v, said):
    """Whether the data file is, byte for byte, what his line gives, places and sizes included: nothing of it is left to write."""
    return diagram_bytes(dict(zip(("boxes", "arrows"), as_read_before(v, said)))) == v["held"]


def items_before(base, v):
    """An item as each data file kept in seen\\ before his version replaced it gives it, the last one first -> (its number, the item); one
    that is no diagram any more is passed over."""
    for k in copies_of(base, v["id"])["before"]:
        one = diagram_from(v, base, copy_bytes(base, v["id"], "before", k) or b"", kept=True)[0]
        if one:
            yield k, one


def his_last(base, v):
    """The number of the last version of his that `read` took, while the data file is, byte for byte, that version; else 0."""
    kept = copies_of(base, v["id"])
    k = max(kept["before"] + kept["his"], default=0)
    return k if k and copy_bytes(base, v["id"], "his", k) == v["held"] else 0


def diagram_again(base, v, shown):
    """(plan 2026-12-26-ai-validation-diagram, « Rulings ») He came back to a page he had answered, still open, and changed the diagram
    again -> the item as that page shows it, or None. `shown`: the item's fingerprint in the text's `page-id`. Only while the data file is,
    byte for byte, the version his last text left (the copy `his` of the last number) and that text answered the diagram the page shows
    (the copy `before` of that same number): never a file the calling AI reworked, or put back by hand, nor another page's text."""
    k = his_last(base, v)
    one = diagram_from(v, base, copy_bytes(base, v["id"], "before", k) or b"", kept=True)[0] if k else None
    return one if one and one["fp"] == shown else None


def put_back_by_him(doc, got, base, shown):
    """(final audit 2026-12-27, A1) He came back to a page he had answered, still open, and put a diagram back as that page shows it: his
    text holds no line for it, while the data file is still the last version of his that `read` took -> one phrase for each, as
    version_gaps(). `shown`: the fingerprints of the text's `page-id`. The page built since shows that version: its text is no such one;
    nor is a text after boxes moved alone, the content he approves being the same."""
    told = []
    for v in (v for v in doc["items"] if v["diagram"] and v["id"] not in got["g"] and shown.get(v["id"]) != v["fp"]):
        k = next((k for k, one in items_before(base, v) if one["fp"] == shown.get(v["id"])), 0) if his_last(base, v) else 0
        if k:
            told.append(f"{v['id']}: he put the diagram back as that page showed it (this text holds no line for it), but {v['file']} still holds "
                        f"his changed version, read before - ask him which one he keeps (that page's: copy {copy_name(v['id'], 'before', k)} over "
                        f"{v['file']}), then build the page again and ask him again")
    return told


def text_again(text, doc, versions, base):
    """Whether a text brings a diagram he changed again on a page already read (diagram_again()): read() itself judges such a text whole."""
    items = {v["id"]: v for v in doc["items"] if v["diagram"]}
    for vid, json_text in filter(None, map(diagram_line, LINE_RE.split(text))):
        said = drawn_by_him(json_text)[0] if vid in items else None
        if said and not diagram_in_file(items[vid], said) and diagram_again(base, items[vid], versions.get(vid)):
            return True
    return False


def diagram_guard(text, doc, versions, where, path):
    """(owner S2) His version is taken only for the diagram he was shown: the text's `page-id` names the one the file holds now
    (`versions`: {Vnn: fingerprint}, None for a text naming none, refused elsewhere), or the file already holds his version (read before),
    or it holds the one he gave on that same page before (diagram_again()). `where`: the text's name in the refusal. -> [] or the lines of the refusal. A line that is not written as the page writes it, or on
    no diagram, is read_answers()'s to refuse."""
    items, held = {v["id"]: v for v in doc["items"] if v["diagram"]}, []
    for n, raw in enumerate(LINE_RE.split(text) if versions is not None else [], 1):
        vid, json_text = diagram_line(raw) or (None, "")
        said = drawn_by_him(json_text)[0] if vid in items and versions.get(vid) != items[vid]["fp"] else None
        if said and not diagram_read_before(items[vid], said) and not diagram_again(os.path.dirname(path), items[vid], versions.get(vid)):
            held.append((n, vid, items[vid]["file"]))
    if not held:
        return []
    return [f"FAIL {where}:{n}: {vid}: the diagram changed since that page was built: {file} is not the one he changed - his version is not "
            f"taken, {file} is unchanged" for n, vid, file in held] + [
        f"FAIL: {len(held)} diagram(s) of another version of the page - {path} is unchanged; build the page again, tell him in the chat what "
        f"he had changed on the earlier one (his line stays in the text), then read the text the new page copies"]


def beside_diagram(said):
    """What his line (drawn_by_him()) holds and no data file does, one phrase each: his arrows with a loose end, his words beside the boxes."""
    notes = [in_guillemets(x.strip()[:DIAG_TEXT]) for x in said["notes"] if not shows_nothing(x)]
    return (([f"{said['loose']} arrow(s) with a loose end, left out"] if said["loose"] else []) + [f"note {x}" for x in notes[:DIAG_NOTES]]
            + ([f"{len(notes) - DIAG_NOTES} more note(s), not shown"] if len(notes) > DIAG_NOTES else []))


def take_diagrams(doc, got, versions, base):
    """His versions of the diagrams (got["g"], each judged alone by read_answers()), set beside the diagrams he was shown: diagram_guard()
    refused any other. Each gets "lines", what `read` says of it, and, when the file must change, "his": the item with his version as its
    data file, and "again": whether it is a second one of the same page (diagram_again()), told against the first. A version the file
    already holds: what stands beside it alone, which he may have added since. Nothing is written here. -> [(line, message)], the refusals."""
    fails, items = [], {v["id"]: v for v in doc["items"]}
    for vid, g in got["g"].items():
        v, shown = items[vid], versions.get(vid)
        again = diagram_again(base, v, shown)
        if shown != v["fp"] and (not again or diagram_in_file(v, g["said"])):
            g["lines"] = beside_diagram(g["said"])
            continue
        g["again"], page = bool(again), v if shown == v["fp"] else again
        known, now = ({b["id"] for b in one["diagram"]["boxes"]} for one in (page, v))
        used = known | now | ids_kept(base, vid)
        stranger = next((b[0] for b in g["said"]["boxes"] if not b[0].startswith("~") and b[0] not in known), None)
        boxes, arrows, limits = his_version(g["said"], page["diagram"], (f"n{k}" for k in itertools.count(1) if f"n{k}" not in used),
                                            [b for b in v["diagram"]["boxes"] if b["id"] not in known])
        why = (f"box {stranger} of his diagram is no box of {v['file']} - expected the ids of that file, and `~…` for a box he drew" if stranger else
               "his diagram holds no box that has a text - an emptied diagram is never taken: ask him what he wants" if not boxes else
               f"his diagram holds {len(boxes)} boxes - expected 1 to {DIAG_BOXES}" if len(boxes) > DIAG_BOXES else
               f"his diagram holds {len(arrows)} arrows - expected at most {DIAG_ARROWS}" if len(arrows) > DIAG_ARROWS else "")
        data = diagram_bytes({"boxes": boxes, "arrows": arrows})
        his, bad = (None, "") if why else diagram_from(v, base, data)  # read back as `build` will: a file it refuses is never written
        if bad:
            why = f"his diagram cannot be saved as a data file: {bad}"
        others = [o["id"] for o in doc["items"] if o is not v and o["file"] and same_file(base, o["file"], v["file"])] if data != v["held"] else []
        if others and not why:
            why = (f"{v['file']} is also the file of {', '.join(others)}: his version would replace what he was shown there - give each item its own "
                   f"copy of the file, then build the page again")
        if why:
            fails.append((g["line"], f"{vid}: {why}"))
            continue
        g["changes"] = diagram_changes(v["diagram"], his["diagram"])
        g["lines"] = g["changes"] + beside_diagram(g["said"]) + limits
        if data != v["held"]:
            g["his"] = his
    return fails


def same_file(base, one, other):
    """Whether two names of a folder are one file (a disk that does not tell capitals apart, a link)."""
    try:
        return os.path.samefile(os.path.join(base, one), os.path.join(base, other))
    except OSError:
        return one == other


def shared_files(doc, base):
    """(`build` and `route`) Two diagrams on one data file: his version of one would replace what he was shown on the other -> [(line,
    message)], one for each later item. `read` refuses it only where he changed one of them (take_diagrams()): that page is already his."""
    fails, first = [], []
    for v in (v for v in doc["items"] if v["diagram"]):
        twin = next((o for o in first if same_file(base, o["file"], v["file"])), None)
        if twin:
            fails.append((v["seen"]["fichier"]["line"], f"{v['id']}: « {VOCAB[doc['lang']].item_shown['fichier']} » names « {v['file']} », the data file of "
                                                        f"{twin['id']} too - expected one data file per diagram: copy it under another name for one of the two"))
        else:
            first.append(v)
    return fails


def diagram_told(v, g):
    """The lines `read` prints after the verdict of a diagram he changed: what changed, then where his version is: already in the file
    when nothing had to be written; else in the file now, the earlier one kept, said as a layout when places or sizes alone changed."""
    end = f"his version is already in {v['file']}"
    if "his" in g:
        moved = not g["changes"] and g["his"]["diagram"]["drawing"] != v["diagram"]["drawing"]
        end = f"{'boxes moved only; his layout' if moved else 'his version'} is now in {v['file']}; yours is kept as {g['copy']}"
    return [f"{v['id']} diagram: {s}" for s in [*g["lines"], end]]


def doc_before(doc, base, held, versions):
    """The questions file as the page his text answers showed it, once a text of that page was read: each diagram of `held` (the ids) as
    the last file kept in seen\\ before his version replaced it whose fingerprint is the one of `versions`. An item with no such file
    stays as it is."""
    return dict(doc, items=[next((one for _, one in items_before(base, v) if one["fp"] == versions.get(v["id"])), v) if v["id"] in held else v
                            for v in doc["items"]])


def answers_apart(text, doc, got, vids):
    """What the second text of a page changes in the questions file beside the diagrams he changed again (`vids`), their verdicts and its
    validation -> "" when nothing, or the reason of the refusal: as for any text of a page already read, his other answers are the ones the
    file holds; and a text he validated before the one read is no later word of his. `text`, `doc`: questions.md."""
    voc = VOCAB[doc.get("lang", "fr")]
    if got["validated"] and doc["stamp"] and got["validated"] < doc["stamp"]:
        return f"in a text he validated on {got['validated']}, before the one read ({doc['stamp']})"
    as_now = {k: a for k, a in got["v"].items() if k not in vids}
    for v in doc["items"]:
        verdict = voc.verdict_re.match(unicodedata.normalize("NFC", v["verdict"])) if v["id"] in vids else None
        if verdict:
            as_now[v["id"]] = {"kind": voc.verdicts[verdict.group(1)], "rhs": v["verdict"]}
    if write_back(text, doc, dict(got, v=as_now, validated=doc["stamp"])) == text:
        return ""
    held = [(q["id"], q["seen"]["votre decision"]["value"], got["q"]) for q in doc["questions"]] + [
        (v["id"], v["verdict"], as_now) for v in doc["items"] if not v["info"]] + [(d["id"], d["answer"] or "", got["d"]) for d in doc["decisions"]]
    apart = [i for i, was, said in held if said.get(i, {}).get("rhs", "") != was]
    return f"with other answers than those {FILE_NAME} holds" + (f" ({', '.join(apart)})" if apart else "")


def keep_copies(base, v, his, made):
    """Before his version (`his`, its bytes) replaces the data file of an item: that file as it is, then his version, byte for byte in
    seen\\ (copy_name()), one number for both: the one after the last any copy of that diagram has. So no copy is ever replaced nor
    removed (owner S7), and the last number is always the last version read (diagram_again()). Each is written, then read back: one that
    is not whole is a usage error, before anything is replaced. `made`: gets (the data file, the copy) for each file created here. -> the
    path of the first, from the folder."""
    kept = copies_of(base, v["id"])
    k = max(kept["before"] + kept["his"], default=0) + 1
    while any(os.path.lexists(os.path.join(base, copy_name(v["id"], what, k))) for what in kept):  # a folder of that name, or in capitals
        k += 1
    for what, data in (("before", v["held"]), ("his", his)):
        name, why = copy_name(v["id"], what, k), ""
        target = os.path.join(base, name)
        try:
            os.makedirs(os.path.join(base, SEEN_DIR), exist_ok=True)
            with open(target, "xb") as copy:
                made.append((v["file"], name))
                copy.write(data)
                copy.flush()
                os.fsync(copy.fileno())
            with open(target, "rb") as f:
                why = "" if f.read() == data else "read back, it is not the same"
        except OSError as ex:
            why = str(ex)
        if why:
            raise UsageError(f"cannot keep a copy of {'his version of ' if what == 'his' else ''}{v['file']} as {name}: {why}")
    return copy_name(v["id"], "before", k)


def save_his_version(path, was, new, doc, got, base):
    """The writing of a read that replaces a data file, every check passed: his verdict and his version saved together, or neither.
    `was`, `new`: the bytes of questions.md. In this order: (1) each file can be written and still holds what was judged; (2) for each
    diagram, the data file and his version copied to seen\\ and read back (keep_copies()); (3) questions.md; (4) the data files, last. A
    failure in (1) leaves everything as it was; one in (2), (3) or (4) puts back what was replaced, removes the copies made here, and says
    so: no copy of his stays without its data file. But a data file that could not be put back holds his version: its two copies stay, the
    earlier one named. Stopped dead (a power cut) after (2): both copies stay, the data file as it was: harmless, the next reading takes the
    next number; between (3) and (4), the verdict names his version, which the file does not hold: `build` asks the item again, never an
    approval of another diagram, and his version is in seen\\."""
    taken = [(v, got["g"][v["id"]]) for v in doc["items"] if "his" in got["g"].get(v["id"], {})]
    held = [(path, was)] + [(os.path.join(base, v["file"]), v["held"]) for v, _ in taken]
    for target, before in held:
        refuse_read_only(target)
        try:
            with open(target, "rb") as f:
                same = f.read() == before
        except OSError as ex:
            raise UsageError(f"cannot read {target}: {ex.strerror} - nothing written") from ex
        if not same:
            raise UsageError(f"{target} was changed by another program while his text was read - nothing written; run the same read again")
    names, fresh = " and ".join([FILE_NAME] + [v["file"] for v, _ in taken]), not os.path.isdir(os.path.join(base, SEEN_DIR))
    made, begun = [], []  # the copies made here; the files whose replacing began
    try:
        for v, g in taken:
            g["copy"] = keep_copies(base, v, diagram_bytes(g["his"]["diagram"]), made)
        begun.append(path)
        write_file(path, new)
        for v, g in taken:
            begun.append(os.path.join(base, v["file"]))
            write_diagram(begun[-1], g["his"]["diagram"])
    except BaseException as ex:
        lost, stuck = {}, []
        for target, before in reversed(held):
            try:
                if target in begun:
                    with open(target, "rb") as f:
                        same = f.read() == before
                    if not same:
                        write_file(target, before)
            except (OSError, UsageError) as why:
                lost[os.path.basename(target)] = str(why)
        for file, name in made:
            try:
                if file not in lost:
                    os.remove(os.path.join(base, name))
            except OSError:
                stuck.append(name)
        if fresh and os.path.isdir(os.path.join(base, SEEN_DIR)) and not os.listdir(os.path.join(base, SEEN_DIR)):
            try:
                os.rmdir(os.path.join(base, SEEN_DIR))
            except OSError:
                pass  # an empty folder
        if not isinstance(ex, UsageError):
            raise
        kept = {v["file"]: g["copy"] for v, g in taken if v["file"] in lost}
        raise UsageError(f"{ex} - " + (
            "; ".join(f"{file} could not be put back as it was ({why})" + (f", its earlier version is {kept[file]}" if file in kept else "") for file, why in lost.items())
            + ": his answers and his diagram do not go together there; solve that, then build the page again and ask him again" if lost else
            f"nothing is replaced, {names} are as they were" if not begun else
            f"{names} are as they were, nothing of his answers is saved; solve that, then read the same text again")
            + (f"; {' and '.join(stuck)}, made by this reading, could not be removed: delete it" if stuck else "")) from ex


# (English words, Task 3, spec § Mismatch warning) everyday words that say a text's language. The spec's lists, but for
# `la`, `que`, `le` and `les`, left out of the French one: Spanish, Italian or Portuguese write them too, and a text in a
# third language trips neither list
MARKERS = {"fr": frozenset(("des", "est", "une", "vous", "votre", "pour", "dans", "avec")),
           "en": frozenset(("the", "is", "are", "you", "your", "for", "that", "this", "with", "which", "should", "what"))}
MARKERS_AT_LEAST, MARKERS_TIMES = 10, 3
MISMATCH = {"fr": ("English", "French", "(« What I decide alone », « Your decision »…)", "a French reader keeps the French ones"),
            "en": ("French", "English", "(« Ce que je décide seul », « Votre décision »…)",
                   "a reader of any other language keeps the English ones")}


def language_gap(doc):
    """(English words, Task 3, R9) The mismatch note `build` and `route` print, or None: the file's prose (its title,
    chapters, question titles and fields, choices, advice, own decisions; never a label, a glossary, a fenced block, a
    register, an item, an answer) holds at least MARKERS_AT_LEAST marker words of the other language and at least
    MARKERS_TIMES times the count of its own. `read` never calls it."""
    lang = doc.get("lang", "fr")
    texts = [doc["title"] or ""]
    for kind, value, section in doc["flow"]:
        if section is None and kind == "line":
            texts.append(value)
        elif section is None and kind == "quote":
            texts += value
    for q in doc["questions"]:
        seen = q.get("seen", {})
        texts += [q["title"], q.get("reason") or ""] + [f["text"] for f in q.get("choices", [])]
        texts += [seen[k]["value"] for k in ("cle", "aujourd'hui", "ce qu'on a vu", "enjeu") if k in seen]
    texts += [d["text"] for d in doc["decisions"]]
    words = re.findall(r"[^\W0-9_]+", " ".join(texts).casefold())
    own = sum(w in MARKERS[lang] for w in words)
    other = sum(w in MARKERS[OTHER_LANG[lang]] for w in words)
    if other < MARKERS_AT_LEAST or other < MARKERS_TIMES * own:
        return None
    reads, fixed, expected, keeps = MISMATCH[lang]
    return (f"the text reads as {reads} while the fixed words are {fixed}: a page built from it shows {fixed} buttons - if the person "
            f"who answers reads {reads}, write the {reads} fixed words {expected}; {keeps}")


def mismatch_notes(doc):
    """-> [(the own-decisions title's line, language_gap()'s note)], or []: the note as check() and route() print it."""
    gap = language_gap(doc)
    return [(doc["own_line"] or doc["title_line"] or 1, gap)] if gap else []


def lint(text, folder=None):
    """-> (fails, notes, stats). fails and notes are sorted lists of (line, message). `folder` holds
    questions.md: the file of each item to validate is read there (build and read give it; without it,
    the in-memory checks of the selftest, no file is read)."""
    doc = parse(text)
    voc = VOCAB[doc["lang"]]  # (English words, 2026-12-18) every label and title a message names, as the file writes it
    fails, notes = [], []

    def fail(line, message):
        fails.append((line, message))

    def note(line, message):
        notes.append((line, message))

    questions = {}
    for q in doc["questions"]:
        check_question(q, fail, note)
        if q["id"] in questions:
            fail(q["line"], f"{q['id']}: this id is already used line {questions[q['id']]['line']} - "
                            f"an id is never reused: expected the next free number")
        else:
            questions[q["id"]] = q
    items = {}
    for v in doc["items"]:
        check_item(v, folder, fail, note)
        # its own fingerprint, and the one `read` wrote under its verdict (grammar § 11): a `bon pour moi` given on another
        # file or title is not this item's verdict any more (`stale`: the page asks it again). `fix_fp`: the one `read` writes
        # under « à corriger », another than `fp` on a diagram alone (its drawing counts)
        v["fp"], v["stale"] = fingerprint(doc, v), False
        v["fix_fp"] = fingerprint(doc, v, drawing=True) if v["diagram"] else v["fp"]
        mark = v["seen"].get(ITEM_MARK)
        said = mark["value"].strip().strip("`").strip() if mark else ""
        if said and not MARK_RE.match(said):
            note(mark["line"], f"{v['id']}: « {voc.mark} » holds « {said} », no fingerprint `read` writes - expected 16 "
                               f"hexadecimal digits, or no such line: the verdict is read as written")
        elif said and said != v["fp"] and (v["text"] or v["image"] or v["video"] or v["sound"] or v["page"] or v["planning"] or v["diagram"]) is not None \
                and (voc.verdict_re.match(unicodedata.normalize("NFC", v["verdict"])) or [None, ""])[1] == voc.ok:
            v["stale"] = True
            note(mark["line"], f"{v['id']}: « {voc.ok} » was given on another version of it ({voc.mark} {said}, now "
                               f"{v['fp']}: its file or its title changed) - the page asks it again (that verdict not "
                               f"taken: the card opens unfolded)")
        if v["id"] in items:
            fail(v["line"], f"{v['id']}: this id is already used line {items[v['id']]['line']} - "
                            f"an id is never reused: expected the next free number")
        else:
            items[v["id"]] = v
    keys = [q for q in doc["questions"] if q["key"].strip("*_` ")]
    if len(keys) > MOST_KEYS:
        note(keys[MOST_KEYS]["seen"]["cle"]["line"], f"{len(keys)} questions are marked « {voc.shown['cle']} » - expected "
                                                     f"at most {MOST_KEYS}: the owner reads those closely and skims the rest")

    for q in doc["questions"]:  # `Porte sur`: the item must be in the file; the question keeps that item's own fingerprint
        if q["about"]:
            target, _, line = q["about"]
            if target not in items:
                fail(line, f"{q['id']}: « {voc.shown['porte sur']} » names {target}, which is no item of this file - "
                           f"expected the id of an item to validate written in it")
            else:
                q["about"][1] = items[target]["fp"]

    edges = {}
    for q in doc["questions"]:
        if not q["depends"]:
            continue
        target, letter, line = q["depends"]
        if target not in questions:
            fail(line, f"{q['id']}: « {voc.shown['depend de']} » names {target}, which is no question of this file - "
                       f"expected the id of a question written in it")
            continue
        if letter not in questions[target]["letters"]:
            fail(line, f"{q['id']}: « {voc.shown['depend de']} » {target}={letter}, but {target} has no choice {letter} - "
                       f"expected one of {', '.join(questions[target]['letters']) or '(no choice read)'}")
        if questions[q["id"]] is q:
            edges[q["id"]] = (target, line)
    reported = set()
    for start in edges:
        if start in reported:
            continue
        path, current = [start], edges[start][0]
        while current in edges and current not in path:
            path.append(current)
            current = edges[current][0]
        if current != start:
            continue
        reported.update(path)
        if len(path) == 1:
            fail(edges[start][1], f"{start} depends on itself: it could never be answered - "
                                  f"expected a dependency on another question, or none")
        else:
            fail(edges[start][1], f"dependency cycle {' -> '.join(path + [start])}: "
                                  f"none of these questions could ever be answered - "
                                  f"expected dependencies that never lead back to their question")

    decisions = {}
    for d in doc["decisions"]:
        if d["id"] in decisions:
            fail(d["line"], f"{d['id']}: this id is already used line {decisions[d['id']]} - "
                            f"an id is never reused: expected the next free number")
        else:
            decisions[d["id"]] = d["line"]
        if not d["text"].strip("*_` "):  # (D11)
            note(d["line"], f"{d['id']}: no words after its id - expected what you decided, and why")
        if d["box"] == " ":
            note(d["line"], f"{d['id']}: `[ ]` is read as `[x]`, the page shows it ticked - a point you did not decide is a "
                            f"question, never an own decision")

    own, register = doc["own_line"], doc["register_line"]
    if own is None:
        fail(register or doc["last_line"], voc.own_missing)
    if register is None:
        fail(doc["last_line"], voc.register_missing)
    if own and register and register < own:
        note(register, f"the register is written before « {voc.own_title} »: the grammar puts it last")
    for line in doc["bad_bullets"]:
        note(line, f"this line of « {voc.own_title} » is not written "
                   f"`{voc.decision_shape}`: not counted as a decision, not shown on the page")
    for line in doc["outside"]:
        note(line, f"a decision line written outside « ## {voc.own_title} »: not counted as a decision")
    if doc["stamp"] or any(q["prev"] for q in doc["questions"]):
        for d in doc["decisions"]:
            if d["answer"] is not None and voc.off_re.match(d["answer"]):
                note(d["answer_line"], f"{d['id']} is still unticked (`{voc.off}`) in a file of a later round: an "
                                       f"unticked own decision becomes a question with the next free id, and its "
                                       f"line and the `{voc.own_answer} {voc.off}` line under it are removed (its "
                                       f"id is never reused) - the page shows it unticked")
    for line in doc["stray"]:
        note(line, "question labels in a quote block with no title line `**Qnn — ...**` above them: "
                   "not read as a question")
    for line in doc["untitled"]:
        note(line, f"an item's label « {voc.item_shown['fichier']} » in a quote block with no title line `**Vnn — ...**` "
                   f"above it: shown as a quotation, not as an item to validate")
    if register is not None:
        rows = {rid for rid, _ in doc["rows"]}
        missing = [qid for qid in questions if qid not in rows]
        if missing:
            note(register, f"the register has no row for: {', '.join(missing)}")
        for rid, line in doc["rows"]:
            if rid not in questions and rid not in decisions:
                note(line, f"register row {rid} names no question and no own decision of this file")
    if not doc["questions"] and not doc["items"]:  # (Pass 98, audit 13 F6) a page of items alone is no mistake
        note(doc["last_line"], "no question read: a question is a quote block opened by `> **Qnn — ...**`")
    said, line, first = intro_words(doc)
    if said > INTRO_WORDS:
        note(line, f"the introduction holds {said} words (its glossary and chapter titles left out) - expected at most "
                   f"{INTRO_WORDS}: the owner reads it before the first question (SKILL.md § 2)")
    if first > OBJECTIVE_WORDS:  # (Pass 85, O15) the objective, the first chapter of the introduction
        note(line, f"the objective (this first chapter, which the page shows under its title) holds {first} words - expected "
                   f"at most {OBJECTIVE_WORDS}, opening on « {voc.objective_opening} … »: what he validates and what comes next "
                   f"(grammar § 1)")
    for q in doc["questions"]:  # (Pass 83) one question per title (grammar § 3); an item's title is no question
        asked = q["title"].count("?")
        if asked > 1:
            note(q["line"], f"{q['id']}: its title holds {asked} « ? » - expected one question per title (grammar § 3)")
    for line, title in heading_repeats(doc):
        note(line, f"this text opens on its chapter's heading « {title} », which the page shows right above it - expected "
                   f"the chapter's fact alone (grammar § 1)")
    # (Pass 85, T14 c) the glossary: a line of another shape gives no word its definition (and the chapter is not shown);
    # a word the page's own text never shows (as the page finds it: the same render, items left out, which carry none)
    for line in doc["gloss_bad"]:
        note(line, f"this line of the glossary is not written `{voc.gloss_shape}`: no word gets a definition from "
                   f"it, and the page does not show it (grammar § 1)")
    tips = tips_of(doc) if not fails else None
    if tips:
        render([e for e in doc["flow"] if e[0] != "item"], tips=tips)
        own_html(doc["decisions"], tips)
        for word, _, line in doc["glossary"]:
            if " ".join(word.split()).casefold() not in tips["hit"]:
                note(line, f"« {word} » is found nowhere in the page's text (its chapters, questions and own decisions; "
                           f"never a title, an item's text or `code`): its definition is shown nowhere - expected a glossary "
                           f"of words the page uses (grammar § 1)")

    stats = {"questions": len(doc["questions"]), "decisions": len(doc["decisions"]),
             "items": sum(not v["info"] for v in doc["items"]), "info": sum(v["info"] for v in doc["items"]),
             "words": [(q["id"], q["words"]) for q in doc["questions"]]
                      + [(d["id"], [("decision", len(d["text"].split()))]) for d in doc["decisions"]],
             "doc": doc}  # the parsed file, checked: what the page is built from
    return sorted(fails), sorted(notes), stats


def read_questions(folder):
    """-> (path, text). Raises UsageError when there is nothing to lint."""
    if not os.path.isdir(folder):
        raise UsageError(f"'{folder}' is not a folder - expected the folder that holds {FILE_NAME}")
    try:
        names = os.listdir(folder)
    except OSError as ex:
        raise UsageError(f"cannot list '{folder}': {ex}") from ex
    path = os.path.normpath(os.path.join(folder, FILE_NAME))
    if FILE_NAME not in names:
        near = [n for n in names if n.casefold() == FILE_NAME]
        hint = f" (found '{near[0]}': the name is all lower case)" if near else ""
        raise UsageError(f"no {FILE_NAME} in '{folder}'{hint} - expected <folder>/{FILE_NAME}")
    try:
        with open(path, "rb") as f:
            data = f.read()
    except OSError as ex:
        raise UsageError(f"cannot read {path}: {ex}") from ex
    try:
        return path, data.decode("utf-8-sig")
    except UnicodeDecodeError as ex:
        raise UsageError(f"{path} is not UTF-8 (byte {ex.start}) - expected a UTF-8 text file") from ex


# --- the page ---------------------------------------------------------------------------------
def inline(s, tips=None):
    """One text of the file, escaped, then its `code`, **bold** and *emphasis* shown. `tips` (Pass 85: tips_of(), the
    page's own text only): each glossary word in it, outside `code`, carries its definition (tipped())."""
    s = html.escape(s.replace("\x00", ""), quote=False)
    codes = []

    def keep(m):
        codes.append(m.group(1))
        return "\x00%d\x00" % (len(codes) - 1)

    s = re.sub(r"`([^`]+)`", keep, s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![*\w])\*([^*]+)\*(?![*\w])", r"<em>\1</em>", s)
    if tips:
        s = tipped(s, tips)
    return re.sub(r"\x00([0-9]+)\x00", lambda m: "<code>%s</code>" % codes[int(m.group(1))], s)


def tips_of(doc):
    """(Pass 85, O15, T14 c) The glossary lines of `doc` (parse(): `- **<mot> :** <définition>` in a chapter titled
    `Lexique`, `Glossaire` or `Mots utilisés`) as {"re": the pattern, "words": {word folded: (word, definition)}, "hit":
    the words folded tipped() found}; None when there is none. A word matches as written or with a final `s` or `x`,
    letter case ignored, whole words only (an accented letter is a letter: `\\w`), its spaces any run of spaces, its
    apostrophe straight or typographic; the longest word first."""
    words = {}
    for word, definition, _ in doc["glossary"]:
        words.setdefault(" ".join(word.split()).casefold(), (word, definition))
    if not words:
        return None
    alts = [r"\s+".join("".join("['’]" if c in "'’" else re.escape(c) for c in part) for part in w.split())
            for w in sorted(words, key=len, reverse=True)]
    return {"re": re.compile(r"(?<!\w)(" + "|".join(alts) + r")[sx]?(?!\w)", re.I), "words": words, "hit": set()}


def tipped(s, tips):
    """(Pass 85) An inline() text (escaped, its `code` set aside) with each glossary word wrapped in a `span.tip` whose
    `aria-description` holds the definition, the one place the page shows it (its stylesheet and script read it there):
    the text of the page is unchanged, so a comment's passage, its excerpt and `read` see the same words. A tag or a
    set-aside `code` is never searched; between them the words are searched as the page shows them (the escaped text read
    back, so « R&D » is found and a word never starts or ends inside `&amp;`), each piece written back escaped as before."""
    def tip(part):
        raw, out, at = html.unescape(part), [], 0
        for m in tips["re"].finditer(raw):
            found = " ".join(m.group(1).replace("’", "'").split()).casefold()
            word = next((w for w in tips["words"] if w.replace("’", "'") == found), None)
            if word is None:
                continue
            tips["hit"].add(word)
            out += [html.escape(raw[at:m.start()], quote=False), '<span class="tip" tabindex="0" aria-description="'
                    f'{plain(tips["words"][word][1])}">{html.escape(m.group(0), quote=False)}</span>']
            at = m.end()
        return "".join(out) + html.escape(raw[at:], quote=False) if out else part
    parts = re.split(r"(<[^>]*>|\x00[0-9]+\x00)", s)
    return "".join(p if i % 2 else tip(p) for i, p in enumerate(parts))


def card_labels(doc):
    """(Pass 85, O15, T14 a) -> {Qnn or Vnn: its label on the page}: `Q<s>-<nn>` a question, `V<s>-<nn>` an item to
    validate, `<s>` its chapter's place among the chapters holding cards (a chapter as render() counts one: a `# ` or `## `
    heading of no section; the cards before the first chapter count as one), `<nn>` its place among its kind there. The
    one place a label is made: build writes it on each card (and on a moot line), the page's script reads it there;
    `questions.md`, the copied text and `read` keep the ids."""
    labels, places, count, chapter = {}, {}, {}, 0
    for kind, value, section in doc["flow"]:
        if kind == "line" and not section and HEADING_RE.match(value) and value.lstrip().startswith(("# ", "## ")):
            chapter += 1
        elif kind in ("question", "item"):
            s, letter = places.setdefault(chapter, len(places) + 1), "Q" if kind == "question" else "V"
            count[(s, letter)] = count.get((s, letter), 0) + 1
            labels.setdefault(value["id"], f"{letter}{s}-{count[(s, letter)]:02d}")
    return labels


def plain(s):
    """A text of the file for a place that holds no tag (the window title, a menu entry)."""
    return html.escape(re.sub(r"[*`]", "", s), quote=True)


def stored(letters):
    """(Pass 84) Letters as the page keeps them (`data-reco`, `data-seed-choice`, « Reprendre »'s `data-choice`, a database
    document's `choice`): `A,C` for the `A, C` of an answer; one letter or a word unchanged."""
    return letters.replace(", ", ",")


def answer_html(q, kind, letter, words):
    """An answer of the owner as a line of the page: the folded decision, the earlier answer. (Pass 84) several letters:
    each with its text. (English page) Its words in the file's language (PAGE_TEXT)."""
    t = PAGE_TEXT[q.get("lang", "fr")]
    if kind in ("letter", "default"):
        text = {f["letter"]: f["text"] for f in q["choices"]}
        s = " · ".join(f"<strong>{x}</strong> — {inline(text[x])}" for x in letter.split(", "))
        s = t["answer_default"].format(choices=s) if kind == "default" else s
        return t["with_words"].format(answer=s, words=inline(words)) if words else s
    if kind == "autre":
        return t["other_said"].format(words=inline(words)) if words else t["other"]
    return t["unclear_said"].format(words=inline(words)) if words else t["unclear"]


def question_html(q, tips=None):
    """One question card. `Autre` and `Pas clair` are added here, never written in the file.
    A second round: the answer `read` wrote is the card's starting state (`data-seed-*`); a decided
    card is folded to one line (`data-fold`); a reopened one quotes the earlier answer. `data-qfp`: the
    question's own fingerprint (Pass 28), by which the page drops an answer it kept for another question of that id."""
    qid, seen, dep = q["id"], q["seen"], q["depends"]
    t = PAGE_TEXT[q.get("lang", "fr")]  # (English page) the card's own words in the file's language
    attrs = f' data-reco="{stored(q["advice"])}"' if q["advice"] else ""
    if q["multi"]:  # (Pass 84) its choices are boxes: several may be ticked (none: no answer)
        attrs += " data-multi"
    if dep:
        attrs += f' data-dep-q="{dep[0]}" data-dep-x="{dep[1]}"'
    seed, fold = q["seed"], q["seed"] and q["seed"][0] in FOLDED
    if seed and seed[0] in ("letter", "autre", "flou"):
        choice = {"letter": stored(seed[1]), "autre": "autre", "flou": "pas_clair"}[seed[0]]
        attrs += f' data-seed-choice="{choice}" data-seed-note="{html.escape(seed[2], quote=True)}"'
    if fold:
        attrs += " data-fold"
    if q.get("flag"):
        attrs += f' data-flag="{q["flag"]}"'
    # (Pass 85, O15, T14 b) a key question: its mark before its title, its `Clé` reason shown on it as a glossary word's
    # definition is (one mechanism, the page's `.tip`); its label (card_labels()) where the card id stood
    mark = f'<span class="tip key" tabindex="0" aria-description="{plain(q["key"])}">{KEY_MARK}</span>' if q["key"] else ""
    o = [f'<section class="q" id="q-{qid}" data-q="{qid}" data-qfp="{fingerprint(None, question=q)}"{attrs} tabindex="-1" aria-labelledby="{qid}-title">',
         f'<header><span class="qn">{q.get("label", qid)}</span>{mark}<h3 id="{qid}-title">{inline(q["title"])}</h3>'
         f'<span class="state" id="{qid}-state" aria-live="polite"></span></header>']
    if fold:
        o.append(f'<p class="foldline" id="{qid}-fold"><span>{t["fold_decision"].format(answer=answer_html(q, *seed))}</span>'
                 f'<button type="button" data-unfold="{qid}">{t["unfold"]}</button></p>')
    if dep:
        moot = t["moot"].format(question=q.get("dep_label", dep[0]), letter=dep[1])
        o.append(f'<p class="mootline" id="{qid}-moot" hidden>{moot}</p>')
    # the context as labelled rows; `Enjeu` holds what is true whatever the choice: the page titles it « À considérer »,
    # `Aujourd'hui` « Statut actuel » (owner 2026-11-11); the file's labels stay what a caller writes
    shown_as = {"aujourd'hui": t["row_today"], "ce qu'on a vu": t["row_seen"], "enjeu": t["row_stake"]}
    rows = [(k, shown_as[k]) for k in ("aujourd'hui", "ce qu'on a vu", "enjeu") if k in seen]
    if not q["advice"] and "mon conseil" in seen:
        rows.append(("mon conseil", t["row_advice"]))  # `aucun`: no badge on a choice, the reason is shown here
    o.append("<dl>")
    for k, shown in rows:
        cls = ' class="stake"' if k == "enjeu" else ""
        o.append(f'<div{cls}><dt>{shown}</dt><dd>{inline(seen[k]["value"], tips)}</dd></div>')
    o.append("</dl>")
    # (Pass 84) a question marked « Plusieurs réponses »: its legend says so once, its choices are boxes, each advised letter
    # « conseillé », the reason once, under the first
    box = "checkbox" if q["multi"] else "radio"
    advised = q["advice"].split(", ") if q["advice"] else []
    o.append(f'<fieldset id="{qid}-set"><legend>{t["legend_multi"] if q["multi"] else t["legend"]}</legend>')
    for f in q["choices"]:
        letter = f["letter"]
        level = t["levels"].get(f["effort"], f["effort"]) if f["effort"] else None  # an internal level, shown in the file's language
        words = [w for w in (level, t["irreversible"] if f["irreversible"] else None) if w]
        extra = ""
        if words:
            text = t["effort"].format(levels=" · ".join(words)) if f["effort"] else " · ".join(words)
            extra += f' <span class="eff {EFFORT_CLASS.get(f["effort"], "eff-2")}">{text}</span>'
        if letter in advised:
            extra += f' <span class="reco">{t["advised"]}</span>'
        if f["effect"]:
            extra += f'<span class="fx">{inline(f["effect"], tips)}</span>'  # under the choice; the advice's reason under it
        if advised and letter == advised[0] and q["reason"]:
            extra += f'<span class="why">{inline(q["reason"], tips)}</span>'
        o.append(f'<label class="opt"><input type="{box}" name="{qid}" id="{qid}-{letter}" value="{letter}">'
                 f'<span class="letter">{letter}</span><span class="txt">{inline(f["text"], tips)}{extra}</span></label>')
    o.append(f'<label class="opt alt"><input type="{box}" name="{qid}" id="{qid}-autre" value="autre">'
             f'<span class="txt">{t["alt_other"]}</span></label>')
    o.append(f'<label class="opt alt"><input type="{box}" name="{qid}" id="{qid}-flou" value="pas_clair">'
             f'<span class="txt">{t["alt_unclear"]}</span></label>')
    o.append("</fieldset>")
    if q["prev"]:
        earlier = answer_of(q, q["prev"])
        shown = answer_html(q, *earlier) if earlier and earlier[0] != "moot" else inline(q["prev"])
        choice, words = reuse_of(q, q["prev"])
        o.append(f'<div class="prev" id="{qid}-prev"><span class="prevlabel">{t["prev_answer"]}</span>'
                 f'<span class="prevtext">{shown}</span><button type="button" data-reuse="{qid}" data-choice="{stored(choice)}" '
                 f'data-note="{html.escape(words, quote=True)}">{t["reuse"]}</button></div>')
    o.append(f'<label class="notelabel" for="{qid}-note">{t["note"]}</label>'
             f'<textarea id="{qid}-note" rows="2"></textarea>')
    o.append("</section>")
    return "\n".join(o)


def own_html(decisions, tips=None, lang="fr"):
    """The checklist of what the AI decided alone: pre-ticked (one the owner unticked, `décoché`, written unticked,
    for a viewer that runs no script), a note field under each line. `data-dfp`: each decision's
    own fingerprint (Pass 32), by which the page drops an unticking it kept for another text of that id. (Pass 85, O15, T14
    d) « 💬 Commenter » beside each decision, outside its `<label>` (a click there never ticks nor unticks): the comment
    window on the decision's whole text, its box left as it is; hidden by the page's stylesheet when no script runs.
    (English page) `lang`: the file's language, its words from PAGE_TEXT (said even when there is no decision)."""
    t = PAGE_TEXT[lang]
    if not decisions:
        return f'<p class="lede">{t["own_none"]}</p>'
    o = [f'<p>{t["own_lede"]}</p>', '<ul class="dlist">']
    for d in decisions:
        did = d["id"]
        off_re = VOCAB[d.get("lang", "fr")].off_re  # (English words, 2026-12-18) `décoché` / `unticked`, the file's word
        off = off_re.match(unicodedata.normalize("NFC", d["answer"])) if d["answer"] is not None else None
        seed = f' data-seed-off="{html.escape(off.group(1) or "", quote=True)}"' if off else ""
        o.append(f'<li class="d" id="d-{did}" data-dfp="{fingerprint(None, decision=d)}" tabindex="-1"><label class="opt">'
                 f'<input type="checkbox" id="{did}-on" data-d="{did}"{seed}{"" if off else " checked"}>'
                 f'<span class="letter">{did}</span><span class="txt">{inline(d["text"], tips)}</span></label>'
                 f'<button type="button" class="dcm" data-dcm="{did}">{t["own_comment"]}</button>'
                 f'<div class="dnote" id="{did}-box" hidden><label class="notelabel" for="{did}-note">'
                 f'{t["own_why"]}</label>'
                 f'<textarea id="{did}-note" rows="2"></textarea></div></li>')
    o.append("</ul>")
    return "\n".join(o)


def list_html(items, tips=None):
    """items: (nested, ordered, text). One level of nesting, as the chapters use it. `tips`: the chapters' glossary words
    (Pass 85; an item's text has none)."""
    tag = "ol" if items[0][1] else "ul"
    top = []
    for nested, _, text in items:
        if nested and top:
            top[-1][1].append(text)
        else:
            top.append((text, []))
    cells = []
    for text, subs in top:
        sub = "<ul>%s</ul>" % "".join("<li>%s</li>" % inline(s, tips) for s in subs) if subs else ""
        cells.append("<li>%s%s</li>" % (inline(text, tips), sub))
    return "<%s>%s</%s>" % (tag, "".join(cells), tag)


def row_cells(value):
    """A table row's cells (Pass 35; Pass 39, the rule of its plan, not GitHub's: GitHub escapes a pipe after any run of
    backslashes, Pass 39 review A-001): a `|` ends its cell after an even number of
    backslashes (none included), each such pair shown as one backslash; after an odd number the pipe stays in the cell,
    its own backslash dropped. The row's opening pipe and its closing one make no cell (a last `\\|` keeps its pipe);
    every other empty cell is one, at an edge too (Pass 48, audit 2026-11-11 e A-001: `||x|` two cells, `|x||` two)."""
    value = value.strip()
    cells, start = [], 0
    for j, c in enumerate(value):
        if c != "|":
            continue
        run = j - len(value[:j].rstrip("\\"))  # the backslashes right before this pipe
        if run % 2 == 0:
            cells.append(value[start:j - run] + "\\" * (run // 2))
            start = j + 1
    cells.append(value[start:])
    # one cell at most at each edge, the one an outside pipe makes (no longer every empty edge cell, as `strip("|")` took
    # them): an empty first cell comes only from an opening pipe, an empty last one only from a closing pipe
    if len(cells) > 1 and cells[0] == "":
        cells.pop(0)
    if len(cells) > 1 and cells[-1] == "":
        cells.pop()
    return [c.strip().replace("\\|", "|") for c in cells]


def table_html(rows, tips=None):
    body = [r for r in rows[1:] if not all(SEPARATOR_RE.match(c) for c in r)]
    head = "".join("<th>%s</th>" % inline(c, tips) for c in rows[0])
    lines = "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % inline(c, tips) for c in r) for r in body)
    return '<div class="scroll"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (head, lines)


def text_flow(text):
    """An item's text (its file, line ends folded) as the chapter renderer reads prose: lines, fenced blocks, quotations.
    The file is the deliverable: a `**Qnn — …**` or `**Vnn — …**` line in it is text, never a question or an item."""
    flow, quote, fence = [], [], None

    def close():
        if quote:
            flow.append(("quote", list(quote), None))
            quote.clear()

    for raw in LINE_RE.split(text):
        mark = FENCE_RE.match(raw)
        if fence:
            closing = bool(mark) and mark.group(1)[0] == fence
            flow.append(("fence", None, None) if closing else ("code", raw, None))
            fence = None if closing else fence
            continue
        if mark:
            close()
            fence = mark.group(1)[0]
            flow.append(("fence", None, None))
            continue
        quote_line = QUOTE_RE.match(raw)
        if quote_line:
            quote.append(quote_line.group(1).strip())
            continue
        close()
        flow.append(("line", raw, None))
    close()
    return flow


def tag_end(text, i):
    """-> the index after the `>` that ends the start tag whose name ends at `i`, as the HTML tokenizer finds it, or None
    (the tag runs to the end of the page). A quote opens a value only after `=` (and after an attribute's name: a `=` before
    any name starts one): a `>` inside a quoted value does not end the tag (Pass 21, audit A-002)."""
    state, n = "before", len(text)  # before an attribute's name, in it, after it, before its value, in an unquoted value
    while i < n:
        c = text[i]
        if c == ">":
            return i + 1
        if state == "before":
            if c not in HTML_WS and c != "/":
                state = "name"
        elif state == "name":
            state = "after" if c in HTML_WS else "before" if c == "/" else "value" if c == "=" else "name"
        elif state == "after":
            state = "value" if c == "=" else "before" if c == "/" else "after" if c in HTML_WS else "name"
        elif state == "value":
            if c in "\"'":
                i = text.find(c, i + 1)
                if i < 0:
                    return None
                state = "before"
            elif c not in HTML_WS:
                state = "unquoted"
        elif c in HTML_WS:  # an unquoted value ends at white space
            state = "before"
        i += 1
    return None


def skip_markup(text, i):
    """-> the index after the white space, comments and bogus comments (`<?…>`, `<!…>` other than a doctype) at `i`: what
    the tokenizer reads as no tag (a comment ends at `-->` or `--!>`; `<!-->` and `<!--->` are whole comments)."""
    n = len(text)
    while i < n:
        if text[i] in HTML_WS:
            i += 1
        elif text.startswith("<!--", i):
            if text.startswith(">", i + 4) or text.startswith("->", i + 4):
                i = text.index(">", i + 4) + 1
                continue
            ends = [j for j in (text.find("-->", i + 4), text.find("--!>", i + 4)) if j >= 0]
            if not ends:
                return n
            i = text.index(">", min(ends)) + 1
        elif text.startswith("<?", i) or (text.startswith("<!", i) and not DOCTYPE_RE.match(text, i)):
            j = text.find(">", i)
            if j < 0:
                return n
            i = j + 1
        else:
            break
    return i


def with_csp(text):
    """A web page to validate (Pass 18) with the CSP `<meta>`, the guard (GUARD) and the bridge right after it (BRIDGE, Pass
    41) put before anything of it that loads or runs (Pass 21, audit A-002): right after its `<head…>` tag when only white space, comments, a doctype and an `<html…>` tag
    stand before it (each tag's end found as the browser finds it, a `>` inside a quoted value included); else right after
    its doctype, when it opens with one (never before it: the page would show in quirks mode); else first. Either way the
    browser reads them in the page's head, before its first element: a head written after other content is that case
    (the browser opened its head before that content), and a doctype written after content is no doctype."""
    at, i = 0, skip_markup(text, 0)
    m = DOCTYPE_RE.match(text, i)
    if m:
        at = i = m.end()
    m = OPEN_TAG_RE.match(text, skip_markup(text, i))
    if m and m.group(1).lower() == "html":
        end = tag_end(text, m.end())
        m = None if end is None else OPEN_TAG_RE.match(text, skip_markup(text, end))
    if m and m.group(1).lower() == "head":
        end = tag_end(text, m.end())
        if end is not None:
            at = end
    return text[:at] + CSP + GUARD + BRIDGE + text[at:]


def srcdoc(v):
    """What the frame of a web page holds: the page with its CSP, escaped whole for the `srcdoc` attribute (no tag of the
    page in the review page; `"`, `&` and `<` written as characters the attribute gives back; a CR as `&#13;`, so the page
    written with LF line ends gives the framed page its own line ends back)."""
    return html.escape(with_csp(v["page"][0]), quote=True).replace("\r", "&#13;")


def approved(v):
    """(Pass 76) Whether an item stands approved from an earlier round: its `bon pour moi` given on this very version (never
    `stale`). item_html() builds its card folded (`data-seed-verdict="ok"`)."""
    voc = VOCAB[v.get("lang", "fr")]  # (English words, 2026-12-18) `bon pour moi` / `approved`, the file's word
    verdict = voc.verdict_re.match(unicodedata.normalize("NFC", v["verdict"])) if v["verdict"] else None
    return bool(verdict) and verdict.group(1) == voc.ok and not v.get("stale")


CHANGED_ITEM = "✏️ Modifié depuis votre dernière lecture"


def changed_blocks(was, now, lang="fr"):
    """(real-use 2026-12-18) A text item's blocks (render()'s top-level pieces) against those of the copy `read` kept at his
    last reading, compared by their text, spaces folded -> (the blocks, each replaced or inserted one carrying the class
    `chg`, added to its first tag: no element added, so a comment's block and its excerpt stay; the line saying how many,
    "" when none moved). (English page) `lang`: the line in the file's language (PAGE_TEXT's `changed`)."""
    def text(b):
        return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", b)).split())

    marked, gone, out = set(), 0, list(now)
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, [text(b) for b in was], [text(b) for b in now],
                                                        autojunk=False).get_opcodes():
        if tag in ("replace", "insert"):
            marked.update(range(j1, j2))
        if tag in ("replace", "delete"):
            gone += max(0, (i2 - i1) - (j2 - j1))
    for j in marked:
        m = re.match(r'<([a-z0-9]+)( class="([^"]*)")?', out[j])
        out[j] = (out[j][:m.end(1)] + f' class="{m.group(3)} chg"' + out[j][m.end():] if m.group(2)
                  else out[j][:m.end(1)] + ' class="chg"' + out[j][m.end(1):])
    return out, PAGE_TEXT[lang]["changed"](len(marked), gone)


# (real-use 2026-12-18) a video's finer controls, under its bar: four steps (each pauses it, then moves it), the speed
# (1x at each opening) and « Plein écran » (shown by the page's script only where the browser offers it); never a sound's.
# (English page) The French ones; PAGE_TEXT holds them in each language.
VIDEO_STEPS = (("b10", "Reculer d'une seconde", "−1 s"), ("b1", "Reculer d'un dixième de seconde", "−0,1 s"),
               ("f1", "Avancer d'un dixième de seconde", "+0,1 s"), ("f10", "Avancer d'une seconde", "+1 s"))
VIDEO_SPEEDS = (("0.25", "0,25×"), ("0.5", "0,5×"), ("1", "1×"), ("1.5", "1,5×"), ("2", "2×"))


def video_more(vid, lang="fr"):
    t = PAGE_TEXT[lang]
    steps = "".join(f'<button type="button" id="{vid}-{k}" aria-label="{name}">{shown}</button>' for k, name, shown in t["video_steps"])
    speeds = "".join(f'<option value="{v}"{" selected" if v == "1" else ""}>{shown}</option>' for v, shown in t["video_speeds"])
    return (f'<div class="vmore">{steps}<select id="{vid}-speed" aria-label="{t["speed"]}">{speeds}</select>'
            f'<button type="button" id="{vid}-full" hidden>{t["full"]}</button></div>')


def plan_picture(i, t):
    """One image of an entry: inside the page as a `data:` address, or the words in its place."""
    if i["data"] is None:
        return f'<p class="pe-noimg" data-why="absent">{html.escape(t["plan_noimg"].format(name=i["name"]), quote=False)}</p>'
    if i["out"]:
        return f'<p class="pe-noimg" data-why="heavy">{t["plan_heavy"]}</p>'
    return f'<img src="data:{i["kind"]};base64,{base64.b64encode(i["data"]).decode("ascii")}" alt="{html.escape(i["name"], quote=True)}">'


def plan_html(v, t):
    """(planning) An item's planning as one static list, each entry once with all its fields: what the page's script draws
    its month and its list from, and what a viewer with no script or a printer shows. The days in order, then « Sans date ».
    An absent field writes no element and no attribute; every text of the data file is escaped once."""
    p = v["planning"]

    def attr(name, value):
        return f' data-{name}="{html.escape(value, quote=True)}"' if value else ""

    def span(name, value):
        return f'<span class="pe-{name}">{html.escape(value, quote=False)}</span>' if value else ""

    def said(day):  # « mardi 12 janvier 2027 »
        d = datetime.date(*(int(x) for x in day.split("-")))
        return t["plan_date"].format(day=t["plan_days"][d.weekday()], number=t["plan_first"] if d.day == 1 else d.day,
                                     month=t["plan_months"][d.month - 1], year=d.year)

    day, clock = p["read_at"].split(" ")
    year, month, number = day.split("-")
    o = [f'<div class="plan" id="{v["id"]}-plan"{attr("read", p["read_at"])}{attr("group-label", p["labels"]["group"])}'
         f'{attr("place-label", p["labels"]["place"])}>',
         f'<p class="planread">{t["plan_read"].format(year=year, month=month, day=number, time=clock)}</p>']
    if p["statuses"]:
        o.append('<ul class="planlegend">' + "".join(f'<li{attr("status", s)}{attr("colour", c)}>{html.escape(s, quote=False)}</li>'
                                                     for s, c in p["statuses"]) + "</ul>")
    if not p["entries"]:
        o.append(f'<p class="planempty">{t["plan_empty"]}</p>')
    else:
        o.append('<div class="planlist">')
        shown = None
        for e in p["entries"]:
            if e["date"] != shown:
                o += ["</section>"] if shown is not None else []
                shown = e["date"]
                o += ([f'<section class="planday" data-date="{shown}"><h4>{said(shown)}</h4>'] if shown else
                      [f'<section class="planday nodate"><h4>{t["plan_nodate"].format(n=sum(not x["date"] for x in p["entries"]))}</h4>'])
            o.append('<article class="pe"' + attr("entry", e["id"])
                     + "".join(attr(k, e[k]) for k in ("date", "time", "group", "place", "status", "colour")) + ">")
            o.append('<p class="pe-head">' + " ".join(x for x in (span(k, e[k]) for k in ("time", "title", "status")) if x) + "</p>")
            if e["group"] or e["place"]:
                o.append('<p class="pe-meta">' + " · ".join(x for x in (span("group", e["group"]), span("place", e["place"])) if x) + "</p>")
            if e["text"]:
                o.append(f'<div class="pe-text">{LINE_RE.sub("&#10;", html.escape(e["text"], quote=False))}</div>')
            if e["images"]:
                o.append('<div class="pe-imgs">' + "".join(plan_picture(i, t) for i in e["images"]) + "</div>")
            if e["link"]:
                o.append(f'<p class="pe-link"><a href="{html.escape(e["link"], quote=True)}" target="_blank" rel="noopener noreferrer">'
                         f'{html.escape(e["link"], quote=False)}</a></p>')
            o.append("</article>")
        o += ["</section>", "</div>"]
    return "\n".join(o + ["</div>"])


def diagram_kit():
    """The script that draws a diagram (DIAG_KIT) as the page carries it, inside a <script type="text/plain"> its own script reads ->
    (the text, ""), or (None, why it cannot be used: unreadable, not UTF-8, empty, a NUL in it). Its line ends LF; `</script` and
    `<!--`, which would close or swallow that element, written `<\\/script` and `<\\!--`: the same script to a browser. It is run as
    it stands there, never turned back."""
    try:
        with open(DIAG_KIT, "rb") as f:
            text = f.read().decode("utf-8-sig")
    except OSError as ex:
        return None, f"cannot be read ({ex.strerror})"
    except UnicodeDecodeError as ex:
        return None, f"is damaged (not UTF-8, byte {ex.start})"
    if shows_nothing(text):
        return None, "is damaged (it holds nothing)"
    if "\x00" in text:  # no browser keeps one: the script would be another
        return None, f"is damaged (a NUL, character {text.index(chr(0))})"
    return re.sub("</(?=script)", r"<\\/", LINE_RE.sub("\n", text), flags=re.I).replace("<!--", "<\\!--"), ""


def diagram_html(v, t):
    """An item's diagram as one static list, its boxes in the file's order, under each the arrows that leave it: what the page's script
    draws it from (a value the file does not give is written "" or as its default), and what a viewer with no script or a printer
    shows. Every text is escaped once. `data-drawing`: the drawing's own fingerprint (`fix_fp`), which the page keeps his answers by. The
    page's first diagram carries the script that draws them all (check(): v["kit"])."""
    d = v["diagram"]
    said = {b["id"]: b["text"] for b in d["boxes"]}

    def shown(x):
        return LINE_RE.sub("&#10;", html.escape(x, quote=False))

    def attrs(**values):
        return "".join(f' data-{k}="{html.escape(str(x), quote=True)}"' for k, x in values.items())

    o = [f'<div data-dg="{v["id"]}" data-drawing="{v["fix_fp"]}">', '<ol class="dg-list">']
    for b in d["boxes"]:
        o.append("<li data-dg-box" + attrs(**{k: b[k] for k in DIAG_BOX if k != "text"}) + ">" + shown(b["text"]) + "".join(
            "<span data-dg-arrow" + attrs(to=a["to"], text=a["text"]) + f"> → {shown(said[a['to']])}"
            + (f" ({shown(a['text'])})" if a["text"] else "") + "</span>" for a in d["arrows"] if a["from"] == b["id"]) + "</li>")
    o += ["</ol>", "</div>"]
    if v.get("kit"):
        o.append(f'<script type="text/plain" id="dg-kit">{v["kit"]}</script>')
    return "\n".join(o)


def plan_images(doc):
    """Every planning image `build` took, in the files' order: plannings, then entries, then each `images` array."""
    return [(v, i) for v in doc["items"] if v["planning"] for e in sorted(v["planning"]["entries"], key=lambda e: e["rank"])
            for i in e["images"] if i["data"] is not None]


def fit_images(doc, weight):
    """(planning) `weight`: the page's bytes with every planning image left out. Takes them in the files' order while the page
    stays under PAGE_BYTES, leaves the others out (their placeholder), and says how many on each planning's lines."""
    t, left = PAGE_TEXT[doc.get("lang", "fr")], {}
    for v, i in plan_images(doc):
        placeholder = len(plan_picture(i, t).encode("utf-8"))
        # the length of what plan_picture() writes for it, its base64 reckoned: 4 characters per 3 bytes, the last group padded
        share = len(plan_picture({**i, "data": b"", "out": False}, t).encode("utf-8")) + 4 * ((len(i["data"]) + 2) // 3) - placeholder
        if weight + share <= PAGE_BYTES:
            weight, i["out"] = weight + share, False
        else:
            left.setdefault(v["id"], (v, []))[1].append(len(i["data"]))
    for vid, (v, sizes) in left.items():
        v["planning"]["info"].insert(v["planning"]["missed"], f"planning {vid}: {len(sizes)} image(s) left out, {sum(sizes)} bytes: the "
                                                              f"page would pass 16 MB")


def item_html(v):
    """One item to validate (grammar § 11) as a card, numbered by the page's script with the questions: its title, « À
    vérifier » as a row, its file's text through the chapter renderer (escaped: HTML shown as text, no link or image, nothing
    from the network), or its image, or its video and the page's player, the owner's words. No button, no hint written here
    (owner, Pass 62): the page's script adds « Ok » / « Corriger » (Pass 96, T21; none without a script) and
    judges it from his press and the comments asking a change on it. A later
    round: `bon pour moi` starts the card folded under it (`data-seed-*`, `data-fold`). `à corriger` read on this very
    version of the item (its `Empreinte` its own fingerprint) is carried (Pass 65 C1, audit 9 A2): `data-seed-verdict="fix"`
    with his words, or with none (his change asked by a comment) FIX_WORDS, which the page puts in its « Commentaires »:
    it opens on « Corriger » pressed. Else (no `Empreinte`, another one: the writer corrected the file) it is not taken,
    the earlier one quoted (a verdict carried over a corrected text would be one he never gave). A `bon pour moi` given on
    another version of the item (`stale`, its `Empreinte`: Pass 21, audit A-001) is not taken either: quoted, the card opens
    unfolded. `data-vfp`: the item's own fingerprint, by which the page drops an answer it kept for an earlier version.
    (planning) A planning: plan_html(). Looked at only (`data-info`): no verdict, so no place for the owner's words.
    A diagram: diagram_html(); its « à corriger » is carried only while its drawing is the one it was read on, places, sizes and
    colours included (`fix_fp`)."""
    vid = v["id"]
    voc = VOCAB[v.get("lang", "fr")]  # (English words, 2026-12-18) the verdict read in the file's words
    t = PAGE_TEXT[voc.lang]  # (English page) the card's own words in the file's language
    verdict = voc.verdict_re.match(unicodedata.normalize("NFC", v["verdict"])) if v["verdict"] else None
    words = (verdict.group(2) or "") if verdict else ""
    fold = approved(v)
    mark = v["seen"].get(ITEM_MARK)
    said_mark = mark["value"].strip().strip("`").strip() if mark else ""
    asked = bool(verdict) and verdict.group(1) == voc.fix
    # whether the `Empreinte` names the item as it is now: `fix_fp` under « à corriger », `fp` under « bon pour moi »; either one with
    # no verdict above it. The two differ on a diagram alone (lint())
    same = said_mark == v["fix_fp"] or said_mark == v["fp"] and not asked
    fix = asked and same
    attrs = f' data-seed-verdict="ok" data-seed-note="{html.escape(words, quote=True)}" data-fold' if fold \
        else f' data-seed-verdict="fix" data-seed-note="{html.escape(words or t["fix_words"], quote=True)}"' if fix else " data-info" if v["info"] else ""
    o = [f'<section class="v" id="v-{vid}" data-item="{vid}" data-vfp="{v["fp"]}"{attrs} tabindex="-1" aria-labelledby="{vid}-title">',
         f'<header><span class="qn">{v.get("label", vid)}</span><h3 id="{vid}-title">{inline(v["title"])}</h3>'
         f'<span class="state" id="{vid}-state" aria-live="polite"></span></header>']

    def said(verdict_text):  # the verdict shown, then the owner's words when he gave some
        return t["with_words"].format(answer=verdict_text, words=inline(words)) if words else verdict_text
    if fold:
        o.append(f'<p class="foldline" id="{vid}-fold"><span>{said(t["fold_verdict"])}</span>'
                 f'<button type="button" data-unfold="{vid}">{t["unfold"]}</button></p>')
    if "a verifier" in v["seen"]:
        o.append(f'<dl><div><dt>{t["to_check"]}</dt><dd>{inline(v["seen"]["a verifier"]["value"])}</dd></div></dl>')
    # (real-use 2026-12-18) an item that is no text changed since the verdict `read` wrote (its `Empreinte` another version):
    # one line; not beside « bon pour moi, sur une version d'avant », which says it already
    if v["text"] is None and MARK_RE.match(said_mark) and not same and not v.get("stale"):
        o.append(f'<div class="chgline">{t["changed_item"]}</div>')
    if v["image"]:
        # an image (Pass 16): inside the page as a `data:` address (nothing from the network, the page stays one file), its
        # title as the alternative text; the layer over it takes a click (a point) or a drag (a frame), its pins in % of it
        kind, data = v["image"]
        o.append(f'<div class="pic" id="{vid}-pic"><img src="data:{kind};base64,{base64.b64encode(data).decode("ascii")}" '
                 f'alt="{plain(v["title"])}" draggable="false"><div class="layer" id="{vid}-layer"></div></div>')
    elif v["video"]:
        # a video (Pass 17): inside the page as a `data:` address too, never playing by itself, no native controls (the page's
        # own bar: « Lecture », the time, the track); the layer over it pauses it and takes a point or a frame at that second
        kind, data = v["video"]
        o.append(f'<div class="player" id="{vid}-player"><div class="pic vid" id="{vid}-pic"><video id="{vid}-video" '
                 f'src="data:{kind};base64,{base64.b64encode(data).decode("ascii")}" preload="metadata" playsinline '
                 f'disablepictureinpicture aria-label="{plain(v["title"])}"></video><div class="layer" id="{vid}-layer"></div></div>'
                 f'<div class="vbar"><button type="button" id="{vid}-play">{t["play"]}</button><span class="time" id="{vid}-time">'
                 f'0:00 / 0:00</span><div class="track" id="{vid}-track" tabindex="0" role="slider" aria-label="{t["position"]}" '
                 f'aria-valuemin="0" aria-valuenow="0"><div class="fill" id="{vid}-fill"></div>'
                 f'<div class="head" id="{vid}-head"></div></div>{video_more(vid, voc.lang)}</div>'
                 f'<p class="fullno" id="{vid}-fullno" hidden>{t["full_no"]}</p></div>')
    elif v["sound"]:
        # a sound (Pass 23): inside the page as a `data:` address too, never playing by itself, no native controls; the video's
        # bar with no picture, and one button « Commenter à ce moment » that pauses it and comments that second
        kind, data = v["sound"]
        o.append(f'<div class="player snd" id="{vid}-player"><audio id="{vid}-audio" '
                 f'src="data:{kind};base64,{base64.b64encode(data).decode("ascii")}" preload="metadata" '
                 f'aria-label="{plain(v["title"])}"></audio>'
                 f'<div class="vbar"><button type="button" id="{vid}-play">{t["play"]}</button><span class="time" id="{vid}-time">'
                 f'0:00 / 0:00</span><div class="track" id="{vid}-track"><div class="fill" id="{vid}-fill"></div>'
                 f'<div class="head" id="{vid}-head"></div></div><button type="button" class="at" id="{vid}-at">'
                 f'{t["comment_now"]}</button></div></div>')
    elif v["page"]:
        # a web page (Pass 18): in a frame that runs its own script (a clickable demo can be tried) and loads nothing (the
        # CSP); a form's submit reaches the page's script and sends nothing (Pass 19: `allow-forms`, the CSP's
        # `form-action 'none'`); no pop-up or move of the review page (the sandbox); the page's own buttons « Commentaires » /
        # « Test » (owner 2026-12-15, audit 14 F6; « Commenter » / « Essayer la page » before) and « Ordinateur » / « Téléphone »
        o.append(f'<div class="sitebar"><div class="seg" role="group" aria-label="{t["cm_or_test"]}"><button type="button" id="{vid}-cm" '
                 f'aria-pressed="true">{t["comments"]}</button><button type="button" id="{vid}-try" aria-pressed="false">{t["test"]}'
                 f'</button></div><div class="seg" role="group" aria-label="{t["screen"]}"><button type="button" id="{vid}-pc" '
                 f'aria-pressed="true">{t["computer"]}</button><button type="button" id="{vid}-phone" aria-pressed="false">{t["phone"]}'
                 f'</button></div></div>')
        o.append(f'<div class="stage"><div class="site" id="{vid}-site"><iframe id="{vid}-frame" title="{plain(v["title"])}" '
                 f'sandbox="{SANDBOX}" srcdoc="{srcdoc(v)}"></iframe></div></div>')
        # shown by the review page's script in a browser with no Navigation API, where the frame keeps running no script
        o.append(f'<p class="pichint" id="{vid}-nonav" hidden>{t["no_nav"]}</p>')
    elif v["planning"]:
        o.append(plan_html(v, t))
    elif v["diagram"]:
        o.append(diagram_html(v, t))
    else:
        blocks = render(text_flow(v["text"] or ""), chapters=False)[0]
        if v.get("was") is not None:
            blocks, line = changed_blocks(render(text_flow(v["was"]), chapters=False)[0], blocks, voc.lang)
            if line:
                o.append(f'<div class="chgline">{line}</div>')
        o.append('<div class="doc">' + "\n".join(blocks) + "</div>")
    if verdict and not fold and not fix:
        prev = t["prev_stale"] if v.get("stale") else t["prev_fix"]
        o.append(f'<div class="prev" id="{vid}-prev"><span class="prevlabel">{t["prev_verdict"]}</span>'
                 f'<span class="prevtext">{said(prev)}</span></div>')
    if not v["info"]:
        o.append(f'<label class="notelabel" for="{vid}-note">{t["note"]}</label>'
                 f'<textarea id="{vid}-note" rows="2"></textarea>')
    o.append("</section>")
    return "\n".join(o)


def flow_html(doc, tips=None):
    """-> (lede, introduction, body, [(anchor, chapter title)]), each as HTML. The lede is what stands
    before the first chapter; the introduction is the chapters written before the first chapter that
    holds a question or an item to validate (the page sets them in step 1). A question or an item
    written before any chapter: nothing is set apart. A glossary chapter is none of them (Pass 85: render() skips it)."""
    out, toc, starts, first_q = render(doc["flow"], tips=tips)
    first = starts[0] if starts else len(out)
    cut = len(out) if first_q is None else starts[first_q] if first_q >= 0 else 0
    first = min(first, cut)
    return "\n".join(out[:first]), "\n".join(out[first:cut]), "\n".join(out[cut:]), toc


def intro_words(doc):
    """(Pass 69) -> (words, line): the words of the introduction as the page shows its text (flow_html()'s chapters before the
    one holding the first question or item), a glossary chapter (Pass 85: never rendered, its heading no chapter here
    either) and every chapter title left out, split as the `words` lines split; `line`, the heading of the first chapter
    counted (None: no chapter counted). Renders the prose before the first question or item only: no question or item is
    rendered here. (Pass 85, O15) -> (words, line, first): `first`, the words of that first chapter alone, the objective
    (Pass 86: the page shows it under its title, its heading not shown)."""
    flow = doc["flow"]
    stop = next((i for i, (kind, _, _) in enumerate(flow) if kind in ("question", "item")), len(flow))
    out, _, starts, _ = render(flow[:stop])
    # each chapter's heading line, as render() counts chapters (a `# ` or `## ` heading out of the own decisions and register)
    lines, k = [], 0
    for kind, value, section in flow[:stop]:
        if kind == "line" and HEADING_RE.match(value):
            if not section and value.lstrip().startswith(("# ", "## ")):
                lines.append(doc["heads"][k])
            k += 1
    counted = len(starts) - 1 if stop < len(flow) else len(starts)  # the chapter of the first question or item is no introduction
    words, line, first = 0, None, 0
    for i in range(max(counted, 0)):
        end = starts[i + 1] if i + 1 < len(starts) else len(out)
        said = len(html.unescape(re.sub(r"<[^>]+>", " ", "\n".join(out[starts[i] + 1:end]))).split())
        words += said
        first = said if line is None else first
        line = lines[i] if line is None else line
    return words, line, first


def heading_repeats(doc):
    """(Pass 83) -> [(line, title)]: each chapter whose first line of text opens on the title the page shows above it
    (grammar § 1). A chapter as render() counts one (a `# ` or `## ` heading out of the own decisions and register), before
    `## Ce que je décide seul`; its title as the `<h2>` writes it (its number left out). Left out: the first introduction
    chapter, whose heading page_template.html prepare() does not show (Pass 86: the objective under the page's title), and a
    glossary, never shown (Pass 85: no chapter here).
    Its first line of text: parse()'s `leads`, a paragraph or a list item (a quote block, a fenced block or a heading first:
    none). Compared without a list marker, a leading number, `*` or `_` marks, letter case or repeated spaces; then `:` or
    nothing must follow."""
    def bare(s):
        item = ITEM_RE.match(s)
        s = re.sub(r"[*_]", "", item.group(3) if item else s)
        return " ".join(NUMBER_RE.sub("", s.strip()).split()).casefold()

    flow, own = doc["flow"], doc["own_line"]
    stop = next((i for i, (kind, _, _) in enumerate(flow) if kind in ("question", "item")), len(flow))
    chapters, k = [], 0  # (place in the flow, heading's line, title)
    for i, (kind, value, section) in enumerate(flow):
        if kind == "line" and HEADING_RE.match(value):
            line, k = doc["heads"][k], k + 1
            if not section and value.lstrip().startswith(("# ", "## ")):
                text = HEADING_RE.match(value).group(1)
                chapters.append((i, line, NUMBER_RE.sub("", text) or text))
    # step 1 = the chapters before the one holding the first question or item (every chapter when there is none)
    first = max((i for i, _, _ in chapters if i < stop), default=-1) if stop < len(flow) else len(flow)
    out, intro = [], 0
    for i, line, title in chapters:
        if own is not None and line > own:
            break
        if i < first:
            intro += 1
            if intro == 1:
                continue
        lead, shown = doc["leads"].get(line), bare(title)
        if lead and shown:
            said = bare(lead[1])
            if said == shown or (said.startswith(shown) and said[len(shown):].lstrip().startswith(":")):
                out.append((lead[0], " ".join(re.sub(r"[*_]", "", title).split())))
    return out


def tab_names(doc):
    """(owner 2026-12-12) -> [(line, title, words)]: each chapter the page makes a tab (references/page.md § 1: a chapter
    holding a question or an item to validate; a card in a glossary counts in the chapter before it, as render() sets it;
    cards before any chapter make the page's own « Questions » tab, never listed), in page order. `title`: the heading as
    the tab shows it (its number left out, `*`, `_` and backticks aside); `words`: its words counted as a tab's name, any run
    of non-space characters holding a letter or a digit, an elided « l' » or « d' » and the small words of SMALL_WORDS
    aside."""
    def counts(word):
        bare = ELIDED_RE.sub("", word.strip(".,;:!?()[]«»\"")).casefold()
        return any(c.isalnum() for c in bare) and bare not in SMALL_WORDS

    out, chapter, k = [], None, 0
    for kind, value, section in doc["flow"]:
        if kind == "line" and HEADING_RE.match(value):
            line, k = doc["heads"][k], k + 1
            if not section and value.lstrip().startswith(("# ", "## ")):
                text = HEADING_RE.match(value).group(1)
                chapter = (line, " ".join(re.sub(r"[*_`]", "", NUMBER_RE.sub("", text) or text).split()))
        elif kind in ("question", "item") and chapter is not None and (not out or out[-1][0] != chapter[0]):
            out.append((chapter[0], chapter[1], sum(1 for w in chapter[1].split() if counts(w))))
    return out


def long_tabs(doc):
    """(owner 2026-12-15, audit 14 F3) -> [(line, refusal)]: each tab whose name holds more than TAB_WORDS words, one line
    naming it. Judged by check() (`build`, `route`) only: `read` takes back answers given on a page built before."""
    small = VOCAB[doc.get("lang", "fr")].small_words  # (English words, 2026-12-18) examples in the file's language
    return [(line, f"the tab « {title} » holds {said} words (small words such as {small} aside) - expected "
                   f"{TAB_WORDS} at most, as a software tab names its screen; the explanation goes in the chapter's text "
                   f"(grammar § 1)") for line, title, said in tab_names(doc) if said > TAB_WORDS]


def render(flow, chapters=True, tips=None):
    """The chapter renderer (references/page.md). -> (HTML pieces, [(anchor, chapter title)], where each chapter starts in the
    pieces, the chapter of the first question or item). Prose as written, each question and each item to validate where
    it stands; the own decisions, the register and a glossary chapter (Pass 85) are not prose and are left out. `chapters`
    False (an item's text): every heading is a sub-heading, no chapter and no menu entry. `tips` (tips_of(), Pass 85): the
    glossary words of the chapters' prose and of each question (never a heading, never an item's text)."""
    tips = tips if chapters else None
    out, toc = [], []
    starts, first_q = [], None  # where each chapter starts in `out`; the chapter of the first question or item
    para, items, rows = [], [], []
    code = None  # the lines of the fenced block being read

    def flush():
        if para:
            out.append("<p>%s</p>" % inline(" ".join(para), tips))
        if items:
            out.append(list_html(items, tips))
        if rows:
            out.append(table_html(rows, tips))
        del para[:], items[:], rows[:]

    def pre():
        out.append('<div class="scroll"><pre><code>%s</code></pre></div>' % html.escape("\n".join(code), quote=False))

    for kind, value, section in flow:
        if kind in ("question", "item"):
            flush()
            if first_q is None:
                first_q = len(starts) - 1
            out.append(question_html(value, tips) if kind == "question" else item_html(value))
        elif section:
            continue
        elif kind == "fence":
            if code is None:
                flush()
                code = []
            else:
                pre()
                code = None
        elif kind == "code":
            code.append(value)
        elif kind == "quote":
            flush()
            out.append("<blockquote>%s</blockquote>" % "<br>".join(inline(t, tips) for t in value if t))
        elif not value.strip():
            flush()
        elif HEADING_RE.match(value):
            flush()
            text = HEADING_RE.match(value).group(1)
            if chapters and value.lstrip().startswith(("# ", "## ")):
                text = NUMBER_RE.sub("", text) or text  # the owner's ruling (Pass 4): no chapter number on the page
                toc.append(("ch%d" % (len(toc) + 1), text))
                starts.append(len(out))
                out.append('<h2 id="%s" tabindex="-1">%s</h2>' % (toc[-1][0], inline(text)))
            else:
                out.append('<h3 class="sub">%s</h3>' % inline(text))
        elif RULE_RE.match(value):
            flush()
            out.append("<hr>")
        elif value.lstrip().startswith("|"):
            if para or items:
                flush()
            rows.append(row_cells(value))
        elif ITEM_RE.match(value):
            if para or rows:
                flush()
            m = ITEM_RE.match(value)
            items.append((len(m.group(1)) >= 2, bool(m.group(2)), m.group(3)))
        elif items and value[:1] in " \t":
            items[-1] = items[-1][:2] + (items[-1][2] + " " + value.strip(),)  # an item on two lines
        else:
            if items or rows:
                flush()
            para.append(value.strip())
    flush()
    if code is not None:
        pre()  # a fenced block left open runs to the end of the file
    return out, toc, starts, first_q


def fingerprint(doc, item=None, question=None, decision=None, drawing=False):
    """What the owner answers on: the questions and the own decisions as parsed. The page keeps
    it with the answers; answers kept under another fingerprint lose their validation. Left out:
    the chapters' prose, `Votre décision` (filled once the answers are read back) and `Votre
    réponse précédente` (where a later round moves it). An item to validate counts by its id, its title
    and its file's text (its line ends and byte-order mark aside: a checkout's line ends change no word), or an
    image's, a video's, a sound's or a web page's raw bytes (no line end folded: a page's script may hold one in a string); a
    file with no item keeps the fingerprint it had before items existed. With `item` (Pass 21, audit A-001): that item's own
    fingerprint, from the same entry the page's counts it by (its `data-vfp`, and the `Empreinte` line `read` writes).
    With `question` (Pass 28, audit 2026-11-08 A-001): that question's own fingerprint (its `data-qfp`), of its id, its
    title and each choice's letter, text, effort tag (its level, `irréversible`) and effect (Pass 32, audit 2026-11-08 c
    A-003); its context, `Dépend de` line and advice with its reason left out (the advice may move, the owner's click on
    the same question stays his); with a `Porte sur` (Pass 36, audit 2026-11-09 d A-003), the id and own fingerprint of the
    item it names, appended (none: as before). With `decision` (Pass 32, audit c A-001): that own decision's (its `data-dfp`), of its
    id and text. (planning) A planning counts by its id, its title and what read_planning() hashed of its data file: never when
    its source was read, nor whether a verdict is asked on it. A diagram counts by its id, its title and diagram_hash(): never where
    its boxes stand nor their size. With `item`, a diagram, and `drawing`: the fingerprint his « à corriger » on it stands on,
    diagram_drawing_hash() in the place of that hash."""
    def entry(v):
        if v["planning"] or v["diagram"]:
            return [v["id"], v["title"], (v["planning"] or v["diagram"])["drawing" if drawing else "hash"]]
        media = (v["image"] or v["video"] or v["sound"] or v["page"] or (None, None))[1]
        return [v["id"], v["title"], hashlib.sha256(media if media is not None else (v["text"] or "").encode("utf-8")).hexdigest()]
    own = None
    if question is not None:
        own = [question["id"], question["title"],
               [[f["letter"], f["text"], f["effort"], f["irreversible"], f["effect"]] for f in question["choices"]]]
        if question.get("about") and question["about"][1]:  # Pass 36: the item its `Porte sur` names, by its own fingerprint
            own.append(question["about"][:2])
        if question.get("multi"):  # (Pass 84) the label, only where written: an unlabeled question keeps its fingerprint
            own.append(["Plusieurs réponses", MULTI_YES])
    elif decision is not None:
        own = [decision["id"], decision["text"]]
    if own is not None:
        return hashlib.sha256(json.dumps(own, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]
    if item is not None:
        return hashlib.sha256(json.dumps(entry(item), ensure_ascii=False).encode("utf-8")).hexdigest()[:16]
    items = [[q["id"], q["title"], [[f["key"], f["letter"], f["value"]] for f in q["fields"]
                                    if f["key"] not in (None, "votre decision", "votre reponse precedente")]]
             for q in doc["questions"]]
    items.append([[d["id"], d["text"]] for d in doc["decisions"]])
    if doc["items"]:
        items.append([entry(v) for v in doc["items"]])
    return hashlib.sha256(json.dumps(items, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]


def second_round(doc):
    """What the file says of earlier rounds -> (seed, banner). The seed is a fingerprint of every
    answer written in the file (empty when none): the page uses the answers kept in the browser only
    when they were kept under the same fingerprint AND the same seed; otherwise, when the seed is not
    empty, it starts from the file. Marks each question still to answer: 3 = reopened (`Votre réponse
    précédente` holds a value), 4 = new (its register row still reads `pending`, which `read` never leaves)."""
    items = [[q["id"], q["seen"]["votre decision"]["value"], q["prev"]] for q in doc["questions"]]
    items += [[d["id"], d["answer"] or ""] for d in doc["decisions"]]
    if doc["items"]:  # an item's verdict is an answer in the file; a file with no item keeps its seed
        items += [[v["id"], v["verdict"]] for v in doc["items"]]
    filled = bool(doc["stamp"] or doc["typed"]) or any(v for item in items for v in item[1:])
    for q in doc["questions"]:
        q["flag"] = 0
        if filled and not q["seen"]["votre decision"]["value"]:
            q["flag"] = 3 if q["prev"] else 4 if doc["rulings"].get(q["id"], "").casefold() == "pending" else 0
    seed = hashlib.sha256(json.dumps([items, doc["stamp"]] + [doc["typed"]] * bool(doc["typed"]), ensure_ascii=False).encode("utf-8")).hexdigest()[:16] if filled else ""
    if not doc["stamp"]:
        return seed, ""
    counts = [sum(1 for q in doc["questions"] if q["flag"] == f) for f in (3, 4)]
    day, _, clock = doc["stamp"].partition(" ")  # STAMP_RE: `<YYYY-MM-DD> <HH:MM>`
    said = PAGE_TEXT[doc.get("lang", "fr")]["banner"].format(date=day, time=clock, reopened=counts[0], new=counts[1])
    return seed, f'<p class="banner" id="banner" data-stamp="{doc["stamp"]}">{said}</p>'


def job_of(base):
    """(Pass 80, 98) The identity kept in <base>/validation.id -> (its 16 digits, the title it was made for, the identity
    before it: line 2's (digits, title), or None), or None: no such file, or not the one or two lines `build` writes (a
    new identity then). `read`, the page and the window use line 1 alone. Unreadable otherwise: a usage error."""
    try:
        with open(os.path.join(base, JOB_NAME), "rb") as f:
            raw = f.read().decode("utf-8")
    except FileNotFoundError:
        return None
    except OSError as ex:
        raise UsageError(f"cannot read {ex.filename}: {ex.strerror}") from ex
    except UnicodeDecodeError:
        return None
    # CR LF line ends too (a Git checkout, an editor): the same identity
    kept = [JOB_RE.match(line) for line in re.split(r"\r\n|\r|\n", raw.rstrip("\r\n"))]
    if len(kept) > 2 or not all(kept):
        return None
    lines = [(k.group(1), k.group(2) or "") for k in kept]
    return lines[0] + (lines[1] if len(lines) == 2 else None,)


def job_line(job, title):
    """One line of validation.id as `build` writes it: the 16 digits, then the title (none: the digits alone)."""
    return job + (" " + title if title else "")


def job_for(base, doc):
    """(Pass 80, 98) -> (the identity this folder's page carries, the bytes `build` writes to validation.id or None when
    kept, build's note or None). The file's `# ` title is line 1's: kept, no note. Line 2's: the two lines swap (that
    earlier validation comes back, with the answers a device kept for it), a note. Another: 16 new random digits on line
    1, the old line 1 on line 2 (the line before it dropped: two lines at most), a note naming both titles, and the
    dropped one when there was one (audit 14 F7). No validation.id (a first build): one line, no note (SPEC T23); one
    build did not understand (empty, not UTF-8, three lines, another shape): one line, a note saying what is lost (F7)."""
    title, kept = doc["title"] or "", job_of(base)
    said = lambda t: f"« {t} »" if t else "(no `# ` title)"
    if kept and kept[1] == title:
        return kept[0], None, None
    if kept and kept[2] and kept[2][1] == title:
        return kept[2][0], (job_line(*kept[2]) + "\n" + job_line(*kept[:2]) + "\n").encode("utf-8"), (
            f"the `# ` title is {said(title)} again: build brings back that earlier validation (line 2 of {JOB_NAME} back "
            f"on line 1) and the answers a device kept for it - the validation titled {said(kept[1])} moves to line 2")
    job = secrets.token_hex(8)
    data = job_line(job, title) + "\n" + (job_line(*kept[:2]) + "\n" if kept else "")
    # (owner 2026-12-15, audit 14 F7) an identity leaving validation.id is said, with what is lost: line 2's dropped by a
    # third title, or a file `build` did not understand (replaced whole)
    if not kept:
        return job, data.encode("utf-8"), None if not os.path.exists(os.path.join(base, JOB_NAME)) else (
            f"{JOB_NAME} is not the one or two lines build writes (`<16 digits> <title>`): build gives this folder a new "
            f"validation - the answers a device kept for the page built before are lost, and read refuses a text copied "
            f"from that page (another validation)")
    gone = (f"; the validation titled {said(kept[2][1])} leaves {JOB_NAME} for good: the answers a device kept for it are "
            f"lost, and that title put back gets a new validation") if kept[2] else ""
    return job, data.encode("utf-8"), (
        f"the `# ` title is now {said(title)}, no longer {said(kept[1])}: build gives this folder a new validation (new "
        f"digits on line 1 of {JOB_NAME}, the earlier one on line 2) - the answers a device kept stay under {said(kept[1])}; "
        f"put that title back and the next build brings them back{gone}")


def page(doc, folder, job=""):
    """-> the text of page.html. Every text of the file is escaped on its way in; the frame is
    filled in ONE pass, so a text of the file is never read as a placeholder. `job`: the validation's identity (Pass 80).
    (English page) The file's language (doc["lang"]) on `<html lang>` and `<body data-lang>`, and each `__T_<key>__` of the
    frame its PAGE_TEXT text, in that same pass; the frame's <style> and <script> hold no token (the window compares them
    with the template's: scripts/mcp_app/server.mjs)."""
    try:
        with open(TEMPLATE, encoding="utf-8") as f:
            template = f.read()
    except (OSError, UnicodeDecodeError) as ex:
        raise UsageError(f"cannot read the page frame {TEMPLATE}: {ex}") from ex
    lang = doc.get("lang", "fr")
    texts = PAGE_TEXT[lang]
    unknown = sorted(set(k for k in TEXT_TOKEN_RE.findall(template) if not isinstance(texts.get(k), str)))
    if unknown:
        raise UsageError(f"the page frame {TEMPLATE} holds __T_{unknown[0]}__, which names no text of PAGE_TEXT")
    seed, banner = second_round(doc)
    # (Pass 85, T14 a) each card's label, written on it (and on a moot line) for the page's script and a viewer with none
    labels = card_labels(doc)
    for card in doc["questions"] + doc["items"]:
        card["label"] = labels.get(card["id"], card["id"])
        if card.get("depends"):
            card["dep_label"] = labels.get(card["depends"][0], card["depends"][0])
    tips = tips_of(doc)
    lede, intro, body, toc = flow_html(doc, tips)
    name = os.path.basename(os.path.abspath(folder))
    title = doc["title"] or name
    toc += [("own", texts["toc_own"]), ("fin", texts["toc_fin"])]
    parts = {
        "LANG": lang,
        "TITLE": plain(title),
        "H1": inline(title),
        "FP": fingerprint(doc),
        "SEED": seed,
        "JOB": job,
        "BANNER": banner,
        "TOC": "".join('<option value="%s">%s</option>' % (anchor, plain(text)) for anchor, text in toc),
        "LEDE": lede,
        "INTRO": intro,
        "BODY": body,
        "OWN": own_html(doc["decisions"], tips, lang),
    }
    parts.update({"T_" + k: texts[k] for k in TEXT_TOKEN_RE.findall(template)})  # the frame's own texts, written as they are
    return re.sub(r"__(%s)__" % "|".join(parts), lambda m: parts[m.group(1)], template)


def refuse_read_only(target):
    """(Pass 59, audit h C1) A read-only target is refused on every system: the rename of write_file() replaces one on Linux
    (`os.access` passes as root on WSL: the mode's owner-write bit is read instead)."""
    try:
        writable = os.stat(target).st_mode & stat.S_IWUSR
    except OSError:  # absent (a first write), or unreadable: the write below says what fails
        writable = True
    if not writable:
        raise UsageError(f"cannot write {target}: read-only file - nothing written")


def write_file(target, data):
    """Written whole or not at all: a temp file, then a rename over the old file."""
    refuse_read_only(target)
    try:
        with open(target + ".tmp", "wb") as f:
            f.write(data)
        os.replace(target + ".tmp", target)
    except OSError as ex:
        try:
            os.remove(target + ".tmp")
        except OSError:
            pass
        raise UsageError(f"cannot write {target}: {ex}") from ex


def inside_skill(folder):
    """The skill ships no generated page: its own example is built on a copy."""
    root = os.path.normcase(os.path.realpath(os.path.dirname(HERE)))
    here = os.path.normcase(os.path.realpath(folder))
    return here == root or here.startswith(root + os.sep)


def ok_line(path, stats):
    """The first line of `build` and `read` on a correct file; read by the calling skills (SKILL.md § 3, § 5)."""
    return (f"OK {path}: {stats['questions']} question(s), {stats['decisions']} own decision(s)"
            + (f", {stats['items']} item(s) to validate" if stats["items"] else "")
            + (f", {stats['info']} item(s) shown for information" if stats["info"] else ""))


# (real-use 2026-12-18) jargon in what the owner reads (grammar § 3: no code, file, tool or English term he would not
# say): information lines of `build` and `route`, never a note, never a refusal, the exit code unchanged
JARGON_WORDS = ("api", "json", "html", "css", "sql", "csp", "mcp", "sdk", "cli", "prd", "rls", "jwt", "regex", "commit",
                "merge", "branch", "repo", "repository", "token", "tokens", "endpoint", "backend", "frontend", "webhook",
                "schema", "payload", "parser", "runtime", "hook", "lint", "refactor", "deploy", "middleware",
                "timeout", "fallback", "bug", "patch")
JARGON_EXTS = "(?:md|txt|py|js|mjs|ts|json|html|css|csv|xlsx|docx|pptx|pdf|yml|yaml|ps1|sh|sql)"
JARGON_RES = (  # in this order, each match set aside before the next pattern looks
    re.compile(r"`([^`]+)`"),  # an inline code span: its text
    # a path: from a drive letter, `.\`, `\\` or a word, then a backslash; it ends on a word character (a full stop left out)
    re.compile(r"(?<![\w\\/.:-])(?:[A-Za-z]:|\.{1,2}|\\|[\w.-]*\w)\\[\w.\\-]*\w"),
    re.compile(r"(?<![\w/.-])[\w.-]*(?:/[\w.-]+)*/[\w-][\w.-]*\." + JARGON_EXTS + r"(?![\w])", re.I),  # a path to a file
    re.compile(r"(?<![\w.-])[\w-]+\." + JARGON_EXTS + r"(?![\w])", re.I),  # a file name
    re.compile(r"(?<![\w])[^\W_]+(?:_[^\W_]+)+(?![\w])"),  # a snake_case identifier
    # a camelCase identifier: two lower-case letters or more, a capital, two letters or more (never iPhone, eBay, kWh, mAh)
    re.compile(r"(?<![\w])(?=[a-z])[a-z0-9]*[a-z]{2}[A-Z][A-Za-z]{2}[A-Za-z0-9]*(?![\w])"),
    re.compile(r"(?<![\w])(?:" + "|".join(JARGON_WORDS) + r")(?![\w])", re.I),  # a word of the list, any letter case
)


def jargon_in(text):
    """-> the jargon tokens of one text, in the order they stand, each once."""
    found, rest = [], text
    for pattern in JARGON_RES:
        for m in pattern.finditer(rest):
            found.append((m.start(), m.group(1) if pattern.groups else m.group(0)))
        rest = pattern.sub(lambda m: " " * len(m.group(0)), rest)
    out = []
    for _, token in sorted(found):
        if token not in out:
            out.append(token)
    return out


def jargon_of(doc):
    """(real-use 2026-12-18) -> [(line, id, label, token)]: the jargon in what the owner reads of a checked file: the
    objective (id `objectif`), each question's title, `Clé`, `Aujourd'hui`, `Ce qu'on a vu`, choices and effects, `Enjeu`
    and the reason of `Mon conseil`, each own decision; never an item's file nor another chapter's prose. A word the
    glossary defines (as written, or with a final `s` or `x`) is never reported: the page explains it. Objective first,
    then the questions and the own decisions in id order, each in the order the card shows its fields."""
    tips = tips_of(doc)
    gloss = set(tips["words"]) if tips else set()
    voc = VOCAB[doc.get("lang", "fr")]  # (English words, 2026-12-18) each id and label as the file's language names it

    def defined(token):
        t = " ".join(token.split()).casefold()
        return t in gloss or (t[-1:] in ("s", "x") and t[:-1] in gloss)

    fields = []
    _, line, _ = intro_words(doc)
    if line is not None:
        chapter, inside = [], False
        stop = next((i for i, (kind, _, _) in enumerate(doc["flow"]) if kind in ("question", "item")), len(doc["flow"]))
        for kind, value, section in doc["flow"][:stop]:
            heading = kind == "line" and HEADING_RE.match(value) and value.lstrip().startswith("## ") and not section
            if heading and inside:
                break
            if heading:
                inside = True
            elif inside and kind == "line":
                chapter.append(value)
        fields.append((line, voc.objective, voc.text, " ".join(chapter)))
    for q in sorted(doc["questions"], key=lambda q: number(q["id"])):
        seen = q.get("seen", {})
        fields.append((q["line"], q["id"], voc.title, q["title"]))
        for k in ("cle", "aujourd'hui", "ce qu'on a vu"):
            if k in seen:
                fields.append((seen[k]["line"], q["id"], voc.shown[k], seen[k]["value"]))
        for f in q.get("choices", []):
            fields.append((f["line"], q["id"], f["shown"], f["text"]))
            if f["effect"]:
                fields.append((f["line"], q["id"], f"{voc.effect} {f['letter']}", f["effect"]))
        if "enjeu" in seen:
            fields.append((seen["enjeu"]["line"], q["id"], voc.shown["enjeu"], seen["enjeu"]["value"]))
        if q.get("reason") and "mon conseil" in seen:
            fields.append((seen["mon conseil"]["line"], q["id"], voc.shown["mon conseil"], q["reason"]))
    for d in sorted(doc["decisions"], key=lambda d: number(d["id"])):
        fields.append((d["line"], d["id"], voc.decision, d["text"]))
    out = []
    for line, fid, label, text in fields:
        for token in jargon_in(text):
            if not defined(token) and (fid, label, token) not in [x[1:] for x in out]:
                out.append((line, fid, label, token))
    return out


def jargon_lines(doc):
    """The `jargon <id>: <label> « <token> »` lines `build` and `route` print (information only)."""
    return [f"jargon {fid}: {label} « {token} »" for _, fid, label, token in jargon_of(doc)]


def check(folder):
    """`build`'s whole judgment of the folder, shared with `route` (Pass 67: one checking, never a second parser).
    -> (exit code, lines to print, the checked file, the page's bytes, the path of questions.md, the bytes of a new
    validation.id or None: Pass 80); on exit 1 the file and the bytes are None and the lines are build's refusal; on exit 0
    they are build's lines before `page:`. Writes nothing (`route` shares it). (speed S2 b) A 7th value: the `jargon`,
    `planning Vnn:`, `diagram Vnn:` and `note` lines `route` prints after its first line (build's, in its order; its note on the
    folder's identity left out). (planning) A `planning Vnn:` or `diagram Vnn:` line says what the calling skill's text cannot fix:
    never a note. The script that draws the diagrams (diagram_kit()) is read here, for the page's first one: absent or damaged, exit 1."""
    path, text = read_questions(folder)
    if inside_skill(folder):
        raise UsageError(f"'{folder}' is inside the skill's own folder, where build must write no "
                         f"{PAGE_NAME} - expected a validation folder, or a copy of the example "
                         f"made outside the skill")
    fails, notes, stats = lint(text, os.path.dirname(path))
    drawn = [v for v in stats["doc"]["items"] if v["diagram"]]
    if drawn:
        drawn[0]["kit"], why = diagram_kit()
        if why:
            fails.append((drawn[0]["seen"]["fichier"]["line"],
                          f"{drawn[0]['id']}: « {drawn[0]['file']} » is a diagram, and the file of this skill that draws it, {DIAG_KIT}, "
                          f"{why} - expected it whole beside {os.path.basename(__file__)}: install the skill again"))
    fails = sorted(fails + long_tabs(stats["doc"]) + shared_files(stats["doc"], os.path.dirname(path)))
    notes = sorted(notes + mismatch_notes(stats["doc"]))  # (English words, Task 3) build and route only, never read
    out = [f"FAIL {FILE_NAME}:{line}: {message}" for line, message in fails]
    if not fails:
        out.append(ok_line(path, stats))
        for item, fields in stats["words"]:
            out.append(f"words {item}: " + " | ".join(f"{name} {count}" for name, count in fields))
        out += jargon_lines(stats["doc"])
    at = len(out)  # where the `planning Vnn:` and `diagram Vnn:` lines go, once the page is weighed
    out += [f"note {FILE_NAME}:{line}: {message}" for line, message in notes]
    if fails:
        out.append(f"FAIL: {len(fails)} structure error(s) in {path} - fix each named line, then run "
                   f"build again (grammar: references/grammar.md)")
        return 1, out, None, None, path, None, []
    job, job_data, job_note = job_for(os.path.dirname(path), stats["doc"])

    def written():
        return page(stats["doc"], folder, job).replace("\r\n", "\n").replace("\x00", "").encode("utf-8")  # (D07) no browser keeps a NUL

    # (planning) a page holding a planning's images is weighed without them (the items' own files alone can refuse it), then
    # written again with those that fit
    pictures = plan_images(stats["doc"])
    for _, i in pictures:
        i["out"] = True
    data = written()
    heavy = too_heavy(stats["doc"], len(data))
    if pictures and not heavy:
        fit_images(stats["doc"], len(data))
        data = written()
    out[at:at] = [x for v in stats["doc"]["items"] if v["planning"] or v["diagram"] for x in (v["planning"] or v["diagram"])["info"]]
    info = [x for x in out if x.startswith(("jargon ", "planning ", "diagram ", "note "))]
    if heavy:
        return 1, [f"FAIL {FILE_NAME}:{heavy[0]}: {heavy[1]}"] + out[1:] + [
            f"FAIL: the page of {path} would weigh more than 16 MB - no page written; make its files lighter, or leave an "
            f"item for a later round (grammar: references/grammar.md § 11)"], None, None, path, None, []
    if job_note:  # (Pass 98, T23) past the page bar (a refused page writes nothing); `route` never prints these lines
        out.append(f"note {FILE_NAME}:{stats['doc']['title_line'] or 1}: {job_note}")
    if notes or job_note:
        out.append(f"notes: {len(notes) + bool(job_note)} information line(s) above - none fails the build")
    return 0, out, stats["doc"], data, path, job_data, info


def build(folder):
    """The `build` command. -> (exit code, lines to print). A new identity (Pass 80) is written before the page."""
    code, out, _, data, path, job_data, _ = check(folder)
    if code:
        return code, out
    if job_data is not None:
        write_file(os.path.join(os.path.dirname(path), JOB_NAME), job_data)
    target = os.path.join(os.path.dirname(path), PAGE_NAME)
    write_file(target, data)
    out.append(f"page: {target}")
    return 0, out


def open_page(path):
    """(speed S8) Opens `path` in the computer's own browser: Windows its default app, macOS `open`, else `xdg-open`.
    -> None once started, else the reason in a few words. Waits for nothing."""
    try:
        if sys.platform == "win32":
            os.startfile(path)
        else:
            subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", path],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError as ex:
        return f"the browser could not be started ({ex.strerror or ex})"
    return None


def build_open(folder):
    """(speed S8) `build --open`: `build`, then the page opened only when it printed no `note` and no `jargon` line (each
    one is to fix first; a `planning Vnn:` or `diagram Vnn:` line is not). One line `opened: <path>` or `not opened: <reason>` just before `page:`, which stays last; exit 1:
    nothing opened, no line."""
    code, out = build(folder)
    if code:
        return code, out
    target = out[-1][len("page: "):]
    pending = len([x for x in out if x.startswith(("note ", "jargon "))])
    reason = f"{pending} note or jargon line{'s' if pending > 1 else ''} to fix first" if pending else open_page(target)
    return 0, out[:-1] + [f"opened: {target}" if reason is None else f"not opened: {reason}", out[-1]]


# (chat drawing, 2026-12-23) `build --chat`: the page as code for a chat that draws HTML itself (Claude's drawing tool). The AI
# copies that code into the tool: the page's markup and CHAT_LOADER, the page's frame (its style and script) fetched from the
# public repository at this copy's own version, through jsDelivr (one of the addresses such a drawing may reach). The page
# runs in a frame of its own: the chat's styles would win over the page's.
CHAT_CHARS = 30000  # the AI writes every character of it: past this, about a minute or more; the page goes by its link
CHAT_FROM = "https://cdn.jsdelivr.net/gh/AyS-0908/ai-validation@%s/skills/ai-validation/scripts/page_template.html"
CHAT_VERSION = "version.txt"  # beside this script in a published copy alone (publish/build_public.py writes it): its version
CHAT_VOID = "area base br col embed hr img input link meta source track wbr".split()  # elements with no end tag
CHAT_BLANK_RE = re.compile("[ \t\r\n\f\u00a0\u202f]+")
CHAT_WORDS = {
    "fr": ("Page de validation", "Chargement de la page…", "Réponses de la page :",
           "La page n'a pas pu s'afficher ici. Écrivez « lien » dans le chat : elle s'ouvrira autrement.",
           "Toujours rien une fois la réponse du chat terminée ? Écrivez « lien » dans le chat : la page s'ouvrira autrement."),
    "en": ("Validation page", "Loading the page…", "Answers from the page:",
           "The page could not be shown here. Write “link” in the chat: it will open another way.",
           "Still nothing once the chat has finished answering? Write “link” in the chat: the page will open another way."),
}
# In the drawing: the markup judged by its sum (a word, a tag, an attribute the AI dropped or changed: no page), the frame by
# its hash; the page's channel (window.aivChannel, Pass 70) hands his text to `sendPrompt`, a first line of ours before it: a
# draft already in his message box is glued to that line, never to an answer. `sendPrompt` missing, throwing or refusing: the
# page is told (audit 2026-12-23 S2). The page says when it is painted; loaded and silent, it is taken away (S9).
# @NAMES@: the attributes this page's markup holds; one that is none of them (a browser extension's) is not judged.
CHAT_LOADER = """<script>
(async function () {
  var box = document.getElementById("aiv"), line = document.getElementById("aiv-loading"), W = @WORDS@, cut = "\\n<script>\\n";
  var names = @NAMES@, blank = /[ \\t\\r\\n\\f\\u00a0\\u202f]+/g;
  function words(n) {
    var s = "";
    n.childNodes.forEach(function (c) {
      if (c.nodeType === 3) s += c.data;
      if (c.nodeType !== 1) return;
      var held = Array.from(c.attributes, function (a) { return [a.name.toLowerCase(), a.value.replace(blank, "_")]; });
      s += "<" + [c.localName.toLowerCase()].concat(held.filter(function (a) { return names.includes(a[0]); }).map(function (a) { return a.join("="); }).sort()).join("|") + ">" + words(c) + "</>";
    });
    return s;
  }
  function refuse(why) { line.textContent = W[3]; console.error("ai-validation: " + why); }
  try {
    document.getElementById("aiv-help").remove();
    var h = 2166136261, i, w = (box.dataset.fp + box.dataset.seed + box.dataset.job + box.dataset.lang + words(box)).replace(blank, "");
    for (i = 0; i < w.length; i++) h = Math.imul(h ^ w.charCodeAt(i), 16777619);
    if ((h >>> 0).toString(16).padStart(8, "0") !== box.dataset.sum) throw new Error("the copied page differs from the page built");
    var r = await fetch("@FROM@", { integrity: "@HASH@", signal: AbortSignal.timeout(20000) });
    if (!r.ok) throw new Error("answer " + r.status);
    var t = await r.text(), body = document.createElement("body"), f = document.createElement("iframe");
    ["fp", "seed", "job", "lang"].forEach(function (k) { body.setAttribute("data-" + k, box.dataset[k]); });
    body.innerHTML = box.innerHTML;
    var chan = "(function(){var n=0,w={};addEventListener('message',function(e){var d=e.data;if(e.source===parent&&d&&d.aiv==='said'&&w[d.n])w[d.n](d.ok)});" +
      "window.aivChannel={host:'chat',ready:function(){parent.postMessage({aiv:'ready'},'*')}," +
      "send:function(t){return new Promise(function(y,x){w[++n]=function(ok){ok?y():x()};parent.postMessage({aiv:'send',text:t,n:n},'*')})}}})();" +
      "new ResizeObserver(function(){parent.postMessage({aiv:'size',h:Math.ceil(document.querySelector('.page').getBoundingClientRect().height)},'*')}).observe(document.querySelector('.page'));";
    f.title = W[0];
    f.allow = "clipboard-write";
    f.style.cssText = "display:block;width:100%;height:600px;border:0;border-radius:12px";
    addEventListener("message", function (e) {
      var d = e.data;
      if (e.source !== f.contentWindow || !d) return;
      if (d.aiv === "size") f.style.height = d.h + "px";
      if (d.aiv === "ready") line.remove();
      function said(ok) { f.contentWindow.postMessage({ aiv: "said", n: d.n, ok: ok }, "*"); }
      if (d.aiv === "send") Promise.race([new Promise(function (r) { r(sendPrompt(W[2] + "\\n" + d.text)); }), new Promise(function (r) { setTimeout(r, 3000); })]).then(function () { said(true); }, function () { said(false); });
    });
    f.onload = function () { setTimeout(function () { if (line.isConnected) { f.remove(); refuse("the page did not start"); } }, 2000); };
    f.srcdoc = t.slice(0, t.indexOf("<body data-fp")).replace("__LANG__", box.dataset.lang).replace("__TITLE__", W[0]) +
      body.outerHTML.replace("</body>", "") + "<script>" + chan + "</" + "script>" + t.slice(t.indexOf(cut));
    box.replaceWith(f);
  } catch (e) { refuse(e.message); }
})();
</script>"""


class ChatWords(html.parser.HTMLParser):
    """A page's markup as CHAT_LOADER's words() reads it: its texts, each element's tag name and attributes (sorted), its
    end. names: every attribute name met."""
    def __init__(self):
        super().__init__()
        self.said, self.names = [], set()

    def handle_data(self, data):
        self.said.append(data)

    def handle_starttag(self, tag, attrs):
        self.names.update(k for k, v in attrs)
        self.said.append("<" + "|".join([tag] + sorted(k + "=" + CHAT_BLANK_RE.sub("_", v or "") for k, v in attrs)) + ">")
        if tag in CHAT_VOID:
            self.said.append("</>")

    def handle_endtag(self, tag):
        if tag not in CHAT_VOID:
            self.said.append("</>")


def chat_text(markup):
    """-> (the text the sum is taken on, the sorted names of the markup's attributes)."""
    p = ChatWords()
    p.feed(markup)
    p.close()
    return CHAT_BLANK_RE.sub("", "".join(p.said)), sorted(p.names)


def chat_sum(text):
    """FNV-1a, 32 bits, over the text's UTF-16 units (JavaScript's charCodeAt). -> 8 hex digits."""
    h, units = 2166136261, text.encode("utf-16-le")
    for i in range(0, len(units), 2):
        h = ((h ^ (units[i] | units[i + 1] << 8)) * 16777619) & 0xffffffff
    return "%08x" % h


def chat_from():
    """-> the public address of this copy's page frame, or None: only a published copy holds its version (CHAT_VERSION)."""
    try:
        with open(os.path.join(HERE, CHAT_VERSION), encoding="utf-8") as f:
            version = f.read().strip()
    except (OSError, ValueError):
        return None
    return CHAT_FROM % version if re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version) else None


def chat_page(page_html, source):
    """-> the drawing's code, from the text of a built page.html and its frame's address."""
    attrs, markup = re.search(r"<body( data-fp=[^>]*)>\n(.*?)\n<script>\n", page_html, re.S).groups()
    markup = re.sub(r"<!--.*?-->\n?|<noscript>.*?</noscript>\n?", "", markup, flags=re.S)  # the frame's own: his texts are escaped
    said = CHAT_WORDS[re.search(r' data-lang="(\w+)"', attrs).group(1)]
    with open(TEMPLATE, "rb") as f:  # hashed as the public repository holds it: LF
        digest = base64.b64encode(hashlib.sha384(f.read().replace(b"\r\n", b"\n")).digest()).decode("ascii")
    identity = "".join(re.findall(r' data-(?:fp|seed|job|lang)="([^"]*)"', attrs))
    text, names = chat_text(markup)
    loader = (CHAT_LOADER.replace("@NAMES@", json.dumps(names)).replace("@WORDS@", json.dumps(said[:4], ensure_ascii=False))
              .replace("@FROM@", source).replace("@HASH@", "sha384-" + digest))
    return (f'<h2 class="sr-only">{said[0]}</h2>\n<p id="aiv-loading">{said[1]}</p>\n<p id="aiv-help">{said[4]}</p>\n'
            f'<div id="aiv"{attrs} data-sum="{chat_sum(identity + text)}" hidden>\n{markup}\n</div>\n{loader}\n')


def build_chat(folder):
    """`build --chat`: `build`, then page.chat.html written beside the page when a chat can draw it. One line `chat: <path>` or
    `not for the chat: <reason>` just before `page:`, which stays last; exit 1: no line, nothing
    touched. Else an earlier one never stays."""
    code, out = build(folder)
    if code:
        return code, out
    target = os.path.join(os.path.dirname(out[-1][len("page: "):]), CHAT_NAME)
    if os.path.isfile(target):
        os.remove(target)
    with open(out[-1][len("page: "):], encoding="utf-8") as f:
        page_html = f.read()
    pending, source, why = len([x for x in out if x.startswith(("note ", "jargon "))]), chat_from(), None
    markup = page_html[page_html.index("<body data-fp"):page_html.index("\n<script>\n")]
    if '<div data-dg="' in markup:  # first: no note put right would bring it to the chat
        why = "a diagram"
    elif pending:
        why = f"{pending} note or jargon line{'s' if pending > 1 else ''} to fix first"
    elif not source:
        why = "this copy of the skill is not a published one"
    elif re.search(r'<(?:img|video|audio|source|iframe)\b[^>]*(?:="data:| srcdoc=")', markup):
        why = "the page holds an image, a sound, a video or a web page"
    else:
        text = chat_page(page_html, source)
        if len(text) > CHAT_CHARS:
            why = f"the page is too long ({len(text)} characters, at most {CHAT_CHARS})"
        else:
            write_file(target, text.encode("utf-8"))
    return 0, out[:-1] + [f"not for the chat: {why}" if why else f"chat: {target}", out[-1]]


def criteria():
    """(Pass 67) The owner's page-or-chat values, read from CRITERIA beside this script (never the working
    directory) -> {key: whole number >= 1}. Anything else is a usage error naming the file and the key."""
    try:
        with open(CRITERIA, "rb") as f:
            values = json.loads(f.read().decode("utf-8-sig"))
    except OSError as ex:
        raise UsageError(f"cannot read the criteria file {CRITERIA}: {ex.strerror} - expected {CRITERIA_TEXT}") from ex
    except ValueError as ex:  # not UTF-8, or not JSON
        raise UsageError(f"the criteria file {CRITERIA} is not JSON ({ex}) - expected {CRITERIA_TEXT}") from ex
    if not isinstance(values, dict):
        raise UsageError(f"the criteria file {CRITERIA} is not one JSON object - expected {CRITERIA_TEXT}")
    for k in values:
        if k not in CRITERIA_KEYS:
            raise UsageError(f"the criteria file {CRITERIA}: key `{k}` is not a criterion - expected only "
                             f"{', '.join(CRITERIA_KEYS)} ({CRITERIA_TEXT})")
    for k in CRITERIA_KEYS:
        if k not in values:
            raise UsageError(f"the criteria file {CRITERIA}: key `{k}` is missing - expected {CRITERIA_TEXT}")
        v = values[k]
        if type(v) is not int or v < 1:  # a JSON true is a bool, never 1; 5.0 and "5" are refused as written
            raise UsageError(f"the criteria file {CRITERIA}: key `{k}` holds {json.dumps(v, ensure_ascii=False)} - "
                             f"expected a whole number, 1 or more ({CRITERIA_TEXT})")
    return values


def to_answer(doc):
    """(Pass 75, 76) The questions still to answer, in id order: `Votre décision` empty, or holding no answer the page writes
    (build's note: the page shows it open), or left at `pas clair` (D09); a question whose `Dépend de Qnn=X` names a question decided otherwise cannot
    apply (`read` takes its `sans objet`): left out. `route` counts them."""
    moot = moot_ids(doc)
    return sorted((q for q in doc["questions"] if not settled(q["seed"]) and q["id"] not in moot), key=lambda q: number(q["id"]))


def settled(seed):
    """(D09) Whether a question's written answer (answer_of()) decides it: any but `pas clair`."""
    return bool(seed) and seed[0] != "flou"


def moot_ids(doc):
    """The questions that cannot apply: their `Dépend de Qnn=X` names a question decided otherwise."""
    seed = {q["id"]: q["seed"] for q in doc["questions"]}
    return {q["id"] for q in doc["questions"]
            if q["depends"] and settled(seed[q["depends"][0]]) and not dep_met(q["depends"], *seed[q["depends"][0]][:2])}


CHAT_ITEM_WORDS = 500  # (O34) about one page: a text he has no kept copy of, past this, is shown on the page, never in the chat
PAGE_HEAD_RE = re.compile(r'^<body data-fp="([0-9a-f]{16})" data-seed="([0-9a-f]{16}|)" data-job="([0-9a-f]{16})"', re.M)
PAGE_ITEM_RE = re.compile(r'^<section class="v" id="v-(V[0-9]+)" data-item="\1" data-vfp="[0-9a-f]{16}"', re.M)


def page_there(base, doc):
    """(O34) The page standing in the folder, when it is this validation's -> (its fp, its seed, the ids of its items), else None."""
    job = job_of(base)
    try:
        with open(os.path.join(base, PAGE_NAME), encoding="utf-8") as f:
            built = f.read()
    except (OSError, UnicodeDecodeError):
        return None
    head = PAGE_HEAD_RE.search(built)
    if not job or not head or head.group(3) != job[0] or job[1] != (doc["title"] or ""):
        return None
    return head.group(1), head.group(2), set(PAGE_ITEM_RE.findall(built))


def answered_before(doc):
    """(O34) Whether the file holds something he said: `VALIDÉ`, the line of his typed words, an `Empreinte`, an earlier answer, or an
    answer `read` wrote (the register row of a question it has not read yet still says `pending`)."""
    return bool(doc["stamp"] or doc["typed"] or any(ITEM_MARK in v["seen"] for v in doc["items"])
                or any(q["prev"] or q["seed"] and doc["rulings"].get(q["id"], "").casefold() != "pending" for q in doc["questions"]))


def last_read(v):
    """(O34) The copy of a text as he last read it, or None: none was kept, or he gave no verdict on it then."""
    return v.get("was") if v["verdict"] else None


def correction_of(doc, base=None):
    """(O22; O34, owner 2026-12-29) What is left to do after his answers, and where. -> {"is": the chat (`route` says CONFIRM), "chat":
    `confirm` can show it, "elements": [{"id": "Vnn", "asked": bool}], "page": [the reasons it is not the chat], "skip": ["Vnn"]}. Per
    item, in id order: approved on this very version (approved()) -> `skip`, not shown again. A page for: an item looked at only, a
    planning, a diagram, an image, video, sound or web page; a text with no verdict that the page built in `base` does not hold; a long
    one (CHAT_ITEM_WORDS) with no copy of what he read. Any other text is an element, `asked` False when he had approved an earlier
    version (« ⚠️ non demandé »). Never how many questions nor which choices: criteria() judges a first round only (route()).
    Two reasons stop `route`, never `confirm`: « à corriger » on this very version (correct it first), and no answer yet, his page
    there (he prefers the chat to a click)."""
    voc, there = VOCAB[doc.get("lang", "fr")], page_there(base, doc) if base else None
    elements, reasons, soft, skip = [], [], 0, []
    for v in sorted(doc["items"], key=lambda v: number(v["id"])):
        vid = v["id"]
        said = voc.verdict_re.match(unicodedata.normalize("NFC", v["verdict"])) if v["verdict"] else None
        mark = v["seen"].get(ITEM_MARK)
        mark = mark["value"].strip().strip("`").strip() if mark else ""
        words = len((v["text"] or "").split())
        if approved(v):
            skip.append(vid)
        elif v["info"]:
            reasons.append(f"{vid}: shown for information")
        elif v["planning"]:
            reasons.append(f"{vid}: a planning")
        elif v["diagram"]:
            reasons.append(f"{vid}: a diagram")
        elif v["text"] is None:
            reasons.append(f"{vid}: an image, video, sound or web page")
        elif not said and (not there or vid not in there[2]):
            reasons.append(f"{vid}: a document he never read")
        elif last_read(v) is None and words > CHAT_ITEM_WORDS:
            reasons.append(f"{vid}: {words} words, and no copy of what he read of it (in the chat up to {CHAT_ITEM_WORDS})")
        else:
            elements.append({"id": vid, "asked": not v.get("stale")})
            if said and mark == v["fp"]:
                reasons.append(f"{vid}: not corrected since « {voc.fix} »")
                soft += 1
    if not answered_before(doc):
        reasons.append("no earlier reading (a first round)")
        soft += bool(there)
    return {"is": not reasons, "chat": len(reasons) == soft, "elements": elements, "page": reasons, "skip": skip}


# (O22, owner 2026-12-19, his words Q6 A) a correction round confirmed in the chat: the message `confirm` prints, in the
# file's language (O21: the English twin), and the placeholders of the answers.txt skeleton (`<…>`: read refuses one left in)
CHAT_WORD = "chat-id"
CHAT_TEXT = {
    "fr": {"opening": "✏️ J'ai appliqué vos corrections. Répondez par élément : 1 oui, 2 non : <ce qui ne va pas>.",
           "to_read": "À valider. Répondez par élément : 1 oui, 2 non : <ce qui ne va pas>.", "same": "(texte inchangé depuis votre lecture)",
           "decided": "Vos décisions, telles que je les ai notées :",
           "not_asked": "⚠️ non demandé", "removed": "(supprimé : {})", "title_only": "(texte inchangé, titre modifié)",
           "answer": "<sa réponse>", "verdict": "<bon pour moi | à corriger — ce qui ne va pas>"},
    "en": {"opening": "✏️ I applied your corrections. Reply per element: 1 yes, 2 no: <what is wrong>.",
           "to_read": "To validate. Reply per element: 1 yes, 2 no: <what is wrong>.", "same": "(text unchanged since you read it)",
           "decided": "Your decisions, as I recorded them:",
           "not_asked": "⚠️ not requested", "removed": "(removed: {})", "title_only": "(text unchanged, title changed)",
           "answer": "<his answer>", "verdict": "<approved | to fix — what is wrong>"},
}
CHAT_NOTE = "note: show the message as written; his yes in the chat is recorded with the same VALIDÉ line as « Valider »"
PEN, GAP = "✏️", "[…]"
SENTENCE_RE = re.compile(r"(?<=[.!?…])\s+")
LIST_LINE_RE = re.compile(r"^(\s*(?:[-*+]|[0-9]+[.)])\s+)(.*)$")
ROW_LINE_RE = re.compile(r"^\s*\|")


def chat_blocks(text):
    """(O22, M3 A) A text item's raw Markdown as the chat shows it -> [[run, kind, lines]]: runs of lines split on blank
    lines; in a run, each heading line, table row and list line is a block of its own (kind `heading`, `row`, `list`),
    the other lines one paragraph block (`para`)."""
    blocks, run, para = [], 0, None
    for line in text.split("\n"):
        if not line.strip():
            run, para = run + 1, None
            continue
        kind = ("heading" if HEADING_RE.match(line) else "row" if ROW_LINE_RE.match(line)
                else "list" if LIST_LINE_RE.match(line) else "para")
        if kind == "para" and para is not None:
            para[2].append(line)
            continue
        blocks.append([run, kind, [line]])
        para = blocks[-1] if kind == "para" else None
    return blocks


def folded(s):
    return " ".join(s.split())


def block_text(b):
    return folded(" ".join(b[2]))


def block_parts(b):
    """-> (the head written before the sentences, the sentences): a list line's marker; a heading's or a row's text whole."""
    if b[1] == "heading":
        return "", [HEADING_RE.match(b[2][0]).group(1)]
    if b[1] == "row":
        return "", [block_text(b)]
    head, body = "", block_text(b)
    if b[1] == "list":
        m = LIST_LINE_RE.match(b[2][0])
        head, body = m.group(1).strip() + " ", folded(m.group(2) + " " + " ".join(b[2][1:]))
    return head, [s for s in SENTENCE_RE.split(body) if s]


def marked(s):
    """A changed passage as the owner's approved sample writes it (Q6 A): in bold, the pen inside the bold."""
    s = s.replace("**", "").strip()
    return f"**{PEN} {s}**" if s else ""


def rewritten(was, now, lang):
    """(final review M2) One sentence rewritten -> as the chat shows it: its words now, each changed run of words marked and
    followed by the words it replaced, `(supprimé : …)` (`Les offres sont gardées **✏️ 90** (supprimé : 30) jours.`); a
    sentence rewritten for the most part, or in its punctuation or emphasis alone: marked whole, then its old wording whole,
    its bold kept. A word that only gained or lost its punctuation pairs with its old self, and is shown changed with the
    run it touches (Codex F4: `9 **✏️ heures, au 12 rue des Lilas.** (supprimé : heures.)`)."""
    a, b = was.replace("**", "").split(), now.replace("**", "").split()
    sm = difflib.SequenceMatcher(None, [w.strip(".,;:!?…") or w for w in a], [w.strip(".,;:!?…") or w for w in b],
                                 autojunk=False)  # a word that only lost or gained its punctuation is the same word
    gone = CHAT_TEXT[lang]["removed"]
    if sm.ratio() < 0.5 or (sm.ratio() == 1.0 and folded(was) != folded(now)):  # (re-check D1) its punctuation alone
        return marked(now) + " " + gone.format(folded(was))
    ops = []  # equal runs cut where a word differs in its punctuation; adjacent changes merged into one
    for t, a1, a2, b1, b2 in sm.get_opcodes():
        steps = [("equal" if a[a1 + k] == b[b1 + k] else "replace", a1 + k, a1 + k + 1, b1 + k, b1 + k + 1)
                 for k in range(a2 - a1)] if t == "equal" else [(t, a1, a2, b1, b2)]
        for s in steps:
            if ops and s[0] != "equal" and ops[-1][0] != "equal":
                ops[-1] = ("replace", ops[-1][1], s[2], ops[-1][3], s[4])
            elif ops and s[0] == "equal" and ops[-1][0] == "equal":
                ops[-1] = ("equal", ops[-1][1], s[2], ops[-1][3], s[4])
            else:
                ops.append(s)
    out = []
    for t, a1, a2, b1, b2 in ops:
        if t == "equal":
            out += b[b1:b2]
            continue
        if b2 > b1:
            out.append(marked(" ".join(b[b1:b2])))
        if a2 > a1:
            out.append(gone.format(" ".join(a[a1:a2]).replace("**", "")))
    return " ".join(out)


def shown_block(b, shown=None):
    """One block as the chat shows it: its head (a list line's marker; a heading shown without its `#`), then its sentences
    as rendered (`shown`), or, None, the block marked whole (an inserted block: one passage)."""
    if b[1] == "row" and shown is None:
        cells = [c.strip() for c in block_text(b).strip().strip("|").split("|")]
        return "| " + " | ".join(marked(c) for c in cells) + " |"
    head, sentences = block_parts(b)
    if b[1] == "heading":
        head = ""
    return head + (marked(" ".join(sentences)) if shown is None else " ".join(s for s in shown if s))


def gone_line(passage, lang):
    """A removed passage on its own line, whole (final review S1: nothing approved unread)."""
    return CHAT_TEXT[lang]["removed"].format(folded(passage).replace("**", ""))


def chat_diff(was, now, lang="fr", whole=False):
    """(O22, M3 A, Q1 A; final review M1-M2, S1-S3) A text item against the copy `read` kept at his last reading -> the lines
    the chat shows. Blocks compared by their text; in a replaced group, sentences paired in order: a sentence rewritten
    shows its changed words marked and the words they replaced (rewritten()), a new one marked whole, one gone with
    nothing in its place on a line `(supprimé : <passage>)` / `(removed: <passage>)` after the group, whole. An inserted
    block marked whole; a removed block on such a line. A changed list line or table row comes with every line of its
    list or table and its lead-in (the lines around it, unmarked). Units apart by a blank line (the lines of one run
    together), non-adjacent ones by a line `[…]`. No block moved: one line `(texte inchangé, titre modifié)`. `whole`
    (« the whole text on his request »): every block, the unchanged ones as written, no `[…]`."""
    old, new = chat_blocks(was or ""), chat_blocks(now or "")
    units, moved, gone_runs = [], False, set()  # [start, end, run or None, lines]: the new blocks start..end it covers (a removal: end == start)
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, [block_text(b) for b in old], [block_text(b) for b in new],
                                                        autojunk=False).get_opcodes():
        moved = moved or tag != "equal"
        if tag == "equal":
            if whole:
                units += [[j, j + 1, new[j][0], list(new[j][2])] for j in range(j1, j2)]
            continue
        if tag != "replace":
            units += [[j, j + 1, new[j][0], [shown_block(new[j])]] for j in range(j1, j2)]
            units += [[j2, j2, None, [gone_line(" ".join(b[2]), lang)]] for b in old[i1:i2]]
            # (re-check S2) a removed list line or table row: the list or table it left, shown around the removal
            kinds = {b[1] for b in old[i1:i2]} & {"list", "row"}
            gone_runs |= {new[j][0] for j in (j1 - 1, j2) if 0 <= j < len(new) and new[j][1] in kinds}
            continue
        was_s = [s for b in old[i1:i2] for s in block_parts(b)[1]]
        now_s = [(j, s) for j in range(j1, j2) for s in block_parts(new[j])[1]]
        shown, gone = {j: [] for j in range(j1, j2)}, []
        for t2, a1, a2, b1, b2 in difflib.SequenceMatcher(None, [folded(s) for s in was_s], [folded(s) for _, s in now_s],
                                                          autojunk=False).get_opcodes():
            if t2 == "equal":
                for j, s in now_s[b1:b2]:
                    shown[j].append(s)
            elif t2 == "replace" and a2 - a1 == b2 - b1:
                for o, (j, s) in zip(was_s[a1:a2], now_s[b1:b2]):
                    shown[j].append(rewritten(o, s, lang))
            else:  # sentences paired in order with the old one they most resemble (half their words or more)
                left = list(range(a1, a2))
                for j, s in now_s[b1:b2]:
                    near = max(left, default=None, key=lambda a: difflib.SequenceMatcher(None, was_s[a].split(), s.split(),
                                                                                         autojunk=False).ratio())
                    if near is not None and difflib.SequenceMatcher(None, was_s[near].split(), s.split(),
                                                                    autojunk=False).ratio() >= 0.5:
                        gone += [was_s[a] for a in left if a < near]
                        left = [a for a in left if a > near]
                        shown[j].append(rewritten(was_s[near], s, lang))
                    else:
                        shown[j].append(marked(s))
                gone += [was_s[a] for a in left]
        if not gone and all(s == x for j in range(j1, j2) for s, x in zip(shown[j], block_parts(new[j])[1])):
            # (Codex F3) its words the same, its structure changed (a heading's level, a paragraph split, list numbers):
            # each new block marked whole as written, the old lines on a removed line
            units += [[j, j + 1, new[j][0], [marked(folded(" ".join(new[j][2])))]] for j in range(j1, j2)]
            units += [[j2, j2, None, [gone_line(" ".join(" ".join(b[2]) for b in old[i1:i2]), lang)]]]
            continue
        units += [[j, j + 1, new[j][0], [shown_block(new[j], shown[j])]] for j in range(j1, j2)]
        units += [[j2, j2, None, [gone_line(s, lang)]] for s in gone]
    # (S2) a changed list line or table row: the other lines of its run (its list or table, its lead-in), unmarked
    covered = {u[0] for u in units if u[1] > u[0]}
    runs = {new[u[0]][0] for u in units if u[1] > u[0] and new[u[0]][1] in ("list", "row")} | gone_runs
    lead = {min(j for j, b in enumerate(new) if b[0] == r) - 1 for r in runs}  # the line that leads into the list or table
    units += [[j, j + 1, b[0], list(b[2])] for j, b in enumerate(new)
              if (b[0] in runs or (j in lead and b[1] in ("para", "heading"))) and j not in covered]
    units.sort(key=lambda u: (u[0], u[1] > u[0]))
    out, last = ([CHAT_TEXT[lang]["title_only"]] + ([""] if units else []), None) if not moved else ([], None)
    for u in units:
        if last is not None:
            if not whole and u[0] != last[1]:
                out += ["", GAP, ""]
            elif not (u[2] is not None and u[2] == last[2] and last[1] > last[0] and u[1] > u[0]):
                out.append("")
        out += u[3]
        last = u
    return out


def chat_line(doc, job):
    """(O22, M4 A) The last line of a chat confirmation's answers.txt: the `page-id` fields of the page `build` would write
    now (its fp, its seed, its job, each item's own fingerprint in id order), under the word `chat-id`."""
    i = identity(doc)
    return (f"{CHAT_WORD} fp={i['fp']} seed={i['seed'] or '-'}" + (f" job={job}" if job else "")
            + "".join(f" {k}={v}" for k, v in sorted(i["v"].items(), key=lambda kv: number(kv[0]))))


def confirm_line(doc, c):
    """(O22) The one line `route` and `confirm` print for the round left to the chat; (O34) the irreversible choices still to answer named."""
    ids, todo = [e["id"] for e in c["elements"]], to_answer(doc)
    marked = [f"{q['id']} {f['letter']}" for q in todo for f in q["choices"] if f["irreversible"]]
    return (f"CONFIRM: {len(ids)} changed item(s) to confirm in the chat" + (f" ({', '.join(ids)})" if ids else "")
            + f", {len(todo)} question(s) to answer" + (f" ({', '.join(q['id'] for q in todo)})" if todo else "")
            + (f", {len(marked)} {VOCAB[doc['lang']].irreversible_word} choice(s): {', '.join(marked)}" if marked else ""))


def text_shown(v, lang):
    """(O34) A text item as the chat shows it: its changes since the copy of what he read (chat_diff()); whole, with no such copy; one
    line when nothing changed since."""
    if last_read(v) is None:
        return v["text"].strip("\n").split("\n")
    mark = v["seen"].get(ITEM_MARK)
    same = v["was"] == v["text"] and (not mark or mark["value"].strip().strip("`").strip() == v["fp"])
    return [CHAT_TEXT[lang]["same"]] if same else chat_diff(v["was"], v["text"], lang)


def decided_lines(doc, labels):
    """(O34, D6) One line per decided question, in id order: its label, its title, his answer with the chosen text as it reads NOW (each
    one's, for several), the irreversible tag, his own words. None for a question that cannot apply or is still to answer."""
    lang, moot, out = doc.get("lang", "fr"), moot_ids(doc), []
    voc = VOCAB[lang]
    for q in sorted(doc["questions"], key=lambda q: number(q["id"])):
        if q["id"] in moot or not settled(q["seed"]) or q["seed"][0] == "moot":
            continue
        kind, letters, words = q["seed"]
        texts = {f["letter"]: f["text"] + (f" ({voc.irreversible_word})" if f["irreversible"] else "") for f in q["choices"]}
        said = voc.other if kind == "autre" else " ; ".join(
            f"{x}{f' ({voc.default})' if kind == 'default' else ''} — {texts[x]}" for x in letters.split(", "))
        out.append(f"- {labels[q['id']]} {q['title']}{voc.colon}{said}" + (f" — « {words} »" if words else ""))
    return out


def confirm(folder, whole=None):
    """(O22; O34) The `confirm` command: build's checking of the folder, then correction_of(). -> (exit code, lines to print);
    writes nothing. Exit 0: the CONFIRM line, `--- message ---` and the message he reads (the opening, then each item to
    approve numbered `<n>. <label> <title>`, « ⚠️ non demandé » when he had approved it, and text_shown(); then his decisions as
    recorded: decided_lines()), `--- answers.txt ---` and the skeleton the AI fills from his reply (questions, items, unticked own decisions
    as the page's copied text writes them; `<…>` where his answer goes), the `chat-id` line last; CHAT_NOTE is the
    second line, outside both blocks. The message ends on the own decisions still ticked (`Ce que je décide seul :`, one
    `- Dnn — <text>` line each), the list he may untick (final review M3). `whole`
    (Vnn): that item's title line and its whole text, its changes marked (Q1 A). Exit 1: the page is needed (§ 4), or
    `whole` names no item of the message."""
    code, out, doc, _, path, _, _ = check(folder)
    if code:
        return code, out
    c, lang = correction_of(doc, os.path.dirname(path)), doc.get("lang", "fr")
    if not c["chat"]:
        return 1, [f"FAIL: the chat cannot show this round - {'; '.join(c['page'])} - build the page (§ 4)"]
    t, labels, voc = CHAT_TEXT[lang], card_labels(doc), VOCAB[lang]
    items = {v["id"]: v for v in doc["items"]}
    heads = {e["id"]: f"{n}. {labels[e['id']]} {items[e['id']]['title']}" + ("" if e["asked"] else f" — {t['not_asked']}")
             for n, e in enumerate(c["elements"], 1)}
    if whole is not None:
        wid = whole.strip().upper()
        if wid not in heads:
            return 1, [f"FAIL: {wid} is no changed item of this round - expected one of {', '.join(heads) or '(none)'}"]
        v = items[wid]
        return 0, [heads[wid], ""] + (chat_diff(v["was"], v["text"], lang, whole=True) if last_read(v) is not None and v["was"] != v["text"]
                                      else v["text"].strip("\n").split("\n"))
    shown = {vid: text_shown(items[vid], lang) for vid in heads}
    changed = any(last_read(items[vid]) is not None and shown[vid] != [t["same"]] for vid in heads)
    message = [t["opening" if changed else "to_read"]] if heads else []
    for vid in heads:
        message += ["", heads[vid], ""] + shown[vid]
    decided = decided_lines(doc, labels)
    message += ([""] if message and decided else []) + ([t["decided"]] + decided if decided else [])
    # (final review M3) the own decisions still ticked, as the `CHAT:` route shows them: one list he may untick
    own = [f"- {d['id']} — {d['text'].strip()}" for d in doc["decisions"]
           if not (d["answer"] is not None and voc.off_re.match(d["answer"]))]
    message += ([""] if message and own else []) + ([voc.own_title + (" :" if lang == "fr" else ":")] + own if own else [])
    todo = {q["id"] for q in to_answer(doc)}
    skeleton = []
    for q in sorted(doc["questions"], key=lambda q: number(q["id"])):
        decided = q["seen"]["votre decision"]["value"]
        if q["seed"] and q["id"] not in todo:
            skeleton.append(f"{q['id']} : {decided}")
        elif q["id"] in todo:
            skeleton.append(f"{q['id']} : {t['answer']}")
        else:  # its `Dépend de` names a question decided otherwise: `sans objet`, as the page copies it
            skeleton.append(f"{q['id']} : {voc.moot} ({q['depends'][0]} ≠ {q['depends'][1]})")
    for v in sorted(doc["items"], key=lambda v: number(v["id"])):
        skeleton.append(f"{v['id']} : " + (unicodedata.normalize("NFC", v["verdict"]) if v["id"] in c["skip"] else t["verdict"]))
    skeleton += [f"{d['id']} : {d['answer']}" for d in doc["decisions"] if d["answer"] is not None and voc.off_re.match(d["answer"])]
    job = (job_of(os.path.dirname(path)) or (None,))[0]
    return 0, ([confirm_line(doc, c), CHAT_NOTE, "--- message ---"] + message + ["--- answers.txt ---"] + skeleton
               + [chat_line(doc, job)])


def route(folder):
    """The `route` command (Pass 67): build's checking of the folder, then the owner's criteria. -> (exit code, lines to
    print); exit 0 = one line, `PAGE: ...` or `CHAT: ...`. Writes nothing. A question still to answer = as the page reads
    it: its `Votre décision` empty, or holding no answer the page writes (build's note: the page shows it open). (Pass 75,
    audit 10 B-F3) A question whose `Dépend de Qnn=X` names a question decided otherwise cannot apply (`read` takes its
    `sans objet`): counted neither as a question nor for its `irréversible` choices; Qnn still to answer, or decided X: counted.
    A diagram he has not approved: always the page, `Vnn: a diagram` among the reasons, whatever the criteria hold.
    (O34) Once he answered (answered_before()): `CONFIRM: ...`, the follow-up in the chat, or `PAGE: ...` with correction_of()'s reasons."""
    bar = criteria()
    code, out, doc, _, path, _, info = check(folder)
    if code:
        return code, out
    # (O22, O34) once he answered, the chat (`confirm`), its one line, or the page for what the chat cannot show; never the criteria
    c = correction_of(doc, os.path.dirname(path))
    if answered_before(doc):
        wait = " - correct it, then run `route` again (already corrected, or he wants it as it is: `confirm`)" if c["chat"] else ""
        return 0, [confirm_line(doc, c) if c["is"] else "PAGE: " + "; ".join(c["page"]) + wait] + info
    todo = to_answer(doc)
    marked = [f"{q['id']} {f['letter']}" for q in todo for f in q["choices"] if f["irreversible"]]
    judged = [v for v in doc["items"] if not v["info"]]  # (planning) an item looked at only always gets the page, by its own reason
    shown = len(judged)
    counts = {"questions": len(todo), "items": shown, "irreversible": len(marked)}
    said = {"questions": f"{len(todo)} question(s) to answer",
            "items": f"{shown} item(s) to validate",
            "irreversible": f"{len(marked)} choice(s) tagged {VOCAB[doc['lang']].irreversible_word}: {', '.join(marked)}"}
    met = [f"{said[k]} (a page from {bar[k]})" for k in CRITERIA_KEYS if counts[k] >= bar[k]]
    # a diagram he has not approved: its own reason, correction_of()'s, whatever the criteria (the chat cannot show one)
    met += [f"{v['id']}: a diagram" for v in judged if v["diagram"] and v["id"] not in c["skip"]]
    if len(judged) < len(doc["items"]):
        met.append(f"{len(doc['items']) - len(judged)} item(s) shown for information (always a page)")
    # (speed S2 b) build's jargon and note lines (the mismatch note among them), in build's order
    if met:
        return 0, ["PAGE: " + "; ".join(met)] + info
    ids = f" ({', '.join(q['id'] for q in todo)})" if todo else ""
    return 0, [f"CHAT: {len(todo)} question(s) to answer{ids}, "
               + (said["items"] if doc["items"] else "no item") + ", "
               + (f"{len(marked)} irreversible choice(s): {', '.join(marked)}" if marked else "no irreversible choice")
               ] + info


def too_heavy(doc, weight):
    """The page bar (grammar § 11, Pass 17): a page of more than PAGE_BYTES bytes (UTF-8, as written) is refused before it
    is written. -> None, or (the line, the refusal): the `Fichier` line of the item at which the page goes over, in file
    order (the page without its images, videos, sounds and web pages, then each one's share added in turn: an image's, a
    video's or a sound's base64, a web page's escaped text), naming every image, video, sound and web page with its size
    (Pass 18: a web page counts; Pass 23: a sound; Pass 17 T3-2: the advice is a lighter file or a later round, as a stage
    keeps one folder, SKILL.md § 1). The script that draws the diagrams counts too, in the share of the item that carries it, and is
    named apart: no calling skill can make it lighter."""
    if weight <= PAGE_BYTES:
        return None
    media = [v for v in doc["items"] if v["image"] or v["video"] or v["sound"] or v["page"] or v.get("kit")]
    sizes = [len(v["kit"].encode("utf-8") if v.get("kit") else (v["image"] or v["video"] or v["sound"] or v["page"])[1]) for v in media]
    editor = "".join(f"beside the diagram editor ({n:,} bytes, the same on every page), " for v, n in zip(media, sizes) if v.get("kit"))
    # base64: 4 characters per 3 bytes, the last group padded; a web page: its escaped text in the frame's srcdoc, as UTF-8
    shares = [n if v.get("kit") else len(srcdoc(v).encode("utf-8")) if v["page"] else 4 * ((n + 2) // 3) for v, n in zip(media, sizes)]
    total = weight - sum(shares)
    at = None
    for v, share in zip(media, shares):
        total += share
        if total > PAGE_BYTES:
            at = v
            break
    line = at["seen"]["fichier"]["line"] if at else (doc["title_line"] or 1)
    files = ", ".join(f"{v['file']} ({n:,} bytes)" for v, n in zip(media, sizes) if not v.get("kit"))
    cut = f": {'make these files lighter, or ' if files else ''}leave {at['id']} and the items after it for a later round" if at else ""
    return line, (f"the page would weigh {weight:,} bytes - expected at most 16 MB ({PAGE_BYTES:,} bytes, the limit of a "
                  f"Claude artifact page); {editor}it carries {files or 'no image, video, sound or web page'}{cut}")


# --- reading the answers back -----------------------------------------------------------------
# Exactly the lines the page's `dump` writes (page_template.html), nothing else. The words after
# ` — ` are one line and may hold ` — ` and `:` themselves.
ANSWER_RE = re.compile(r"^([QVCD][0-9]+)\s*:\s*(.*)$")
REMARK_RE = re.compile(r"^remarque\s*:\s*(.*)$")
STAMP_RE = re.compile(r"^VALIDÉ ([0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2})$")
# (O34) the line `read` leaves under the title, in the place of VALIDÉ, when words he typed changed the record of a folder whose
# page is built: it enters the seed, so no page built before it is ever taken again (the same words typed twice included). The
# next text of a page or of `confirm` removes it. The same in both languages
TYPED_RE = re.compile(r"^CHAT ([0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{3})$")
# (Pass 53, audit 2026-11-11 f F2) the copied text's last line names the version of the page it answers: the page's fp,
# its seed (`-` when empty: a first round) and each item's own fingerprint (`data-vfp`), in id order (`dump()` in
# page_template.html). It matches no answer shape: an older `read` refuses it as `no line the page writes`. (Pass 80) After
# the seed, the validation's identity (`job=`, its validation.id); a page built before Pass 80 writes none.
IDENT_WORD = "page-id"
IDENT_RE = re.compile(r"^page-id fp=([0-9a-f]{16}) seed=([0-9a-f]{16}|-)(?: job=([0-9a-f]{16}))?((?: V[0-9]+=[0-9a-f]{16})*)$")
# (O22) the last line of a chat confirmation (`confirm` prints it): the same fields, under the word `chat-id`
CHAT_RE = re.compile(r"^chat-id fp=([0-9a-f]{16}) seed=([0-9a-f]{16}|-)(?: job=([0-9a-f]{16}))?((?: V[0-9]+=[0-9a-f]{16})*)$")
IDENT_TEXT = ("`page-id fp=<16 hex digits> seed=<16 hex digits, or -> job=<16 hex digits> V01=<16 hex digits> …` "
              "(one per item)")
# the end of every `draft:` line (Pass 52's stamp gap, Pass 53's text with no page-id): a draft once read changed the file,
# so the page it came from cannot confirm it any more (review A-002): a plain yes in chat does (Pass 59, audit h F1: a page
# built again starts with no comment, so its read would leave the draft's out; Pass 62: its untouched items read `ok`)
DRAFT_TAIL = " - read as validated: no; the owner confirms it by a plain yes in chat (a page built again only changes answers)"
# (planning) the same end in a folder with nothing to validate (nothing_to_validate()), and the stamp its page writes in the
# place of VALIDÉ: he sent his comments, he approved nothing
SENT_TAIL = " - read as sent: no; ask him a plain yes in the chat before acting on it"
SENT_RE = re.compile(r"^ENVOYÉ ([0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2})$")
SENT_SHAPES = ("`Cnn : Vnn (entrée <id>) <request>`, `Cnn : <anchor> « <excerpt> » <request>`, `remarque : <words>` or "
               "`ENVOYÉ <YYYY-MM-DD HH:MM>`")
# (Pass 84) one letter, or several joined by `, ` (letters_of() judges them against the question)
PICK_RE = re.compile(r"^([A-Z](?:, [A-Z])*)(?: — (\S.*))?$")
DEFAULT_RE = re.compile(r"^par défaut ([A-Z](?:, [A-Z])*)$")
OTHER_RE = re.compile(r"^(autre|pas clair)(?: — (\S.*))?$")
MOOT_RE = re.compile(r"^sans objet \((Q[0-9]+) ≠ ([A-Z])\)$")
OFF_RE = re.compile(r"^décoché(?: — (\S.*))?$")
# what an earlier read wrote, removed before writing again
OWN_ANSWER_RE = re.compile(r"^[ \t]+\*\*Votre décision :\*\*")
SHAPES = ("`Qnn : <answer>`, `Vnn : <verdict>`, `Cnn : <anchor> « <excerpt> » <request>`, `Dnn : décoché`, "
          "`remarque : <words>` or `VALIDÉ <YYYY-MM-DD HH:MM>`")
# The verdict on an item to validate (references/grammar.md § 11): the copied word in French -> the decision line's in English
VERDICTS = {"bon pour moi": "ok", "à corriger": "fix"}
# (Pass 65 C1) the words of an earlier `à corriger` carried with none (his change was asked by a comment): item_html()
FIX_WORDS = "Ma demande de modification d'avant tient toujours."
VERDICT_RE = re.compile(r"^(" + "|".join(VERDICTS) + r")(?: — (\S.*))?$")
VERDICT_TEXT = "`bon pour moi` or `à corriger`, each optionally followed by ` — <words>`"
C_ID_RE = re.compile(r"^C(?:0[1-9]|[1-9][0-9]+)$")  # the page's comment ids: C01…C99, C100… (`two()` in page_template.html)
# A comment line (references/grammar.md § 10). Neither the excerpt nor the new text holds « or », so each
# ends at the first closing guillemet a valid line allows; the words come last and may hold anything.
REQUESTS = {"changer": "change", "ajouter": "add", "supprimer": "remove", "question": "question", "réécrire": "rewrite"}
WORDED = ("changer", "ajouter", "question")  # the page always writes the owner's words after these
NO_BREAK = (chr(0x00A0), chr(0x202F))
EXCERPT_END_RE = re.compile(r" » (" + "|".join(REQUESTS) + r")(?= |$)")
NEW_END_RE = re.compile(r" »(?= — |$)")
WORDS_RE = re.compile(r"^ — (\S.*)$")
COMMENT = "`Cnn : <anchor> « <excerpt> » <request>[ → « <new text> »][ — <words>]`"
# A comment on a place of an image (grammar § 10, Pass 16): a point `(x 32 %, y 40 %)` or a frame `(x 6–94 %, y 93–98 %)`,
# whole numbers 0 to 100 joined by an en dash, then a request with no text to replace
EN_DASH = chr(0x2013)
PLACE = f"`(x <a> %, y <b> %)` (a point) or `(x <a>{EN_DASH}<c> %, y <b>{EN_DASH}<d> %)` (a frame)"
PLACE_REQUESTS = ("changer", "ajouter", "supprimer", "question")
# On a video (Pass 17) the place opens on its second, `à <minutes>:<seconds>`: minutes with no leading zero, seconds 00 to 59
TIMED_PLACE = (f"`(à <m>:<ss>, x <a> %, y <b> %)` (a point at that second) or "
               f"`(à <m>:<ss>, x <a>{EN_DASH}<c> %, y <b>{EN_DASH}<d> %)` (a frame at that second)")
# On a sound (Pass 23) the place is its second alone: no picture, so no x and no y
SOUND_PLACE = "`(à <m>:<ss>)` (that second of the sound)"
# On a planning the place is one of its entries, by its id (free text, but never a bracket nor a guillemet: PLAN_ID_RE)
ENTRY_PLACE = "`(entrée <id>)`"
ENTRY_IDS = 12  # the ids named in the refusal of an unknown one
SECOND_RE = re.compile(r"^(0|[1-9][0-9]*):([0-5][0-9])$")
SECOND_ALONE_RE = re.compile(r"^\(à [^,()]*\)")  # `(à 0:05)`: a sound's place, as written (its second checked apart)
PERCENT_RE = re.compile(r"^(?:0|[1-9][0-9]?|100)$")
OTHER_DASH_RE = re.compile(r"^[0-9]+(?:[.,][0-9]+)?[-—][0-9]+(?:[.,][0-9]+)?$")  # 6-94: a hyphen or an em dash between two numbers


# --- the fixed words of a file, in French or in English -------------------
class Vocab:
    """(English words, 2026-12-18; owner SPEC O20) The fixed words one language writes in questions.md and answers.txt. A file
    is read in ONE vocabulary, VOCAB[doc["lang"]] (lang_of(): its own-decisions title says which); the engine keeps its
    internal keys and kinds (LABELS' keys, ITEM_LABELS' keys, `choix`, the levels of LEVELS, kinds `autre` / `flou`) in both,
    so a vocabulary only translates at the edges: words read in, names printed. The French one is today's constants."""

    def __init__(self, **words):
        self.__dict__.update(words)


VOCAB = {
    "fr": Vocab(
        lang="fr",
        labels={k: k for k in LABELS},  # folded label -> internal key (LABELS)
        shown={k: LABELS[k][1] for k in LABELS},  # internal key -> the label as this language writes it
        choice="Choix", choice_re=CHOICE_RE, effect="Effet", colon=" : ",
        order_text=ORDER_TEXT,
        item_labels={k: k for k in ITEM_LABELS}, item_shown={k: ITEM_LABELS[k][1] for k in ITEM_LABELS},
        item_order=ITEM_ORDER, mark_key=ITEM_MARK, mark="Empreinte",
        own_section=OWN_SECTION, own_title="Ce que je décide seul",
        register_section=REGISTER_SECTION, register_title="Registre des décisions",
        own_missing=("section « ## Ce que je décide seul » is missing - expected at the end of the file, "
                     "before the register (it may be empty)"),
        register_missing=("section « ## Registre des décisions » is missing - expected as the "
                          "last section: a table Q | Item | Reco | Ruling"),
        glossary_titles=GLOSSARY_TITLES,
        levels={w: w for w in LEVELS}, level_words=LEVELS, irreversible=IRREVERSIBLE, irreversible_word="irréversible",
        effort_text=EFFORT_TEXT,
        yes=MULTI_YES, none="aucun", advice_re=ADVICE_RE, several_re=SEVERAL_RE,
        answer_shapes=ANSWER_SHAPES, multi_shapes=MULTI_SHAPES,
        stamp="VALIDÉ", stamp_re=STAMP_RE, own_answer="**Votre décision :**", own_answer_re=OWN_ANSWER_RE,
        decision_shape="- [x] **Dnn —** <decision> : <reason>", gloss_shape="- **<mot> :** <définition>",
        objective_opening="Valider", small_words="« le », « de », « à »",
        objective="objectif", title="titre", decision="décision",
        # the answer words (Task 2 of the plan reads answers.txt with them)
        default="par défaut", other="autre", unclear="pas clair", moot="sans objet", ok="bon pour moi", fix="à corriger",
        off="décoché", remark="remarque", requests=tuple(REQUESTS), at="à", text="texte",
        verdicts=VERDICTS, default_re=DEFAULT_RE, other_re=OTHER_RE, moot_re=MOOT_RE, off_re=OFF_RE, verdict_re=VERDICT_RE,
        verdict_text=VERDICT_TEXT, remark_re=REMARK_RE,
        # (Task 2) the rest of a pasted line's words: refusals, comments, places; what read writes for kind `autre`
        shapes=SHAPES, request_of={w: w for w in REQUESTS}, rewrite="réécrire", worded=WORDED, place_requests=PLACE_REQUESTS,
        excerpt_end_re=EXCERPT_END_RE, timed_place=TIMED_PLACE, sound_place=SOUND_PLACE, second_alone_re=SECOND_ALONE_RE,
        at_said="the letter à", decided_other="decided autre",
        # (planning) an entry's comment; the stamp of a page with nothing to validate
        entry="entrée", entry_place=ENTRY_PLACE, sent="ENVOYÉ", sent_re=SENT_RE, sent_shapes=SENT_SHAPES,
        diagram="schéma"),  # the line that carries his version of a diagram: `Vnn schéma : <json>`
    "en": Vocab(
        lang="en",
        labels={"key": "cle", "today": "aujourd'hui", "what we saw": "ce qu'on a vu", "several answers": "plusieurs reponses",
                "at stake": "enjeu", "my advice": "mon conseil", "depends on": "depend de", "about": "porte sur",
                "your previous answer": "votre reponse precedente", "your decision": "votre decision"},
        shown={"cle": "Key", "aujourd'hui": "Today", "ce qu'on a vu": "What we saw", "plusieurs reponses": "Several answers",
               "enjeu": "At stake", "mon conseil": "My advice", "depend de": "Depends on", "porte sur": "About",
               "votre reponse precedente": "Your previous answer", "votre decision": "Your decision"},
        choice="Choice", choice_re=re.compile(r"^choice ([a-z])$"), effect="Effect", colon=": ",
        order_text=("Key (optional), Today, What we saw (optional), Several answers (optional), Choice A to D, At stake, "
                    "My advice, Depends on (optional), About (optional), Your previous answer (optional), Your decision"),
        item_labels={"file": "fichier", "to check": "a verifier", "your verdict": "votre verdict", "for information": "pour information"},
        item_shown={"fichier": "File", "a verifier": "To check", "votre verdict": "Your verdict", "pour information": "For information"},
        item_order="File, To check (optional), Your verdict (or For information, on a planning shown to look at only)", mark_key="fingerprint", mark="Fingerprint",
        own_section="what i decide alone", own_title="What I decide alone",
        register_section="decision register", register_title="Decision register",
        own_missing=("section « ## What I decide alone » is missing - expected at the end of the file, before the register "
                     "(it may be empty; a file written with the French words titles it « ## Ce que je décide seul »)"),
        register_missing=("section « ## Decision register » is missing - expected as the last section: a table "
                          "Q | Item | Reco | Ruling (a file written with the French words titles it "
                          "« ## Registre des décisions »)"),
        glossary_titles=("glossary",),
        levels={"none": "aucun", "small fix": "petite correction", "major work": "gros chantier"},
        level_words=("none", "small fix", "major work"), irreversible="irreversible", irreversible_word="irreversible",
        effort_text="none / small fix / major work, optionally followed by `, irreversible`",
        yes="yes", none="none",
        advice_re=re.compile(r"^(?:choice\s+)?(?:(none)(?![\w'’])|([a-z])[*_`\s]*(?:$|[—–:;,.!?()]|-(?!\w)))", re.I),
        several_re=re.compile(r"^(?:choice\s+)?([a-z](?:\s*,\s*[a-z])+)[*_`\s]*(?:$|[—–:;.!?()]|-(?!\w))", re.I),
        answer_shapes="`X`, `X — <words>`, `default X`, `other`, `unclear`, `not applicable (Qnn ≠ X)`",
        multi_shapes=("; on a question marked « Several answers », X may be several letters in alphabetical order, joined "
                      "by `, ` (`A, C`)"),
        stamp="VALIDATED", stamp_re=re.compile(r"^VALIDATED ([0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2})$"),
        own_answer="**Your decision:**", own_answer_re=re.compile(r"^[ \t]+\*\*Your decision:\*\*"),
        decision_shape="- [x] **Dnn —** <decision>: <reason>", gloss_shape="- **<word>:** <definition>",
        objective_opening="Validate", small_words="« the », « of », « to »",
        objective="objective", title="title", decision="decision",
        default="default", other="other", unclear="unclear", moot="not applicable", ok="approved", fix="to fix",
        off="unticked", remark="remark", requests=("change", "add", "remove", "question", "rewrite"), at="at", text="text",
        verdicts={"approved": "ok", "to fix": "fix"},
        default_re=re.compile(r"^default ([A-Z](?:, [A-Z])*)$"),
        other_re=re.compile(r"^(other|unclear)(?: — (\S.*))?$"),
        moot_re=re.compile(r"^not applicable \((Q[0-9]+) ≠ ([A-Z])\)$"),
        off_re=re.compile(r"^unticked(?: — (\S.*))?$"),
        verdict_re=re.compile(r"^(approved|to fix)(?: — (\S.*))?$"),
        verdict_text="`approved` or `to fix`, each optionally followed by ` — <words>`",
        remark_re=re.compile(r"^remark\s*:\s*(.*)$"),
        shapes=("`Qnn : <answer>`, `Vnn : <verdict>`, `Cnn : <anchor> « <excerpt> » <request>`, `Dnn : unticked`, "
                "`remark : <words>` or `VALIDATED <YYYY-MM-DD HH:MM>`"),
        request_of={"change": "changer", "add": "ajouter", "remove": "supprimer", "question": "question", "rewrite": "réécrire"},
        rewrite="rewrite", worded=("change", "add", "question"), place_requests=("change", "add", "remove", "question"),
        excerpt_end_re=re.compile(r" » (change|add|remove|question|rewrite)(?= |$)"),
        timed_place=(f"`(at <m>:<ss>, x <a> %, y <b> %)` (a point at that second) or "
                     f"`(at <m>:<ss>, x <a>{EN_DASH}<c> %, y <b>{EN_DASH}<d> %)` (a frame at that second)"),
        sound_place="`(at <m>:<ss>)` (that second of the sound)", second_alone_re=re.compile(r"^\(at [^,()]*\)"),
        at_said="the word at", decided_other="decided other",
        entry="entry", entry_place="`(entry <id>)`", sent="SENT",
        sent_re=re.compile(r"^SENT ([0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2})$"),
        sent_shapes=("`Cnn : Vnn (entry <id>) <request>`, `Cnn : <anchor> « <excerpt> » <request>`, `remark : <words>` or "
                     "`SENT <YYYY-MM-DD HH:MM>`"),
        diagram="diagram"),
}
OTHER_LANG = {"fr": "en", "en": "fr"}


# --- the page's own words, in French or in English ---------------------------
def changed_fr(n, gone):
    """(real-use 2026-12-18) The line over a text item changed since his last reading, in French: `n` passages replaced or
    added, `gone` removed; "" when none moved. French plural: one up to 1, several from 2."""
    s = lambda k: "s" if k > 1 else ""
    if n and gone:
        return f"✏️ {n} passage{s(n)} modifié{s(n)} ou ajouté{s(n)} depuis votre dernière lecture, {gone} supprimé{s(gone)}"
    if n:
        return f"✏️ {n} passage{s(n)} modifié{s(n)} ou ajouté{s(n)} depuis votre dernière lecture"
    return f"✏️ {gone} passage{s(gone)} supprimé{s(gone)} depuis votre dernière lecture" if gone else ""


def changed_en(n, gone):
    """changed_fr() in English. English plural: one for 1, several otherwise."""
    s = lambda k: "" if k == 1 else "s"
    if n and gone:
        return f"✏️ {n} passage{s(n)} changed or added since you last read it, {gone} removed"
    if n:
        return f"✏️ {n} passage{s(n)} changed or added since you last read it"
    return f"✏️ {gone} passage{s(gone)} removed since you last read it" if gone else ""


# (English page, owner SPEC O20, O21) every text the page shows that the file does not write, by the file's language
# (doc["lang"]): page_template.html's head and body markup through its tokens `__T_<key>__` (page() fills each in its one
# pass; a value holds no <, >, & nor "), and the cards build writes (question_html(), own_html(), item_html(), video_more(),
# second_round(), page()). The French values are the texts written before this table, byte for byte; the English ones use
# the owner's approved words. A sentence is whole, its varying parts
# named placeholders (str.format); a count's plural is a function of its language (changed_fr(), changed_en()).
PAGE_TEXT = {
    "fr": {
        # page_template.html, head and body markup
        "search": "Page de validation : des questions à choix avec un conseil déjà coché, des éléments à approuver et des "
                  "commentaires. Les réponses sont copiées ou enregistrées pour l'assistant.",
        "bar": "Sections", "tabs": "Sections de la validation", "jump": "Aller à un chapitre", "jump_first": "Aller à un chapitre…",
        "noscript": "Pour répondre, ouvrez ce fichier dans Edge ou Chrome (double-clic sur page.html) : cet affichage permet "
                    "seulement de le lire.",
        "intro": "Introduction", "own_tab": "☑️ Décisions IA", "remarks": "Autres remarques",
        "remark_label": "Vos remarques (facultatif)",
        "fin_how": "« Valider » copie vos réponses : collez-les ensuite dans votre chatbot.",
        "validate": "Valider", "copy": "Copier vos réponses", "unvalidate": "Annuler la validation", "dump": "Vos réponses, en texte",
        "comment_btn": "Commenter ce passage", "cw_title": "Commentaire", "close": "Fermer", "new_text": "Nouveau texte",
        "cw_words": "Commentaires - Questions", "cw_hint": "Ce qui ne va pas, ce que vous voulez à la place, ou votre question…",
        "cw_q": "C'est une question (rien à modifier)", "delete": "Supprimer", "cancel": "Annuler", "save": "Enregistrer",
        # page(): the two menu entries after the chapters
        "toc_own": "Ce que je décide seul", "toc_fin": "Valider et copier mes réponses",
        # second_round(): the banner of a later round
        "banner": "Tour précédent validé le {date} à {time} ; questions rouvertes : {reopened}, nouvelles : {new}.",
        # answer_html(): an answer as a line of the page
        "answer_default": "{choices} (conseillé, gardé par défaut)", "with_words": "{answer} · vos mots : « {words} »",
        "other": "Autre", "other_said": "Autre : « {words} »", "unclear": "Pas clair", "unclear_said": "Pas clair : « {words} »",
        # question_html(): a question card
        "fold_decision": "Votre décision : {answer}", "unfold": "Modifier",
        "moot": "Sans objet tant que la question {question} n’a pas la réponse {letter}.",
        "row_today": "Statut actuel", "row_seen": LABELS["ce qu'on a vu"][1], "row_stake": "À considérer", "row_advice": "Mon conseil",
        "legend": "Votre décision", "legend_multi": MULTI_LEGEND, "effort": "effort : {levels}",
        "levels": {w: w for w in LEVELS}, "irreversible": "irréversible", "advised": "conseillé",
        "alt_other": "Autre : je l'écris ci-dessous", "alt_unclear": "Pas clair : à réexpliquer",
        "prev_answer": "Votre réponse précédente", "reuse": "Reprendre cette réponse", "note": "Commentaires (optionnel)",
        # own_html(): the own decisions
        "own_none": "Rien n'a été décidé sans vous.",
        "own_lede": "Ces décisions ont été prises sans vous les demander. Décochez celle que vous voulez rediscuter : elle vous "
                    "sera posée comme une question au prochain tour.",
        "own_comment": "💬 Commenter", "own_why": "Pourquoi la rediscuter ? (facultatif)",
        # item_html(), video_more(), changed_blocks(): an item card
        "fold_verdict": "Votre avis : bon pour moi", "to_check": "À vérifier", "changed_item": CHANGED_ITEM, "changed": changed_fr,
        "play": "Lecture", "position": "Position dans la vidéo", "video_steps": VIDEO_STEPS, "video_speeds": VIDEO_SPEEDS,
        "speed": "Vitesse", "full": "Plein écran",
        "full_no": "Plein écran indisponible ici : ouvrez la page dans votre navigateur.",
        "comment_now": "Commenter à ce moment", "cm_or_test": "Commentaires ou test", "comments": "Commentaires", "test": "Test",
        "screen": "Taille d'écran", "computer": "Ordinateur", "phone": "Téléphone",
        "no_nav": "Ce navigateur ne peut pas garder cette page hors ligne : son script ne tourne pas ici (ouvrez la page dans Edge "
                  "ou Chrome à jour pour l'essayer).",
        "prev_verdict": "Votre avis précédent", "prev_stale": "bon pour moi, sur une version d'avant", "prev_fix": "à corriger",
        "fix_words": FIX_WORDS,
        # plan_html(): a planning's static list
        "plan_read": "Données lues le {day}/{month}/{year} à {time}", "plan_group": "Groupe", "plan_place": "Lieu",
        "plan_date": "{day} {number} {month} {year}", "plan_first": "1er",
        "plan_days": ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"),
        "plan_months": ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre",
                        "décembre"),
        "plan_nodate": "Sans date ({n})", "plan_empty": "Aucune entrée.", "plan_noimg": "Image absente : {name}",
        "plan_heavy": "Image non incluse : page trop lourde",
    },
    "en": {
        "search": "Validation page: multiple-choice questions with the advised answer already ticked, items to approve and "
                  "comments. The answers are copied or saved for the assistant.",
        "bar": "Sections", "tabs": "Sections of the validation", "jump": "Go to a chapter", "jump_first": "Go to a chapter…",
        "noscript": "To answer, open this file in Edge or Chrome (double-click page.html): this view only lets you read it.",
        "intro": "Introduction", "own_tab": "☑️ AI decisions", "remarks": "Other remarks", "remark_label": "Your remarks (optional)",
        "fin_how": "“Validate” copies your answers: then paste them into your chatbot.",
        "validate": "Validate", "copy": "Copy your answers", "unvalidate": "Undo validation", "dump": "Your answers, as text",
        "comment_btn": "Comment on this passage", "cw_title": "Comment", "close": "Close", "new_text": "New text",
        "cw_words": "Comments - Questions", "cw_hint": "What is wrong, what you want instead, or your question…",
        "cw_q": "It's a question (nothing to change)", "delete": "Delete", "cancel": "Cancel", "save": "Save",
        "toc_own": "What I decide alone", "toc_fin": "Validate and copy my answers",
        "banner": "Previous round validated on {date} at {time}; questions reopened: {reopened}, new: {new}.",
        "answer_default": "{choices} (advised, kept by default)", "with_words": "{answer} · your words: “{words}”",
        "other": "Other", "other_said": "Other: “{words}”", "unclear": "Unclear", "unclear_said": "Unclear: “{words}”",
        "fold_decision": "Your decision: {answer}", "unfold": "Change",
        "moot": "Not applicable unless question {question} is answered {letter}.",
        "row_today": "Current status", "row_seen": "What we saw", "row_stake": "To consider", "row_advice": "My advice",
        "legend": "Your decision", "legend_multi": "Your decision: you may pick several", "effort": "effort: {levels}",
        "levels": {"aucun": "none", "petite correction": "small fix", "gros chantier": "major work"},
        "irreversible": "irreversible", "advised": "advised",
        "alt_other": "Other: I'll write it below", "alt_unclear": "Unclear: please explain again",
        "prev_answer": "Your previous answer", "reuse": "Use this answer again", "note": "Comments (optional)",
        "own_none": "Nothing was decided without you.",
        "own_lede": "These decisions were made without asking you. Untick the one you want to discuss again: it will be asked "
                    "as a question in the next round.",
        "own_comment": "💬 Comment", "own_why": "Why discuss it again? (optional)",
        "fold_verdict": "Your verdict: approved", "to_check": "To check", "changed_item": "✏️ Changed since you last read it",
        "changed": changed_en,
        "play": "Play", "position": "Position in the video",
        "video_steps": (("b10", "Back one second", "−1 s"), ("b1", "Back one tenth of a second", "−0.1 s"),
                        ("f1", "Forward one tenth of a second", "+0.1 s"), ("f10", "Forward one second", "+1 s")),
        "video_speeds": (("0.25", "0.25×"), ("0.5", "0.5×"), ("1", "1×"), ("1.5", "1.5×"), ("2", "2×")),
        "speed": "Speed", "full": "Full screen",
        "full_no": "Full screen is not available here: open the page in your browser.",
        "comment_now": "Comment at this moment", "cm_or_test": "Comments or test", "comments": "Comments", "test": "Test",
        "screen": "Screen size", "computer": "Computer", "phone": "Phone",
        "no_nav": "This browser cannot keep this page offline: its script does not run here (open the page in an up-to-date "
                  "Edge or Chrome to try it).",
        "prev_verdict": "Your previous verdict", "prev_stale": "approved, on an earlier version", "prev_fix": "to fix",
        "fix_words": "My earlier change request still stands.",
        "plan_read": "Data read on {year}-{month}-{day} at {time}", "plan_group": "Group", "plan_place": "Place",
        "plan_date": "{day} {number} {month} {year}", "plan_first": "1",
        "plan_days": ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"),
        "plan_months": ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
                        "December"),
        "plan_nodate": "No date ({n})", "plan_empty": "No entry.", "plan_noimg": "Image missing: {name}",
        "plan_heavy": "Image not included: page too heavy",
    },
}
TEXT_TOKEN_RE = re.compile(r"__T_(\w+?)__")  # a text of PAGE_TEXT in page_template.html


def with_words(word, words):
    """An answer's fixed word, then ` — <words>` when there are words: as the page writes it."""
    return word + (f" — {words}" if words else "")


def canonical_place(place, voc):
    """(Task 2) A place as `voc` writes it -> as the decision line prints it: `(at 0:05, …)` -> `(à 0:05, …)`, `(entry r3)`
    -> `(entrée r3)`."""
    return placed(place, voc, VOCAB["fr"])


def placed(place, was, now):
    """A place whose opening word, a second's or an entry's, is in `was`'s words -> the same place in `now`'s."""
    for old, new in ((was.at, now.at), (was.entry, now.entry)):
        if place.startswith("(" + old + " "):
            return "(" + new + place[1 + len(old):]
    return place


def leans(rhs, voc, other, plannings=()):
    """(Task 2) Whether what follows `Cnn : ` holds a fixed word `voc` writes and `other` does not: its anchor, a request,
    the word opening a second. Names the vocabulary of a comment line read in neither. The request is read in its slot
    alone: the word right after the excerpt's first closing guillemet, or after the place's first `)`, else the first word;
    a word inside the excerpt or among the owner's words never turns a refusal. On a planning (`plannings`), the word opening
    an entry's place too."""
    anchor, _, rest = rhs.partition(" ")
    own = set(voc.request_of) - set(other.request_of)
    close = rest.find("»") if rest.startswith("«") else rest.find(")") if rest.startswith("(") else -1
    slot = rest[close + 1:] if close >= 0 else "" if rest.startswith(("«", "(")) else " " + rest
    word = re.match(r"\S*", slot[1:]).group() if slot.startswith(" ") else ""
    return (anchor == voc.text or rest.startswith("(" + voc.at + " ") or word in own
            or anchor in plannings and rest.startswith("(" + voc.entry + " "))


def number(item_id):
    return int(item_id[1:])


def cut_to(s, n):
    """A piece of a refused line quoted in its refusal: at most n characters, the last one `…`."""
    return s if len(s) <= n else s[:n - 1] + "…"


def read_axis(text, name, shape=PLACE):
    """One half of a place on an image or a video, `x 32 %` or `x 6–94 %`. -> ([one number] or [first, last], None) or
    (None, the refusal; `shape` the place's shapes, as the refusal names them)."""
    if not text.startswith(name + " "):
        return None, f"no `{name} ` (the letter {name}, then one space) where the {name} numbers start - expected {shape}"
    body = text[2:]
    mark = body.find(" %")
    if mark >= 0 and body[mark + 2:]:  # more after the ` %`: the comma or the ) is missing there (Pass 16 T3-4)
        after, closing = ("comma", ",") if name == "x" else ("`)`", ")")
        # only spaces before the comma or the ): quoted with it, so the refusal shows what stands there (Pass 17 T3-5)
        stands = body[mark + 2:].strip() or body[mark + 2:] + closing
        return None, f"no {after} right after the {name} numbers' ` %` (`{cut_to(stands, 30)}` stands there) - expected {shape}"
    if not body.endswith(" %"):
        return None, f"no ` %` (one space, then %) after the {name} numbers - expected {shape}"
    body = body[:-2]
    if OTHER_DASH_RE.match(body):
        return None, f"`{body}`: a hyphen or another dash between the {name} numbers - expected an en dash `{EN_DASH}`: {shape}"
    parts = body.split(EN_DASH)
    if len(parts) > 2:  # three numbers or more, each named as written (Pass 16 T3-4)
        return None, f"`{name} {body}`: {len(parts)} {name} numbers - expected one number (a point) or two joined by one en dash (a frame): {shape}"
    for p in parts:
        if not PERCENT_RE.match(p):
            return None, f"`{p}` is no whole number from 0 to 100 - expected the {name} numbers as the page writes them: {shape}"
    nums = [int(p) for p in parts]
    if len(nums) == 2 and nums[0] == nums[1]:
        return None, f"`{name} {body}`: a frame of no {'width' if name == 'x' else 'height'} - expected two different numbers, the smaller first"
    if len(nums) == 2 and nums[0] > nums[1]:
        return None, f"`{name} {body}`: the first {name} number is the larger - expected the smaller first (`{name} {nums[1]}{EN_DASH}{nums[0]} %`)"
    return nums, None


def second_said(token):
    """Why `token` (what follows `à `) is no second the page writes: one reason, the first one met."""
    minutes, colon, seconds = token.partition(":")
    if not colon:
        return "no `:` between the minutes and the seconds"
    if ":" in seconds:  # Pass 17 T3-5: `1:00:05` is hours, minutes and seconds
        return "hours, minutes and seconds (two `:`), where the page writes minutes and seconds only (`60:05` for 1:00:05)"
    if not re.fullmatch(r"[0-9]+", minutes):
        return "the minutes are no whole number"
    if len(minutes) > 1 and minutes[0] == "0":
        return "a zero before the minutes (the page writes `0:05`, `12:34`)"
    if re.fullmatch(r"[0-9]+[.,][0-9]*", seconds):
        return "a fraction of a second (the page writes whole seconds)"
    if not re.fullmatch(r"[0-9]{2}", seconds):
        return "the seconds are not two digits (the page writes `0:05`)"
    return "the seconds are not 00 to 59"


def read_second(inner, shape=None, voc=None):
    """The second that opens a place on a video, `à 0:05, ` (Pass 17), or that is a sound's whole place, `à 0:05` (Pass 23:
    `shape` SOUND_PLACE). -> ((the second, what follows it: after its `, ` on a video), None) or (None, the refusal).
    (Task 2) `voc`: the line's vocabulary (French when none): `à 0:05` or `at 0:05`, its shapes named in its words."""
    voc = voc or VOCAB["fr"]
    shape = shape or voc.timed_place
    lead = voc.at + " "
    if not inner.startswith(lead):
        return None, (f"no `{lead}` ({voc.at_said}, then one space) where the second starts (`{cut_to(inner.split(',')[0], 20)}` "
                      f"stands there) - expected {shape}")
    token = re.match(r"[^\s,]*", inner[len(lead):]).group()
    rest = inner[len(lead) + len(token):]
    if not token:
        return None, f"no second after `{lead}` - expected `{voc.at} <minutes>:<seconds>` (`{voc.at} 0:05`): {shape}"
    m = SECOND_RE.match(token)
    if not m:
        return None, f"`{voc.at} {token}`: {second_said(token)} - expected `{voc.at} <minutes>:<seconds>`: {shape}"
    second = int(m.group(1)) * 60 + int(m.group(2))
    if shape == voc.sound_place:
        if rest.startswith(", x") or rest.startswith(", y"):
            return None, (f"`{cut_to(rest[2:], 30)}` after the second: a sound has no picture, so no x or y - expected "
                          f"{voc.sound_place}: x and y are written on an image or a video only")
        if rest:
            return None, f"`{cut_to(rest, 30)}` right after `{voc.at} {token}` - expected `)` right after the second: {voc.sound_place}"
        return (second, ""), None
    if not rest:  # Pass 23: `(à 0:05)` alone is a sound's place
        return None, (f"`({voc.at} {token})`: a second alone, the place of a sound - expected {voc.timed_place}: a place on a "
                      f"video holds x and y after its second")
    if not rest.startswith(", "):
        return None, (f"no `, ` (a comma, then one space) right after `{voc.at} {token}` - expected `{voc.at} {token}, x …`: "
                      f"{voc.timed_place}")
    return (second, rest[2:]), None


def read_place(text, timed=False, voc=None):
    """What follows the anchor of a comment on an image, or on a video (`timed`: its second first), starting `(`. ->
    ((the place as written, request, words), None) or (None, the refusal). (Task 2) `voc`: the line's vocabulary."""
    voc = voc or VOCAB["fr"]
    noun, a_noun, shape = ("video", "a video", voc.timed_place) if timed else ("image", "an image", PLACE)
    close = text.find(")")
    if close < 0:
        return None, f"no ) closing the place on the {noun} - expected {shape}"
    inner = text[1:close]
    if timed:
        got, why = read_second(inner, voc=voc)
        if why:
            return None, why
        inner = got[1]
    elif inner.startswith(voc.at):
        return None, (f"a second (`{cut_to(inner.split(',')[0], 20)}`) in a place on an image, which has no time - "
                      f"expected {PLACE}: a second is written on a video or a sound only")
    xpart, comma, ypart = inner.partition(",")
    if not comma:
        return None, f"no comma between the x and y parts of the place - expected {shape}"
    if not ypart.startswith(" "):
        return None, f"no space after the comma of the place - expected `, y ...`: {shape}"
    x, why = read_axis(xpart, "x", shape)
    y, why = (None, why) if why else read_axis(ypart[1:], "y", shape)
    if why:
        return None, why
    if len(x) != len(y):
        return None, f"one number on one side, two on the other - expected both one number (a point) or both two (a frame): {shape}"
    return read_request(text, close, a_noun, voc=voc)


def read_sound_place(text, voc=None):
    """What follows the anchor of a comment on a sound (Pass 23), starting `(`: its second alone, `(à 0:05)`. ->
    ((the place as written, request, words), None) or (None, the refusal). (Task 2) `voc`: the line's vocabulary."""
    voc = voc or VOCAB["fr"]
    close = text.find(")")
    if close < 0:
        return None, f"no ) closing the place on the sound - expected {voc.sound_place}"
    inner = text[1:close]
    if inner.startswith("x ") or inner.startswith("y "):
        return None, (f"`({cut_to(inner, 30)})`: a point or a frame on a sound, which has no picture - expected {voc.sound_place}: "
                      f"x and y are written on an image or a video only")
    got, why = read_second(inner, voc.sound_place, voc)
    if why:
        return None, why
    return read_request(text, close, "a sound", "a moment", voc)


def read_entry(text, vid, ids, voc=None):
    """What follows the anchor of a comment on a planning (`vid`), starting `(entrée `: one of its entries by its id (`ids`),
    `(entrée r3)`. An id holds no bracket, so the first `)` closes it, whatever else it holds (a second, a percentage, a dash);
    compared in NFC. -> ((the place as written, request, words), None) or (None, the refusal)."""
    voc = voc or VOCAB["fr"]
    close, lead = text.find(")"), "(" + voc.entry + " "
    if close < 0:
        return None, f"no ) closing the entry - expected {voc.entry_place}"
    eid = unicodedata.normalize("NFC", text[len(lead):close])
    if eid not in ids:
        known = ", ".join(ids[:ENTRY_IDS]) + (f", … ({len(ids)} entries)" if len(ids) > ENTRY_IDS else "")
        return None, (f"`{cut_to(eid, 64)}` is no entry of the planning of {vid} - expected "
                      + (f"one of {known}" if ids else "none: it holds no entry"))
    got, why = read_request(text, close, "a planning", "an entry", voc)
    return (None, why) if why else ((f"{lead}{eid})", *got[1:]), None)


def read_request(text, close, a_noun, region="a region", voc=None):
    """The request and the words after a place that ends at `close` (an image's, a video's, a sound's, a planning's). ->
    ((the place as written, request, words), None) or (None, the refusal). (Task 2) `voc`: the line's vocabulary; the
    request is returned as written."""
    voc = voc or VOCAB["fr"]
    rest = text[close + 1:]
    word = re.match(r" (\S+)", rest)
    if not word:
        return None, (f"no request after the place - expected one of {', '.join(voc.place_requests)}" if not rest.strip()
                      else f"no plain space between the place and the request - expected `) <request>`")
    request, tail = word.group(1), rest[word.end():]
    if request == voc.rewrite:
        return None, (f"`{voc.rewrite}` on a place of {a_noun}: {region} has no text to replace - expected one of "
                      f"{', '.join(voc.place_requests)}")
    if request not in voc.place_requests:
        return None, (f"`{request}` is no request the page writes on {a_noun} - expected one of {', '.join(voc.place_requests)}, "
                      f"in lower case")
    words = WORDS_RE.match(tail)
    if tail and not words:
        return None, f"after `{request}`, expected ` — <words>` or the end of the line"
    if request in voc.worded and not words:
        return None, (f"`{request}` with no words - expected `{request} — <words>`: the page writes the owner's words after "
                      f"{', '.join(voc.worded)}")
    return (text[:close + 1], request, words.group(1) if words else ""), None


def quoted(text, end_re, what):
    """`text` starts with `«`. -> ((the words between `« ` and ` »`, the closing match), None), or
    (None, the refusal), or (None, None) when no closing guillemet fits: the caller says why."""
    end, close = end_re.search(text, 1), text.find("»", 1)
    if text[1:2] in NO_BREAK or (not end and close > 0 and text[close - 1] in NO_BREAK):
        side = "after the «" if text[1:2] in NO_BREAK else "before the »"
        return None, f"a no-break space {side} of the {what} - expected the plain space the page writes"
    if not end:
        return None, None
    if not text.startswith("« "):
        return None, f"no space after the « of the {what} - expected `« <{what}> »`"
    inner = text[2:max(2, end.start())]
    if not inner.strip():
        return None, f"the {what} is empty - expected words between « and »"
    if inner != inner.strip():
        return None, f"spaces pad the {what} inside its guillemets - expected one plain space after « and one before », no more"
    if "«" in inner or "»" in inner:
        return None, f'the {what} holds « or » - expected none inside it (the page writes them ")'
    return (inner, end), None


def read_comment(cid, rhs, questions, decisions, items=(), images=(), videos=(), pages=(), sounds=(), plannings=None, voc=None):
    """What follows `Cnn : `. -> (comment, None) or (None, the refusal); comment = {"anchor", "request",
    "excerpt", "new", "words", "place"}: `place` the point or frame on an image (`images`: the items that are one), or on a
    video at a second (`videos`), or the second of a sound (`sounds`, Pass 23), as written, with no excerpt; "" for a passage
    of text, or for an element of a web page (`pages`, Pass 18), quoted as a passage is. (Task 2) `voc`: the vocabulary the
    line is read in (French when none), its refusals named in its words; the comment comes back in the words the decision
    line prints: the request as REQUESTS' key, anchor `texte`, a second `(à …`, an entry `(entrée …`. `plannings`: {id: its
    entries' ids} of the items that are a planning: after one of them, an entry's place and nothing else; after any other
    anchor such a place is refused as any place there."""
    voc = voc or VOCAB["fr"]
    anchor, _, rest = rhs.partition(" ")
    if not anchor:
        return None, f"{cid}: holds no comment - expected {COMMENT}"
    if re.fullmatch(r"Q[0-9]+", anchor) and anchor not in questions:
        return None, f"{cid}: {anchor} is no question of {FILE_NAME} - expected one of {', '.join(questions) or '(none)'}"
    if re.fullmatch(r"V[0-9]+", anchor) and anchor not in items:
        return None, f"{cid}: {anchor} is no item to validate of {FILE_NAME} - expected one of {', '.join(items) or '(none)'}"
    if re.fullmatch(r"D[0-9]+", anchor) and anchor not in decisions:
        return None, f"{cid}: {anchor} is no own decision of {FILE_NAME} - expected one of {', '.join(decisions) or '(none)'}"
    if anchor not in questions and anchor not in items and anchor not in decisions and anchor != voc.text:
        return None, (f"{cid}: `{anchor}` is no anchor the page writes - expected `Qnn` (a question), `Vnn` (an item "
                      f"to validate), `Dnn` (an own decision) or `{voc.text}`, then the excerpt: {COMMENT}")
    if anchor in (plannings or {}):
        if not rest.startswith("(" + voc.entry + " "):
            return None, (f"{cid}: {anchor} is a planning - expected the entry after the anchor, {voc.entry_place}, then the request: "
                          f"no « <excerpt> », no point, no second")
        got, why = read_entry(rest, anchor, plannings[anchor], voc)
        if why:
            return None, f"{cid}: {why}"
        place, request, words = got
        return {"anchor": anchor, "request": voc.request_of[request], "excerpt": "", "new": "", "words": words,
                "place": canonical_place(place, voc)}, None
    if anchor in images or anchor in videos:  # an image or a video has no words to quote: a place on it, or nothing
        timed = anchor in videos  # a video's place opens on its second (Pass 17)
        if not rest.startswith("("):
            return None, (f"{cid}: {anchor} is " + (f"a video - expected a place on it after the anchor, {voc.timed_place}" if timed
                          else f"an image - expected a place on it after the anchor, {PLACE}") + ", not « <excerpt> »")
        got, why = read_place(rest, timed, voc)
        if why:
            return None, f"{cid}: {why}"
        place, request, words = got
        return {"anchor": anchor, "request": voc.request_of[request], "excerpt": "", "new": "", "words": words,
                "place": canonical_place(place, voc)}, None
    if anchor in sounds:  # a sound (Pass 23): no words to quote, no picture: its second alone, or nothing
        if not rest.startswith("("):
            return None, f"{cid}: {anchor} is a sound - expected a place on it after the anchor, {voc.sound_place}, not « <excerpt> »"
        got, why = read_sound_place(rest, voc)
        if why:
            return None, f"{cid}: {why}"
        place, request, words = got
        return {"anchor": anchor, "request": voc.request_of[request], "excerpt": "", "new": "", "words": words,
                "place": canonical_place(place, voc)}, None
    if rest.startswith("("):
        what = ("a question" if anchor in questions else "a web page to validate (an element is quoted)" if anchor in pages
                else "a text to validate" if anchor in items else "an own decision" if anchor in decisions else "the page's text")
        if voc.second_alone_re.match(rest):  # Pass 23: a second alone is a sound's place
            return None, (f"{cid}: a place on a sound after {anchor}, {what} - expected « <excerpt> »: a second alone is "
                          f"written on a sound to validate only")
        # `(at` opens a video's place as a word only (`(attention)` is no second); `(à` glued or not
        on = "a video" if rest.startswith("(" + voc.at + ("" if voc is VOCAB["fr"] else " ")) else "an image"
        return None, (f"{cid}: a place on {on} after {anchor}, {what} - expected « <excerpt> »: a point or a frame is "
                      f"written on an image or a video to validate only")
    if not rest.startswith("«"):
        return None, f"{cid}: no « <excerpt> » after the anchor {anchor} - expected {COMMENT}"
    got, why = quoted(rest, voc.excerpt_end_re, "excerpt")
    if got is None and not why:  # no ` » <request>`: say what stands there instead, one reason
        close = rest.find("»")
        after = rest[close + 1:]
        word = re.match(r"\S*", after[1:]).group()  # the word right after the space that follows the »
        if close < 0:
            why = f"no » closing the excerpt - expected {COMMENT}"
        elif rest[close - 1] != " ":
            why = "no space before the » of the excerpt - expected `« <excerpt> »`"
        elif not after:
            why = f"no request after the excerpt - expected one of {', '.join(voc.requests)}"
        elif after[0] in NO_BREAK:
            why = "a no-break space after the » of the excerpt - expected the plain space the page writes"
        elif not after.startswith(" "):
            why = "no space after the » of the excerpt - expected ` » <request>`"
        elif not word:
            why = "more than one space before the request - expected one plain space: ` » <request>`"
        elif word in voc.request_of:  # the request is right: a space of another kind follows it
            why = f"`{word}` is followed by a space other than the plain one - expected the plain space the page writes, or the end of the line"
        else:
            why = f"`{word}` is no request the page writes - expected one of {', '.join(voc.requests)}, in lower case"
    if got is None:
        return None, f"{cid}: {why}"
    (excerpt, end), request, new = got, got[1].group(1), ""
    tail = rest[end.end():]
    if tail.startswith(" → «"):
        if request != voc.rewrite:
            return None, f"{cid}: a new text after `{request}` - expected ` → « <new text> »` after `{voc.rewrite}` only"
        tail = tail[len(" → "):]
        got, why = quoted(tail, NEW_END_RE, "new text")
        if got is None:
            return None, f"{cid}: " + (why or "no ` »` closing the new text, at the end of the line or before "
                                              f"` — <words>` - expected `{voc.rewrite} → « <new text> »[ — <words>]`")
        (new, end), tail = got, tail[got[1].end():]
        if new == excerpt:
            return None, f"{cid}: the new text equals the excerpt - expected the words that replace the passage"
    elif request == voc.rewrite:
        return None, f"{cid}: `{voc.rewrite}` with no new text - expected `{voc.rewrite} → « <new text> »`"
    words = WORDS_RE.match(tail)
    if tail and not words:
        return None, f"{cid}: after `{request}`" + (" → « … »" if new else "") + ", expected ` — <words>` or the end of the line"
    if request in voc.worded and not words:
        return None, (f"{cid}: `{request}` with no words - expected `{request} — <words>`: the page writes the owner's "
                      f"words after {', '.join(voc.worded)}")
    return {"anchor": VOCAB["fr"].text if anchor == voc.text else anchor, "request": voc.request_of[request], "excerpt": excerpt,
            "new": new, "words": words.group(1) if words else "", "place": ""}, None


def comment_text(c, voc):
    """(Task 2) A comment read by read_comment() -> what follows `Cnn : ` in `voc`'s words, as the page writes the line:
    `<anchor> « <excerpt> » <request>[ → « <new text> »][ — <words>]`, or `<anchor> <place> <request>[ — <words>]`."""
    said = {internal: word for word, internal in voc.request_of.items()}
    place = placed(c["place"], VOCAB["fr"], voc)
    return (f"{voc.text if c['anchor'] == VOCAB['fr'].text else c['anchor']} " + (place or f"« {c['excerpt']} »")
            + f" {said[c['request']]}" + (f" → « {c['new']} »" if c["new"] else "") + (f" — {c['words']}" if c["words"] else ""))


def anchors_of(doc):
    """The ids a comment line may name, by kind, in read_comment()'s order: questions (by id), own decisions, items, then
    the items that are an image, a video, a web page, a sound, a planning ({its id: its entries' ids}, in the order shown)."""
    return ({q["id"]: q for q in doc["questions"]}, [d["id"] for d in doc["decisions"]], [v["id"] for v in doc["items"]],
            [v["id"] for v in doc["items"] if v.get("image")], [v["id"] for v in doc["items"] if v.get("video")],
            [v["id"] for v in doc["items"] if v.get("page")], [v["id"] for v in doc["items"] if v.get("sound")],
            {v["id"]: [e["id"] for e in v["planning"]["entries"]] for v in doc["items"] if v.get("planning")})


def nothing_to_validate(doc):
    """(planning) Whether the page asks him nothing: no question, no own decision, and items all shown for information. Its send
    button writes `ENVOYÉ`, never `VALIDÉ`; `read` ends on `sent:` and never writes questions.md, so the same folder is shown
    and sent again as often as he wants, never as a later round."""
    return not doc["questions"] and not doc["decisions"] and bool(doc["items"]) and all(v["info"] for v in doc["items"])


def other_stamp(line, sends):
    """(planning) Whether a line is the send line of the other kind of folder: `VALIDÉ` where nothing is to validate (`sends`),
    `ENVOYÉ` where something is; in either language."""
    return any(line.startswith(v.stamp) if sends else line.split()[:1] == [v.sent] for v in VOCAB.values())


def entry_comments(text, doc):
    """The lines of a copied text that comment an entry of a planning of this file, before any is judged (an entry gone since
    is no unknown id: the planning changed). -> [(line number, Cnn, Vnn)]"""
    plannings = {v["id"] for v in doc["items"] if v["planning"]}
    shape = re.compile(r"(C[0-9]+)\s*:\s*(V[0-9]+) \((?:" + "|".join(v.entry for v in VOCAB.values()) + ") ")
    hits = [(n, shape.match(s)) for n, s in enumerate(LINE_RE.split(unicodedata.normalize("NFC", text)), 1)]
    return [(n, m.group(1), m.group(2)) for n, m in hits if m and m.group(2) in plannings]


def entry_guard(text, doc, versions, where, path):
    """(planning, spec D9) A comment on an entry is read only on the version of the planning it was written on: an id, above all
    a rank `#<n>`, never names another entry. `versions`: {Vnn: fingerprint} of the text's `page-id` line, None when it has none
    (a chat reply); `where`: the text's name in the refusal. -> [] or the lines of the refusal, which quote nothing of the text."""
    now = {v["id"]: v["fp"] for v in doc["items"]}
    held = [(n, cid, vid) for n, cid, vid in entry_comments(text, doc) if versions is None or versions.get(vid) != now[vid]]
    if not held:
        return []
    return [f"FAIL {where}:{n}: {cid}: " + (
        f"the planning of {vid} changed since that page was built" if versions is not None else
        f"this text holds no {IDENT_WORD} line (a chat reply): the planning of {vid} may have changed since that page was built")
        + " - an entry is commented on the page of the planning as it is now" for n, cid, vid in held] + [
        f"FAIL: {len(held)} comment(s) on an entry of another version of a planning - {path} is unchanged; build the page again, ask him "
        f"to comment that page, then read the text it copies"]


def in_words(s, doc):
    """(Task 2, read --db) One copied line with its fixed words in the file's language (doc["lang"]): a line that reads in
    the other vocabulary gets the file's words for them, the owner's words and the letters untouched; any other line (the
    file's words, none, or no shape the page writes: read() judges it) comes back as it is."""
    fv = VOCAB[doc.get("lang", "fr")]
    ov = VOCAB[OTHER_LANG[fv.lang]]
    if ov.stamp_re.match(s):
        return fv.stamp + s[len(ov.stamp):]
    if ov.sent_re.match(s):
        return fv.sent + s[len(ov.sent):]
    if ov.remark_re.match(s):
        return fv.remark + s[len(ov.remark):]
    item = re.match(r"^([QVCD][0-9]+\s*:\s*)(.*)$", s)  # ANSWER_RE, its head kept as written
    if not item:
        return s
    head, rhs = item.groups()
    if head[0] == "Q":
        default, other, moot = ov.default_re.match(rhs), ov.other_re.match(rhs), ov.moot_re.match(rhs)
        if default:
            rhs = f"{fv.default} {default.group(1)}"
        elif other:
            rhs = with_words(fv.other if other.group(1) == ov.other else fv.unclear, other.group(2) or "")
        elif moot:
            rhs = f"{fv.moot} ({moot.group(1)} ≠ {moot.group(2)})"
    elif head[0] == "V" and ov.verdict_re.match(rhs):
        verdict = ov.verdict_re.match(rhs)
        rhs = with_words(fv.ok if ov.verdicts[verdict.group(1)] == "ok" else fv.fix, verdict.group(2) or "")
    elif head[0] == "D" and ov.off_re.match(rhs):
        rhs = with_words(fv.off, ov.off_re.match(rhs).group(1) or "")
    elif head[0] == "C":
        cid = re.match(r"C[0-9]+", head).group()
        comment, why = read_comment(cid, rhs, *anchors_of(doc), voc=ov)
        if not why and read_comment(cid, rhs, *anchors_of(doc), voc=fv)[1]:
            rhs = comment_text(comment, fv)
    return head + rhs


def read_answers(text, doc):
    """The pasted text, judged against the checked questions file the page was built from.
    -> (fails, got): fails = sorted (line, message); got = {"q": {id: answer}, "v": {id: answer}, "c": {id: comment},
    "d": {id: answer}, "g": {id: {"said", "line"}}, "remark", "validated", "ident", "refused"}, an answer = {"kind", "letter", "words", "rhs", "line"}
    (an item's kind: `ok` or `fix`), a comment = read_comment's, with its "line"; "ident" = the `page-id` line read (Pass 53:
    {"fp", "seeds", "v", "jobs", "line"}; "jobs" = {its `job=`, None when it has none}: Pass 80), None when the text has
    none; "refused" = the ids of the questions whose line is refused. "validated" = the date of the stamp of this kind of
    folder, `VALIDÉ` or, with nothing to validate, `ENVOYÉ`; "g" = his version of each diagram he changed (drawn_by_him()),
    judged alone here, then set beside the file's by take_diagrams().
    (English words, Task 2) Each line is read in either vocabulary, the file's first; an answer's "rhs" is in the file's
    words (its fixed word replaced when the line wrote the other one's); a refusal names the words of the line's vocabulary,
    the file's when it reads in neither; the labels it names are the file's."""
    kinds = questions, decisions, items, *_, plannings = anchors_of(doc)
    asked = [v["id"] for v in doc["items"] if not v["info"]]  # (planning) the items a verdict is asked on
    sends = nothing_to_validate(doc)  # its stamp is `ENVOYÉ`, else `VALIDÉ`: the other word is refused
    fv = VOCAB[doc.get("lang", "fr")]  # the file's words: what read writes back
    ov = VOCAB[OTHER_LANG[fv.lang]]
    got = {"q": {}, "v": {}, "c": {}, "d": {}, "g": {}, "remark": None, "validated": None, "ident": None, "refused": set()}
    fails, where, refused = [], {}, got["refused"]
    lines = [raw.rstrip() for raw in LINE_RE.split(unicodedata.normalize("NFC", text))]
    drawn = {n: diagram_line(raw) for n, raw in enumerate(LINE_RE.split(text), 1)}  # as pasted: NFC moves no line end
    diagrams = [v["id"] for v in doc["items"] if v["diagram"]]
    from_page = any(s.startswith(IDENT_WORD) for s in lines)
    end = max([n for n, s in enumerate(lines, 1) if s] or [0])
    # the last answer line: (O22) a `chat-id` line is an identity line as a `page-id` one is
    last = max([n for n, s in enumerate(lines, 1) if s and not s.startswith((IDENT_WORD, "chat-id"))] or [0])

    def fail(n, message):
        fails.append((n, message))

    for n, s in enumerate(lines, 1):
        if not s:
            continue
        item = ANSWER_RE.match(s)
        # (Task 2) the vocabulary whose stamp word opens the line, whose remark shape it has (None: neither)
        sv = next((v for v in (VOCAB["fr"], VOCAB["en"]) if s.startswith(v.stamp) or s.split()[0] == v.sent), None)
        rv = next((v for v in (VOCAB["fr"], VOCAB["en"]) if v.remark_re.match(s)), None)
        if s.startswith((IDENT_WORD, "chat-id")):
            # (O22) a `chat-id` line (confirm prints it) is read as a `page-id` line is, its refusals naming its word
            word, shape = (IDENT_WORD, IDENT_RE) if s.startswith(IDENT_WORD) else ("chat-id", CHAT_RE)
            ident = shape.match(s)
            pairs = re.findall(r" (V[0-9]+)=([0-9a-f]{16})", ident.group(4)) if ident else []
            if IDENT_WORD in where:
                fail(n, f"a second {word} line (first line {where[IDENT_WORD]}) - expected one, as the page writes it")
            elif not ident or len(pairs) != len(dict(pairs)):
                fail(n, f"the {word} line is not written as the page writes it - expected {IDENT_TEXT}" if word == IDENT_WORD
                     else f"the {word} line is not written as confirm prints it - expected it as printed")
            elif n != end:
                fail(n, f"the {word} line is not the last line - expected it last, as the page writes it")
            else:
                got["ident"] = {"fp": ident.group(1), "seeds": {"" if ident.group(2) == "-" else ident.group(2)},
                                "v": dict(pairs), "jobs": {ident.group(3)}, "line": n,
                                "via": "page" if word == IDENT_WORD else "chat"}
            where.setdefault(IDENT_WORD, n)
        elif other_stamp(s, sends):
            had, want = (sv.stamp, sv.sent) if sends else (sv.sent, sv.stamp)
            fail(n, f"{'an' if had == 'ENVOYÉ' else 'a'} {had} line, but {FILE_NAME} holds {'nothing' if sends else 'something'} to validate - "
                    f"expected `{want} <YYYY-MM-DD HH:MM>`, as its page writes it")
        elif sv:
            word, stamp = (sv.sent, sv.sent_re.match(s)) if sends else (sv.stamp, sv.stamp_re.match(s))
            try:
                ok = bool(stamp) and bool(datetime.datetime.strptime(stamp.group(1), "%Y-%m-%d %H:%M"))
            except ValueError:
                ok = False
            if not ok:
                fail(n, f"the {word} line is not written `{word} <YYYY-MM-DD HH:MM>` with a real date - "
                        "expected the line as the page copied it")
            elif n != last:
                fail(n, f"the {word} line is not the last line - expected it last (only the {IDENT_WORD} line after it), "
                        f"as the page writes it")
            else:
                got["validated"] = stamp.group(1)
        elif rv:
            remark = rv.remark_re.match(s)
            if not remark.group(1):
                fail(n, f"`{rv.remark} :` holds no words - expected the remark after the colon (the page writes "
                        "no line for an empty remark)")
            elif got["remark"] is not None:
                fail(n, f"a second `{rv.remark}` line (first line {where['remarque']}) - expected one")
            else:
                got["remark"], where["remarque"] = remark.group(1), n
        elif drawn[n]:
            (vid, said), mark = drawn[n], drawn[n][0] + " diagram"
            state, why = drawn_by_him(said) if vid in diagrams else (None, "")
            if vid not in diagrams:
                fail(n, f"{vid} is no diagram of {FILE_NAME} - expected this line only after the verdict of one of {', '.join(diagrams) or '(none)'}")
            elif mark in where:
                fail(n, f"{vid} already has a diagram line (line {where[mark]}) - expected one line per item")
            elif why:
                fail(n, f"{vid}: {why}")
            else:
                got["g"][vid] = {"said": state, "line": n}
            where.setdefault(mark, n)
        elif not item:
            fail(n, f"no line the page writes - expected {fv.sent_shapes if sends else fv.shapes}")
        elif item.group(1) in where:
            fail(n, f"{item.group(1)} already has a line (line {where[item.group(1)]}) - expected one line per item")
        else:
            iid, rhs = item.group(1), item.group(2)
            where[iid] = n
            answer = {"kind": None, "letter": None, "words": "", "rhs": rhs, "line": n}
            if iid.startswith("V"):
                vv = fv if fv.verdict_re.match(rhs) or not ov.verdict_re.match(rhs) else ov  # the line's vocabulary
                verdict = vv.verdict_re.match(rhs)
                if iid in items and iid not in asked:
                    fail(n, f"{iid} is shown for information: no verdict is asked on it - expected no line for it")
                elif iid not in items:
                    fail(n, f"{iid} is no item to validate of {FILE_NAME} - expected one of {', '.join(asked) or '(none)'}")
                elif not verdict:
                    fail(n, f"{iid}: no verdict the page writes - expected {fv.verdict_text}")
                else:
                    kind, words = vv.verdicts[verdict.group(1)], verdict.group(2) or ""
                    answer.update(kind=kind, words=words)
                    if vv is not fv:  # written in the file's words (R6)
                        answer["rhs"] = with_words(fv.ok if kind == "ok" else fv.fix, words)
                    got["v"][iid] = answer
                continue
            if iid.startswith("C"):
                if not C_ID_RE.match(iid):
                    fail(n, f"`{iid}` is no comment id the page writes - expected `C01`, `C02`…: C, then two digits "
                            f"at least, from 01")
                    continue
                comment, why = read_comment(iid, rhs, *kinds, voc=fv)
                if why:  # (Task 2) read in the other vocabulary; refused in both: the refusal of the one it leans to
                    alt, why_alt = read_comment(iid, rhs, *kinds, voc=ov)
                    if not why_alt:
                        comment, why = alt, None
                    elif leans(rhs, ov, fv, plannings) and not leans(rhs, fv, ov, plannings):
                        why = why_alt
                if why:
                    fail(n, why)
                else:
                    got["c"][iid] = dict(comment, line=n)
                continue
            if iid.startswith("D"):
                dv = fv if fv.off_re.match(rhs) or not ov.off_re.match(rhs) else ov  # the line's vocabulary
                off = dv.off_re.match(rhs)
                if iid not in decisions:
                    fail(n, f"{iid} is no own decision of {FILE_NAME} - expected one of {', '.join(decisions) or '(none)'}")
                elif not off:
                    fail(n, f"{iid}: no answer the page writes for an own decision - expected `{fv.off}` "
                            f"or `{fv.off} — <words>`")
                else:
                    answer.update(kind="off", words=off.group(1) or "")
                    if dv is not fv:  # written in the file's words (R6)
                        answer["rhs"] = with_words(fv.off, answer["words"])
                    got["d"][iid] = answer
                continue
            q = questions.get(iid)
            if q is None:
                fail(n, f"{iid} is no question of {FILE_NAME} - expected one of {', '.join(questions) or '(none)'}")
                continue
            pick = PICK_RE.match(rhs)
            # (Task 2) the line's vocabulary: the file's, unless the line holds the other one's fixed word (a letter has none)
            lv = ov if not pick and any(r.match(rhs) for r in (ov.default_re, ov.other_re, ov.moot_re)) else fv
            default, other, moot = lv.default_re.match(rhs), lv.other_re.match(rhs), lv.moot_re.match(rhs)
            dep = q["depends"]
            # (Pass 84) the letters judged by letters_of(), the one reading: a list without the label, an unknown, a repeated
            # or an unsorted letter refused; `par défaut` judged so only when it names several (one: as before)
            said = pick.group(1) if pick else default.group(1) if default and ", " in default.group(1) else ""
            why = letters_of(q, said)[1] if said else ""
            if why:
                fail(n, why)
            elif pick:
                answer.update(kind="letter", letter=pick.group(1), words=pick.group(2) or "")
            elif default and default.group(1) == q["advice"]:
                answer.update(kind="default", letter=q["advice"])
            elif default:
                # (audit 2026-12-23, S5) the advice moved since: a chat reply restating the decision the file holds stands,
                # as answer_of() reads it, the letter alone; a refusal never proposes another letter than the line's
                his, held = default.group(1), fv.default_re.match(unicodedata.normalize("NFC", q["seen"]["votre decision"]["value"]))
                known = all(x in q["letters"] for x in his.split(", "))
                if known and held and held.group(1) == his and not from_page:
                    answer.update(kind="letter", letter=his)
                else:
                    fail(n, f"`{lv.default} {his}`, but " + (
                        f"{iid} has no advice (`{fv.shown['mon conseil']}{fv.colon}{fv.none}`) - expected a choice, "
                        f"`{lv.other}` or `{lv.unclear}`" if not q["advice"] else
                        f"the advice of {iid} is {q['advice']} - expected `{iid} : {his}` if that is his choice" if known else
                        f"{iid} has no choice {his} - expected one of {', '.join(q['letters'])}"))
            elif other:
                answer.update(kind="autre" if other.group(1) == lv.other else "flou", words=other.group(2) or "")
            elif moot and dep and moot.groups() == dep[:2]:
                answer.update(kind="moot")
            elif moot:
                fail(n, f"`{lv.moot}`, but " + (f"{iid} depends on {dep[0]}={dep[1]} - expected "
                                                f"`{lv.moot} ({dep[0]} ≠ {dep[1]})`" if dep else
                                                f"{iid} has no « {fv.shown['depend de']} » - expected a choice, `{lv.other}` "
                                                f"or `{lv.unclear}`"))
            else:
                fail(n, f"{iid}: no answer the page writes - expected one of: a choice letter "
                        f"({', '.join(q['letters'])}), `<letter> — <words>`"
                        + (", several letters in alphabetical order joined by `, ` (`A, C`)" if q["multi"] else "")
                        + (f", `{lv.default} {q['advice']}`" if q["advice"] else "")
                        + f", `{lv.other}`, `{lv.unclear}` (each optionally followed by ` — <words>`)"
                        + (f", `{lv.moot} ({dep[0]} ≠ {dep[1]})`" if dep else ""))
            if answer["kind"]:
                answer["lang"] = lv.lang  # the words of a later refusal on this line (below)
                if lv is not fv:  # written in the file's words (R6): its fixed word alone replaced
                    answer["rhs"] = (f"{fv.default} {default.group(1)}" if default else
                                     f"{fv.moot} ({moot.group(1)} ≠ {moot.group(2)})" if answer["kind"] == "moot" else
                                     with_words(fv.other if answer["kind"] == "autre" else fv.unclear, answer["words"]))
                got["q"][iid] = answer
            else:
                refused.add(iid)

    for vid, g in got["g"].items():  # the verdict and the version it stands on go together: neither is ever read without the other
        if vid not in where:
            fail(g["line"], f"{vid}: his diagram, and no verdict line of {vid} - expected `{vid} : {fv.ok}` or `{vid} : {fv.fix}` too, as the page writes them")
    # the page writes `sans objet` exactly when the named question gives no such letter
    for iid, answer in got["q"].items():
        dep = questions[iid]["depends"]
        if not dep or dep[0] in refused:
            continue
        other = got["q"].get(dep[0])
        met = bool(other) and dep_met(dep, other["kind"], other["letter"])
        moot_word = VOCAB[answer.get("lang", fv.lang)].moot  # (Task 2) the line's word, the file's label
        if answer["kind"] == "moot" and met:
            fail(answer["line"], f"{iid} is written `{moot_word}`, but {dep[0]} is answered {dep[1]}: its "
                                 f"« {fv.shown['depend de']} » {dep[0]}={dep[1]} is met - expected an answer for {iid}")
        elif answer["kind"] != "moot" and not met:
            fail(answer["line"], f"{iid} is answered, but its « {fv.shown['depend de']} » {dep[0]}={dep[1]} is not met "
                                 f"({dep[0]} is not answered {dep[1]}) - expected `{moot_word} ({dep[0]} ≠ {dep[1]})`")
    return sorted(fails), got


def ruling(answer, lang="fr"):
    """The register's Ruling cell: the contract state without the words. (Task 2) `lang`: the file's; an English file writes
    `decided other` where a French one writes `decided autre`, every other cell the same."""
    kind = answer["kind"] if answer else None
    if kind == "letter":
        return f"decided {answer['letter']}"
    if kind == "default":
        return f"decided {answer['letter']} (default)"
    return {"autre": VOCAB[lang].decided_other, "moot": "moot"}.get(kind, "open")


def contract(doc, got):
    """One line per item for the calling skill, each kind in id order: the questions, the items to
    validate, the comments, the own decisions; the last line says the validation, or, with nothing to validate, the
    sending (`sent:`). No line for an item shown for information. After a diagram's, one line per change he made on it."""
    out = []
    for q in sorted(doc["questions"], key=lambda q: number(q["id"])):
        a, qid = got["q"].get(q["id"]), q["id"]
        kind, words = (a["kind"], a["words"]) if a else (None, "")
        if kind == "letter":
            out.append(f"{qid}: decided {a['letter']}" + (f" — {words}" if words else ""))
        elif kind == "default":
            out.append(f"{qid}: decided {a['letter']} (default)")
        elif kind == "autre":
            out.append(f"{qid}: decided autre" + (f" — {words}" if words else ""))
        elif kind == "flou":
            out.append(f"{qid}: open — pas clair" + (f": {words}" if words else ""))
        elif kind == "moot":
            out.append(f"{qid}: moot ({q['depends'][0]} ≠ {q['depends'][1]})")
        else:
            out.append(f"{qid}: open — unanswered")
    for v in sorted((v for v in doc["items"] if not v["info"]), key=lambda v: number(v["id"])):
        a = got["v"].get(v["id"])
        out.append(f"{v['id']}: open — unreviewed" if not a else f"{v['id']}: {a['kind']}" + (f" — {a['words']}" if a["words"] else ""))
        out += diagram_told(v, got["g"][v["id"]]) if v["id"] in got["g"] else []
    for cid in sorted(got["c"], key=number):
        c = got["c"][cid]
        out.append(f"{cid}: {REQUESTS[c['request']]} {c['anchor']} " + (c["place"] or f"« {c['excerpt']} »")
                   + (f" → « {c['new']} »" if c["new"] else "") + (f" — {c['words']}" if c["words"] else ""))
    for d in sorted(doc["decisions"], key=lambda d: number(d["id"])):
        a = got["d"].get(d["id"])
        out.append(f"{d['id']}: kept" if not a else f"{d['id']}: open — décoché" + (f": {a['words']}" if a["words"] else ""))
    if got["remark"] is not None:
        out.append(f"remark: {got['remark']}")
    out.append(f"{'sent' if nothing_to_validate(doc) else 'validated'}: {got['validated'] or 'no'}")
    return out


def with_value(raw, value):
    """A label line of a question, its value replaced; the quote mark, bullet and label kept as written."""
    quote = QUOTE_RE.match(raw)
    content = quote.group(1)
    start = quote.start(1) + len(content) - len(content.lstrip())
    label = LABEL_RE.match(content.strip())
    return raw[:start + label.start(2)].rstrip() + (" " + value if value else "")


def with_ruling(raw, value, col=None):
    """A register row, its last cell (Ruling) replaced. A row of one cell is left alone. (D05) `col`: the place of `Ruling`
    when the header names a column after it: that cell is replaced, what stands after it is kept."""
    row = raw.rstrip()
    bars = [m.start() for m in CELL_RE.finditer(row)]
    if col is not None and len(bars) > col + 1:
        return row[:bars[col] + 1] + " " + value + " " + row[bars[col + 1]:]
    closed = row.endswith("|")
    body = row[:-1] if closed else row
    cut = body.rfind("|")
    if "|" not in body[:cut]:
        return raw
    return body[:cut + 1] + " " + value + (" |" if closed else "")


def write_back(text, doc, got):
    """-> the new text of questions.md: what an earlier read wrote is removed, the answers written.
    Each line keeps its own line end; an added line takes the file's first one (LF when none). (Task 2) Every line it adds,
    removes or fills is in the file's words (VOCAB[doc["lang"]]): `VALIDÉ` / `VALIDATED`, `Empreinte` / `Fingerprint`,
    `**Votre décision :**` / `**Your decision:**`, `decided autre` / `decided other`. (planning) Nothing is written under an
    item shown for information; nothing at all when the page asks nothing (nothing_to_validate()). (O34) An item of got["keep"]
    keeps its lines; got["typed"], the time of the words he typed, is written in the place of the stamp (TYPED_RE)."""
    if nothing_to_validate(doc):
        return text
    voc = VOCAB[doc.get("lang", "fr")]
    parts = re.split(r"(\r\n|\n|\r)", text)
    lines, ends = parts[0::2], parts[1::2] + [""]
    nl = ends[0] or "\n"
    change, drop, add = {}, set(), {}  # line number -> new text; numbers removed; number -> lines added after it

    def fill(field, value):
        """(D04) A label's value replaced whole: the lines it ran on to go with it, or they would read as the new value's."""
        change[field["line"]] = with_value(lines[field["line"] - 1], value)
        drop.update(range(field["line"] + 1, field.get("end", field["line"]) + 1))

    for q in doc["questions"]:
        a, field = got["q"].get(q["id"]), q["seen"]["votre decision"]
        fill(field, a["rhs"] if a else "")
        earlier = q["seen"].get("votre reponse precedente")
        if a and earlier and earlier["value"]:
            # reopened, now answered: the earlier answer is emptied (the line stays), or the file
            # would hold both labels filled, which build refuses (grammar § 5, rule 13)
            fill(earlier, "")
    for v in doc["items"]:  # the verdict as pasted; emptied when the text has no line for the item (grammar § 9)
        if v["info"] or v["id"] in got.get("keep", ()):
            continue
        a, field = got["v"].get(v["id"]), v["seen"]["votre verdict"]
        fill(field, a["rhs"] if a else "")
        # under a verdict, the item's own fingerprint on a line of its own (Pass 21, audit A-001: `build` takes the verdict
        # only while the item is the same; `à corriger` on a diagram: of its drawing too, lint()'s `fix_fp`); the verdict line
        # itself is left whole (a caller reads it so)
        drop.update(f["line"] for f in v["fields"] if key(f["label"]) == voc.mark_key)
        if a:
            raw = lines[field["line"] - 1]
            add[field["line"]] = [raw[:raw.index("**")] + f"**{voc.mark}{voc.colon.rstrip()}** " + v["fix_fp" if a["kind"] == "fix" else "fp"]]
    rulings = {q["id"]: ruling(got["q"].get(q["id"]), voc.lang) for q in doc["questions"]}
    rulings.update({d["id"]: "open" if d["id"] in got["d"] else "kept" for d in doc["decisions"]})
    for rid, n in doc["rows"]:
        if rid in rulings:
            change[n] = with_ruling(lines[n - 1], rulings[rid], doc["ruling_col"])
    for d in doc["decisions"]:
        n = d["line"]
        while n < len(lines) and voc.own_answer_re.match(lines[n]):  # lines[n] is line n + 1
            n += 1
            drop.add(n)
        if d["id"] in got["d"]:
            add[d["line"]] = ["  " + voc.own_answer + " " + got["d"][d["id"]]["rhs"]]
    top = doc["title_line"] or 0  # the line after the title; line 1 when there is no title
    for at in {0, top}:  # (D01) line 1 too: a title written since below the line an earlier read left there
        if at < len(lines) and (voc.stamp_re.match(lines[at].rstrip()) or TYPED_RE.match(lines[at].rstrip())):
            drop.add(at + 1)
    if got["validated"]:
        add.setdefault(top, []).insert(0, voc.stamp + " " + got["validated"])
    elif got.get("typed"):
        add.setdefault(top, []).insert(0, "CHAT " + got["typed"])
    out = [[s, nl] for s in add.get(0, [])]
    for n, (line, end) in enumerate(zip(lines, ends), 1):
        if n not in drop:
            out.append([change.get(n, line), end])
        out += [[s, nl] for s in add.get(n, [])]
    for i, item in enumerate(out):  # only the last line has no line end
        item[1] = "" if i == len(out) - 1 else item[1] or nl
    return "".join(s + end for s, end in out)


def record_of(doc):
    """(O34) What the file holds of his answers: each question's by what it decides (`par défaut A` = `A`), each item's verdict with its
    `Empreinte`, each unticked own decision."""
    return ([(q["id"], q["seed"][1:] if q["seed"] and q["seed"][0] in ("letter", "default") else q["seen"]["votre decision"]["value"])
             for q in doc["questions"]] + [(d["id"], d["answer"]) for d in doc["decisions"]]
            + [[v["id"]] + [(v["seen"].get(k) or {}).get("value") for k in ("votre verdict", ITEM_MARK)] for v in doc["items"]])


def identity(doc):
    """(Pass 53, audit 2026-11-11 f F2) The version of the page `build` would write from this file NOW: its fp, its seed
    (which moves after any `read`: it hashes the answers written in the file) and each item's own fingerprint, from its
    file as it is now (the `Empreinte` `read` would write, never the one already in the file)."""
    return {"fp": fingerprint(doc), "seed": second_round(doc)[0], "v": {v["id"]: v["fp"] for v in doc["items"]}}


def version_gaps(ident, doc, job=None):
    """-> what differs between the version of the page a text answers (`ident`: its fp, every seed it carries, its item
    versions, or None when unknown; the jobs it names, Pass 80) and identity(doc): one phrase each, [] when it is this
    version. `job`: this folder's identity, when it holds one: a text naming none answers a page built before it."""
    now, gaps = identity(doc), []
    if job and None in ident.get("jobs", ()):
        gaps.append(f"the text names no job (a page built before its {JOB_NAME}, now job {job})")
    if ident["fp"] != now["fp"]:
        gaps.append(f"the page changed since the text was copied (fp {ident['fp']}, now {now['fp']})")
    if ident["v"] is not None:
        moved = sorted((k for k in set(ident["v"]) | set(now["v"]) if ident["v"].get(k) != now["v"].get(k)), key=number)
        if moved:
            gaps.append(f"{', '.join(moved)} changed since the page was copied: build the page again and ask him again")
    seeds = sorted(set(ident["seeds"]) - {now["seed"]}, key=str)
    if seeds:
        gaps.append(f"the answers in {FILE_NAME} changed since the page was built (by a read, a reopened question or another round: seed "
                    f"{', '.join('(none)' if s is None else s or '-' for s in seeds)}, now {now['seed'] or '-'})")
    return gaps


def told_apart(pasted, doc, versions=None):
    """(O34, D4) What a page's text says otherwise than questions.md, once his typed words or the AI's corrections moved it on -> one
    phrase per line, in the file's order: the AI asks him these once. An answer counts by what it decides (`par défaut A` = `A`); one
    asked again shows the earlier one; a verdict given on another version (`versions`: {Vnn: fingerprint}, None: unknown) is always told."""
    voc, said, out = VOCAB[doc.get("lang", "fr")], {}, []
    for raw in LINE_RE.split(unicodedata.normalize("NFC", pasted)):
        s = in_words(raw.rstrip(), doc)
        line, remark = ANSWER_RE.match(s), voc.remark_re.match(s)
        if line or remark:
            said.setdefault(line.group(1) if line else voc.remark, line.group(2) if line else remark.group(1))

    def told(iid, held):
        there = said.pop(iid, "")
        out.append(f"{iid}: that page says {f'« {there} »' if there else 'nothing'}, {FILE_NAME} holds {held}")

    def same(a, b):
        return a == b or bool(a and b) and {a[0], b[0]} == {"letter", "default"} and a[1:] == b[1:]

    moot = moot_ids(doc)
    for q in sorted(doc["questions"], key=lambda q: number(q["id"])):
        held, his = q["seen"]["votre decision"]["value"], answer_of(q, said.get(q["id"], ""))
        if said.get(q["id"], "") == held or his and same(his, q["seed"]) or q["id"] in moot and (not his or his[0] == "moot"):
            said.pop(q["id"], None)
        else:
            told(q["id"], f"« {held} »" if held else f"no answer: asked again, he had said « {q['prev']} »" if q["prev"] else "no answer")
    for v in sorted((v for v in doc["items"] if not v["info"]), key=lambda v: number(v["id"])):
        moved = versions is not None and v["id"] in versions and versions[v["id"]] != v["fp"]
        if said.get(v["id"], "") == v["verdict"] and not moved and not v.get("stale"):
            said.pop(v["id"], None)
        else:
            told(v["id"], (f"« {v['verdict']} »" if v["verdict"] else "no verdict") + (", the document changed since that page" if moved or v.get("stale") else ""))
    for d in doc["decisions"]:
        held = d["answer"] if d["answer"] is not None and voc.off_re.match(d["answer"]) else ""
        if said.get(d["id"], "") == held:
            said.pop(d["id"], None)
        else:
            told(d["id"], f"« {held} »" if held else "it ticked")
    gone = [iid for iid in said if iid[0] in "QVD"]
    for iid in said if gone or out or doc["typed"] else ():  # an id the file holds no more; his comments and his remark, kept in no file
        out.append(f"{iid}: that page says « {said[iid]} », {FILE_NAME} holds no such line")
    return out


def not_taken(path, gaps, apart, where):
    """(O34, D4) The refusal of a page's text the record moved on from: why, then each line to ask him about."""
    return [f"FAIL {where}: {gap.replace(': build the page again and ask him again', '')}" for gap in gaps] + [f"FAIL {where}: {x}" for x in apart] + [
        f"FAIL: this text answers another version of the page - {path} is unchanged; ask him once, in the chat, about each question and each "
        f"correction that differs above, `read` his reply as typed words (no {IDENT_WORD} line), then run `route`: a document to approve is shown "
        f"to him again by what it says, never approved by that reply (the same answers read twice change nothing and are read)"]


def overtaken(ident, doc, base):
    """(O34) Whether a copied text (`ident`: an IDENT_RE match) is the one of the page standing in the folder, that page overtaken since
    by words he typed or by a corrected file: read() then says which lines differ."""
    there = page_there(base, doc) if doc else None
    return bool(there and there[:2] == (ident.group(1), ident.group(2).strip("-")) and (doc["typed"] or there[0] != fingerprint(doc)))


def keep_seen(base, doc, versions=None):
    """(real-use 2026-12-18) After a read that wrote questions.md: a byte copy of each text item's file (`.md`, `.txt`) as
    seen\\<Vnn><ext>, replacing the earlier copy of that item; anything else in seen\\ is left as it is. The product's own,
    disposable copy (the next page marks what changed since: item_html); a copy that cannot be written is left out (nothing
    is marked then), never a refusal: the answers are already written. (O34) Only the version the text names (`versions`: {Vnn:
    fingerprint}, None: every one, as the documents' fp says), never a later one; never after words he typed, which name none."""
    for v in doc["items"]:
        if v["text"] is None or not v["file"] or versions is not None and versions.get(v["id"]) != v["fp"]:
            continue
        try:
            with open(os.path.join(base, v["file"]), "rb") as f:
                data = f.read()
            os.makedirs(os.path.join(base, SEEN_DIR), exist_ok=True)
            write_file(os.path.join(base, SEEN_DIR, v["id"] + os.path.splitext(v["file"])[1].lower()), data)
        except (OSError, UsageError):
            pass


def read(folder, ident=None, same_page=False):
    """The `read --paste` command. -> (exit code, lines to print). Everything is judged before
    anything is written: a refusal leaves questions.md byte for byte as it was. `ident` (from read_db): the version of
    the page the documents answer; otherwise the text's `page-id` line (Pass 53). A text answering another version is
    refused whole unless reading it changes nothing (the same answers read again); a text with no `page-id` line is a
    draft: its VALIDÉ is left out, one `draft:` line says why. (Pass 80) A text or documents naming another job than this
    folder's validation.id are refused whole, one line; naming none beside a validation.id: another version. (audit
    2026-12-23, S3) One case has its own line: a text copied from a page of these very questions, in a folder never read (built
    again, or its validation.id lost); `same_page` (his word that he answered that page) then takes it, no other text.
    (planning) A comment on an entry of a planning that changed since its page was built: refused whole (entry_guard()). A
    folder with nothing to validate (nothing_to_validate()): its answers are said, ending on `sent:`, and nothing is written.
    (owner S2) His version of a diagram replaces its data file exactly when the item's verdict is written, last, the earlier file
    kept first (save_his_version()); only on the diagram he was shown (diagram_guard()). A second text of a page already read, his
    diagram changed again on it (diagram_again()), is taken too, its other answers being the ones the file holds (answers_apart())."""
    path, text = read_questions(folder)
    if inside_skill(folder):
        raise UsageError(f"'{folder}' is inside the skill's own folder, where read must write nothing - "
                         f"expected a validation folder, or a copy of the example made outside the skill")
    base = os.path.dirname(path)
    names = os.listdir(base)
    answers = os.path.join(base, ANSWERS_NAME)
    if ANSWERS_NAME not in names:
        near = [n for n in names if n.casefold() == ANSWERS_NAME]
        hint = f" (found '{near[0]}': the name is all lower case)" if near else ""
        raise UsageError(f"no {ANSWERS_NAME} in '{folder}'{hint} - expected the owner's pasted text, "
                         f"saved as <folder>/{ANSWERS_NAME}")
    try:
        with open(answers, "rb") as f:
            pasted = f.read().decode("utf-8-sig")
        with open(path, "rb") as f:
            bom = f.read(3) == b"\xef\xbb\xbf"
    except OSError as ex:
        raise UsageError(f"cannot read {ex.filename}: {ex.strerror}") from ex
    except UnicodeDecodeError as ex:
        raise UsageError(f"{answers} is not UTF-8 (byte {ex.start}) - expected the pasted text saved as UTF-8") from ex

    fails, _, stats = lint(text, base)
    if fails:
        return 1, [f"FAIL {FILE_NAME}:{line}: {message}" for line, message in fails] + [
            f"FAIL: {len(fails)} structure error(s) in {path} - nothing written; fix each named line, "
            f"then build and send the page again (grammar: references/grammar.md)"]
    doc = stats["doc"]
    sends = nothing_to_validate(doc)  # (planning) `sent:` in place of `validated:`, and questions.md never written
    refused, got = read_answers(pasted, doc)
    by_id, voc_of = {v["id"]: v for v in doc["items"]}, VOCAB[doc.get("lang", "fr")]
    # (Pass 80, T13) the job the text or the documents answer, against this folder's validation.id: another job's
    # answers are refused whole, one line, whatever they hold (the same questions in two folders share fp and seed)
    carried = (ident or got["ident"] or {}).get("jobs") or set()
    job = (job_of(base) or (None,))[0]
    other = sorted(j for j in carried if j is not None and j != job)
    his = got["ident"] if ident is None and (got["ident"] or {}).get("via") == "page" else None
    earlier = ((job_of(base) or (None, None, None))[2] or (None,))[0]  # validation.id names it another validation (T23): never a twin
    # (his version of a diagram) the file as that page showed it, when a text of that page was read before: else the file itself
    shown = (ident or got["ident"] or {}).get("v") or {}
    then = doc_before(doc, base, [vid for vid, g in got["g"].items() if diagram_read_before(by_id[vid], g["said"])
                                  or diagram_again(base, by_id[vid], shown.get(vid))], shown) if got["g"] and shown else doc
    # with his word (same_page), a folder read since is told the ordinary version lines below: nothing of his can change there
    twin = (bool(other and his) and earlier not in other and (same_page or not identity(doc)["seed"])
            and not version_gaps(dict(his, jobs=set(), **({"seeds": set()} if same_page else {})), then))
    if twin and not same_page:
        return 1, [f"FAIL: this text answers the same questions, copied from a page built under another {JOB_NAME} (job "
                   f"{', '.join(other)}; this folder's job: {job or 'none'}): this folder may have been built again, or its {JOB_NAME} "
                   f"lost - {path} is unchanged; ask him in one line whether the page he answered is « {doc['title'] or os.path.basename(base)} », "
                   f"for this very subject; on his yes, the same command with --same-page takes this text; on his no, never"]
    if other and not twin:
        return 1, [(f"FAIL: these documents were written by another validation page (job {', '.join(other)}; this "
                    f"folder's job: {job or 'none'}) - {path} is unchanged; export the artifact of this folder's own page "
                    f"(publish the page built here, if not)") if ident is not None else
                   (f"FAIL: this text was copied from another validation (job {', '.join(other)}; this folder's job: "
                    f"{job or 'none'}) - {path} is unchanged; run `confirm` again in this folder and show him the new message")
                   if (got["ident"] or {}).get("via") == "chat" else
                   (f"FAIL: this text was copied from another validation page (job {', '.join(other)}; this folder's "
                    f"job: {job or 'none'}) - {path} is unchanged; paste the text copied from this folder's own page "
                    f"({os.path.join(base, PAGE_NAME)}), never another page's")]
    if ident is not None and got["ident"] is not None:  # the documents carry the version; no document writes this line
        refused.append((got["ident"]["line"], f"a {IDENT_WORD} line among the documents' lines - the page writes it in "
                                              f"the copied text only"))
    # (Pass 74) a text holding no page-id line at all (a chat reply, SKILL.md § 3) is fixed by its lines, never by a copy
    chat = ident is None and not any(s.startswith((IDENT_WORD, "chat-id")) for s in LINE_RE.split(unicodedata.normalize("NFC", pasted)))
    # (planning) an entry's comment, on the version of the planning it was written on; a `page-id` line there and not taken is
    # one of `refused`, said below; the documents of a database hold no item's version, their fp (this file's) covers each
    said_id = ident or got["ident"]
    if said_id is not None or chat:
        versions = (None if said_id is None or said_id.get("via") == "chat" else said_id["v"] if said_id["v"] is not None else
                    identity(doc)["v"] if said_id["fp"] == fingerprint(doc) else {})
        guard = entry_guard(pasted, doc, versions, ANSWERS_NAME, path) or diagram_guard(pasted, doc, versions, ANSWERS_NAME, path)
        if guard:
            return 1, guard
        if versions is not None:
            refused = sorted(refused + take_diagrams(doc, got, versions, base))
        elif chat:
            refused = sorted(refused + [(g["line"], f"{vid}: a diagram is changed on the page alone, never by words typed in the chat - remove this line")
                                        for vid, g in got["g"].items()])
    # (O22) a chat confirmation: the text ends on the `chat-id` line `confirm` printed (his yes or no per changed item,
    # given in the chat, SKILL.md § 3). Read only while the folder is still that correction round, every item and every
    # decided question restated; `read` writes its VALIDÉ (the time of this reading), never the text
    via_chat = ident is None and (got["ident"] or {}).get("via") == "chat"
    if via_chat:
        stamp_at = next((n for n, s in enumerate(LINE_RE.split(unicodedata.normalize("NFC", pasted)), 1)
                         if s.startswith((VOCAB["fr"].stamp, VOCAB["en"].stamp))), None)
        if stamp_at:
            word = next(v.stamp for v in (VOCAB["fr"], VOCAB["en"]) if LINE_RE.split(unicodedata.normalize("NFC", pasted))[
                stamp_at - 1].startswith(v.stamp))
            return 1, [f"FAIL {ANSWERS_NAME}:{stamp_at}: a chat confirmation holds no {word} line - read writes it",
                       f"FAIL: 1 line of {answers} refused - {path} is unchanged; remove that line (his yes in the chat is "
                       f"the approval: read writes its {word} line)"]
        c = correction_of(doc, base)
        if not c["chat"]:
            return 1, [f"FAIL: this chat-id text answers no correction round any more ({'; '.join(c['page'])}) - {path} is "
                       f"unchanged; build the page (§ 4)"]
        fv = VOCAB[doc.get("lang", "fr")]
        items = {v["id"]: v for v in doc["items"]}
        absent = [f"FAIL {FILE_NAME}:{items[vid]['seen']['votre verdict']['line']}: {vid} stands approved and "
                  f"{ANSWERS_NAME} holds no line for it - a chat confirmation restates it: expected `{vid} : {fv.ok}`"
                  for vid in c["skip"] if vid not in got["v"]] + [
                  f"FAIL {FILE_NAME}:{items[e['id']]['seen']['votre verdict']['line']}: {e['id']} was shown in the chat and "
                  f"{ANSWERS_NAME} holds no line for it - expected his yes or no" for e in c["elements"] if e["id"] not in got["v"]]
        lost = [q for q in doc["questions"] if settled(q["seed"]) and q["id"] not in got["q"] and q["id"] not in got["refused"]]
        open_q = [q for q in to_answer(doc) if q["id"] not in got["q"] and q["id"] not in got["refused"]]
        absent += [f"FAIL {FILE_NAME}:{q['seen']['votre decision']['line']}: {q['id']} is still to answer and {ANSWERS_NAME} "
                   f"holds no line for it - expected his answer" for q in open_q]
        # (Codex F2) an unticked own decision is restated, as an approved item is; an item he was not shown keeps its approval
        absent += [f"FAIL {FILE_NAME}:{d['line']}: {d['id']} is unticked and {ANSWERS_NAME} holds no line for it - a chat "
                   f"confirmation restates it: expected `{d['id']} : {d['answer']}`" for d in doc["decisions"]
                   if d["answer"] is not None and fv.off_re.match(d["answer"]) and d["id"] not in got["d"]]
        absent += [f"FAIL {ANSWERS_NAME}:{got['v'][vid]['line']}: {vid} was not shown in the chat and stands approved - its "
                   f"line stays `{vid} : {fv.ok}`; he reopens it: save his words as a typed reply (no {CHAT_WORD} line), `read` them, correct, then `confirm` again"
                   for vid in c["skip"] if vid in got["v"] and got["v"][vid]["kind"] != "ok"]
        absent += [f"FAIL {ANSWERS_NAME}:{g['line']}: {vid}: a diagram is changed on the page alone, never in a chat confirmation - remove "
                   f"this line; to let him change it, build the page (§ 4)" for vid, g in got["g"].items()]
        # (Codex F5) a placeholder of the skeleton left inside a line is never written in the record
        holes = {CHAT_TEXT[k][w] for k in CHAT_TEXT for w in ("answer", "verdict")}
        taken = {line for line, _ in refused}
        absent += [f"FAIL {ANSWERS_NAME}:{n}: a placeholder of the skeleton left in this line - expected his answer in its place"
                   for n, s in enumerate(LINE_RE.split(unicodedata.normalize("NFC", pasted)), 1)
                   if n not in taken and any(h in s for h in holes)]
        told = [f"FAIL {ANSWERS_NAME}:{line}: {message}" for line, message in sorted(refused)] + absent + [
            f"FAIL {FILE_NAME}:{q['seen']['votre decision']['line']}: {q['id']} is decided and {ANSWERS_NAME} holds no line "
            f"for it - a chat confirmation restates it: expected `{q['id']} : {q['seen']['votre decision']['value']}` (or his "
            f"new answer)" for q in lost]
        if told:
            return 1, told + [
                f"FAIL: a chat confirmation refused ({len(refused)} line(s) refused, {len(absent) - len(open_q)} other "
                f"line(s), {len(open_q)} question(s) to answer and {len(lost)} decided question(s) left out) - {path} is unchanged; correct or add the lines named above from the skeleton "
                f"confirm printed and his reply: an answer of his that names no element, or reads two ways, is asked back in "
                f"one line, never chosen for him"]
        got["validated"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    # (Pass 67, T11) a text with no page-id line (a chat reply, or a page built before Pass 53) replaces every answer:
    # a decided question it leaves out would be emptied, an earlier decision erased. Refused, each one named with the line
    # that restates it; a decided question = as `route` and the page read it (an answer the page writes). (Pass 75, audit 10
    # A-F2) named in the same output as the text's own refused lines, never only once those are fixed; a question whose
    # line is refused is not left out
    lost = [q for q in doc["questions"] if q["seed"] and q["id"] not in got["q"] and q["id"] not in got["refused"]] if chat else []
    # (audit 2026-12-23, S6) an unticked own decision too: left out, it would be ticked again and his words erased
    off = [d for d in doc["decisions"] if d["answer"] is not None and VOCAB[doc.get("lang", "fr")].off_re.match(d["answer"])
           and not re.search(rf"(?m)^{d['id']}[^0-9]", pasted)] if chat else []
    told = [f"FAIL {ANSWERS_NAME}:{line}: {message}" for line, message in sorted(refused)] + [
        f"FAIL {FILE_NAME}:{q['seen']['votre decision']['line']}: {q['id']} is decided and {ANSWERS_NAME} holds no line for "
        f"it - a text with no {IDENT_WORD} line would empty it: expected `{q['id']} : {q['seen']['votre decision']['value']}` "
        f"(or his new answer)" for q in lost] + [
        f"FAIL {FILE_NAME}:{d['answer_line']}: {d['id']} is unticked and {ANSWERS_NAME} holds no line for it - a text with no "
        f"{IDENT_WORD} line would tick it again: expected `{d['id']} : {d['answer']}` (he said since that he accepts it: remove "
        f"this line of {FILE_NAME} first)" for d in off]
    left = " and ".join([f"{len(lost)} decided question(s)"] * bool(lost) + [f"{len(off)} own decision(s) he unticked"] * bool(off))
    # (O34, D4) a page's text the record moved on from: its lines no longer fit the file; what differs is said, never « copy it again »
    said_id = ident or got["ident"]
    if refused and said_id is not None and not via_chat and not any(vid in got["g"] for vid in by_id):
        gaps = version_gaps(said_id, doc, job)
        apart = told_apart(pasted, doc, said_id["v"]) if gaps else []
        if apart:
            return 1, not_taken(path, gaps, apart, ANSWERS_NAME)
    if refused:
        return 1, told + [
            f"FAIL: {len(refused)} line(s) of {answers} refused" + (f", {left} left out" if left else "")
            + f" - {path} is unchanged; "
            + (f"a text with no {IDENT_WORD} line (a chat reply): correct or add the lines named above, but an answer of his "
               f"that names no choice is asked back in one line, never chosen for him; never ask him for a copy"
               if chat else
               "a text holding a chat-id line (a chat confirmation): correct the lines named above from the skeleton confirm "
               "printed, the chat-id line last, or run `confirm` again and show him the new message"
               if any(s.startswith(CHAT_WORD) for s in LINE_RE.split(unicodedata.normalize("NFC", pasted))) else
               "expected the text exactly as the page copied it: save the owner's paste again, or ask him to copy it again")]
    if left:
        return 1, told + [
            f"FAIL: {left} left out of {answers} - {path} is unchanged; a text with no "
            f"{IDENT_WORD} line (a chat reply) restates every decided question of {FILE_NAME} as written, or gives his new answer"
            + ("; every own decision he unticked too" if off else "")]
    ident = ident or got["ident"]
    if ident is None:  # words he typed in the chat: they name no version, never read as an approval
        # (Pass 53 review A-001; O34) an item's `bon pour moi` is never written: it would approve a version he may not have seen;
        # `à corriger` approves nothing: written, on the item as it is now. An item he does not name keeps its lines
        held = sorted((vid for vid, a in got["v"].items() if a["kind"] == "ok"), key=number)
        left = ([f"{'ENVOYÉ' if sends else 'VALIDÉ'} {got['validated']}"] if got["validated"] else []) + [f"{vid} : bon pour moi" for vid in held]
        draft = (f"draft: no {IDENT_WORD} line (an older page, or a text the page did not copy)"
                 + (f": {', '.join(left)} left out" if left else "") + (SENT_TAIL if sends else DRAFT_TAIL))
        got["validated"] = None
        for vid in held:
            del got["v"][vid]
        got["keep"] = {v["id"] for v in doc["items"] if v["id"] not in got["v"]}
        if doc["typed"] or os.path.isfile(os.path.join(base, PAGE_NAME)):
            got["typed"] = datetime.datetime.now().isoformat(" ", "milliseconds")
    # the bytes this read would write, whole, before anything is written; under a diagram he changed, the `Empreinte` of his version
    new = write_back(text, dict(doc, items=[got["g"].get(v["id"], {}).get("his", v) for v in doc["items"]]), got)
    if ident is None and not sends:
        # (O34, D1) typed words that change no answer (a remark, a « bon pour moi ») write nothing: an earlier VALIDÉ stays
        still, judged_now, there = record_of(doc) == record_of(lint(new, base)[2]["doc"]), [v for v in doc["items"] if not v["info"]], page_there(base, doc)
        new = text if still else new
        stands = still and bool(doc["stamp"]) and not got["c"] and not to_answer(doc) and all(approved(v) for v in judged_now)
        if still and (judged_now or stands or there):
            tail = " - nothing to record, the answers held are unchanged" + (
                "" if stands else "; his approval: he clicks « Valider » on the page he has, or, if he prefers the chat, run `confirm`"
                if there and there[:2] == (fingerprint(doc), second_round(doc)[0]) else "; his approval: run `route`")
        elif judged_now or there:
            tail = (" - recorded, never as an approval; tell him not to validate the page still open any more (its text will be refused), "
                    "correct what he asks, then run `route`")
        else:
            tail = DRAFT_TAIL
        draft = draft[:-len(DRAFT_TAIL)] + tail
    if via_chat:
        # (Codex F1; O34) a question his new answer makes apply: answered in the chat too, its irreversible choices named
        was_moot, (_, _, after) = moot_ids(doc), lint(new, base)
        line_of_q = {q["id"]: q["seen"]["votre decision"]["line"] for q in doc["questions"]}
        # only an answer makes one apply: a parent he left `pas clair` decides nothing yet
        said_now = {q["id"]: settled(q["seed"]) for q in after["doc"]["questions"]}
        newly = [q for q in after["doc"]["questions"] if q["id"] in was_moot and q["id"] not in moot_ids(after["doc"])
                 and said_now[q["depends"][0]]]
        told = [f"FAIL {FILE_NAME}:{line_of_q[q['id']]}: {q['id']} now applies (his answer to {q['depends'][0]}) and "
                f"{ANSWERS_NAME} holds no answer for it - ask it in the chat (grammar § 3)"
                + "".join(f", its choice {f['letter']} said {VOCAB[doc['lang']].irreversible_word}" for f in q["choices"] if f["irreversible"])
                + ", then add its line" for q in to_answer(after["doc"]) if q in newly and not q["seed"]]
        if told:
            return 1, told + [f"FAIL: a chat confirmation refused - {path} is unchanged"]
    gaps = version_gaps(ident, doc, job) if ident is not None else []
    # (his version of a diagram) a text of an earlier page never replaces a data file, even where it would change no answer: that
    # diagram was put back since (« reviens à la version d'avant »), or changed
    theirs = [(g["line"], vid) for vid, g in got["g"].items() if "his" in g] if gaps else []
    # (Pass 59, audit h F1) only the answers moved (a read since the page was built), and the diagrams that read took with them
    seed_only, why = bool(gaps) and version_gaps(dict(ident, seeds=set()), then, job) == [], ""
    if seed_only:
        gaps = version_gaps(ident, then, job)
    if seed_only and theirs and all(got["g"][vid]["again"] for _, vid in theirs):
        why = answers_apart(text, doc, got, [vid for _, vid in theirs])
        gaps, theirs = (gaps, theirs) if why else ([], [])
    # a text that changes nothing in the file is « the same answers read twice », unless it gives up a version of his the data file holds;
    # said of any text another version refuses too (the re-check 2026-12-27): its line alone names the copy that page shows. Never of a
    # chat confirmation: the chat shows no diagram, he put nothing back there
    undone = put_back_by_him(doc, got, base, shown) if gaps and not via_chat else []
    gaps = undone + gaps
    # (planning) with nothing to validate, no read ever moves the file: « the same answers read twice » excuses no version there
    if gaps and (new != text or sends or theirs or undone):
        # a draft read from that page is confirmed in chat; a page built again would start without its comments and its `à corriger`
        seed_only = seed_only and not theirs
        # (O34, D4) what that text says otherwise; a diagram's own refusals keep their words
        apart = [] if via_chat or sends or theirs or undone or why else told_apart(pasted, then if seed_only else doc, ident["v"])
        if apart:
            return 1, not_taken(path, gaps, apart, ANSWERS_NAME)
        if via_chat:  # (re-check S5) a chat-id text is answered by confirm again, never by a page
            gaps = [g.replace("build the page again and ask him again", "run `confirm` again and show him the new message")
                    for g in gaps]
        # (final audit C4) what stands beside a diagram this text does not change is in no file: said here, or nobody reads it
        gaps = gaps + [f"{vid} diagram: {x} - not in {by_id[vid]['file']}: references/diagram.md § 4, step 4"
                       for vid, g in got["g"].items() if "his" not in g for x in beside_diagram(g["said"])]
        return 1, [f"FAIL {ANSWERS_NAME}: {gap}" for gap in gaps] + [
            f"FAIL {ANSWERS_NAME}:{n}: {vid}: " + (
                f"his diagram, changed again on a page already read, {why}" if why else
                f"{by_id[vid]['file']} does not hold his version of this text, which answers an earlier page")
            + f": it is not taken, {by_id[vid]['file']} is unchanged" for n, vid in theirs] + [
            f"FAIL: this text answers another version of the page - {path} is unchanged; "
            + ("run `confirm` again and show him the new message" if via_chat else
               "a draft already read from that page is confirmed by his plain yes in chat; build the page again only to "
               "change answers" if seed_only else "build the page again and ask the owner again")
            + ("" if sends else " (the same answers read twice change nothing and are read)")]

    def said():
        # (O34) an item his typed words do not name: its verdict as the file holds it, on the version of now; an earlier VALIDÉ that stands
        held = {v["id"]: voc_of.verdict_re.match(unicodedata.normalize("NFC", v["verdict"])) for v in doc["items"] if v["id"] in got.get("keep", ())}
        kept = {v["id"]: {"kind": voc_of.verdicts[held[v["id"]].group(1)], "words": held[v["id"]].group(2) or ""} for v in doc["items"]
                if held.get(v["id"]) and (v["seen"].get(ITEM_MARK) or {}).get("value") in (None, v["fp"], v["fix_fp"])}
        out = [ok_line(path, stats)] + contract(doc, dict(got, v={**got["v"], **kept}, validated=doc["stamp"] if ident is None and not sends and stands else got["validated"]))
        return out if ident is not None else out[:-1] + [draft] + out[-1:]
    if sends:
        return 0, said()
    # (real-use 2026-12-18) a `seen` that is no folder (a file of his) is never replaced: refused before anything is written
    seen_dir = os.path.join(base, SEEN_DIR)
    if os.path.lexists(seen_dir) and not os.path.isdir(seen_dir):
        raise UsageError(f"'{seen_dir}' is a file, where read keeps a copy of each text item as the owner read it - "
                         f"nothing written; expected no file of that name in the validation folder (move it aside)")
    mark = b"\xef\xbb\xbf" if bom else b""
    if any("his" in g for g in got["g"].values()):
        save_his_version(path, mark + text.encode("utf-8"), mark + new.encode("utf-8"), doc, got, base)
    elif new != text or not got["g"] and ident is not None:  # his text read again, its diagram already in the file: nothing is written
        write_file(path, mark + new.encode("utf-8"))
    if ident is not None:
        keep_seen(base, doc, ident["v"])
    return 0, said()


# --- reading the answers from the Claude artifact's database ------------------------------------
# The page writes one document per item into its collection `answers` (page_template.html, `bodies`):
# {q, choice, note, line, fp, seed, updatedAt}; `line` is the item's line of the copied text, "" when
# none; (his version of a diagram) `diagram`, on a Vnn alone, the JSON of its diagram line. `ArtifactData list` with `out_dir` = <folder> saves each one as <folder>/answers/<id>.json.
EXPORT_DIR = "answers"
DOC_ID_RE = re.compile(r"^(?:[QVCD][0-9]+|remarque|valide)$")
STAMP_KEY_RE = re.compile(r"[QVCD][0-9]+|V[0-9]+ diagram|remarque|valide")  # the keys of `valide`'s `lines`
# (real-use 2026-12-18) an artifact server's listing saved as it returns it: one JSON object per line,
# {"id": "<id>", "data": {the document}, …} (other keys ignored), blank lines ignored
LISTING_NAME = "answers.jsonl"


def export_entries(export):
    """The documents of <folder>/answers -> [(shown name, the document, None) or (shown name, None, why refused)]."""
    entries = []
    for name in sorted(os.listdir(export)):
        if name.startswith(".") or name.casefold() in ("desktop.ini", "thumbs.db"):
            continue  # (D08) what a computer adds to a folder by itself (macOS, Windows), no document
        shown = f"{EXPORT_DIR}/{name}"
        full = os.path.join(export, name)
        if not name.endswith(".json") or not os.path.isfile(full):
            entries.append((shown, None, f"not a document of the export - expected only <id>.json files in {EXPORT_DIR}"))
            continue
        try:
            with open(full, "rb") as f:
                entries.append((shown, json.loads(f.read().decode("utf-8-sig")), None))
        except OSError as ex:
            raise UsageError(f"cannot read {full}: {ex.strerror}") from ex
        except (UnicodeDecodeError, ValueError) as ex:
            entries.append((shown, None, f"not a JSON document ({ex}) - expected the file as ArtifactData saved it"))
    return entries


def listing_entries(listing):
    """The documents of <folder>/answers.jsonl -> as export_entries(), each named `answers.jsonl:<line>`: a line that is no
    JSON object, lacks `id` or `data`, or repeats an `id` is refused; its `data` is the document."""
    try:
        with open(listing, "rb") as f:
            raw = f.read().decode("utf-8-sig")
    except OSError as ex:
        raise UsageError(f"cannot read {listing}: {ex.strerror}") from ex
    except UnicodeDecodeError as ex:
        raise UsageError(f"{listing} is not UTF-8 (byte {ex.start}) - expected the listing saved as UTF-8") from ex
    entries, seen = [], {}
    for n, line in enumerate(LINE_RE.split(raw), 1):
        if not line.strip():
            continue
        shown = f"{LISTING_NAME}:{n}"
        try:
            row = json.loads(line)
        except ValueError as ex:
            entries.append((shown, None, f"not JSON ({ex}) - expected one JSON object per line, as the listing returned it"))
            continue
        if not isinstance(row, dict):
            entries.append((shown, None, "not a JSON object - expected one JSON object per line, as the listing returned it"))
        elif "id" not in row or "data" not in row:
            entries.append((shown, None, "no `id` or no `data` - expected `id` and `data` on each line, as the listing "
                                         "returned them"))
        elif json.dumps(row["id"]) in seen:
            entries.append((shown, None, f"`id` {row['id']} already on line {seen[json.dumps(row['id'])]} - expected each "
                                         f"document once"))
        else:
            seen[json.dumps(row["id"])] = n
            entries.append((shown, row["data"], None))
    return entries


def doc_order(q):
    """Where a document's line stands in the copied text: questions, items to validate (`Vnn diagram`, his version of one: right
    after its verdict), comments, own decisions, remark, validation."""
    if q in ("remarque", "valide"):
        return (4 if q == "remarque" else 5, 0)
    q, _, drawn = q.partition(" ")
    digits = q[1:].lstrip("0")
    return ("QVCD".index(q[0]), (len(digits), digits), drawn)  # as the number they write, however long


def stamp_gap(stamp, docs, sends=False, drawn=()):
    """(Pass 52, audit 2026-11-11 f F1) Why the `valide` document's stamp does not approve the exported answers, or
    None when it does. The page writes, beside a stamp, `lines`: every other document's line as the owner had it at
    « Valider » (page_template.html, `bodies`). It approves the export only when those lines equal the export's, id for
    id: none missing, none extra, none changed. An empty line and an absent document are the same (no answer: the
    reader renders neither). No `lines` at all: a page built before Pass 52, or a hand-made export. `sends`: the page has
    nothing to validate, its stamp is « Envoyer mes commentaires »'s, `ENVOYÉ`. `drawn`: {"Vnn diagram": the `diagram` field of that
    document}, which `lines` names under that same key: a stamp approves no diagram it does not hold."""
    # (Task 2 review E2) the stamp named in its canonical word, as read --paste's draft line names it, whatever its language
    said = stamp["line"]
    for en, fr in ((VOCAB["en"].stamp, VOCAB["fr"].stamp), (VOCAB["en"].sent, VOCAB["fr"].sent)):
        said = fr + said[len(en):] if said.startswith(en + " ") else said
    if "lines" not in stamp:
        return f"{said} names no answers (an older page): publish the page again"
    want = {k: v for k, v in stamp["lines"].items() if v}
    have = {q: dict(drawn).get(q, line) for _, q, line, _ in docs if q != "valide" and line}
    gaps = [(what, sorted(ids, key=doc_order)) for what, ids in (
        ("changed", [q for q in want if q in have and have[q] != want[q]]),
        ("missing", [q for q in want if q not in have]),
        ("extra", [q for q in have if q not in want]))]
    named = "; ".join(f"{what}: {', '.join(ids)}" for what, ids in gaps if ids)
    return f"{said} {'was put on other comments' if sends else 'approved other answers'} ({named})" if named else None


def export_before(entries, doc, base):
    """(his version of a diagram) When the documents of an export name another page than this file's, each with the same `fp`, and every
    diagram they hold is already the one of its data file, or one he changed again on that page (diagram_again()): the page of before that
    reading -> identity() of the file as it was then, or None: this file's page, or one that is not known. The documents name that page as
    a whole: it is looked for among the diagrams the copies of seen\\ and the files hold. A diagram they do not hold while its file is
    still his last version read: he may have put it back there, which read() refuses in its own words (put_back_by_him())."""
    docs = [d for _, d, why in entries if not why and isinstance(d, dict)]
    said = {d["q"]: d["diagram"] for d in docs if isinstance(d.get("q"), str) and isinstance(d.get("diagram"), str) and d["diagram"] and d.get("line")}
    items, fps = {v["id"]: v for v in doc["items"] if v["diagram"]}, {d.get("fp") for d in docs if isinstance(d.get("fp"), str)}
    if len(fps) != 1 or fps == {fingerprint(doc)} or not all(vid in items for vid in said):
        return None
    held = {d["q"] for d in docs if isinstance(d.get("q"), str) and d.get("diagram")}
    back = [vid for vid, v in items.items() if vid not in held and his_last(base, v)]
    if not said and not back:
        return None
    states = {vid: drawn_by_him(x)[0] for vid, x in said.items()}
    if not all(states.values()):
        return None
    before = {vid: [one for _, one in items_before(base, items[vid])] for vid in [*back, *said]}
    choices = [list({one["fp"]: one for one in ones}.values())
               for ones in [[items[vid], *before[vid]] for vid in back] + [[*before[vid], items[vid]] for vid in said]]
    for picked in itertools.islice(itertools.product(*choices), 4096):  # the last copies first; far more than a page has rounds
        by = {one["id"]: one for one in picked}
        page_then = dict(doc, items=[by.get(v["id"], v) for v in doc["items"]])
        if fps == {fingerprint(page_then)}:
            known = all(diagram_read_before(items[vid], state) or diagram_again(base, items[vid], by[vid]["fp"]) for vid, state in states.items())
            return identity(page_then) if known else None
    return None


def read_db(folder):
    """The `read --db` command. -> (exit code, lines to print). Renders answers.txt from the exported
    documents (every non-empty `line`, in the page's order), then runs `read --paste` unchanged; a line
    it refuses is named with the document it came from. A stamp whose `lines` are not the exported answers
    (stamp_gap) is left out: the answers are read as a draft (`validated: no`, exit 0), one `draft:` line above it
    says why. Compared with the export's own documents, never with questions.md: a second read gives the same lines.
    The documents' seed (Pass 53) is compared by read() with the seed build would write now: another round's export
    is refused unless reading it changes nothing (the same export read again)."""
    path, text = read_questions(folder)
    if inside_skill(folder):
        raise UsageError(f"'{folder}' is inside the skill's own folder, where read must write nothing - "
                         f"expected a validation folder, or a copy of the example made outside the skill")
    base = os.path.dirname(path)
    export = os.path.join(base, EXPORT_DIR)
    listing = os.path.join(base, LISTING_NAME)
    if os.path.isdir(export) and os.path.exists(listing):
        raise UsageError(f"both an {EXPORT_DIR} folder and {LISTING_NAME} in '{folder}' - expected one export: remove the "
                         f"older one, then export the page's collection again if unsure")
    if not os.path.isdir(export) and not os.path.isfile(listing):
        raise UsageError(f"no {EXPORT_DIR} folder nor {LISTING_NAME} in '{folder}' - expected the documents of the page's "
                         f"database (collection {EXPORT_DIR}): {EXPORT_DIR}/<id>.json, one file per document, or "
                         f"{LISTING_NAME}, one document per line")
    entries = listing_entries(listing) if not os.path.isdir(export) else export_entries(export)
    if not entries:
        raise UsageError(f"'{listing if not os.path.isdir(export) else export}' holds no document - expected the export "
                         f"of the page's collection {EXPORT_DIR}: an empty export is never read as unanswered")
    fails, _, stats = lint(text, base)
    fp = None if fails else fingerprint(stats["doc"])
    refused, docs, stamp, seeds, jobs, late = [], [], None, set(), set(), []
    ours = (job_of(base) or (None,))[0]
    # (his version of a diagram) the same export read again: its documents name the page as it was before his version replaced a file
    shown_then, drawn = None if fails else export_before(entries, stats["doc"], base), {}
    fp = shown_then["fp"] if shown_then else fp
    for shown, doc, why in entries:
        if why:
            refused.append(f"FAIL {shown}: {why}")
            continue
        q = doc.get("q") if isinstance(doc, dict) else None
        # fullmatch: `$` alone also matches before a last line break (`valide` + LF), an id the page never writes (Pass 39)
        if not isinstance(doc, dict) or not isinstance(q, str) or not DOC_ID_RE.fullmatch(q) \
                or not isinstance(doc.get("line"), str) or not isinstance(doc.get("fp"), str):
            refused.append(f"FAIL {shown}: no document the page writes - expected an object with the strings "
                           f"`q` (Qnn, Vnn, Cnn, Dnn, remarque or valide), `line` and `fp`")
        elif LINE_RE.search(doc["line"]):
            refused.append(f"FAIL {shown}: its `line` holds a line break - the page writes one line per item")
        elif q == "valide" and "lines" in doc and not (isinstance(doc["lines"], dict)
                                                       and all(isinstance(v, str) for v in doc["lines"].values())):
            refused.append(f"FAIL {shown}: its `lines` is not the page's list - expected an object of lines by id")
        elif q == "valide" and not all(STAMP_KEY_RE.fullmatch(k) for k in doc.get("lines", ())):
            strange = next(k for k in doc["lines"] if not STAMP_KEY_RE.fullmatch(k))
            refused.append(f"FAIL {shown}: its `lines` names {said_value(strange)}, which is no line of the page - expected the ids of its lines: "
                           f"Qnn, Vnn, `Vnn diagram`, Cnn, Dnn or remarque")
        elif doc.get("diagram") not in (None, "") and (q[0] != "V" or not isinstance(doc["diagram"], str) or LINE_RE.search(doc["diagram"])):
            refused.append(f"FAIL {shown}: its `diagram` is not what the page writes - expected, on a Vnn document alone, one line of text: "
                           f"{DIAG_LINE_TEXT}")
        elif fp is not None and doc["fp"] != fp:
            if ours and doc.get("job") == ours and not doc.get("diagram") and not entry_comments(doc["line"], stats["doc"]):
                late.append((doc_order(q), q, doc["line"], shown))  # (O34, D4) this folder's own page, before a file was corrected
            refused.append(f"FAIL {shown}: written by a page of other questions (fp {doc['fp']}, expected {fp}) - "
                           f"expected the export of the artifact built from this {FILE_NAME}"
                           + ("; a comment on an entry: the planning changed since that page was built, if it is this one: build the "
                              "page again and ask him to comment that page" if entry_comments(doc["line"], stats["doc"]) else
                              "; his version of a diagram: the diagram changed since that page was built, if it is this one: build the page "
                              "again and tell him in the chat what he had changed" if doc.get("diagram") else ""))
        else:
            docs.append((doc_order(q), q, doc["line"], shown))
            if doc.get("diagram") and doc["line"]:  # changed with no verdict given: no answer yet, as an empty `line`
                voc = VOCAB[stats["doc"].get("lang", "fr")] if not fails else VOCAB["fr"]
                drawn[q + " diagram"] = doc["diagram"]
                docs.append((doc_order(q + " diagram"), q + " diagram", f"{q} {voc.diagram}{voc.colon}{doc['diagram']}", shown))
            seeds.add(doc.get("seed") if isinstance(doc.get("seed"), str) else None)  # (Pass 53) its round, read below
            jobs.add(doc.get("job") if isinstance(doc.get("job"), str) else None)  # (Pass 80) its validation, read below
            if q == "valide":
                stamp = doc
    if late and len(late) == len(refused):
        then = sorted({d["fp"] for _, d, _ in entries if isinstance(d, dict) and isinstance(d.get("fp"), str)} - {fp})
        return 1, not_taken(path, [f"the page changed since these documents were written (fp {', '.join(then)}, now {fp})"],
                            told_apart("\n".join(d[2] for d in sorted(late + docs)), stats["doc"]), EXPORT_DIR)
    if refused:
        return 1, refused + [f"FAIL: {len(refused)} document(s) of {export if os.path.isdir(export) else listing} refused - nothing written; export the "
                             f"page's collection again, or publish the page built from this {FILE_NAME}"]
    sends = not fails and nothing_to_validate(stats["doc"])
    # the other kind's stamp stays among the lines, whatever its `lines`: read() refuses it by its word, never a draft
    gap = stamp_gap(stamp, docs, sends, drawn) if stamp is not None and stamp["line"] and not other_stamp(stamp["line"], sends) else None
    docs = [d for d in sorted(docs) if d[2] and not (gap and d[1] == "valide")]
    # an import `read` refuses (exit 1) or cannot write (exit 2) leaves answers.txt as it was, or absent (Pass 21, audit
    # A-004): its bytes kept here, put back after any refusal; the two writes cannot be one on Windows
    answers = os.path.join(base, ANSWERS_NAME)
    try:
        with open(answers, "rb") as f:
            prior = f.read()
    except FileNotFoundError:
        prior = None
    except OSError as ex:
        raise UsageError(f"cannot read {answers}: {ex.strerror} - nothing written") from ex

    def put_back():
        if prior is not None:
            write_file(answers, prior)
        elif os.path.exists(answers):
            try:
                os.remove(answers)
            except OSError as ex:
                raise UsageError(f"cannot remove {answers}, written by this import: {ex.strerror}") from ex

    # (Task 2 review E1) read judges the documents' own lines, so a refusal names a line as the document writes it
    write_file(answers, "\n".join(d[2] for d in docs).encode("utf-8"))
    try:
        # (Pass 53, audit 2026-11-11 f F2) the version the documents answer: their fp (equal to this file's, checked
        # above; it covers each item's file) and every seed they carry, compared by read() with what build would write now;
        # (Pass 80) and every job they carry, compared by read() with this folder's validation.id
        code, out = read(folder, {"fp": fp, "seeds": seeds, "v": shown_then and shown_then["v"], "jobs": jobs})
    except UsageError as ex:
        put_back()
        raise UsageError(f"{ex} - {ANSWERS_NAME} put back as it was") from ex
    if code:
        put_back()
    elif not fails:  # (Task 2, R8) read: each line in the file's words, a line in the other vocabulary given them (in_words)
        worded = "\n".join(in_words(d[2], stats["doc"]) for d in docs)
        if worded != "\n".join(d[2] for d in docs):
            write_file(answers, worded.encode("utf-8"))
    line_re = re.compile(r"^FAIL " + re.escape(ANSWERS_NAME) + r":([0-9]+): ")
    for i, s in enumerate(out):
        m = line_re.match(s)
        if m and 0 < int(m.group(1)) <= len(docs):
            out[i] = f"{s} (document {docs[int(m.group(1)) - 1][3]})"
    if gap and not code:
        out.insert(len(out) - 1, f"draft: {gap}{SENT_TAIL if sends else DRAFT_TAIL}")
    return code, out


# (speed S7) the largest copied text taken from the clipboard or saved by the window, in UTF-8 bytes: about 58 times the
# largest real one (8,991 characters)
ANSWERS_MAX_BYTES = 524288


def clipboard_text():
    """(speed S7 a) The computer's clipboard as text. -> str ('' when it holds no text). Windows: the system's own
    clipboard calls; macOS: `pbpaste`; else `wl-paste`, `xclip` or `xsel`. No reader: a usage error."""
    if sys.platform == "win32":
        import ctypes
        user, kernel = ctypes.windll.user32, ctypes.windll.kernel32
        user.GetClipboardData.restype = ctypes.c_void_p
        kernel.GlobalLock.restype, kernel.GlobalLock.argtypes = ctypes.c_void_p, [ctypes.c_void_p]
        kernel.GlobalUnlock.argtypes = [ctypes.c_void_p]
        for _ in range(20):  # another program may hold it a moment
            if user.OpenClipboard(None):
                break
            time.sleep(0.05)
        else:
            raise UsageError("the clipboard is held by another program - ask him to paste his answers in the chat")
        try:
            handle = user.GetClipboardData(13)  # CF_UNICODETEXT
            locked = kernel.GlobalLock(handle) if handle else None
            if not locked:
                return ""
            try:
                return ctypes.wstring_at(locked)
            finally:
                kernel.GlobalUnlock(handle)
        finally:
            user.CloseClipboard()
    readers = [["pbpaste"]] if sys.platform == "darwin" else [["wl-paste", "--no-newline"], ["xclip", "-selection", "clipboard", "-o"], ["xsel", "-b", "-o"]]
    env = dict(os.environ, LANG="en_US.UTF-8") if sys.platform == "darwin" else None
    for cmd in readers:
        try:
            p = subprocess.run(cmd, capture_output=True, timeout=10, env=env)
        except (OSError, subprocess.TimeoutExpired):
            continue
        if p.returncode == 0:
            try:
                return p.stdout.decode("utf-8")
            except UnicodeDecodeError as ex:
                raise UsageError("the clipboard does not hold UTF-8 text - ask him to paste his answers in the chat") from ex
    raise UsageError("no clipboard reader on this computer - ask him to paste his answers in the chat")


def judged(qtext, base):
    """-> the checked questions file of a folder, or None when it lints with a FAIL (read says it)."""
    fails, _, stats = lint(qtext, base)
    return None if fails else stats["doc"]


def earlier_version(ident, doc, job):
    """(Task 8 review F2) -> True when the `page-id` line `ident` (an IDENT_RE match) answers another version of the page than
    the one build would write now from `doc` (its fp, seed, item versions, job): a text copied before a read moved the
    seed, in an earlier round, or before an item changed. `doc` None, a file that lints with a FAIL: False (read reports it)."""
    return bool(doc and version_gaps(
        {"fp": ident.group(1), "seeds": {"" if ident.group(2) == "-" else ident.group(2)},
         "v": item_versions(ident), "jobs": {ident.group(3)}}, doc, job))


def item_versions(ident):
    """-> {Vnn: fingerprint} of a `page-id` line (an IDENT_RE match)."""
    return dict(re.findall(r" (V[0-9]+)=([0-9a-f]{16})", ident.group(4) or ""))


def read_clipboard(folder, grab=None, stamp=None):
    """(speed S7 a) `read --clipboard`: the page's copied text taken from the clipboard (`grab`, default clipboard_text),
    kept only when its last non-empty line is a `page-id` line naming this folder's validation (`job=` = validation.id's
    line 1) and, `stamp` given (his message's `VALIDÉ <date> <time>` line, or `none`), its own stamp line is that one
    (both absent: equal); then saved as answers.txt byte for byte (temp + rename) and read as `read --paste`. A refusal:
    a usage error (exit 2) quoting nothing of the clipboard, nothing written."""
    path, qtext = read_questions(folder)
    if inside_skill(folder):
        raise UsageError(f"'{folder}' is inside the skill's own folder, where read must write nothing - "
                         f"expected a validation folder, or a copy of the example made outside the skill")
    base = os.path.dirname(path)
    try:
        text = (grab or clipboard_text)()
        data = text.encode("utf-8") if isinstance(text, str) else b""  # a lone surrogate: no UTF-8 form
    except UsageError:
        raise
    except Exception as ex:  # a reader that failed in any way, or a text with no UTF-8 form: his paste instead
        raise UsageError("the clipboard could not be read - ask him to paste his answers in the chat") from ex
    if len(data) > ANSWERS_MAX_BYTES:
        raise UsageError(f"the clipboard holds {len(data)} bytes, more than a copied text ({ANSWERS_MAX_BYTES}) - "
                         f"nothing written; ask him to paste his answers in the chat")
    lines = [x.strip() for x in re.split(r"\r\n|\r|\n", data.decode("utf-8")) if x.strip()]
    ident = IDENT_RE.match(lines[-1]) if lines else None
    job = job_of(base)
    if not ident or not job or ident.group(3) != job[0]:
        raise UsageError("the clipboard holds no copied text of this validation (its last line is not this page's "
                         "page-id) - nothing written; ask him to paste his answers in the chat")
    doc = judged(qtext, base)
    # (planning) his message's own text, an entry commented on an earlier version of the planning: pasted, it would be refused alike
    said = (data.decode("utf-8"), doc, item_versions(ident), "clipboard", path)
    guard = entry_guard(*said) or diagram_guard(*said) if doc and same_stamp(lines, stamp, doc) else []
    if guard:
        return 1, guard
    if earlier_version(ident, doc, job[0]) and not text_again(said[0], doc, said[2], base) and not overtaken(ident, doc, base):
        raise UsageError("the clipboard holds a copied text of an earlier version of this page - nothing written; "
                         "ask him to paste his answers in the chat")
    if not same_stamp(lines, stamp, doc):
        raise UsageError("the clipboard's validation line is not the one in his message - nothing written; "
                         "save his message as answers.txt and run read --paste")
    return read_saved(folder, base, data)


def same_stamp(lines, stamp, doc=None):
    """-> True when `stamp` (his message's `VALIDÉ <date> <time>` line, `VALIDATED` on an English page, or `none`; None:
    not given) is the last such line of `lines` (stripped, non-empty), both absent counting as equal; spaces collapsed.
    In a folder with nothing to validate (`doc`), that line is `ENVOYÉ …`, `SENT …` on an English page; `doc` None (the file
    lints with a FAIL, its kind unknown): a line of either kind, and read says what is wrong in the file."""
    if stamp is None:
        return True
    kinds = ("stamp_re", "sent_re") if doc is None else ("sent_re",) if nothing_to_validate(doc) else ("stamp_re",)
    own = [x for x in lines if any(getattr(v, k).match(x) for v in VOCAB.values() for k in kinds)]
    his = " ".join(stamp.split())
    return (own[-1] if own else "none") == (his if his.lower() != "none" else "none")


def read_saved(folder, base, data):
    """(Task 8 review F1) answers.txt replaced by `data` (temp + rename), then read as `read --paste`; read refusing with a
    usage error (exit 2: a write refused, a folder changed meanwhile) puts answers.txt back as it was, or removes it when
    there was none, and says so: an exit 2 then never reads as the clipboard's. Exit 1 keeps `data`, as after a paste."""
    answers = os.path.join(base, ANSWERS_NAME)
    try:
        with open(answers, "rb") as f:
            prior = f.read()
    except FileNotFoundError:
        prior = None
    except OSError as ex:
        raise UsageError(f"cannot read {answers}: {ex.strerror} - nothing written") from ex
    write_file(answers, data)
    try:
        return read(folder)
    except UsageError as ex:
        try:
            if prior is not None:
                write_file(answers, prior)
            elif os.path.exists(answers):
                os.remove(answers)
        except (OSError, UsageError) as ex2:
            raise UsageError(f"{ex} - {ANSWERS_NAME} could not be put back as it was: {ex2}") from ex
        raise UsageError(f"{ex} - {ANSWERS_NAME} put back as it was") from ex


WINDOW_ANSWERS_NAME = "answers.window.txt"


def read_window(folder, stamp=None):
    """(speed S7 b) `read --window`: the copied text the window's program saved beside the validation (answers.window.txt,
    written only when its page-id line named this validation's job), kept only when that line answers this version of the
    page and, `stamp` given (his message's VALIDÉ line, or none: Task 9 review I1), its own VALIDÉ line is that one, all
    checked before anything is written; then saved as answers.txt byte for byte and read as `read --paste` (read_saved);
    taken once: removed after a read (exit 0 or 1). None saved, an earlier version, another VALIDÉ line, or a usage error
    of read: exit 2, answers.window.txt left, nothing written (answers.txt put back)."""
    path, qtext = read_questions(folder)
    if inside_skill(folder):
        raise UsageError(f"'{folder}' is inside the skill's own folder, where read must write nothing - "
                         f"expected a validation folder, or a copy of the example made outside the skill")
    base = os.path.dirname(path)
    src = os.path.join(base, WINDOW_ANSWERS_NAME)
    try:
        with open(src, "rb") as f:
            data = f.read(ANSWERS_MAX_BYTES + 1)
    except FileNotFoundError:
        raise UsageError("no answers saved by the window - nothing written; save his message as answers.txt and run "
                         "read --paste") from None
    except OSError as ex:
        raise UsageError(f"cannot read {src}: {ex.strerror} - nothing written") from ex
    if len(data) > ANSWERS_MAX_BYTES:
        raise UsageError(f"{WINDOW_ANSWERS_NAME} holds more than a copied text ({ANSWERS_MAX_BYTES} bytes) - nothing "
                         f"written; save his message as answers.txt and run read --paste")
    try:
        lines = [x.strip() for x in re.split(r"\r\n|\r|\n", data.decode("utf-8")) if x.strip()]
    except UnicodeDecodeError:
        lines = []
    ident = IDENT_RE.match(lines[-1]) if lines else None
    job = job_of(base)
    if not ident or not job or ident.group(3) != job[0]:
        raise UsageError(f"{WINDOW_ANSWERS_NAME} holds no copied text of this validation - nothing written; save his "
                         f"message as answers.txt and run read --paste")
    doc = judged(qtext, base)
    # (planning) as read_clipboard(): the window's text left where it is
    said = (data.decode("utf-8"), doc, item_versions(ident), WINDOW_ANSWERS_NAME, path)
    guard = entry_guard(*said) or diagram_guard(*said) if doc and same_stamp(lines, stamp, doc) else []
    if guard:
        return 1, guard
    if earlier_version(ident, doc, job[0]) and not text_again(said[0], doc, said[2], base) and not overtaken(ident, doc, base):
        raise UsageError(f"{WINDOW_ANSWERS_NAME} holds a copied text of an earlier version of this page - nothing "
                         f"written; save his message as answers.txt and run read --paste")
    if not same_stamp(lines, stamp, doc):
        raise UsageError(f"the validation line {WINDOW_ANSWERS_NAME} holds is not the one in his message - nothing "
                         f"written; save his message as answers.txt and run read --paste")
    result = read_saved(folder, base, data)
    try:
        os.remove(src)
    except OSError:
        pass  # answers.txt holds it now: a copy left behind is refused next time only if the page moved on (a read did)
    return result


def main():
    # Windows consoles default to a legacy code page that cannot print every character
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(prog="validation.py",
                                description="Check the questions file of an owner validation, "
                                            "then write the owner's page.")
    p.add_argument("--selftest", action="store_true", help="run the offline self-test and exit")
    sub = p.add_subparsers(dest="command")
    g = sub.add_parser("route", help=f"lint <folder>/{FILE_NAME} as build does, then say PAGE or CHAT by the "
                                     f"owner's criteria ({os.path.basename(CRITERIA)}); writes nothing")
    g.add_argument("folder", help=f"the folder that holds {FILE_NAME}")
    c = sub.add_parser("confirm", help=f"a correction round (route says CONFIRM): print the chat message and the "
                                       f"{ANSWERS_NAME} skeleton; writes nothing")
    c.add_argument("folder", help=f"the folder that holds {FILE_NAME}")
    c.add_argument("--whole", metavar="VNN", help="print that changed item's whole text, its changes marked")
    b = sub.add_parser("build", help=f"lint <folder>/{FILE_NAME}, then write <folder>/{PAGE_NAME}")
    b.add_argument("folder", help=f"the folder that holds {FILE_NAME}")
    b.add_argument("--open", action="store_true", help=f"then open {PAGE_NAME} in the computer's browser, only when no "
                                                       f"note and no jargon line was printed")
    b.add_argument("--chat", action="store_true", help=f"also write {CHAT_NAME}, the page's code for a chat that draws HTML itself "
                                                       f"(Claude), or say why not; never with --open")
    r = sub.add_parser("read", help=f"lint <folder>/{FILE_NAME}, read the owner's answers, write them "
                                    f"into {FILE_NAME}, print the contract")
    feed = r.add_mutually_exclusive_group(required=True)
    feed.add_argument("--paste", metavar="FOLDER",
                      help=f"the folder that holds {FILE_NAME} and the owner's pasted text {ANSWERS_NAME}")
    feed.add_argument("--db", metavar="FOLDER",
                      help=f"the folder that holds {FILE_NAME} and the export of the page's database, "
                           f"{EXPORT_DIR}/<id>.json or {LISTING_NAME}; writes {ANSWERS_NAME} from it, then reads it as --paste does")
    feed.add_argument("--clipboard", metavar="FOLDER",
                      help=f"the folder that holds {FILE_NAME}; takes the page's copied text from the clipboard, only when "
                           f"it ends on this validation's page-id line, saves it as {ANSWERS_NAME}, then reads it as --paste does")
    feed.add_argument("--window", metavar="FOLDER",
                      help=f"the folder that holds {FILE_NAME}; takes the copied text the window saved there "
                           f"({WINDOW_ANSWERS_NAME}) as {ANSWERS_NAME}, once, then reads it as --paste does")
    r.add_argument("--same-page", action="store_true", help="with --paste, after the refusal that names this flag and his yes: takes the text of a "
                                                            "page of these very questions built under another validation.id; no other text")
    r.add_argument("--stamp", metavar="LINE", help="with --clipboard or --window: his message's VALIDÉ (VALIDATED) line (ENVOYÉ, SENT on a page with nothing "
                                                   "to validate), or none; another one there "
                                                   "refuses the text")
    a = p.parse_args()

    if a.selftest:
        test = os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_validation.py")
        if not os.path.isfile(test):
            print("no self-test to run here: it stays with the skill's author, the skill is complete without it", file=sys.stderr)
            sys.exit(2)
        sys.exit(subprocess.call([sys.executable, "-B", test]))
    if a.command not in ("route", "build", "read", "confirm"):
        p.error("nothing to do - expected: build <folder>, route <folder>, confirm <folder>, read --paste <folder>, "
                "read --db <folder>, or --selftest")
    try:
        # (Pass 69) the folder made absolute once, before anything reads it: `read --paste .` lists the folder itself, and
        # (D10) the path printed opens from any directory
        folder = os.path.abspath(a.paste or a.db or a.clipboard or a.window) if a.command == "read" else a.folder and os.path.abspath(a.folder)
        if a.command == "read" and a.stamp is not None and not (a.clipboard or a.window):
            raise UsageError("--stamp goes with --clipboard or --window only")
        if a.command == "read" and a.same_page and not a.paste:
            raise UsageError("--same-page goes with --paste only")
        if a.command == "build" and a.open and a.chat:
            raise UsageError("--chat or --open, never both: the answers given in one copy of the page are missing from the other")
        code, out = (route(folder) if a.command == "route" else (build_open if a.open else build_chat if a.chat else build)(folder) if a.command == "build"
                     else confirm(folder, a.whole) if a.command == "confirm" else read(folder, same_page=a.same_page) if a.paste
                     else read_clipboard(folder, stamp=a.stamp) if a.clipboard else read_window(folder, stamp=a.stamp) if a.window else read_db(folder))
    except UsageError as ex:
        p.error(str(ex))
    print("\n".join(out))
    sys.exit(code)


if __name__ == "__main__":
    main()
