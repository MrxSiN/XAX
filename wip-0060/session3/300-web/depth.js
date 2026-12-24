const { chromium } = require("playwright");
const fs = require("fs");
const [pagePath, flags = "", channel = ""] = process.argv.slice(2);
(async () => {
  const browser = await chromium.launch({ args: flags ? flags.split(" ") : [], ...(channel ? { channel } : {}) });
  const html = fs.readFileSync(pagePath);
  async function ok(text) {
    const context = await browser.newContext(); const page = await context.newPage();
    const errors = []; page.on("pageerror", e => errors.push(String(e))); page.on("crash", () => errors.push("CRASH"));
    await page.route("http://xax.test/", r => r.fulfill({ contentType: "text/html", body: html }));
    await page.addInitScript(t => document.addEventListener("readystatechange", () => {
      if (document.readyState !== "interactive") return;
      document.body.textContent = t;
      new MutationObserver(() => { window.__done = true; }).observe(document.body, { childList: true });
    }), text);
    await page.goto("http://xax.test/");
    for (let i = 0; i < 2000 && !errors.length && !(await page.evaluate(() => !!window.__done)); i++) await page.waitForTimeout(5);
    await context.close();
    return errors.length ? errors[0] : "";
  }
  const shapes = { array: d => "[".repeat(d) + "]".repeat(d), object: d => '{"a":'.repeat(d) + "1" + "}".repeat(d) };
  for (const [name, make] of Object.entries(shapes)) {
    let lo = 1, hi = 513, why = "";
    while (hi - lo > 1) { const mid = (lo + hi) >> 1; const e = await ok(make(mid)); if (e) { hi = mid; why = e; } else lo = mid; }
    const top = await ok(make(512));
    console.log(browser.version(), name, "deepest passing", lo, "first failing", hi, why.slice(0, 80), "| at 512:", top.slice(0, 40) || "passes");
  }
  await browser.close();
})();
