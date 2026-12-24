// The timed harness of XAX_BENCHMARKS.md 15.0f, for Node with no packages. JavaScript because only a script can
// instrument a page, and an XAX host program cannot start a browser (15.0b "Host logic"). For measurement only.
//   node web_jsonmin.js <arms> <document> <reference output> <evidence.json> [rounds] [warm-up]
// <arms> holds xax\, em\, rs\ and null\, each with page.html and the files it loads. CHROME names the browser.
"use strict";
const fs = require("fs"), path = require("path"), http = require("http"), { spawn } = require("child_process"), os = require("os"), crypto = require("crypto");
const CHROME = process.env.CHROME;
const sleep = ms => new Promise(r => setTimeout(r, ms));
const TYPES = { ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".wasm": "application/wasm" };

function serve(dir) {
  return new Promise(done => {
    const server = http.createServer((request, response) => {
      const name = path.basename(new URL(request.url, "http://x").pathname) || "page.html";
      let body;
      try { body = fs.readFileSync(path.join(dir, name)); } catch { response.writeHead(404); return response.end(); }
      response.writeHead(200, { "Content-Type": TYPES[path.extname(name)] || "application/octet-stream",
        "Cross-Origin-Opener-Policy": "same-origin", "Cross-Origin-Embedder-Policy": "require-corp", "Cache-Control": "no-store" });
      response.end(body);
    });
    server.listen(0, "127.0.0.1", () => done(server));
  });
}

async function launch() {
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), "web-jsonmin-"));
  const child = spawn(CHROME, ["--headless=new", "--remote-debugging-port=0", `--user-data-dir=${profile}`,
    "--no-first-run", "--no-default-browser-check", "--disable-extensions", "--disable-background-networking", "about:blank"], { stdio: "ignore" });
  const portFile = path.join(profile, "DevToolsActivePort");
  for (let i = 0; i < 1200 && !(fs.existsSync(portFile) && fs.readFileSync(portFile, "utf8").includes("\n")); i++) await sleep(25);
  const [port, endpoint] = fs.readFileSync(portFile, "utf8").split("\n");
  const socket = new WebSocket(`ws://127.0.0.1:${port}${endpoint}`);
  await new Promise((yes, no) => { socket.onopen = yes; socket.onerror = no; });
  let next = 0;
  const waiting = new Map(), listeners = new Set();
  socket.onmessage = event => {
    const message = JSON.parse(event.data);
    if (message.id) { const w = waiting.get(message.id); waiting.delete(message.id); message.error ? w.no(new Error(message.error.message)) : w.yes(message.result); }
    else for (const listener of listeners) listener(message);
  };
  const send = (method, params = {}, sessionId) => new Promise((yes, no) => { waiting.set(++next, { yes, no }); socket.send(JSON.stringify({ id: next, method, params, sessionId })); });
  const version = (await send("Browser.getVersion")).product;
  return {
    send, listeners, version,
    async close() {
      const exited = new Promise(r => child.once("exit", r));
      await send("Browser.close").catch(() => {});
      await Promise.race([exited, sleep(5000).then(() => child.kill())]);
      socket.close();
      for (let i = 0; i < 40; i++) { try { fs.rmSync(profile, { recursive: true, force: true }); break; } catch { await sleep(100); } }
    },
  };
}

// Runs in the page before any of its scripts: places the document as the body's text when parsing ends, and takes the
// times of 15.0f at the instantiation call, at its resolution and at the return of the write of the body's text.
function inject(base64) {
  const raw = Uint8Array.from(atob(base64), c => c.charCodeAt(0));
  const text = new TextDecoder("utf-8", { ignoreBOM: true }).decode(raw);
  for (const name of ["instantiate", "instantiateStreaming"]) {
    const original = WebAssembly[name];
    WebAssembly[name] = async (...args) => {
      window.__t0 = performance.now();
      const result = await original.apply(WebAssembly, args);
      window.__t1 = performance.now();
      window.__memory = Object.values(result.instance.exports).find(v => v instanceof WebAssembly.Memory);
      return result;
    };
  }
  document.addEventListener("readystatechange", () => {
    if (document.readyState !== "interactive") return;
    const property = Object.getOwnPropertyDescriptor(Node.prototype, "textContent");
    property.set.call(document.body, text);
    window.__placed = performance.now();
    Object.defineProperty(document.body, "textContent", {
      get() { return property.get.call(this); },
      set(value) { property.set.call(this, value); window.__t2 = performance.now(); },
    });
  });
}

// Reads the times, the output's digest and the sizes.
async function collect() {
  const bytes = new TextEncoder().encode(document.body.textContent);
  const digest = Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256", bytes)), b => b.toString(16).padStart(2, "0")).join("");
  return { wall: (__t2 - __t1) / 1000, instantiate: (__t1 - __t0) / 1000, page: (__t2 - __placed) / 1000, digest,
    memory: __memory.buffer.byteLength, isolated: crossOriginIsolated };
}

async function load(browser, url, data) {
  const { browserContextId } = await browser.send("Target.createBrowserContext");
  const { targetId } = await browser.send("Target.createTarget", { url: "about:blank", browserContextId });
  const { sessionId } = await browser.send("Target.attachToTarget", { targetId, flatten: true });
  const errors = [];
  let crashed = false;
  const listener = m => {
    if (m.sessionId !== sessionId) return;
    if (m.method === "Runtime.exceptionThrown") errors.push(String(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text).split("\n")[0].slice(0, 200));
    if (m.method === "Inspector.targetCrashed") { crashed = true; errors.push("PAGE CRASH"); }
  };
  browser.listeners.add(listener);
  const evaluate = async expression => (await browser.send("Runtime.evaluate", { expression, returnByValue: true, awaitPromise: true }, sessionId)).result.value;
  let result = {};
  try {
    for (const domain of ["Page", "Runtime", "Inspector"]) await browser.send(`${domain}.enable`, {}, sessionId);
    await browser.send("Page.addScriptToEvaluateOnNewDocument", { source: `(${inject})("${data.toString("base64")}");` }, sessionId);
    await browser.send("Page.navigate", { url }, sessionId);
    for (let i = 0; i < 6000 && !errors.length; i++) {
      if (await evaluate("window.__t2 !== undefined")) break;
      await sleep(50);
    }
    if (!crashed) result = await evaluate(`(${collect})()`);
  } catch (error) { errors.push("HARNESS " + String(error).slice(0, 200)); }
  browser.listeners.delete(listener);
  await browser.send("Target.disposeBrowserContext", { browserContextId }).catch(() => {});
  return { ...result, errors, crashed };
}

const ARMS = { xax: "xax", clang_emscripten: "em", rustc_wasm_bindgen: "rs", null: "null" };
const sha256 = data => crypto.createHash("sha256").update(data).digest("hex");
const median = values => [...values].sort((a, b) => a - b)[values.length >> 1];

async function main() {
  const [root, input, reference, evidence, rounds = "31", warmup = "2"] = process.argv.slice(2);
  const document = fs.readFileSync(input), expected = sha256(fs.readFileSync(reference)), empty = sha256("0");
  const names = Object.keys(ARMS), results = {}, urls = {}, servers = [], order = [];
  let version;
  for (const name of names) {
    const dir = path.join(root, ARMS[name]), server = await serve(dir), files = {};
    for (const file of fs.readdirSync(dir)) files[file] = { bytes: fs.statSync(path.join(dir, file)).size, sha256: sha256(fs.readFileSync(path.join(dir, file))) };
    servers.push(server);
    urls[name] = `http://127.0.0.1:${server.address().port}/page.html`;
    results[name] = { files, page_bytes: Object.values(files).reduce((sum, f) => sum + f.bytes, 0),
      wall_seconds_samples: [], instantiate_seconds_samples: [], page_seconds_samples: [], memory_bytes: [] };
  }
  for (let round = 0; round < Number(warmup) + Number(rounds); round++) {
    for (let i = 0; i < names.length; i++) {
      const name = names[(round + i) % names.length], browser = await launch();
      version = browser.version;
      const r = await load(browser, urls[name], document);
      await browser.close();
      if (r.errors.length || !r.isolated || r.digest !== (name === "null" ? empty : expected)) throw new Error(`${name}, round ${round}: ${JSON.stringify(r)}`);
      if (round < Number(warmup)) continue;
      order.push(name);
      const to = results[name];
      to.wall_seconds_samples.push(r.wall);
      to.instantiate_seconds_samples.push(r.instantiate);
      to.page_seconds_samples.push(r.page);
      to.memory_bytes.push(r.memory);
    }
  }
  for (const name of names) console.log(name, median(results[name].wall_seconds_samples), median(results[name].page_seconds_samples), Math.max(...results[name].memory_bytes));
  fs.writeFileSync(evidence, JSON.stringify({ schema: "xax-web-jsonmin-evidence-v1", issue: "#300", role: "leadership", r4_device: os.hostname(),
    host: { os: `${os.version()} ${os.release()}`, cpu: os.cpus()[0].model, browser: version, node: process.version },
    method: { rounds: Number(rounds), warmup: Number(warmup), document_sha256: sha256(document), output_sha256: expected, order }, results }, null, 1) + "\n");
  servers.forEach(server => server.close());
}
main().catch(error => { console.error(error); process.exit(1); });
