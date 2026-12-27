// The diagram editor inside its locked frame (make.mjs bundles it into ..\diagram_kit.js). It draws in the first <div> of the
// frame's body and talks to the page that made the frame, by messages only:
//   page → frame   {dg: 1, kind: "load", lang, boxes: [[id, text, shape, colour, x, y, w, h]], arrows: [[from, to, text]], his}
//                  {dg: 1, kind: "flush"}
//   frame → page   {dg: 1, kind: "ready"}   the diagram of a `load` is drawn
//                  {dg: 1, kind: "error", text}   a `load` cannot be drawn, `text` says why in one line (`flaw`): nothing is
//                  drawn any more, `flush` has no answer, and the frame waits for another `load`
//                  {dg: 1, kind: "state", b: [[id, text, shape, x, y, w, h]], a: [[from, to, text]], l, t: [[text, x, y]]}
//                  300 ms after his last change, at once on `flush`
// `his` is an earlier state (of another shape: the diagram as built is drawn), `l` the number of arrows with an end on no box,
// `t` the texts that belong to no box and no arrow.
import React from "react";
import { createRoot } from "react-dom/client";
import { CaptureUpdateAction, Excalidraw, MainMenu, convertToExcalidrawElements, hashElementsVersion } from "@excalidraw/excalidraw";
import css from "@excalidraw/excalidraw/index.css";

const SHAPES = { step: "rectangle", choice: "diamond", end: "ellipse" };
const SHAPE_OF = { rectangle: "step", diamond: "choice", ellipse: "end" };
const COLOURS = { blue: "#a5d8ff", green: "#b2f2bb", amber: "#fff3bf", red: "#ffc9c9", violet: "#d0bfff", grey: "#e9ecef" };
const TEXT_SIZE = 16, ARROW_TEXT_SIZE = 14, GAP = 4, APART = 12, WAIT = 300;

// ---- what the editor does not offer ---------------------------------------------------------------------------------
const OPTIONS = {
  // off in the toolbar and by the keyboard
  tools: { image: false, line: false, freedraw: false, frame: false, magicframe: false, embeddable: false, laser: false },
  // off by the keyboard: saving, exporting, theme, frames, links, styles; `toggleEditMenu` is the style panel of a narrow frame
  canvasActions: { loadScene: false, saveToActiveFile: false, saveFileToDisk: false, export: false, saveAsImage: false, copyAsPng: false,
    toggleTheme: false, changeViewBackgroundColor: false, setFrameAsActiveTool: false, wrapSelectionInFrame: false, hyperlink: false,
    copyStyles: false, pasteStyles: false, increaseFontSize: false, decreaseFontSize: false, toggleEditMenu: false },
};
// the entries of a right click this kit does not offer: image export, library, frames, styles, links
const HIDDEN = ":is(" + ["copyAsPng", "copyAsSvg", "addToLibrary", "wrapSelectionInFrame", "selectAllElementsInFrame", "removeAllElementsFromFrame",
  "copyStyles", "pasteStyles", "hyperlink", "copyElementLink"].map(name => `[data-testid="${name}"]`).join(",") + ")";
const OWN_CSS = `
html, body, body > div { height: 100%; margin: 0; overflow: hidden; }
.excalidraw :is(.App-toolbar__extra-tools-trigger, .sidebar-trigger__label-element, .selected-shape-actions, .App-mobile-menu, .HelpDialog__header),
.excalidraw .App-toolbar__divider:has(+ .App-toolbar__extra-tools-trigger), .excalidraw .sidebar-tab-trigger[aria-controls$="library"],
.excalidraw .context-menu li${HIDDEN}, .excalidraw .context-menu li${HIDDEN} + hr { display: none !important; }`;
// what is left of the editor's menu once saving, exporting, the theme, the colours and the links to the web are out
const MENU = (
  <MainMenu>
    <MainMenu.DefaultItems.SearchMenu />
    <MainMenu.DefaultItems.Help />
    <MainMenu.DefaultItems.ClearCanvas />
  </MainMenu>
);

const writes = e => e.isContentEditable || e.tagName === "TEXTAREA" || (e.tagName === "INPUT" && !/^(radio|checkbox|button)$/.test(e.type));
// the shortcuts the library ties to no option: colours, eye dropper and font (the style panel), the export window, a toast
// about a command palette that is not there
addEventListener("keydown", e => {
  if (writes(e.target)) return;
  const key = e.key.toLowerCase(), ctrl = e.ctrlKey || e.metaKey;
  if ((!ctrl && !e.altKey && (/^[sgi]$/.test(key) || (e.shiftKey && key === "f"))) || (ctrl && ((e.shiftKey && key === "e") || key === "p"))) e.stopImmediatePropagation();
}, true);
// a press that also brings him in from the page gives the window its focus after it: the library then drops the gesture under
// way, and the first box he drags would stay where it is
let pressed = false;
addEventListener("pointerdown", () => { pressed = true; }, true);
for (const type of ["pointerup", "pointercancel"]) addEventListener(type, () => { pressed = false; }, true);
addEventListener("blur", e => { if (e.target === window) { pressed = false; finish(); } }, true);
addEventListener("focus", e => { if (pressed && e.target === window) e.stopImmediatePropagation(); }, true);
// a link of the library's own windows would take the frame to another page (its sandbox does not stop that); a key on it is a click
for (const type of ["click", "auxclick"]) addEventListener(type, e => { if (e.target.closest?.("a[href]")) e.preventDefault(); }, true);
// a file or an address dropped on the diagram would replace it, or leave the frame
for (const type of ["dragover", "drop"]) addEventListener(type, e => {
  e.preventDefault();
  e.stopImmediatePropagation();
  if (e.dataTransfer) e.dataTransfer.dropEffect = "none";
}, true);
// pasted: boxes, arrows and texts; a table is its lines of text (the library would draw a chart of it)
let pasted = "";
addEventListener("paste", e => { pasted = e.clipboardData?.getData("text/plain") || ""; }, true);
function onPaste(data) {
  if (data.spreadsheet) { data.spreadsheet = undefined; data.text = pasted; }
  if (!data.elements) return true;
  data.elements = data.elements.filter(e => SHAPE_OF[e.type] || e.type === "arrow" || e.type === "text").map(e => ({ ...e, link: null, frameId: null }));
  return data.elements.length > 0;
}

// ---- the diagram of a `load` -------------------------------------------------------------------------------------------
// why a diagram cannot be drawn, in one line ("" when it can). A missing arrow text, a colour that is none of the six and a size
// under 1 are no reason
function flaw(boxes, arrows, texts) {
  const ids = new Set(), numbers = list => list.every(Number.isFinite), four = [4, 5, 6, 7];
  if (!Array.isArray(boxes)) return "boxes: not a list";
  for (const [i, box] of boxes.entries()) {
    if (!Array.isArray(box)) return `box ${i + 1}: not a list`;
    const [id, text, shape] = box, name = `box ${i + 1} (${id})`;
    if (typeof id !== "string" || !id) return `box ${i + 1}: its id is no text`;
    if (ids.has(id)) return `${name}: a second box of this id`;
    if (typeof text !== "string") return `${name}: its text is no text`;
    if (!Object.hasOwn(SHAPES, shape)) return `${name}: its shape is not step, choice or end`;
    if (!numbers(four.map(k => box[k]))) return `${name}: its place or its size is no number`;
    ids.add(id);
  }
  if (!Array.isArray(arrows)) return "arrows: not a list";
  for (const [i, arrow] of arrows.entries()) {
    if (!Array.isArray(arrow)) return `arrow ${i + 1}: not a list`;
    if (!ids.has(arrow[0]) || !ids.has(arrow[1])) return `arrow ${i + 1}: an end on no box`;
    if (typeof (arrow[2] ?? "") !== "string") return `arrow ${i + 1}: its text is no text`;
  }
  if (!Array.isArray(texts) || !texts.every(t => Array.isArray(t) && typeof t[0] === "string" && numbers([t[1], t[2]]))) return "texts: not a list of [text, x, y]";
  return "";
}

// [boxes, arrows, texts]: his, when his state has the shape this editor gives it; else as built
function diagramOf({ boxes, arrows, his }) {
  const built = [boxes, arrows ?? [], []], wrong = flaw(...built);
  if (wrong) throw new Error(wrong);
  if (!Array.isArray(his?.b)) return built;
  const colour = new Map(boxes.map(b => [b[0], b[3]]));
  const kept = [his.b.map(b => Array.isArray(b) ? [...b.slice(0, 3), colour.get(b[0]), ...b.slice(3)] : b), his.a ?? [], his.t ?? []];
  return flaw(...kept) ? built : kept;
}

// ---- the diagram, drawn ------------------------------------------------------------------------------------------------
// An element of a loaded box is named « <load>:<box id> »: the library never makes an id holding « : », so any other box is
// one he drew; and its caches, kept by id in plain objects, never meet an id twice nor a word such as « constructor »
let loads = 0;
const keyOf = id => `${loads}:${id}`;
const idOf = e => e.id.includes(":") ? e.id.slice(e.id.indexOf(":") + 1) : "~" + e.id;

// an arrow runs straight from centre to centre and stops at each outline; two arrows between the same boxes stand apart
function lineOf(from, to, pair) {
  const centre = ([, , , , x, y, w, h]) => [x + w / 2, y + h / 2];
  const [x1, y1] = centre(from), [x2, y2] = centre(to);
  const dx = x2 - x1 || (y2 === y1 ? 1 : 0), dy = y2 - y1, length = Math.hypot(dx, dy);
  const inside = ([, , shape, , , , w, h]) => {
    const u = Math.abs(dx) * 2 / w, v = Math.abs(dy) * 2 / h;
    return 1 / (shape === "choice" ? u + v : shape === "end" ? Math.hypot(u, v) : Math.max(u, v)) + GAP / length;
  };
  let start = inside(from), end = 1 - inside(to);
  // boxes that touch or cover each other: from centre to centre, never shorter than what a hand can take
  if (start >= end) [start, end] = [0, Math.max(1, 40 / length)];
  const side = pair ? APART / length : 0;
  return { x: x1 + dx * start - dy * side, y: y1 + dy * start + dx * side, points: [[0, 0], [dx * (end - start), dy * (end - start)]] };
}

// the library's converter moves the first point of a bound arrow by half a pixel; its editor wants that point at 0, 0
function fromZero(e) {
  if (e.type !== "arrow") return e;
  const [x, y] = e.points[0];
  return { ...e, x: e.x + x, y: e.y + y, points: e.points.map(p => [p[0] - x, p[1] - y]) };
}

function elementsOf(given, arrows, texts) {
  // (a box he drew flat has no height; the library would give it one of its own)
  const boxes = given.map(([id, text, shape, colour, x, y, w, h]) => [id, text, shape, colour, x, y, Math.max(w, 1), Math.max(h, 1)]);
  const at = new Map(boxes.map(b => [b[0], b])), pairs = new Set(arrows.map(([from, to]) => `${from} ${to}`));
  const made = convertToExcalidrawElements([
    ...boxes.map(([id, text, shape, colour, x, y, w, h]) => ({
      type: SHAPES[shape], id: keyOf(id), x, y, width: w, height: h, backgroundColor: Object.hasOwn(COLOURS, colour) ? COLOURS[colour] : "transparent", fillStyle: "solid",
      roundness: shape === "choice" || shape === "end" ? null : { type: 3 }, ...(text && { label: { text, fontSize: TEXT_SIZE } }) })),
    ...arrows.map(([from, to, text], i) => ({
      type: "arrow", id: keyOf(`arrow ${i}`), ...lineOf(at.get(from), at.get(to), pairs.has(`${to} ${from}`)),
      start: { id: keyOf(from) }, end: { id: keyOf(to) }, ...(text && { label: { text, fontSize: ARROW_TEXT_SIZE } }) })),
    ...texts.map(([text, x, y], i) => ({ type: "text", id: keyOf(`text ${i}`), text, x, y, fontSize: TEXT_SIZE })),
  ], { regenerateIds: false });
  // each label right above its own box: one box laid on another covers its text too
  const labels = new Map(made.filter(e => e.containerId).map(e => [e.containerId, e]));
  return made.filter(e => !e.containerId).map(fromZero).flatMap(e => labels.has(e.id) ? [e, labels.get(e.id)] : [e]);
}

// ---- the diagram, read back --------------------------------------------------------------------------------------------
const whole = v => Math.round(v) || 0;
const labelOf = (e, by) => ((e.boundElements || []).map(b => by.get(b.id)).find(t => t?.type === "text")?.originalText || "").trim();
const placeOf = e => [whole(e.x), whole(e.y), whole(e.width), whole(e.height)];
const valuesOf = (e, by) => SHAPE_OF[e.type] ? [labelOf(e, by), ...placeOf(e)] : e.type === "arrow" ? [labelOf(e, by)] : [e.originalText.trim(), ...placeOf(e).slice(0, 2)];
const byId = elements => new Map(elements.map(e => [e.id, e]));

// `as`: for each loaded element, the values the editor made of it (a tab become spaces, a box grown to hold its text) and
// those given: a value he did not touch is told as it was given
function stateOf(elements, as) {
  const by = byId(elements), state = { b: [], a: [], l: 0, t: [] };
  const told = e => { const was = as.get(e.id), now = valuesOf(e, by); return was ? now.map((v, i) => v === was.made[i] ? was.given[i] : v) : now; };
  const box = binding => { const e = binding && by.get(binding.elementId); return e && SHAPE_OF[e.type] ? e : null; };
  for (const e of elements) {
    if (SHAPE_OF[e.type]) { const [text, ...place] = told(e); state.b.push([idOf(e), text, SHAPE_OF[e.type], ...place]); }
    else if (e.type === "arrow") {
      const from = box(e.startBinding), to = box(e.endBinding);
      if (from && to) state.a.push([idOf(from), idOf(to), ...told(e)]); else state.l++;
    } else if (e.type === "text" && !e.containerId && e.originalText.trim()) state.t.push(told(e));  // (one he has not written yet is nothing)
  }
  return state;
}

// ---- one load after the other ------------------------------------------------------------------------------------------
const post = message => window.parent.postMessage({ dg: 1, ...message }, "*");
const pause = ms => new Promise(done => setTimeout(done, ms));
// (a frame that is not shown draws no animation frame)
const frames = n => Promise.race([pause(250), new Promise(done => { const next = () => n-- > 0 ? requestAnimationFrame(next) : done(); next(); })]);
let root = null, now = null, timer = 0, touched = false;

function say(always) {
  clearTimeout(timer);
  const state = stateOf(now.api.getSceneElements(), now.as), text = JSON.stringify(state);
  if (!always && text === now.said) return;
  now.said = text;
  post({ kind: "state", ...state });
}

// an arrow drawn click by click is tied to its last box only when it is finished: by Escape, as he would (its first click alone
// is no arrow yet, and goes). A text being typed is in the scene as it is typed, and is left to him
function finish() {
  if (now?.api.getAppState().multiElement) document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", code: "Escape", bubbles: true, cancelable: true }));
}

// the whole diagram in view, never larger than its own size, clear of the toolbar and of the buttons at the bottom
function fit(width, height) {
  now.width = width;
  now.height = height;
  if (width && height) now.api.scrollToContent(now.api.getSceneElements(), { fitToContent: true, animate: false, canvasOffsets: { top: 72, right: 16, bottom: 64, left: 16 } });
}
for (const type of ["pointerdown", "wheel", "keydown"]) addEventListener(type, () => { touched = true; }, { capture: true, passive: true });

function load(message) {
  clearTimeout(timer);
  const mine = ++loads;
  now = null;
  touched = false;
  const refuse = e => {
    if (mine !== loads) return;
    now = null;
    root?.render(null);
    post({ kind: "error", text: String(e?.message || e).replace(/\s+/g, " ").slice(0, 200) });
  };
  let api = null, started = false, diagram;
  try { diagram = diagramOf(message); } catch (e) { refuse(e); return; }
  const start = async () => {
    const [drawn, , texts] = diagram, lines = diagram[1].map(([from, to, text]) => [from, to, text || ""]);
    // the texts are measured as they are drawn: their font first (the editor, just started, has named it to the browser)
    const words = [...drawn.map(b => b[1]), ...lines.map(a => a[2]), ...texts.map(t => t[0])].join(" ") || " ";
    await Promise.race([document.fonts.load(`${TEXT_SIZE}px Excalifont`, words).catch(() => {}), pause(3000)]);
    if (mine !== loads) return;
    api.updateScene({ elements: elementsOf(drawn, lines, texts), captureUpdate: CaptureUpdateAction.NEVER });
    api.history.clear();
    const given = new Map([...drawn.map(([id, text, , , ...place]) => [keyOf(id), [text, ...place]]),
      ...lines.map((a, i) => [keyOf(`arrow ${i}`), [a[2]]]), ...texts.map((t, i) => [keyOf(`text ${i}`), t])]);
    const made = api.getSceneElements(), by = byId(made);
    const as = new Map(made.filter(e => given.has(e.id)).map(e => [e.id, { made: valuesOf(e, by), given: given.get(e.id) }]));
    now = { api, as, seen: hashElementsVersion(api.getSceneElementsIncludingDeleted()), said: JSON.stringify(stateOf(made, as)) };
    const { width, height } = api.getAppState();
    fit(width, height);
    await frames(2);
    if (mine === loads) post({ kind: "ready" });
  };
  const onChange = (elements, view) => {
    if (mine !== loads) return;
    if (!started) { started = true; start().catch(refuse); return; }
    if (!now) return;
    if (!touched && (view.width !== now.width || view.height !== now.height)) fit(view.width, view.height);
    // the pointer, a selection or a scroll change nothing of the diagram: the wait starts again on a change only
    const seen = hashElementsVersion(elements);
    if (seen === now.seen) return;
    now.seen = seen;
    clearTimeout(timer);
    timer = setTimeout(say, WAIT);
  };
  root ||= createRoot(document.body.querySelector("div"));
  root.render(
    <Excalidraw key={mine} langCode={message.lang === "en" ? "en" : "fr-FR"} UIOptions={OPTIONS} aiEnabled={false} validateEmbeddable={false}
      viewModeEnabled={false} zenModeEnabled={false /* set by the host: no key nor menu changes them */}
      handleKeyboardGlobally={true} detectScroll={false} onPaste={onPaste} onChange={onChange} excalidrawAPI={given => { api = given; }}
      initialData={{ appState: { currentItemFontSize: TEXT_SIZE, currentItemFillStyle: "solid" } }}>
      {MENU}
    </Excalidraw>);
}

const style = document.createElement("style");
style.textContent = css + OWN_CSS;
document.head.append(style);
addEventListener("message", e => {
  if (e.source !== window.parent || e.data?.dg !== 1) return;
  if (e.data.kind === "load") load(e.data);
  else if (e.data.kind === "flush" && now) { finish(); say(true); }
});
