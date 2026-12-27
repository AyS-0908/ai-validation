#!/usr/bin/env node
// Builds the diagram editor of the validation page: one self-contained script, and the licences of what it holds.
//
//   npm ci                 once, in this folder: the exact versions of package-lock.json (node_modules is never committed)
//   node make.mjs          writes ..\diagram_kit.js and ..\diagram_kit.notices.txt
//   node make.mjs --check  writes nothing; exit 0 = both files are what a rebuild gives, byte for byte; 1 = one is not
//   exit 2 = usage, no node_modules here, or one that holds another version than package.json or package-lock.json names
//
// The kit is the editor (entry.jsx) with what would load from outside taken out of the library's own code, never only
// blocked: each cut below names the text it expects and how many times, and the finished kit is searched again. A new version
// of the library that moves one of these texts stops the build.
// Line ends: a rebuild holds no CR (checked), so git stores it as written; a checkout that turned LF into CR LF
// (core.autocrlf) is read back as LF before the comparison, which loses nothing.
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const KIT = path.join(HERE, "..", "diagram_kit.js"), NOTICES = path.join(HERE, "..", "diagram_kit.notices.txt");
const EDITOR = path.join(HERE, "node_modules", "@excalidraw", "excalidraw");
const stop = (code, message) => { console.error(message); process.exit(code); };

const args = process.argv.slice(2);
if (args.length > 1 || (args.length && args[0] !== "--check")) stop(2, "usage: node make.mjs [--check]");
if (!fs.existsSync(path.join(EDITOR, "package.json"))) stop(2, `no node_modules in ${HERE}: run \`npm ci\` in that folder first`);
// a rebuild says something of the committed files only when it is made from the versions they were made from
const json = (...at) => JSON.parse(fs.readFileSync(path.join(HERE, ...at), "utf8"));
const pins = json("package.json"), wanted = [...Object.entries({ ...pins.dependencies, ...pins.devDependencies }).map(([name, version]) => [`node_modules/${name}`, version]),
  ...Object.entries(json("package-lock.json").packages).filter(([folder]) => folder).map(([folder, p]) => [folder, p.version, p.optional])];
const others = wanted.flatMap(([folder, version, optional]) => {
  const there = fs.existsSync(path.join(HERE, folder, "package.json")) ? json(folder, "package.json").version : "";
  return there === version || (!there && optional) ? [] : [`${folder}: ${there || "absent"}, ${version} expected`];
});
if (others.length) stop(2, `node_modules is not what package.json and package-lock.json name: run \`npm ci\` in ${HERE}\n  ${[...new Set(others)].join("\n  ")}`);
const { build } = await import("esbuild");

// ---- the cuts in the library's code ---------------------------------------------------------------------------------
const cuts = new Map();
// `count` replacements made in `text`, or the build stops
function cut(name, text, re, by, count) {
  let n = 0;
  const out = text.replace(re, (...m) => { n++; return typeof by === "function" ? by(...m) : by; });
  if (n) cuts.set(name, [(cuts.get(name)?.[0] || 0) + n, count]);
  return out;
}

const FONTS = path.join(EDITOR, "dist", "prod", "fonts");
function fonts(code) {
  // the address of each font file is a string of its own: `ec="./fonts/Excalifont/….woff2"`, named by the faces that use it:
  // `{uri:ec,descriptors:{unicodeRange:"…"}}`. Excalifont's become the file itself, the other fonts' faces go.
  const others = new Set();
  code = cut("a font address", code, /([\w$]+)="\.\/fonts\/(\w+)\/([\w.-]+\.woff2)"/g, (_, name, family, file) => {
    if (family === "Excalifont") return `${name}="data:font/woff2;base64,${fs.readFileSync(path.join(FONTS, family, file)).toString("base64")}"`;
    others.add(name);
    return `${name}=""`;
  }, 230);
  return cut("a face of another font", code, /\{uri:([\w$]+)(?:,descriptors:\{[^{}]*\})?\},?/g, (whole, name) => others.has(name) ? "" : whole, 232);
}

// The box an arrow's end goes to. The library takes the one drawn last, and the middle of a box only when that box is filled.
// Here: the smallest box the pointer is in, whatever its colour and what lies over it. Just beside a box (the library's own
// margin, 16 to 32 px) is that box too, the nearest one; inside a larger box, only when the smaller one's outline is the nearer.
// A free text is taken only where there is no box.
function ties(code) {
  // the library's own functions this needs, by what they do: the margin test (with the shape of a box and the maker of a point),
  // « is this point in this shape », the distance to an outline, « the box this end was tied to, when it is still there »
  const margin = code.match(/([\w$]+)=\(([\w$]+),\{x:([\w$]+),y:([\w$]+)\},([\w$]+),[\w$]+,[\w$]+\)=>\{let [\w$]+=[\w$]+\(\2,\2\.width,\2\.height,[\w$]+\),[\w$]+=([\w$]+)\(\2,\5\);return [\w$]+\(([\w$]+)\(\3,\4\)/);
  const inside = code.match(/([\w$]+)=\(([\w$]+),([\w$]+)\)=>\{switch\(\3\.type\)\{case"polygon":return [\w$]+\(\2,\3\.data\);case"line":return!1/);
  const distance = code.match(/,gap:Math\.max\(1,([\w$]+)\(/);
  const kept = code.match(/([\w$]+)=\([\w$]+,([\w$]+),[\w$]+,[\w$]+\)=>\{let [\w$]+=[\w$]+\([\w$]+,\2,[\w$]+\),[\w$]+=\2==="start"\?[\w$]+\.startBinding\?\.elementId:/);
  if (!margin || !inside || !distance || !kept) return code;
  const [, near, , , , , shape, point] = margin;
  code = cut("the box under an arrow's end", code, /([\w$]+)=\(([\w$]+),([\w$]+),([\w$]+),([\w$]+),([\w$]+),([\w$]+)\)=>\{if\(\7\)\{let [\w$]+=!1,[\w$]+=[\w$]+\(\3,([\w$]+)=>([\w$]+)\(\8,!1\)&&[\w$]+\(\8,\2,\4,\5,\(\6\|\|![\w$]+\(\8\)\)&&!([\w$]+)\(\8\)\)\)[^]{0,400}?\.pop\(\)\}return [\w$]+\(\3,([\w$]+)=>[^;{}]*?\)\)&&![\w$]+\(\11\)\)\)\}/g,
    (_, name, ...m) => `${name}=(pointer,elements,map,zoom)=>{const place=${point}(pointer.x,pointer.y),size=box=>box.width**2+box.height**2,away=box=>${distance[1]}(box,place),within=box=>${inside[1]}(place,${shape}(box,map)),`
      + `all=elements.filter(box=>!box.isDeleted&&${m[7]}(box,!1)&&!${m[8]}(box)&&${near}(box,pointer,map,zoom,!0)).reverse(),boxes=all.filter(box=>box.type!=="text"),found=boxes.length?boxes:all,`
      + `under=found.filter(within).sort((one,two)=>size(one)-size(two))[0],beside=found.filter(box=>!within(box)&&(!under||size(box)<size(under)&&away(box)<away(under))).sort((one,two)=>away(one)-away(two))[0];return beside||under||null}`, 1);
  // an end he does not drag stays tied to its box: the library looks again for a box at that place, and lets go of an end that
  // stands deep in its box, so of an arrow drawn from middle to middle, once it is moved with the whole
  code = cut("an end deep in its box", code, /(let ([\w$]+)=[\w$]+\.get\([\w$]+\);if\([\w$]+\(\2\)&&[\w$]+\(\2,[\w$]+,[\w$]+,[\w$]+)(\)\)return \2\}return null)/g, (_, head, name, tail) => `${head},!0${tail}`, 1);
  code = cut("an arrow moved whole", code, /([\w$]+)&&([\w$]+)\?[\w$]+\([\w$]+,"(?:start|end)",[\w$]+,[\w$]+,[\w$]+\):null/g, (_, box, on) => `${box}&&${on}?${box}:null`, 2);
  return cut("the end he does not drag", code, /\?"keep":([\w$]+\(([\w$]+),("start"|"end"),([\w$]+),[\w$]+,([\w$]+)\))/g, (_, search, arrow, end, map, zoom) => `?"keep":${kept[1]}(${arrow},${end},${map},${zoom})||${search}`, 2);
}

const library = { name: "library", setup(b) {
  // (Go's patterns know no negative lookahead: a plain filter, the choice made here)
  const stub = { path: path.join(HERE, "stub.js") };
  b.onResolve({ filter: /mermaid-to-excalidraw/ }, () => stub);
  b.onResolve({ filter: /locales\/[A-Za-z-]+-[A-Z0-9]+\.js$/ }, a => /locales\/fr-FR-/.test(a.path) ? null : stub);
  b.onLoad({ filter: /excalidraw.dist.prod.[\w.-]+\.js$/ }, a => {
    let code = fonts(fs.readFileSync(a.path, "utf8"));
    code = cut("the fonts' fallback address", code, /`https:\/\/esm\.sh\/\$\{[\w$.]+\?`[^`]*`:"@excalidraw\/excalidraw"\}\/dist\/prod\/`/g, '""', 1);
    code = cut("a widget's script", code, /<script async[^>]* src="https:\/\/[\w./]+\/widgets\.js"[^>]*><\\\/script>/g, "", 2);
    code = cut("a server of the library, or its key", code, /VITE_APP_\w+:(?:"[^"]*"|'[^']*'|`[^`]*`),/g, "", 14);
    // the library lets its host turn the image tool off, and forgets the others the same option names
    code = cut("the tools' option", code, /tools:\{image:([\w$]+)\.UIOptions\?\.tools\?\.image\?\?!0\}/g, (_, props) => `tools:{...${props}.UIOptions?.tools}`, 1);
    // Alt held while a box is dragged leaves a copy behind, which takes the place, the arrows and the rank of the box
    code = cut("a copy by Alt", code, /[\w$]+\.altKey&&![\w$]+\.hit\.hasBeenDuplicated/g, "!1", 1);
    code = ties(code);
    return { contents: code, loader: "js" };
  });
  b.onLoad({ filter: /excalidraw.dist.prod.index\.css$/ }, a => ({
    contents: cut("a font of the style sheet", fs.readFileSync(a.path, "utf8"), /@font-face\{[^{}]*url\("\.\/fonts\/[^{}]*\}/g, "", 4), loader: "text" }));
} };

const made = await build({
  absWorkingDir: HERE, entryPoints: ["entry.jsx"], outfile: "kit.js", write: false, metafile: true, logLevel: "warning",
  bundle: true, minify: true, format: "iife", target: "es2022", charset: "ascii", legalComments: "external",
  conditions: ["production"], plugins: [library], loader: { ".css": "text" },
  // the library's own worker is found through its address, which one script inside a page does not have
  define: { "process.env.NODE_ENV": '"production"', "import.meta.env": "{}", "import.meta.url": "undefined" },
});
for (const [name, [n, count]] of cuts) if (n !== count) stop(1, `${name}: ${n} found, ${count} expected: the library changed, read make.mjs again`);
if (cuts.size !== 12) stop(1, `${cuts.size} of the 12 cuts were made (${[...cuts.keys()].join(", ")}): the library changed, read make.mjs again`);

const text = end => made.outputFiles.find(f => f.path.endsWith(end)).text;
// the kit stands in an HTML script: `<!--` would change how the page reads what follows it. In the kit it is only ever inside
// a string or a pattern, where `<\!--` is the same text (one elsewhere would no longer parse, below)
const kit = text("kit.js").replaceAll("<!--", "<\\!--");
new vm.Script(kit);
for (const [what, re] of [["an address of a font server", /esm\.sh/], ["a widget's script", /widgets\.js/], ["the library's servers or their key", /firebase|cloudfunctions|AIza/], ["a font file's address", /\/fonts\/|\.woff2["'`)]/], ["a relative address of the style sheet", /url\(["']?\.\.?\//],
  ["an `@import`", /@import/], ["an end of script", /<\/script/i], ["a comment's opening", /<!--/], ["a CR", /\r/], ["this folder's address", new RegExp(path.basename(path.resolve(HERE, "..", "..")).replace(/[^\w\s-]/g, "\\$&") + "[\\\\/]")]])
  if (re.test(kit)) stop(1, `the kit still holds ${what}: ${kit.slice(Math.max(0, kit.search(re) - 60), kit.search(re) + 60)}`);

// ---- the licences ----------------------------------------------------------------------------------------------------
const lf = s => s.replace(/\r\n?/g, "\n");
const read = p => lf(fs.readFileSync(p, "utf8")).trim();
// every package a part of the kit comes from, by its folder
const folders = new Set();
for (const input of Object.keys(Object.values(made.metafile.outputs).find(o => o.entryPoint).inputs)) {
  const m = input.match(/^(.*node_modules\/(?:@[^/]+\/)?[^/]+)\//);
  if (m) folders.add(m[1]);
}
const packages = [...folders].map(folder => {
  const about = JSON.parse(fs.readFileSync(path.join(HERE, folder, "package.json"), "utf8"));
  const file = fs.readdirSync(path.join(HERE, folder)).sort().find(f => /^licen[cs]e/i.test(f));
  // (`licenses`, a list, is how old packages say it)
  const licence = about.license || (about.licenses || []).map(l => l.type).join(" OR ");
  if (!licence) stop(1, `${about.name} ${about.version} names no licence`);
  return { name: about.name, version: about.version, licence, text: file ? read(path.join(HERE, folder, file)) : "" };
}).sort((a, b) => a.name < b.name ? -1 : a.name > b.name ? 1 : a.version < b.version ? -1 : 1)
  // (npm lays some versions in more than one folder)
  .filter((p, i, all) => !i || p.name !== all[i - 1].name || p.version !== all[i - 1].version);
// the editor's package ships no licence file: its text is the one its sister package ships, of the year of its repository
const mit = owner => read(path.join(HERE, "node_modules", "@excalidraw", "laser-pointer", "LICENSE")).replace(/Copyright \(c\) \d+ Excalidraw/, `Copyright (c) ${owner}`);
// nor do Radix's packages: the same text, under the line of their repository's own (read on 2026-12-26:
// https://github.com/radix-ui/primitives/blob/main/LICENSE)
const RADIX = "2022 WorkOS", radix = packages.filter(p => p.name.startsWith("@radix-ui/") && !p.text);
// Excalifont's licence stands in the library's sources, above the font's faces
const sources = fs.readdirSync(path.join(EDITOR, "dist", "dev")).filter(f => f.endsWith(".js.map")).sort().map(f => JSON.parse(fs.readFileSync(path.join(EDITOR, "dist", "dev", f), "utf8")));
const faces = sources.flatMap(m => m.sources.map((s, i) => /fonts\/Excalifont\/index\.ts$/.test(s) ? m.sourcesContent[i] : "")).find(Boolean) || "";
const ofl = lf(faces).match(/copyright: (.+)\n[\s\S]*?(-{20,}\nSIL OPEN FONT LICENSE[\s\S]*?)\nlicenseURL:/);
if (!ofl) stop(1, "Excalifont's licence is not where it was: read make.mjs again");
const editor = packages.find(p => p.name === "@excalidraw/excalidraw");
editor.text ||= mit("2020 Excalidraw");
const bare = packages.filter(p => !p.text && !radix.includes(p));
if (bare.length || radix.some(p => p.licence !== "MIT")) stop(1, `a package whose licence text is nowhere: ${[...bare, ...radix.filter(p => p.licence !== "MIT")].map(p => `${p.name} ${p.version}`).join(", ")}`);
const rule = "=".repeat(100);
const notices = [
  "The licences of what scripts/diagram_kit.js holds: the diagram editor of ai-validation, built from the packages below by",
  "scripts/diagram_kit/make.mjs, which writes this file too.",
  "",
  ...packages.map(p => `${p.name} ${p.version}: ${p.licence}`),
  "Excalifont (font): SIL Open Font License 1.1",
  ...packages.filter(p => p.text).flatMap(p => ["", rule, `${p.name} ${p.version}`, rule, "", p.text]),
  "", rule, `The ${radix.length} packages @radix-ui/* of the list above`, rule, "", mit(RADIX),
  "", rule, "Excalifont", rule, "", ofl[1], "", ofl[2].trim(),
  "", rule, "Notices found in the packages' own code", rule, "", lf(text("kit.js.LEGAL.txt")).trim(), "",
].join("\n");

// ---- written, or compared ---------------------------------------------------------------------------------------------
const files = [[KIT, kit], [NOTICES, notices]];
if (args[0] === "--check") {
  const other = files.filter(([file, want]) => !fs.existsSync(file) || !Buffer.from(fs.readFileSync(file, "latin1").replace(/\r\n/g, "\n"), "latin1").equals(Buffer.from(want, "utf8")));
  for (const [file] of other) console.log(`NOT THE REBUILD: ${path.basename(file)}`);
  if (!other.length) console.log(`CHECK OK (${Buffer.byteLength(kit)} bytes)`);
  process.exit(other.length ? 1 : 0);
}
for (const [file, want] of files) fs.writeFileSync(file, want);
console.log(`${path.basename(KIT)}: ${Buffer.byteLength(kit)} bytes; ${path.basename(NOTICES)}: ${Buffer.byteLength(notices)} bytes, ${packages.length} packages`);
