// The window's glue (Pass 71): runs as a module after the ext-apps App bundle, in the window server.mjs serves.
// On `show-validation-page`'s result, in this order (the page reads its channel once, when its script starts:
// references/page.md § 1, « A window inside a conversation »):
// 1. window.aivChannel = { host, send }: `host` the host's name, `send` the text as the owner's message (`ui/message`);
//    refused, the same text into the AI's context (`ui/update-model-context`), then "context"; both refused, rejected.
//    The page words every line itself (Pass 70).
// 2. (speed S1) the markup (the last part) and each media value fetched from the server's app-only tool, the values put
//    back into the markup by one string splice (never through a DOM attribute, which would unescape a srcdoc value): the
//    markup the page gets is the one build wrote;
// 3. the page's markup in place, then its own script (window.__aivStart), byte for byte the template's. (speed S4) A page
//    built from another template than the program read at its start (aiv.frame): its own style and script, two more parts,
//    run in place of the window's copy (the style into <style id="aiv-frame">, the script as a script element, then a
//    one-line sentinel); a script that does not read the channel by its names, or that did not run, says so.
// A result with no page (Pass 72): the loading line says why, in the result's own text.
// (English page, plan 2 Task 4) The window's own lines in the language it speaks: the browser's until a page arrives, then the
// page's (server.mjs WORDS, set before the first paint).
const App = window.__McpApp;
const app = new App({ name: "ai-validation-window", version: "1.0.0" }, {}, { autoResize: true });
const PART_TOOL = "validation-page-part";
const restore = (markup, mark, parts) => markup.split(mark).map((s, i) => (i ? parts[i - 1] : "") + s).join("");
// (speed S4) the names this window gives the page, which a page's own script must read: the channel and its two members
const ENTRY = [["window.aivChannel", /\bwindow\.aivChannel\b/], ["send", /\.send\b/], ["host", /\.host\b/]];
let started = false, folder = "";

async function send(text) {
  // (speed S7 b) his copied text saved beside his validation first (`read --window`); a refusal or a failure there never
  // stops the message, which still carries the same text
  if (folder) {
    try { await app.callServerTool({ name: "save-answers", arguments: { folder, text } }); } catch (e) { /* the message carries it */ }
  }
  const content = [{ type: "text", text }];
  return app.sendMessage({ role: "user", content })
    .then(r => { if (r && r.isError) throw new Error("ui/message refused"); })
    .catch(() => app.updateModelContext({ content }).then(r => {
      if (r && r.isError) throw new Error("ui/update-model-context refused");
      return "context";
    }))
    .catch(async e => {
      // (Task 9 review I2) refused both ways: the page falls back to his copy and paste, which he may edit; the saved text
      // dropped, so that his paste is what is read
      if (folder) {
        try { await app.callServerTool({ name: "save-answers", arguments: { folder, text: "" } }); } catch (e2) { /* read --window then refuses on the stamp */ }
      }
      throw e;
    });
}

// (English page, plan 2 Task 4) one of the window's own lines (window.__aivWords, server.mjs WORDS) in the language it speaks
// now (window.__aivLang), its `{why}` replaced once, the reason as given
const say = (key, why) => window.__aivWords[window.__aivLang][key].replace("{why}", () => String(why));
// a page's language as its script reads it: its body's data-lang when the window has words for it, else French
const langOf = body => (m => m && Object.prototype.hasOwnProperty.call(window.__aivWords, m[1]) ? m[1] : "fr")(/\sdata-lang="([^"]*)"/.exec(body || ""));

function failed(why) {
  const l = document.getElementById("aiv-loading");
  if (l) l.textContent = say("failed", why);
}

async function render(aiv) {
  if (started) return;
  // (speed S1, S4) only the result this glue knows: v 3, the markup fetched after the media values, then (aiv.frame) the
  // page's own style and script; another shape says so, never waits
  if (!aiv || aiv.v !== 3 || typeof aiv.page !== "string" || !Number.isInteger(aiv.parts)) return failed(say("noPage"));
  started = true;
  folder = typeof aiv.folder === "string" ? aiv.folder : "";
  // (English page, plan 2 Task 4) from now on the window speaks the page's language: its <html lang>, title, loading line
  window.__aivSay(langOf(aiv.body));
  const host = app.getHostVersion() || {};
  window.aivChannel = { host: String(host.name || ""), send };
  const parts = [];
  // (two programs, 2026-12-22) the page as this window was given it, for a program that did not build it (server.mjs reread)
  const again = typeof aiv.sum === "string" ? { again: { folder, sum: aiv.sum, frame: aiv.frame === true } } : {};
  try {
    for (let i = 0; i <= aiv.parts + (aiv.frame === true ? 2 : 0); i++) {
      const r = await app.callServerTool({ name: PART_TOOL, arguments: { page: aiv.page, index: i, ...again } });
      // refused, the page's own style and script not asked for: this program may run another template; asked once with them
      if (i === 0 && r && r.isError && again.again && aiv.frame !== true) { started = false; return render({ ...aiv, frame: true }); }
      const t = r && r.content && r.content[0] && r.content[0].text;
      if (!r || r.isError || typeof t !== "string") throw new Error(typeof t === "string" ? t : "part " + i + " refused");
      parts.push(t);
    }
  } catch (e) { return failed((e && e.message) || e); }
  const own = aiv.frame === true ? { script: parts.pop(), style: parts.pop() } : null;
  const markup = parts.pop();
  if (markup.split(aiv.mark).length !== parts.length + 1) return failed("its parts do not match its markup");
  const missing = own ? ENTRY.filter(([, re]) => !re.test(own.script)).map(([n]) => n) : [];
  if (missing.length) return failed("its page template does not read this window's channel: " + missing.join(", "));
  if (own) document.getElementById("aiv-frame").textContent = own.style;
  if (aiv.title) document.title = aiv.title;
  const attrs = document.createElement("template");
  attrs.innerHTML = "<p" + (aiv.body || "") + "></p>";
  for (const a of attrs.content.firstChild.attributes) document.body.setAttribute(a.name, a.value);
  document.body.innerHTML = restore(markup, aiv.mark, parts);
  if (!own) return window.__aivStart();
  for (const code of [own.script, "window.__aivRan = 1;"]) {
    const s = document.createElement("script");
    s.textContent = code;
    document.body.appendChild(s);
  }
  if (window.__aivRan !== 1) {
    document.body.innerHTML = '<p id="aiv-loading"></p>';
    failed("this app does not run the page's script");
  }
}

// (Pass 72) a result with no page (the program refused: build's FAIL lines, a folder with no questions.md…): its own text
app.ontoolresult = params => {
  const aiv = params && params.structuredContent && params.structuredContent.aiv;
  if (aiv) return render(aiv);
  const text = ((params && params.content) || []).map(c => (c && c.text) || "").join("\n").trim();
  failed(text || say("noPage"));
};
app.connect().catch(e => failed(say("noHost", (e && e.message) || e)));
