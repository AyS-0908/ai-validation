#!/usr/bin/env node
// Real-browser proof of the diagram editor (scripts\diagram_kit.js, built by make.mjs).
//
//   node scripts/diagram_kit/test_kit.mjs <a folder for screenshots>
//
// It writes, in the system temp folder, a parent page holding the kit as an inert text and building the editor's frame from
// it: a srcdoc frame sandboxed `allow-scripts` alone, the CSP below, one root element, one script. The parent sends `load`
// and records every message the frame posts. Headless Edge or Chrome is driven over the DevTools protocol in real seconds
// (a virtual clock never shows a sandboxed frame's messages), every target attached and held until its Network domain is on.
// The diagram is edited by pointer and keyboard events of the browser only: the kit has no path for this test. Where the
// drawing stands on the screen is read from its own pixels (the green and the red box). Made by the test inside the frame: the
// pastes, as the real ones would use this PC's clipboard; for one page, a browser that measures no text; the focus on a link.
// The browser resolves no host name (nothing leaves this PC, whatever a kit asks); a request it would have made still shows.
//   exit 0 = last line `KIT OK (<n> checks)`
//   exit 1 = one `FAIL <check>` line per broken check
//   exit 2 = usage error, or no browser found
// Browser: the AI_VALIDATION_BROWSER variable when set (then the only path tried), else Edge or Chrome at their usual paths.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const KIT = path.join(HERE, '..', 'diagram_kit.js');
// the CSP of the editor's frame: each source is one the kit does not run without
const CSP = "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; font-src data:";

// the plan's example at the positions of its layout: [id, text, shape, colour, x, y, w, h], [from, to, text]
const BOXES = [
  ['b1', 'Le salarié dépose sa demande', 'step', '', 40, 130, 220, 80],
  ['b2', 'Le manager accepte ?', 'choice', '', 350, 110, 220, 120],
  ['b3', 'Les RH enregistrent le congé', 'step', 'green', 660, 60, 220, 80],
  ['b4', 'La paie est mise à jour', 'step', '', 970, 130, 220, 80],
  ['b5', 'Le salarié est prévenu du refus', 'step', 'red', 660, 200, 220, 80]];
const ARROWS = [['b1', 'b2', ''], ['b2', 'b3', 'oui'], ['b3', 'b4', ''], ['b2', 'b5', 'non']];
// a `state` names no colour
const told = boxes => boxes.map(([id, text, shape, , x, y, w, h]) => [id, text, shape, x, y, w, h]);
const GREEN = [178, 242, 187], RED = [255, 201, 201];
const TOOLS = {
  fr: ['Garder l\'outil sélectionné actif après le dessin — Q', 'Mains (outil de déplacement de la vue) — H', 'Sélection — V ou 1',
    'Rectangle — R ou 2', 'Losange — D ou 3', 'Ellipse — O ou 4', 'Flèche — A ou 5', 'Texte — T ou 8', 'Gomme — E ou 0'],
  en: ['Keep selected tool active after drawing — Q', 'Hand (panning tool) — H', 'Selection — V or 1', 'Rectangle — R or 2',
    'Diamond — D or 3', 'Ellipse — O or 4', 'Arrow — A or 5', 'Text — T or 8', 'Eraser — E or 0'] };

const VIEW = { width: 1440, height: 860 }, AT = 20, FRAME = { width: 1400, height: 800 };
const NAMED = process.env.AI_VALIDATION_BROWSER;
const CANDIDATES = NAMED ? [NAMED] : [
  // Chrome first: in a new profile Edge signs in to the Windows account by itself and copies its passwords and history (2026-12-28)
  'C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
  '/usr/bin/microsoft-edge', '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser',
  '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'];
const sleep = ms => new Promise(r => setTimeout(r, ms));
const stop = (code, message) => { console.error(message); process.exit(code); };
const show = v => JSON.stringify(v);

if (process.argv.length !== 3) stop(2, 'usage: node test_kit.mjs <a folder for screenshots>');
const shots = path.resolve(process.argv[2]);
const exe = CANDIDATES.find(p => fs.existsSync(p));
if (!exe) stop(2, 'no Edge or Chrome found. Path(s) tried:\n  ' + CANDIDATES.join('\n  ')
  + (NAMED ? '\nAI_VALIDATION_BROWSER is set: it is the only path tried.' : '\nSet AI_VALIDATION_BROWSER to the browser executable.'));
fs.mkdirSync(shots, { recursive: true });

let count = 0;
const fails = [];
function check(name, ok, detail = '') { count++; if (!ok) fails.push(name + (detail ? ' - ' + detail : '')); }
function same(name, got, want) { check(name, show(got) === show(want), `expected ${show(want)}, got ${show(got)}`); }

// ---- the parent page ------------------------------------------------------------------------------------------------
const kit = fs.existsSync(KIT) ? fs.readFileSync(KIT, 'utf8') : '';
const inScript = v => JSON.stringify(v).replace(/</g, '\\' + 'u003c');
// opts: load (its lang, his, boxes, arrows), csp (false: no CSP in the frame), hidden (the frame not shown at first), extra (markup of a control, before the kit)
// A check of time is read on the frame's own clock, never on this PC's speed: the test has the frame post a mark from a timer of
// its own, and `after` says how many messages of the kit came before it. The mark « up » has the page ask at once (`flush`).
const parentPage = ({ load, csp = true, hidden = false, extra = '' }) => `<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><title>kit</title>
<style>body{margin:0;background:#ddd}iframe{position:absolute;left:${AT}px;top:${AT}px;width:${FRAME.width}px;height:${FRAME.height}px;border:0;background:#fff}</style></head>
<body><script type="text/plain" id="dg-kit">${kit.replace(/<\/script/gi, '<\\/script').replace(/<!--/g, '<\\!--')}</script>
<script>
const got = [], marks = [], frame = document.createElement('iframe');
const tell = m => { frame.contentWindow.postMessage({ dg: 1, ...m }, '*'); return got.length; };
frame.setAttribute('sandbox', 'allow-scripts');
${hidden ? "frame.style.display = 'none';" : ''}
frame.srcdoc = ${inScript(`<!DOCTYPE html><html><head><meta charset="utf-8">${csp ? `<meta http-equiv="Content-Security-Policy" content="${CSP}">` : ''}</head><body><div></div>${extra}<script>`)}
  + document.getElementById('dg-kit').textContent + ${inScript('</script></body></html>')};
addEventListener('message', e => {
  if (e.source !== frame.contentWindow) return;
  if (!e.data?.mark) { got.push({ m: e.data }); return; }
  marks.push({ mark: e.data.mark, after: got.length });
  if (e.data.mark === 'up') tell({ kind: 'flush' });
});
frame.addEventListener('load', () => tell({ kind: 'load', ...${inScript(load)} }));
document.body.append(frame);
</script></body></html>`;
const LOAD = { lang: 'fr', boxes: BOXES, arrows: ARROWS, his: null };

// ---- the browser ----------------------------------------------------------------------------------------------------
async function launch() {
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'ai-validation-kit-'));
  const proc = spawn(exe, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${profile}`, '--no-first-run', '--disable-sync', '--disable-features=msImplicitSignin,msWindowTabManagerPublic,msEdgeStartupBoost',
    '--no-default-browser-check', '--disable-extensions', '--disable-background-networking', '--disable-component-update',
    '--hide-scrollbars', '--mute-audio', '--force-device-scale-factor=1', '--host-resolver-rules=MAP * ~NOTFOUND', 'about:blank'], { stdio: 'ignore' });
  const portFile = path.join(profile, 'DevToolsActivePort');
  let address = '';
  for (let i = 0; i < 150 && !address; i++) {
    try {
      const [port, ws] = fs.readFileSync(portFile, 'utf8').trim().split(/\r?\n/);
      if (/^[0-9]+$/.test(port) && /^\/devtools\/browser\/\S+$/.test(ws || '')) address = `ws://127.0.0.1:${port}${ws}`;
    } catch (e) { if (e.code !== 'EBUSY' && e.code !== 'ENOENT') throw e; }
    if (!address) await sleep(100);
  }
  if (!address) { proc.kill(); stop(2, `browser did not start (no DevToolsActivePort after 15 s): ${exe}`); }
  const ws = new WebSocket(address);
  await new Promise((ok, ko) => { ws.onopen = ok; ws.onerror = () => ko(new Error('cannot connect to the browser')); });
  let id = 0;
  const wait = new Map(), handlers = new Set();
  ws.onmessage = m => {
    const d = JSON.parse(m.data);
    if (d.id && wait.has(d.id)) { const [ok, ko] = wait.get(d.id); wait.delete(d.id); d.error ? ko(new Error(d.error.message)) : ok(d.result); }
    else handlers.forEach(h => h(d));
  };
  const send = (method, params = {}, sessionId) => new Promise((ok, ko) => { const i = ++id; wait.set(i, [ok, ko]); ws.send(JSON.stringify({ id: i, method, params, sessionId })); });
  return {
    send, handlers,
    async close() {
      try { await send('Browser.close'); } catch { }
      await Promise.race([new Promise(ok => proc.exitCode !== null ? ok() : proc.once('exit', ok)), sleep(5000)]);
      proc.kill();
      for (const end = Date.now() + 5000; fs.existsSync(profile) && Date.now() < end;)
        try { fs.rmSync(profile, { recursive: true, force: true, maxRetries: 2, retryDelay: 100 }); } catch { await sleep(300); }
      if (fs.existsSync(profile)) console.log(`note: the browser profile could not be deleted: ${profile}`);
    },
  };
}

const work = fs.mkdtempSync(path.join(os.tmpdir(), 'ai-validation-kit-page-'));
let browser, pages = 0;

// one page, opened: its requests from the first byte (its frames' too), its errors, its hands
async function open(html) {
  const file = path.join(work, `page-${++pages}.html`), url = pathToFileURL(file).href;
  fs.writeFileSync(file, html);
  const { targetId } = await browser.send('Target.createTarget', { url: 'about:blank' });
  const { sessionId } = await browser.send('Target.attachToTarget', { targetId, flatten: true });
  const S = (m, p) => browser.send(m, p, sessionId);
  const kids = [], requests = [], problems = [];
  const listen = async s => {
    await Promise.all(['Network.enable', 'Runtime.enable', 'Log.enable'].map(m => browser.send(m, {}, s).catch(e => problems.push(`${m}: ${e.message}`))));
    await browser.send('Target.setAutoAttach', { autoAttach: true, waitForDebuggerOnStart: true, flatten: true }, s);
  };
  const handler = d => {
    if (d.sessionId !== sessionId && !kids.includes(d.sessionId)) return;
    const p = d.params;
    if (d.method === 'Network.requestWillBeSent' && !/^(data|blob|about):/.test(p.request.url)) requests.push(p.request.url);
    if (d.method === 'Network.webSocketCreated') requests.push(p.url);
    if (d.method === 'Runtime.exceptionThrown') problems.push('script error: ' + (p.exceptionDetails.exception?.description || p.exceptionDetails.text));
    if (d.method === 'Runtime.consoleAPICalled' && p.type === 'error') problems.push('console error: ' + p.args.map(a => a.value ?? a.description).join(' '));
    if (d.method === 'Log.entryAdded') {
      // the browser hands over the lines written before the domain was on: a request made by the frame's first bytes, before
      // its target could be attached, is seen here (it always fails: no host is resolved)
      if (p.entry.source === 'network' && p.entry.url) requests.push(p.entry.url);
      if (p.entry.level === 'error') problems.push('browser: ' + p.entry.text);
    }
    // a frame or a worker, held by the browser until its Network domain is on
    if (d.method === 'Target.attachedToTarget') {
      kids.push(p.sessionId);
      listen(p.sessionId).then(() => browser.send('Runtime.runIfWaitingForDebugger', {}, p.sessionId)).catch(e => problems.push(`attach: ${e.message}`));
    }
    if (d.method === 'Target.detachedFromTarget') kids.splice(kids.indexOf(p.sessionId), 1);
  };
  browser.handlers.add(handler);
  await S('Page.enable');
  await listen(sessionId);
  await S('Emulation.setDeviceMetricsOverride', { ...VIEW, deviceScaleFactor: 1, mobile: false });
  await S('Page.navigate', { url });
  const evalIn = async (expression, s) => {
    const r = await browser.send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true }, s);
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
    return r.result.value;
  };
  const p = {
    url, requests, problems, S, view: null,
    ev: x => evalIn(x, sessionId),
    fr: x => { if (!kids.length) throw new Error('the frame has no target of its own'); return evalIn(x, kids[0]); },
    got: () => p.ev('got'),
    // every address asked for: the Network domain's, the browser's log, and the frame's own list, kept from its first byte
    async asked() {
      const own = await p.fr("performance.getEntriesByType('resource').map(e => e.name).filter(n => !/^(data|blob|about):/.test(n))");
      return [...new Set([...requests, ...own])].sort();
    },
    states: async (from = 0) => (await p.got()).slice(from).map(g => g.m).filter(m => m.kind === 'state'),
    last: async () => (await p.states()).at(-1),
    // `flush`, and its answer (null: none within `ms`)
    async ask(ms = 5000) { const n = await p.ev("tell({ kind: 'flush' })"); return await p.until(`got.length > ${n}`, ms) ? (await p.got())[n].m : null; },
    tool: name => p.press(`[data-testid="toolbar-${name}"]`),
    // true as soon as `x` (an expression of the parent page) holds, false after `ms`
    async until(x, ms = 20000) { for (const end = Date.now() + ms; Date.now() < end; await sleep(50)) if (await p.ev(`typeof got !== 'undefined' && (${x})`)) return true; return false; },
    async shot(name) { fs.writeFileSync(path.join(shots, name), Buffer.from((await S('Page.captureScreenshot', { format: 'png' })).data, 'base64')); },
    mouse: (type, [x, y], more = {}) => S('Input.dispatchMouseEvent', { type, x, y, button: 'left', buttons: type === 'mouseReleased' ? 0 : 1, clickCount: 1, ...more }),
    hover: at => p.mouse('mouseMoved', at, { button: 'none', buttons: 0, clickCount: 0 }),
    async click(at, more = {}) { await p.hover(at); await p.mouse('mousePressed', at, more); await p.mouse('mouseReleased', at, more); },
    async twice(at) { await p.click(at); await p.click(at, { clickCount: 2 }); },
    async drag(from, to, more = {}, steps = 10) {
      await p.hover(from);
      await p.mouse('mousePressed', from, more);
      for (let i = 1; i <= steps; i++) await p.mouse('mouseMoved', [from[0] + (to[0] - from[0]) * i / steps, from[1] + (to[1] - from[1]) * i / steps], more);
      await p.mouse('mouseReleased', to, more);
    },
    async key(key, { code = '', vk = 0, text = '', ctrl = false, shift = false, alt = false } = {}) {
      const base = { key, code, windowsVirtualKeyCode: vk, modifiers: (alt ? 1 : 0) + (ctrl ? 2 : 0) + (shift ? 8 : 0) };
      await S('Input.dispatchKeyEvent', { type: text ? 'keyDown' : 'rawKeyDown', ...base, text });
      await S('Input.dispatchKeyEvent', { type: 'keyUp', ...base });
    },
    letter: (l, more = {}) => p.key(l, { code: /[0-9]/.test(l) ? 'Digit' + l : 'Key' + l.toUpperCase(), vk: l.toUpperCase().charCodeAt(0), text: more.ctrl || more.alt ? '' : l, ...more }),
    escape: () => p.key('Escape', { code: 'Escape', vk: 27 }),
    async type(text) { for (const c of text) await S('Input.dispatchKeyEvent', { type: 'keyDown', key: c, text: c }).then(() => S('Input.dispatchKeyEvent', { type: 'keyUp', key: c })); },
    // where the drawing stands: the green box (b3) and the red one (b5) found by their pixels, on a copy of the canvas
    async locate(green = [770, 100], red = [770, 240]) {
      const [g, r] = await p.fr(`(() => {
        const c = document.querySelector('canvas.static'), t = document.createElement('canvas');
        t.width = c.width; t.height = c.height;
        const x = t.getContext('2d'); x.drawImage(c, 0, 0);
        const d = x.getImageData(0, 0, t.width, t.height).data;
        return ${show([GREEN, RED])}.map(k => {
          let a = 1e9, b = 1e9, e = -1, f = -1;
          for (let i = 0; i < d.length; i += 4) if (Math.abs(d[i] - k[0]) + Math.abs(d[i + 1] - k[1]) + Math.abs(d[i + 2] - k[2]) < 9) {
            const px = i / 4 % t.width, py = Math.floor(i / 4 / t.width);
            a = Math.min(a, px); e = Math.max(e, px); b = Math.min(b, py); f = Math.max(f, py);
          }
          return e < 0 ? null : [(a + e + 1) / 2, (b + f + 1) / 2, e - a, f - b];
        });
      })()`);
      if (!g || !r) return null;
      // (the editor zooms by steps of a tenth)
      const zoom = Math.round((r[1] - g[1]) / (red[1] - green[1]) * 10) / 10;
      return p.view = { zoom, x: g[0] - green[0] * zoom, y: g[1] - green[1] * zoom, green: g, red: r };
    },
    // a point of the drawing, as a point of the page
    on: (x, y) => [AT + p.view.x + x * p.view.zoom, AT + p.view.y + y * p.view.zoom],
    // the centre of an element of the frame, as a point of the page (null: not there, or not shown)
    async at(selector) {
      const r = await p.fr(`(() => { const e = document.querySelector(${show(selector)})?.closest('label, button, li'); if (!e || !e.checkVisibility()) return null;
        const b = e.getBoundingClientRect(); return b.width ? [b.x + b.width / 2, b.y + b.height / 2] : null; })()`);
      return r && [AT + r[0], AT + r[1]];
    },
    async press(selector) { const at = await p.at(selector); if (!at) throw new Error(`nothing shown to press: ${selector}`); await p.click(at); },
    // what the frame shows of `selector`, by `value` (an expression on e)
    shown: (selector, value) => p.fr(`[...document.querySelectorAll(${show(selector)})].filter(e => e.checkVisibility() && e.getBoundingClientRect().width > 0).map(e => ${value})`),
    async close() {
      for (const { m } of await p.got()) kinds.add(m?.dg === 1 ? m.kind : show(m));
      browser.handlers.delete(handler);
      await browser.send('Target.closeTarget', { targetId });
    },
  };
  return p;
}
const kinds = new Set();  // what the frames of this run said, all pages together
const ready = n => `got.filter(g => g.m.kind === 'ready').length >= ${n}`;
const REST = 1000;  // longer than the 300 ms the kit waits after his last change

// ---- his hands on the example: run under the CSP, then without it -----------------------------------------------------
async function hands(p, tag) {
  const t = s => `${tag}: ${s}`;
  check(t('(a) `ready` arrives'), await p.until(ready(1)));
  if (!await p.ev(ready(1))) { check(t('the frame said nothing: its checks could not run'), false, show(p.problems.slice(0, 5))); return; }
  same(t('(a) the first message is `ready`, whole'), (await p.got())[0].m, { dg: 1, kind: 'ready' });
  const view = await p.locate();
  check(t('the green and the red box are drawn'), view, 'not found by their colours');
  if (!view) return;
  same(t('the whole diagram fits, at its own size'), [view.zoom === 1, await p.shown('.reset-zoom-button', 'e.textContent')], [true, ['100%']]);
  same(t('the font of the labels is loaded, from the kit'), await p.fr("document.fonts.check('16px Excalifont', 'Le salarié')"), true);

  // (b) nothing is said before he does something: a look around, the pointer over the boxes, the hidden tools' keys below
  await p.hover(p.on(150, 170)); await p.hover(p.on(770, 100)); await p.hover(p.on(600, 400));
  await sleep(REST);
  same(t('(b) no `state` before any gesture'), (await p.got()).length, 1);
  await p.ev("tell({ kind: 'flush' })");
  await p.until('got.length > 1', 2000);
  same(t('`flush` on an untouched diagram: what was loaded, whole'), (await p.got())[1]?.m, { dg: 1, kind: 'state', b: told(BOXES), a: ARROWS, l: 0, t: [] });

  // (c) b1 dragged 50 px to the right
  let from = (await p.got()).length;
  // two marks of the frame's own clock, 200 and 900 ms after the release: the kit's timer runs on that same clock
  await p.fr(`addEventListener('pointerup', () => { for (const ms of [200, 900]) setTimeout(() => parent.postMessage({ mark: ms }, '*'), ms); }, { capture: true, once: true })`);
  await p.drag(p.on(60, 145), p.on(110, 145));
  await p.until('marks.length === 2');
  const said = (await p.got()).slice(from);
  same(t('(c) b1 dragged 50 px right: one `state`, b1 at x 90, the rest and the four arrows as they were'), said.map(g => g.m),
    [{ dg: 1, kind: 'state', b: told(BOXES).map(b => b[0] === 'b1' ? ['b1', b[1], 'step', 90, 130, 220, 80] : b), a: ARROWS, l: 0, t: [] }]);
  same(t('  said of itself about 300 ms after his last change: not yet at 200 ms, done at 900 ms, by the frame\'s clock'), await p.ev('marks.splice(0)'), [{ mark: 200, after: from }, { mark: 900, after: from + 1 }]);

  // (g) dragged back, coming from the page around it: one gesture is enough. The page asks as he lets go (the mark « up »): the
  // answer is there before a timer of 0 ms of the frame, set as it is asked, so without any wait; it holds the last state
  await p.click([5, 5]);
  from = (await p.got()).length;
  await p.fr(`addEventListener('pointerup', () => parent.postMessage({ mark: 'up' }, '*'), { capture: true, once: true });
    addEventListener('message', () => setTimeout(() => parent.postMessage({ mark: 'asked' }, '*'), 0), { once: true })`);
  await p.drag(p.on(110, 145), p.on(60, 145));
  await p.until('marks.length === 2');
  same(t('(g) `flush` right after a drag: answered at once'), await p.ev('marks.splice(0)'), [{ mark: 'up', after: from }, { mark: 'asked', after: from + 1 }]);
  same(t('  with the last state'), (await p.got())[from]?.m.b[0], told(BOXES)[0]);
  await sleep(REST);
  same(t('  and not said a second time'), (await p.got()).length, from + 1);

  // (d) b3 renamed: a double-click, the text typed, a click beside
  const NEW = 'Les RH valident « le solde »';
  await p.twice(p.on(770, 100));
  await p.type(NEW);
  await p.click(p.on(200, 420));
  await sleep(REST);
  let last = (await p.states()).at(-1);
  same(t('(d) a double-click on b3 and a text typed: its new text, the other boxes as they were'), last?.b.map(b => b.slice(0, 3)), BOXES.map(b => [b[0], b[0] === 'b3' ? NEW : b[1], b[2]]));

  // (e) a rectangle drawn with its tool, then named by Enter
  await p.press('[data-testid="toolbar-rectangle"]');
  await p.drag(p.on(300, 400), p.on(500, 480));
  await sleep(REST);
  last = (await p.states()).at(-1);
  const drawn = last?.b.at(-1) || [];
  check(t('(e) a rectangle drawn: one more box, with a `~` id'), last?.b.length === 6 && /^~./.test(drawn[0]), show(drawn));
  same(t('  a step with no text, where it was drawn'), [...drawn.slice(1, 3), ...drawn.slice(3).map((v, i) => Math.abs(v - [300, 400, 200, 80][i]) <= 2)], ['', 'step', true, true, true, true]);
  await p.key('Enter', { code: 'Enter', vk: 13, text: '\r' });
  await p.type('Contrôle');
  await p.escape();
  await sleep(REST);
  same(t('  named: the same id, its text'), (await p.states()).at(-1)?.b.at(-1)?.slice(0, 3), [drawn[0], 'Contrôle', 'step']);

  // (f) the end of the arrow b3 → b4 dragged off its box, then undone and done again
  const line = [[880, 124.8], [970, 145.2]], along = k => p.on(...line[0].map((v, i) => v + (line[1][i] - v) * k));
  await p.click(p.on(200, 420));
  await p.click(along(0.3));
  await p.drag(along(0.95), p.on(925, 330));
  await sleep(REST);
  last = (await p.states()).at(-1);
  same(t('(f) the end of the arrow b3 → b4 dragged off b4: one loose arrow, out of `a`'), [last?.l, last?.a], [1, ARROWS.filter(a => a[0] !== 'b3')]);
  await p.letter('z', { ctrl: true });
  await sleep(REST);
  last = (await p.states()).at(-1);
  same(t('Ctrl+Z: the arrow holds b4 again'), [last?.l, last?.a], [0, ARROWS]);
  await p.press('[data-testid="button-redo"]');
  await sleep(REST);
  same(t('the « redo » button: loose again'), (await p.states()).at(-1)?.l, 1);
  await p.press('[data-testid="button-undo"]');
  await sleep(REST);
  same(t('the « undo » button: bound again'), (await p.states()).at(-1)?.l, 0);

  // a free text: written beside the boxes, it is no box
  await p.press('[data-testid="toolbar-text"]');
  await p.click(p.on(60, 420));
  await p.type('à revoir avec la paie');
  await p.escape();
  await sleep(REST);
  last = (await p.states()).at(-1);
  same(t('a text written beside the boxes: in `t`, never in `b`'), [last?.t.map(x => x[0]), last?.b.length], [['à revoir avec la paie'], 6]);

  // b5 erased: its arrow stays, with a loose end
  await p.click(p.on(200, 500));
  await p.click(p.on(680, 215));
  await p.key('Delete', { code: 'Delete', vk: 46 });
  await sleep(REST);
  last = (await p.states()).at(-1);
  same(t('b5 erased: out of `b`, its arrow out of `a` and loose'), [last?.b.map(b => b[0]).slice(0, 4), last?.a, last?.l], [['b1', 'b2', 'b3', 'b4'], ARROWS.slice(0, 3), 1]);

  // nothing of what the plan hides comes by the keyboard, a paste or a drop
  from = (await p.got()).length;
  await p.click(p.on(200, 500));
  for (const l of ['p', 'x', '7', 'l', '6', '9', 'f', 'k']) {
    await p.letter(l);
    same(t(`the key « ${l} » starts no hidden tool`), await p.shown('.App-toolbar input:checked', 'e.dataset.testid'), ['toolbar-selection']);
  }
  await p.drag(p.on(200, 500), p.on(260, 540));
  for (const [l, more, what] of [['s', {}, 'colours of the outline'], ['g', {}, 'colours of the inside'], ['i', {}, 'eye dropper'], ['S', { shift: true }, 'eye dropper'], ['G', { shift: true }, 'eye dropper'],
    ['F', { shift: true }, 'fonts'], ['e', { ctrl: true, shift: true }, 'export'], ['k', { ctrl: true }, 'link'], ['p', { ctrl: true, shift: true }, 'a palette that is not there']]) {
    await p.click(p.on(60, 145));
    await p.letter(l, more);
    await sleep(150);
    same(t(`the keys « ${more.ctrl ? 'Ctrl+' : ''}${more.shift ? 'Shift+' : ''}${l} » open nothing (${what})`), await p.fr("[...document.querySelectorAll('[data-radix-popper-content-wrapper], .Dialog, .Modal, .excalidraw-eye-dropper-backdrop, .excalidraw-hyperlinkContainer, .Toast')].map(e => e.className || e.tagName)"), []);
    await p.escape();
  }
  await p.click(p.on(200, 500));
  await sleep(REST);
  same(t('  and nothing changed'), (await p.got()).length, from);

  // an address of the web pasted or dropped is a text or nothing: never a page shown, never a request
  const VIDEO = 'https://www.youtube.com/watch?v=gkGMXY0wekg';
  const paste = data => p.fr(`(() => { const d = new DataTransfer(); for (const [k, v] of Object.entries(${inScript(data)})) d.setData(k, v);
    document.dispatchEvent(new ClipboardEvent('paste', { clipboardData: d, bubbles: true, cancelable: true })); })()`);
  await p.hover(p.on(400, 510));
  await paste({ 'text/plain': VIDEO });
  await sleep(REST);
  same(t('a video address pasted: a text'), (await p.states()).at(-1)?.t.map(x => x[0]), ['à revoir avec la paie', VIDEO]);
  await p.hover(p.on(400, 540));
  await paste({ 'text/plain': 'vu sur le web', 'text/html': '<p>vu sur le web</p><img src="https://kit-check.invalid/a.png"><p>fin</p>' });
  await sleep(REST);
  same(t('a piece of a web page pasted: its words alone'), (await p.states()).at(-1)?.t.slice(2).map(x => x[0]), ['vu sur le web', 'fin']);
  await paste({ 'text/plain': 'mois\tjours\njanvier\t4\nfévrier\t7' });
  await sleep(REST);
  same(t('a table pasted: one text a line, no window of charts'), [(await p.states()).at(-1)?.t.slice(4).map(x => x[0].split(/\s+/)), await p.shown('.Dialog, .Modal', 'e.className')], [[['mois', 'jours'], ['janvier', '4'], ['février', '7']], []]);
  // what this kit does not offer, copied from another Excalidraw with a box: the box alone comes in. The others are magenta
  const element = (type, id, x, colour, more) => ({ type, id, x, y: 0, width: 100, height: 60, version: 1, versionNonce: 1, isDeleted: false, groupIds: [], boundElements: [], angle: 0, opacity: 100, strokeColor: colour,
    backgroundColor: colour, fillStyle: 'solid', strokeWidth: 4, strokeStyle: 'solid', roughness: 0, seed: 1, updated: 1, locked: false, frameId: null, index: null, roundness: null, link: null, ...more });
  const magenta = () => p.fr(`(() => { const c = document.querySelector('canvas.static'), d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0;
    for (let i = 0; i < d.length; i += 4) if (d[i] > 240 && d[i + 1] < 20 && d[i + 2] > 240) n++; return n; })()`);
  await p.hover(p.on(600, 20));
  await paste({ 'text/plain': show({ type: 'excalidraw/clipboard', files: {}, elements: [element('rectangle', 'r1', 0, '#ffec99'), element('embeddable', 'e1', 120, '#ff00ff', { link: VIDEO, validated: true }),
    element('line', 'l1', 240, '#ff00ff', { points: [[0, 0], [100, 60]], lastCommittedPoint: null, startBinding: null, endBinding: null, startArrowhead: null, endArrowhead: null }),
    element('freedraw', 'f1', 360, '#ff00ff', { points: [[0, 0], [50, 30], [100, 60]], pressures: [], simulatePressure: true, lastCommittedPoint: null })] }) });
  await sleep(REST);
  same(t('a box, a web page, a line and a free drawing pasted: the box alone'), [(await p.states()).at(-1)?.b.length, await magenta()], [6, 0]);
  await p.letter('z', { ctrl: true });
  await sleep(REST);
  // a diagram file dropped would take the place of his
  const other = path.join(work, 'other.excalidraw');
  fs.writeFileSync(other, show({ type: 'excalidraw', version: 2, source: '', elements: [element('rectangle', 'r2', 0, '#ff00ff')], appState: {}, files: {} }));
  for (const type of ['dragEnter', 'dragOver', 'drop']) await p.S('Input.dispatchDragEvent', { type, x: p.on(700, 400)[0], y: p.on(700, 400)[1], data: { items: [], files: [other], dragOperationsMask: 1 } });
  await sleep(REST);
  same(t('a diagram file dropped: his diagram stays'), [(await p.states()).at(-1)?.b.length, await magenta()], [5, 0]);
  for (const type of ['dragEnter', 'dragOver', 'drop'])
    await p.S('Input.dispatchDragEvent', { type, x: p.on(700, 400)[0], y: p.on(700, 400)[1], data: { items: [{ mimeType: 'text/plain', data: VIDEO }, { mimeType: 'text/uri-list', data: VIDEO }], dragOperationsMask: 1 } });
  await sleep(REST);
  same(t('no page of the web inside the diagram'), await p.fr("document.querySelectorAll('iframe, .excalidraw__embeddable-container').length"), 0);
  last = (await p.states()).at(-1);
  same(t('  his boxes and arrows as they were'), [last?.b.map(b => b[0]).slice(0, 4), last?.b.length, last?.a, last?.l], [['b1', 'b2', 'b3', 'b4'], 5, ARROWS.slice(0, 3), 1]);

  // (j) storage is refused in the frame, and the editor ran all this without it
  same(t('(j) storage refused in the frame'), await p.fr('(() => { try { return String(localStorage.length); } catch (e) { return e.name; } })()'), 'SecurityError');
  same(t('(j) no script error, no console error, no refusal by the CSP'), p.problems, []);
  // (h), (i) its requests, from the first byte, every frame and worker included
  same(t('(h) requests: the page\'s own file and nothing else'), await p.asked(), [p.url]);
}

// what his toolbar, menus and windows hold (language, hidden entries)
async function controls(p, lang) {
  const t = s => `${lang}: ${s}`;
  same(t(`(k) the toolbar: these tools, in this order, titled in ${lang === 'en' ? 'English' : 'French'}`), await p.shown('.App-toolbar label.ToolIcon, .App-toolbar button', 'e.title'), TOOLS[lang]);
  same(t('undo, redo and zoom are there'), await p.shown('.App-menu_bottom button', 'e.dataset.testid || e.className').then(l => [l.includes('button-undo'), l.includes('button-redo'), l.some(c => /zoom-in/.test(c)), l.some(c => /zoom-out/.test(c)), l.some(c => /reset-zoom/.test(c))]), [true, true, true, true, true]);
  same(t('no library button'), await p.shown('.sidebar-trigger, .library-button', 'e.className'), []);
  // a box selected: no style panel
  await p.click(p.on(60, 145));
  await sleep(200);
  same(t('a box selected: no style panel'), await p.shown('.selected-shape-actions, .App-mobile-menu, .color-picker__button', 'e.className'), []);
  // the menu
  await p.press('[data-testid="main-menu-trigger"]');
  await sleep(300);
  await p.shot(`${lang}-menu.png`);
  const entries = await p.shown('[data-testid="dropdown-menu"] button', 'e.dataset.testid');
  check(t('the menu opens'), entries.length > 0);
  same(t('  no load, save, export, theme nor colour entry'), entries.filter(e => /load|save|export|image|dark|theme|background|palette/i.test(e)), []);
  same(t('  no link to the web'), await p.shown('a[href]', 'e.href'), []);
  await p.escape();
  // the menu of a right click on a box
  await p.click(p.on(60, 145), { button: 'right', buttons: 2 });
  await sleep(300);
  await p.shot(`${lang}-right-click.png`);
  const items = await p.shown('.context-menu li', 'e.dataset.testid');
  check(t('a right click on a box opens its menu'), items.includes('deleteSelectedElements'), show(items));
  same(t('  no export, library, frame, style nor link entry'), items.filter(e => /png|svg|library|frame|style|link/i.test(e)), []);
  await p.escape();
  // the help window
  await p.press('.help-icon');
  await sleep(300);
  same(t('the help window: no link to the web'), [(await p.shown('.HelpDialog', '1')).length, await p.shown('a[href]', 'e.href')], [1, []]);
  await p.escape();
  // the search and its side panel
  await p.letter('f', { ctrl: true });
  await sleep(500);
  same(t('the search panel: no library tab'), await p.shown('.sidebar-tab-trigger', 'e.getAttribute("aria-controls") || ""').then(l => l.filter(x => /library/i.test(x))), []);
}

/// each tool he is given, used once, the arrows drawn as a hand does: from the middle of a box to the middle of another
async function tools(p) {
  const tool = name => p.press(`[data-testid="toolbar-${name}"]`), last = async () => (await p.states()).at(-1);
  // b1 and b4 have no colour, b5 has one
  await tool('arrow');
  await p.drag(p.on(1080, 185), p.on(150, 185));
  await sleep(REST);
  let said = await last();
  same('an arrow drawn from the middle of b4 to the middle of b1: bound at both ends', [said?.a, said?.l], [[...ARROWS, ['b4', 'b1', '']], 0]);
  await p.shot('arrow.png');
  await p.escape();
  await p.twice(p.on(615, 185));
  await p.type('à refaire');
  await p.escape();
  await sleep(REST);
  same('  a double-click on it and a text typed: its text', (await last())?.a.at(-1), ['b4', 'b1', 'à refaire']);
  for (const [name, shape, x] of [['diamond', 'choice', 100], ['ellipse', 'end', 400]]) {
    await tool(name);
    await p.drag(p.on(x, 380), p.on(x + 180, 460));
    await sleep(REST);
    const drawn = (await last())?.b.at(-1) || [];
    same(`the tool « ${name} »: a box of the shape « ${shape} »`, [/^~./.test(drawn[0]), ...drawn.slice(1, 3)], [true, '', shape]);
  }
  // an arrow between two boxes he has just drawn, still with no text
  await tool('arrow');
  await p.drag(p.on(190, 420), p.on(490, 420));
  await sleep(REST);
  said = await last();
  same('an arrow between the two boxes he drew: bound, named by their ids', [said?.a.at(-1), said?.l], [[said?.b.at(-2)[0], said?.b.at(-1)[0], ''], 0]);
  await tool('eraser');
  await p.click(p.on(680, 215));
  await sleep(REST);
  said = await last();
  same('the eraser on b5: out of `b`, its arrow loose', [said?.b.map(b => b[0]).slice(0, 4), said?.b.length, said?.l], [['b1', 'b2', 'b3', 'b4'], 6, 1]);
  await p.letter('z', { ctrl: true });
  await sleep(REST);
  same('  Ctrl+Z: b5 again, its arrow bound', [(await last())?.b.length, (await last())?.l], [7, 0]);
  // the hand and the zoom move the view, never the diagram
  const from = (await p.got()).length, { zoom, x, y } = p.view;
  await tool('hand');
  await p.drag(p.on(700, 400), p.on(740, 430));
  await sleep(300);
  await p.locate();
  same('the hand: the view moved by 40 and 30 px', [Math.round(p.view.x - x), Math.round(p.view.y - y)], [40, 30]);
  await p.press('.zoom-out-button');
  await sleep(300);
  await p.locate();
  same('the button « zoom out »: a tenth less', [zoom, p.view.zoom], [1, 0.9]);
  await sleep(REST);
  same('  and nothing said: the diagram did not change', (await p.got()).length, from);
  same('the tools: no error, no request', [p.problems, await p.asked()], [[], [p.url]]);
}

// boxes laid one over the other: an arrow goes to the smallest box under the pointer, and stays there
async function covered(p) {
  const draw = async (from, to) => { await p.tool('arrow'); await p.drag(from, to); await sleep(REST); return p.last(); };
  const b1 = p.on(150, 170), b3 = p.on(770, 100), b4 = p.on(1080, 170), b5 = p.on(770, 240);
  // a large box drawn around b3 and b5, so over them, and a small one close to the right side of b1
  await p.tool('rectangle');
  await p.drag(p.on(630, 30), p.on(910, 310));
  await p.tool('rectangle');
  await p.drag(p.on(268, 150), p.on(308, 190));
  await sleep(REST);
  const [large, small] = ((await p.last())?.b || []).slice(-2).map(b => b[0]);
  check('two boxes drawn, one of them over b3 and b5', /^~./.test(large) && /^~./.test(small), show([large, small]));
  await p.shot('covered.png');
  const want = [...ARROWS];
  for (const [what, from, to, arrow] of [
    ['from the middle of b3 to the middle of b5, both under a larger box: tied to both', b3, b5, ['b3', 'b5', '']],
    ['from the middle of b1 to the middle of b3: to b3, not to the box over it', b1, b3, ['b1', 'b3', '']],
    ['from b4 to a place where the larger box is alone: to that box', b4, p.on(770, 170), ['b4', large, '']],
    ['from b5 to a place of b1 close to its small neighbour: to b1', p.on(700, 260), p.on(256, 190), ['b5', 'b1', '']],
    ['from b4 to just below b3, over the larger box: to b3, as anywhere beside a box', b4, p.on(700, 147), ['b4', 'b3', '']]]) {
    want.push(arrow);
    const said = await draw(from, to);
    same(`an arrow ${what}`, [said?.a, said?.l], [want, 0]);
  }
  // a free text laid over the larger box is no box: an arrow to it goes to the box under it
  await p.tool('text');
  await p.click(p.on(60, 420));
  await p.type('Sous-traité');
  await p.escape();
  await p.drag(p.on(75, 430), p.on(700, 172));
  await p.escape();
  want.push(['b4', large, '']);
  let said = await draw(b4, p.on(700, 170));
  same('an arrow from b4 to a free text laid over the larger box: to that box', [said?.t.map(x => x[0]), said?.a, said?.l], [['Sous-traité'], want, 0]);
  // the end he drags moves; the other does not, though it stands in the larger box, 4 px from b3, and a small box is laid over it
  const along = k => p.on(880 + 90 * k, 124.8 + 20.4 * k);
  await p.tool('rectangle');
  await p.drag(p.on(872, 112), p.on(898, 138));
  await p.escape();
  await p.click(along(0.5));
  await p.drag(along(0.95), p.on(150, 200));
  await sleep(REST);
  want[2] = ['b3', 'b1', ''];
  said = await p.last();
  same('the end of the arrow b3 → b4 dragged onto b1: b3 → b1, the other arrows as they were', [said?.a, said?.l], [want, 0]);
  // the whole moved, by a key then by hand: arrows drawn from middle to middle hold
  await p.letter('a', { ctrl: true });
  await p.key('ArrowDown', { code: 'ArrowDown', vk: 40 });
  await sleep(REST);
  const places = b => b?.map(x => x.slice(3, 5));
  const before = places(said?.b);
  said = await p.last();
  same('everything selected and moved by an arrow key: every arrow holds', [places(said?.b), said?.a, said?.l], [before?.map(([x, y]) => [x, y + 1]), want, 0]);
  await p.drag(p.on(60, 145), p.on(60, 185));
  await sleep(REST);
  said = await p.last();
  same('  and by hand', [places(said?.b), said?.a, said?.l], [before?.map(([x, y]) => [x, y + 41]), want, 0]);
  // the box over them loaded with a colour, so filled: the same drawing area, its place known from the example
  await p.ev(`tell({ kind: 'load', ...${inScript({ ...LOAD, boxes: [...BOXES, ['zone', 'Une zone', 'step', 'blue', 630, 30, 280, 280]] })} })`);
  await p.until(ready(2));
  said = await draw(b3, b5);
  same('under a larger box that is filled: tied to both too', [said?.a, said?.l], [[...ARROWS, ['b3', 'b5', '']], 0]);
  await p.shot('covered-filled.png');
  same('boxes one over the other: no error, no request', [p.problems, await p.asked()], [[], [p.url]]);
}

// what he has not finished when the page asks (`flush`) or when he goes to the page
async function unfinished(p) {
  const b1 = p.on(150, 170), b3 = p.on(770, 100), b4 = p.on(1080, 170), b5 = p.on(770, 240);
  const twoClicks = async (from, to) => { await p.tool('arrow'); await p.click(from); await p.hover([(from[0] + to[0]) / 2, (from[1] + to[1]) / 2 + 30]); await p.click(to); };
  await twoClicks(b1, b5);
  let said = await p.ask();
  same('an arrow drawn by two clicks, then `flush`: tied at both ends', [said?.a, said?.l], [[...ARROWS, ['b1', 'b5', '']], 0]);
  await twoClicks(b4, b1);
  await p.click([5, 5]);
  await sleep(REST);
  said = await p.last();
  same('an arrow drawn by two clicks, then a click on the page around: tied at both ends', [said?.a, said?.l], [[...ARROWS, ['b1', 'b5', ''], ['b4', 'b1', '']], 0]);
  // its first click alone makes no arrow
  await p.tool('arrow');
  await p.click(b3);
  await p.hover(p.on(600, 420));
  said = await p.ask();
  same('one click alone, then `flush`: no arrow, not even a loose one', [said?.a.length, said?.l], [6, 0]);
  // a text being typed is held, and he can go on typing
  await p.twice(b3);
  await p.type('Fait');
  same('a text being typed, then `flush`: what is typed so far', (await p.ask())?.b[2].slice(0, 2), ['b3', 'Fait']);
  await p.type(' vite');
  await p.click([5, 5]);
  await sleep(REST);
  same('  typed on, then a click on the page around: the whole text', (await p.last())?.b[2].slice(0, 2), ['b3', 'Fait vite']);
  // a free text not written yet is nothing
  await p.tool('text');
  await p.click(p.on(60, 420));
  same('a free text still empty, then `flush`: nothing in `t`', (await p.ask())?.t, []);
  await p.type('note');
  same('  written: there', (await p.ask())?.t.map(x => x[0]), ['note']);
  await p.click([5, 5]);
  await sleep(REST);
  said = await p.last();
  same('  the same after a click on the page around, his arrows as he drew them', [said?.t.map(x => x[0]), said?.a, said?.l], [['note'], [...ARROWS, ['b1', 'b5', ''], ['b4', 'b1', '']], 0]);
  same('what he has not finished: no error, no request', [p.problems, await p.asked()], [[], [p.url]]);
}

// gestures of the library this editor refuses
async function refused(p) {
  const ids = said => said?.b.map(b => b[0].replace(/^~.+/, '~')), at = [p.on(680, 75), p.on(680, 375)];
  await p.drag(...at, { modifiers: 1 });
  await sleep(REST);
  let said = await p.last();
  same('b3 dragged with Alt held: b3 moves with its arrows, no copy', [ids(said), said?.b[2].slice(0, 5), said?.a, said?.l], [['b1', 'b2', 'b3', 'b4', 'b5'], ['b3', BOXES[2][1], 'step', 660, 360], ARROWS, 0]);
  await p.letter('d', { ctrl: true });
  await sleep(REST);
  said = await p.last();
  same('Ctrl+D on b3: one more box, of its text; b3 keeps its place and its arrows', [ids(said).sort(), said?.b.filter(b => b[1] === BOXES[2][1]).length, said?.b.find(b => b[0] === 'b3')?.slice(3, 5), said?.a, said?.l],
    [['b1', 'b2', 'b3', 'b4', 'b5', '~'], 2, [660, 360], ARROWS, 0]);
  // the modes that take the tools, or « undo », away
  await p.click(p.on(200, 450));
  const there = () => p.shown('.App-toolbar label.ToolIcon, [data-testid="button-undo"], [data-testid="button-redo"], .help-icon', 'e.title || e.dataset.testid || e.className');
  const all = await there();
  for (const l of ['r', 'z']) {
    await p.letter(l, { alt: true });
    await sleep(800);
    same(`the keys « Alt+${l} »: the tools, « undo » and the help stay`, [all.length > 9, await there(), await p.fr("document.querySelectorAll('.zen-mode, .excalidraw--view-mode').length")], [true, all, 0]);
    await p.letter(l, { alt: true });
  }
  await p.click(p.on(200, 450), { button: 'right', buttons: 2 });
  await sleep(300);
  const items = await p.shown('.context-menu li', 'e.dataset.testid');
  same('a right click beside the boxes: its menu, with no view nor zen mode', [items.includes('selectAll'), items.filter(e => /view|zen/i.test(e))], [true, []]);
  await p.escape();
  same('the gestures refused: no error, no request', [p.problems, await p.asked()], [[], [p.url]]);
}

// the library's window for a browser that refuses to measure texts (Brave) holds three links to the web: the frame stays
const BRAVE = `<script>navigator.brave = { isBrave: function isBrave() {} };
{ const own = CanvasRenderingContext2D.prototype.measureText; let first = true;
  CanvasRenderingContext2D.prototype.measureText = function (text) { if (first) { first = false; return { width: 0 }; } return own.call(this, text); }; }</script>`;
async function webLinks(p) {
  const found = await p.shown('a[href]', '[e.href, (r => [r.x + r.width / 2, r.y + r.height / 2])(e.getClientRects()[0])]');
  same('a browser that measures no text: the library\'s window and its links', found.map(l => new URL(l[0]).hostname), ['docs.excalidraw.com', 'github.com', 'discord.gg']);
  await p.shot('links.png');
  await p.fr("window.same = true");
  // (a link opened elsewhere asks from a tab of its own, which this page's requests do not show)
  const tabs = async () => (await browser.send('Target.getTargets')).targetInfos.filter(t => t.type === 'page').length, open = await tabs();
  for (const [i, [href, [x, y]]] of found.entries()) {
    const at = [AT + x, AT + y];
    for (const [what, act] of [['a click of the wheel', () => p.click(at, { button: 'middle', buttons: 4 })], ['Ctrl and a click', () => p.click(at, { modifiers: 2 })], ['Shift and a click', () => p.click(at, { modifiers: 8 })], ['a click', () => p.click(at)],
      ['the key Enter on it', async () => { await p.fr(`document.querySelectorAll('a[href]')[${i}].focus()`); await p.key('Enter', { code: 'Enter', vk: 13, text: '\r' }); }]]) {
      const [stays, focus] = await act().then(() => sleep(250)).then(() => p.fr(`[window.same === true && document.querySelectorAll('canvas').length === 2, document.activeElement?.href || '']`)).catch(e => [e.message]);
      same(`${what} on the link to ${new URL(href).hostname}: no request, no other tab, the editor stays`, [stays, [...new Set(p.requests)], await tabs(), what.includes('Enter') ? focus : href], [true, [p.url], open, href]);
    }
  }
  same('  and it still answers the page', (await p.ask(2000))?.b, told(BOXES));
}

// a `load` that cannot be drawn is said so, and the next one is drawn
async function refusals(p) {
  const load = async (more, ms = 5000) => { const n = await p.ev(`tell({ kind: 'load', ...${inScript({ ...LOAD, ...more })} })`); return await p.until(`got.length > ${n}`, ms) ? (await p.got())[n].m : null; };
  const error = text => ({ dg: 1, kind: 'error', text }), b = BOXES[0], but = (i, v) => { const c = [...b]; c[i] = v; return [c, ...BOXES.slice(1)]; };
  check('a first `load` whose boxes are no list: an answer', await p.until('got.length > 0', 5000));
  same('  `error`, in one line', (await p.got())[0]?.m, error('boxes: not a list'));
  for (const [more, text] of [
    [{ boxes: undefined }, 'boxes: not a list'],
    [{ boxes: [...BOXES, 'b6'] }, 'box 6: not a list'],
    [{ boxes: [...BOXES, null] }, 'box 6: not a list'],
    [{ boxes: but(0, '') }, 'box 1: its id is no text'],
    [{ boxes: but(0, 7) }, 'box 1: its id is no text'],
    [{ boxes: [...BOXES, ['b3', 'Un autre', 'step', '', 40, 400, 220, 80]] }, 'box 6 (b3): a second box of this id'],
    [{ boxes: but(1, 12) }, 'box 1 (b1): its text is no text'],
    [{ boxes: but(2, 'constructor') }, 'box 1 (b1): its shape is not step, choice or end'],
    [{ boxes: but(4, '40') }, 'box 1 (b1): its place or its size is no number'],
    [{ boxes: but(7, null) }, 'box 1 (b1): its place or its size is no number'],
    [{ boxes: [b.slice(0, 5)] , arrows: [] }, 'box 1 (b1): its place or its size is no number'],
    [{ arrows: 'b1' }, 'arrows: not a list'],
    [{ arrows: { length: 1 } }, 'arrows: not a list'],
    [{ arrows: [...ARROWS, 'b1'] }, 'arrow 5: not a list'],
    [{ arrows: [...ARROWS, ['b1', 'b9', '']] }, 'arrow 5: an end on no box'],
    [{ arrows: [...ARROWS, ['b1', 'b4', 4]] }, 'arrow 5: its text is no text']]) {
    same(`a \`load\` it cannot draw: \`error\`, « ${text} »`, await load(more, 2000), error(text));
  }
  same('  after it, `flush` has no answer: nothing is drawn', await p.ask(700), null);
  same('a good `load` after them: `ready`', await load({}), { dg: 1, kind: 'ready' });
  same('  the diagram as given', await p.ask(), { dg: 1, kind: 'state', b: told(BOXES), a: ARROWS, l: 0, t: [] });
  check('  and drawn', await p.locate());
  same('a `load` it cannot draw after a good one: `error`', await load({ boxes: 0 }), error('boxes: not a list'));
  same('  the diagram before it is gone', [await p.ask(700), await p.fr("document.querySelectorAll('canvas').length")], [null, 0]);

  // his state: the built diagram when it has another shape
  const his = { b: [['b1', 'Le mien', 'step', 40, 130, 220, 80]], a: [], l: 0, t: [] };
  const built = { b: told(BOXES), a: ARROWS, l: 0, t: [] };
  for (const [what, wrong] of [['a text', 'b1'], ['a list', [his.b]], ['with no boxes', { a: [] }], ['its boxes no list', { ...his, b: 'b1' }], ['a box no list', { ...his, b: [null] }], ['a box\'s text a number', { ...his, b: [['b1', 3, 'step', 40, 130, 220, 80]] }],
    ['two boxes of one id', { ...his, b: [his.b[0], his.b[0]] }], ['its arrows no list', { ...his, a: 'b1' }], ['an arrow no list', { ...his, a: [7] }], ['an arrow to no box', { ...his, a: [['b1', 'b9', '']] }],
    ['its texts no list', { ...his, t: 'note' }], ['a text no list', { ...his, t: ['note'] }], ['a text\'s place no number', { ...his, t: [['note', null, 3]] }]]) {
    const first = await load({ his: wrong }, 3000);
    same(`his state of another shape (${what}): the built diagram, then \`ready\``, [first?.kind, first?.kind === 'ready' ? await p.ask() : null], ['ready', { dg: 1, kind: 'state', ...built }]);
  }
  // and what is read without a word
  for (const [what, more, want] of [
    ['no `arrows`: no arrow', { arrows: undefined }, { ...built, a: [] }],
    ['`arrows` null: no arrow', { arrows: null }, { ...built, a: [] }],
    ['an arrow with no text, a colour that is none, another language: drawn', { lang: 'xx', boxes: but(3, 'constructor'), arrows: [['b1', 'b2']] }, { ...built, a: [['b1', 'b2', '']] }],
    ['no box at all: an empty diagram', { boxes: [], arrows: [] }, { b: [], a: [], l: 0, t: [] }],
    ['his state with `b` alone: his boxes', { his: { b: his.b } }, his],
    ['his state with every box erased: empty', { his: { b: [], a: [], l: 2, t: [] } }, { b: [], a: [], l: 0, t: [] }],
    ['his state with a box he drew flat, an arrow to it and one to itself: as he left it', { his: { ...his, b: [...his.b, ['~k', '', 'step', 400, 300, 120, 0]], a: [['b1', '~k', ''], ['b1', 'b1', '']] } }, { ...his, b: [...his.b, ['~k', '', 'step', 400, 300, 120, 0]], a: [['b1', '~k', ''], ['b1', 'b1', '']] }]]) {
    const first = await load(more, 3000);
    same(`a \`load\` with ${what}`, [first?.kind, first?.kind === 'ready' ? await p.ask() : null], ['ready', { dg: 1, kind: 'state', ...want }]);
  }
  same('the refusals: no script error, no request', [p.problems, await p.asked()], [[], [p.url]]);
}

// ---- the run ----------------------------------------------------------------------------------------------------------
const LIMIT = 900000;
setTimeout(async () => {
  for (const f of fails) console.log('FAIL ' + f);
  console.log(`FAIL the run stopped: no end after ${LIMIT / 1000} s, ${count} check(s) done`);
  await Promise.race([browser?.close(), sleep(12000)]);
  process.exit(1);
}, LIMIT).unref();

let code = 1;
try {
  check('the kit is there: ' + path.basename(KIT), kit, 'run `node make.mjs` first');
  browser = await launch();
  console.log(`browser: ${exe} (${(await browser.send('Browser.getVersion')).product})`);

  let p = await open(parentPage({ load: LOAD }));
  if (await p.until(ready(1), 20000)) { await sleep(300); await p.shot('fr.png'); }
  await hands(p, 'with the CSP');
  await p.shot('fr-edited.png');
  await p.close();

  p = await open(parentPage({ load: LOAD, csp: false }));
  await hands(p, '(i) with no CSP');
  await p.close();

  // the witness of (h) and (i): a frame that does ask for an outside address is seen, by its page and by a script
  p = await open(parentPage({ load: LOAD, csp: false, extra: '<img src="https://kit-check.invalid/a.png"><script>fetch("https://kit-check.invalid/b").catch(() => {})</script>' }));
  await sleep(1500);
  same('the witness: a frame that asks for two outside addresses is seen doing it', (await p.asked()).filter(u => u !== p.url), ['https://kit-check.invalid/a.png', 'https://kit-check.invalid/b']);
  await p.close();

  for (const lang of ['fr', 'en']) {
    p = await open(parentPage({ load: { ...LOAD, lang } }));
    if (await p.until(ready(1)) && await p.locate()) { await p.shot(`${lang}.png`); await controls(p, lang); same(`${lang}: no error, no request`, [p.problems, await p.asked()], [[], [p.url]]); }
    else check(`${lang}: the editor is drawn`, false, show(p.problems.slice(0, 5)));
    await p.close();
  }

  for (const [what, run, extra = ''] of [['the tools', tools], ['boxes one over the other', covered], ['what he has not finished', unfinished], ['the gestures refused', refused], ['the links', webLinks, BRAVE]]) {
    p = await open(parentPage({ load: LOAD, extra }));
    if (await p.until(ready(1)) && await p.locate()) await run(p).catch(e => check(`${what}: the checks ran to their end`, false, e.message));
    else check(`${what}: the editor is drawn`, false, show(p.problems.slice(0, 5)));
    await p.close();
  }

  p = await open(parentPage({ load: { ...LOAD, boxes: 'b1' } }));
  await refusals(p).catch(e => check('a `load` it cannot draw: the checks ran to their end', false, e.message));
  await p.close();

  // his saved state given back: his boxes, his texts, his arrows, his free text; then the diagram as built, in the same frame
  const HIS = {
    b: [['b1', BOXES[0][1], 'step', 10, 300, 220, 80], ['b2', 'Accord du manager ?', 'choice', 350, 110, 220, 120], ['b3', BOXES[2][1], 'step', 660, 60, 220, 80],
      ['~k1', 'Contrôle', 'end', 970, 330, 160, 70], ['b5', BOXES[4][1], 'step', 660, 200, 220, 80]],
    a: [['b1', 'b2', ''], ['b2', '~k1', 'oui, sous réserve']], l: 1, t: [['à revoir', 40, 480]] };
  p = await open(parentPage({ load: { ...LOAD, his: HIS } }));
  if (await p.until(ready(1)) && await p.locate()) {
    await sleep(REST);
    same('his state given back: nothing said before a gesture', (await p.got()).length, 1);
    await p.ev("tell({ kind: 'flush' })");
    await p.until('got.length > 1', 2000);
    // a loose arrow is only counted in a saved state: it cannot be drawn again
    same('  his boxes, arrows and free text as he left them, his temporary id kept, the built colours', (await p.got())[1]?.m, { dg: 1, kind: 'state', ...HIS, l: 0 });
    await p.shot('his.png');
    await p.letter('z', { ctrl: true });
    await sleep(REST);
    same('  nothing to undo in it', (await p.got()).length, 2);
    await p.drag(p.on(30, 315), p.on(130, 315));
    await p.ev(`tell({ kind: 'load', ...${inScript(LOAD)} })`);
    check('a second `load`: `ready` again', await p.until(ready(2)));
    await sleep(REST);
    const since = (await p.got()).map(g => g.m.kind);
    same('  no `state` of the diagram it replaces after it', since.lastIndexOf('ready'), since.length - 1);
    await p.ev("tell({ kind: 'flush' })");
    await sleep(200);
    same('  the diagram as built', (await p.states()).at(-1), { dg: 1, kind: 'state', b: told(BOXES), a: ARROWS, l: 0, t: [] });
    // the frame listens to its parent only
    const n = (await p.got()).length;
    await p.fr("postMessage({ dg: 1, kind: 'flush' }, '*')");
    await sleep(500);
    same('a message that does not come from the parent: no answer', (await p.got()).length, n);
    same('his state: no error, no request', [p.problems, await p.asked()], [[], [p.url]]);
  } else check('his state given back: the editor is drawn', false, show(p.problems.slice(0, 5)));
  await p.close();

  // texts and ids that break a careless page, long texts, no arrow, two arrows between the same boxes, boxes one on the other
  const HARD = 'Il dit « oui » et "non"\n</script><!-- <script> 🙂\tfin ';
  const LONG = 'Vérifier le solde des congés, le planning de l\'équipe et la date de retour, puis prévenir le salarié et le manager si une des trois conditions manque, avant la clôture de la paie du mois en cours, svp.';
  const hard = [['constructor', HARD, 'step', 'blue', -500, 0, 220, 80], ['__proto__', LONG, 'choice', 'amber', 0, 0, 220, 120], ['1', LONG, 'end', 'violet', 400, 0, 160, 70],
    ['b3', 'vert', 'step', 'green', 0, 600, 220, 80], ['b5', 'rouge', 'step', 'red', 0, 740, 220, 80], ['g', 'gris', 'step', 'grey', 400, 600, 40, 40], ['h', 'dessus', 'step', '', 400, 600, 40, 40]];
  const links = [['b3', 'b5', 'aller'], ['b5', 'b3', 'retour'], ['g', 'h', 'même place'], ['constructor', '__proto__', '« </script> »']];
  p = await open(parentPage({ load: { lang: 'fr', boxes: hard, arrows: links, his: null } }));
  if (await p.until(ready(1)) && await p.locate([110, 640], [110, 780])) {
    await p.shot('hard.png');
    await p.ev("tell({ kind: 'flush' })");
    await p.until('got.length > 1', 2000);
    same('texts with guillemets, line breaks, tags, an emoji, a tab: said as they were given, sizes and arrows too', (await p.got())[1]?.m, { dg: 1, kind: 'state', b: told(hard), a: links, l: 0, t: [] });
    await p.drag(p.on(20, 615), p.on(20, 655));
    await sleep(REST);
    same('  one box moved: that box alone', (await p.states()).at(-1)?.b, told(hard).map(b => b[0] === 'b3' ? ['b3', 'vert', 'step', 0, 640, 220, 80] : b));
    same('hard texts: no error, no request', [p.problems, await p.asked()], [[], [p.url]]);
  } else check('hard texts: the editor is drawn', false, show(p.problems.slice(0, 5)));
  await p.close();

  // a frame that is not shown when it starts (a tab the page has not opened yet): the whole diagram once it is
  p = await open(parentPage({ load: LOAD, hidden: true }));
  check('a frame not shown yet: `ready` arrives', await p.until(ready(1)), show(p.problems.slice(0, 5)));
  await p.ev("frame.style.display = ''; 1");
  await sleep(REST);
  if (await p.ev(ready(1)) && await p.locate()) same('  shown: the whole diagram, at its own size', [p.view.zoom === 1, Math.abs(p.view.x + 615 - FRAME.width / 2) < 40], [true, true]);
  else check('  shown: the diagram is drawn', false);
  await p.ev("frame.style.width = '700px'; 1");
  await sleep(REST);
  if (await p.locate()) same('  a narrower frame, before any gesture: still the whole diagram', [p.view.x + 40 * p.view.zoom >= 0, p.view.x + 1190 * p.view.zoom <= 700], [true, true]);
  else check('  a narrower frame: the diagram is drawn', false);
  await p.shot('narrow.png');
  await p.close();
  same('the frames of all these pages said `error`, `ready` and `state`, nothing else', [...kinds].sort(), ['error', 'ready', 'state']);
} catch (e) {
  fails.push(`the run stopped after ${count} check(s): ` + (e.stack || e.message));
} finally {
  if (browser) await browser.close();
  try { fs.rmSync(work, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }); } catch { console.log(`note: not deleted: ${work}`); }
}
if (fails.length) { for (const f of fails) console.log('FAIL ' + f); console.log(`FAIL: ${fails.length} of ${count} check(s)`); }
else { console.log(`screenshots: ${shots}`); console.log(`KIT OK (${count} checks)`); code = 0; }
process.exit(code);
