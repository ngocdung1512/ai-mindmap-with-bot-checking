// tools/generate_previews.js
const fs = require("fs");
const fsp = require("fs/promises");
const path = require("path");
const puppeteer = require("puppeteer");
const minimist = require("minimist");

const args = minimist(process.argv.slice(2));
const CAT = args.cat || "education";
const ORIGIN = args.origin || "http://127.0.0.1:8014";

const indexJsonLocal = path.join(process.cwd(), "frontend", "assets", "templates", CAT, "index.json");
const indexJsonUrlBase = `${ORIGIN}/static/assets/templates/${encodeURIComponent(CAT)}/index.json`;
const outDir = path.join(process.cwd(), "frontend", "assets", "thumbs", "previews", CAT);

async function ensureDir(dir){ await fsp.mkdir(dir, { recursive: true }).catch(() => {}); }

(async function main(){
  console.log(`==> Category: ${CAT}`);
  await ensureDir(outDir);

  if (!fs.existsSync(indexJsonLocal)) throw new Error(`Không tìm thấy: ${indexJsonLocal}`);
  const indexData = JSON.parse(fs.readFileSync(indexJsonLocal, "utf-8"));
  const items = indexData.items || indexData;

  const browser = await puppeteer.launch({
    headless: "new",
    defaultViewport: { width: 1200, height: 675 }
  });
  const page = await browser.newPage();

  // Forward console từ trang ra terminal để dễ debug
  page.on('console', msg => {
    const args = msg.args();
    Promise.all(args.map(a => a.jsonValue().catch(()=>undefined))).then(vals => {
      console.log('[preview console]', msg.type(), ...vals);
    });
  });

  for (const it of items) {
    if (!it || !it.json) continue;

    const jsonAbs = new URL(it.json, indexJsonUrlBase).toString();
    const bgAbs   = it.thumb ? new URL(it.thumb, indexJsonUrlBase).toString() : '';

    let outName;
    if (it.preview) {
      outName = path.basename(new URL(it.preview, indexJsonUrlBase).pathname);
    } else {
      outName = `${it.id}_preview.jpg`;
      it.preview = `../../thumbs/previews/${CAT}/${outName}`;
    }

    const outPath = path.join(outDir, outName);
    const previewerUrl =
      `${ORIGIN}/static/preview.html?json=${encodeURIComponent(jsonAbs)}&bg=${encodeURIComponent(bgAbs)}`;

    console.log(` - ${it.id}: ${previewerUrl}`);

    await page.goto(previewerUrl, { waitUntil: "networkidle2", timeout: 60000 });

    // Chờ renderDone xuất hiện (true hoặc 'error')
    await page.waitForFunction(`window.renderDone !== undefined`, { timeout: 60000 });
    const state = await page.evaluate(() => window.renderDone);
    if (state !== true) {
      throw new Error(`Preview render failed for ${it.id} (state=${state}). Kiểm tra console ở trên để biết lỗi cụ thể.`);
    }

    await page.screenshot({ path: outPath, type: "jpeg", quality: 88 });
    console.log(`   ✅ Saved: ${path.relative(process.cwd(), outPath)}`);
  }

  await browser.close();
  fs.writeFileSync(indexJsonLocal, JSON.stringify(indexData, null, 2), "utf-8");
  console.log(`🎉 Updated: ${path.relative(process.cwd(), indexJsonLocal)}`);
})().catch(err => {
  console.error(err);
  process.exit(1);
});
