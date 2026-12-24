// scratch harness: node run.js page.html dir [--headed-args]; dir/NNN.in -> dir/NNN.seen, dir/NNN.out, dir/results.json
const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");
const [pagePath, dir, flagText = "", perPage = ""] = process.argv.slice(2);
(async () => {
  const browser = await chromium.launch({ args: flagText ? flagText.split(" ") : [] });
  const html = fs.readFileSync(pagePath);
  const results = [];
  let crashed = 0;
  const names = fs.readdirSync(dir).filter(n => n.endsWith(".in")).sort();
  for (const name of names) {
    const context = await browser.newContext();
    const page = await context.newPage();
    const errors = [];
    let dead = false;
    page.on("pageerror", e => errors.push(String(e).slice(0, 200)));
    page.on("crash", () => { dead = true; crashed++; errors.push("PAGE CRASH"); });
    await page.route("http://xax.test/", route => route.fulfill({ contentType: "text/html; charset=utf-8", body: html }));
    await page.addInitScript(b64 => {
      const raw = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
      const text = new TextDecoder("utf-8", { ignoreBOM: true }).decode(raw);
      const instantiate = WebAssembly.instantiate;
      WebAssembly.instantiate = async (...a) => { const r = await instantiate(...a); window.__memory = r.instance.exports.memory; return r; };
      document.addEventListener("readystatechange", () => {
        if (document.readyState !== "interactive") return;
        document.body.textContent = text;
        window.__seen = text;
        new MutationObserver(() => { window.__done = true; }).observe(document.body, { childList: true, characterData: true, subtree: true });
      });
    }, fs.readFileSync(path.join(dir, name)).toString("base64"));
    let result = { name };
    try {
      await page.goto("http://xax.test/", { timeout: 60000 });
      const deadline = Date.now() + 60000;
      let state = {};
      while (Date.now() < deadline && !errors.length && !dead) {
        state = await page.evaluate(() => ({ done: !!window.__done }));
        if (state.done) break;
        await page.waitForTimeout(5);
      }
      if (!dead) {
        const got = await page.evaluate(() => {
          const enc = s => { const b = new TextEncoder().encode(s); let t = ""; for (let i = 0; i < b.length; i += 32768) t += String.fromCharCode.apply(null, b.subarray(i, i + 32768)); return btoa(t); };
          return { seen: enc(window.__seen), out: enc(document.body.textContent), done: !!window.__done, bytes: window.__memory && window.__memory.buffer.byteLength };
        });
        fs.writeFileSync(path.join(dir, name.replace(/in$/, "seen")), Buffer.from(got.seen, "base64"));
        fs.writeFileSync(path.join(dir, name.replace(/in$/, "out")), Buffer.from(got.out, "base64"));
        result.done = got.done; result.memory = got.bytes;
      }
    } catch (e) { errors.push("HARNESS " + String(e).slice(0, 200)); }
    result.errors = errors;
    results.push(result);
    await context.close().catch(() => {});
  }
  fs.writeFileSync(path.join(dir, "results.json"), JSON.stringify({ version: browser.version(), crashed, results }));
  await browser.close();
})();
