// Open the app's pages in Chrome at phone and desktop width and list what is broken.
//   node browse.mjs <base-url> <rules.json> <out.json> [before.json]
// With before.json: exit 1 if a problem is new, twice in a row.
// 3D is drawn in software: GitHub's machines have no graphics card, and maps would look broken.
import fs from "node:fs";
import { chromium } from "playwright-core";

const [base, rulesFile, out, beforeFile] = process.argv.slice(2);
const { pages } = JSON.parse(fs.readFileSync(rulesFile, "utf8"));
const origin = new URL(base).origin;
const strip = (s) => String(s).replaceAll(origin, "").replace(/[?&]kz=\d+/g, "").replace(/\s+/g, " ").slice(0, 200);

async function look() {
  const found = new Set(), slow = [], browser = await chromium.launch({ channel: "chrome", args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"] });
  try {
    const jobs = [["phone", 375, 812], ["desktop", 1280, 800]].flatMap((size) => pages.map((path) => [path, ...size]));
    const worker = async () => { for (let job; (job = jobs.shift());) {
      const [path, name, width, height] = job, page = await browser.newPage({ viewport: { width, height } }), add = (s) => found.add(`${path} (${name}): ${strip(s)}`);
      // the host caches scripts for minutes after a release, so ask for a fresh copy
      await page.route((u) => u.origin === origin, (r) => { const u = new URL(r.request().url()); u.searchParams.set("kz", Date.now()); return r.continue({ url: u.href }); });
      page.on("pageerror", (e) => add("script error: " + e.message));
      page.on("response", (r) => { if (r.status() >= 400 && new URL(r.url()).origin === origin) add(`missing (${r.status()}): ${r.url()}`); });
      const start = Date.now();
      try {
        await page.goto(origin + path, { waitUntil: "load", timeout: 45000 });
        if (Date.now() - start > 8000) slow.push(`${path} (${name}): ${Math.round((Date.now() - start) / 1000)} s to load`);
        await page.waitForTimeout(2500);
        const s = await page.evaluate(() => ({ wide: document.documentElement.scrollWidth - innerWidth, text: document.body.innerText.trim().length }));
        if (s.wide > 1) add("page scrolls sideways");
        if (s.text < 20) add("page is blank");
      } catch (e) { add("did not load: " + e.message.split("\n")[0]); }
      await page.close();
    } };
    await Promise.all([1, 2, 3, 4].map(worker));   // four pages at a time
  } finally { await browser.close(); }
  return { problems: [...found].sort(), slow };
}

const now = await look();
fs.writeFileSync(out, JSON.stringify(now, null, 1));
if (beforeFile) {
  const old = new Set(JSON.parse(fs.readFileSync(beforeFile, "utf8")).problems), fresh = (r) => r.problems.filter((p) => !old.has(p));
  let bad = fresh(now);
  if (bad.length) { const again = new Set(fresh(await look())); bad = bad.filter((p) => again.has(p)); }
  if (bad.length) { console.log("new problems:\n" + bad.join("\n")); process.exit(1); }
}
console.log(`${pages.length} pages, ${now.problems.length} known problem(s), ${now.slow.length} slow`);
