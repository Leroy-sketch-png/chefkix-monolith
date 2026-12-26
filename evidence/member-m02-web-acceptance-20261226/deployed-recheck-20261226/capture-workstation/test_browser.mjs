// Browser smoke test with Chrome's synthetic camera, isolated temporary data only.
import { createRequire } from "node:module";
import { spawn } from "node:child_process";
import { mkdtemp, readFile, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";
import assert from "node:assert/strict";

const require = createRequire(import.meta.url);
const { chromium } = require(process.env.M02_PLAYWRIGHT_MODULE || "@playwright/test");
const here = path.dirname(import.meta.filename);
const root = await mkdtemp(path.join(tmpdir(), "m02-synthetic-browser-"));
const server = spawn(process.env.M02_PYTHON || "python",
  [path.join(here, "server.py"), "--port", "0", "--data-dir", root],
  {stdio:["ignore","pipe","pipe"], windowsHide:true});
let browser;
try {
  const site = await new Promise((resolve, reject) => {
    let output = "";
    const timer = setTimeout(() => reject(new Error("Server startup timed out")), 15000);
    server.stdout.on("data", chunk => {
      output += chunk;
      const match = output.match(/http:\/\/127\.0\.0\.1:\d+/);
      if (match) { clearTimeout(timer); resolve(match[0]); }
    });
    server.once("exit", code => { clearTimeout(timer); reject(new Error("Server exited " + code)); });
    server.once("error", error => { clearTimeout(timer); reject(error); });
  });
  browser = await chromium.launch({
    ...(process.env.M02_CHROME ? {executablePath:process.env.M02_CHROME} : {}),
    headless:true, args:["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"]
  });
  const context = await browser.newContext({permissions:["camera"]});
  const page = await context.newPage();
  await page.goto(site);
  assert.match(await page.locator("#coverage-summary").textContent(), /0\/60/);
  assert.equal(await page.locator("#coverage-classes tr").count(), 30);
  const duplicateCheck = await page.evaluate(() => {
    const make = (group, hash, labels, scope = "supported_raw") => ({capture_group_id:group,
      sha256:hash, label:{blind_to_predictions:true, labeler_token:"a"}, reviews:[{
        selected:true, independent_review:true, duplicates_checked:true, reviewer_token:"b",
        form_scope:scope, oos_target_verified:scope === "oos_only", labels}]});
    const rows = [make("same", "a".repeat(64), {chicken:"present"}),
      make("same", "b".repeat(64), {chicken:"present"}),
      make("oos", "c".repeat(64), {chicken:"absent"}, "oos_only")];
    return coverageCounts(["chicken"], rows);
  });
  assert.equal(duplicateCheck.conflicts, 2);
  assert.equal(duplicateCheck.selected, 1);
  assert.equal(duplicateCheck.oos, 1);
  assert.deepEqual(duplicateCheck.counts.chicken, {present:0, absent:1});
  await page.getByRole("button", {name:"Mở camera"}).click();
  await page.waitForFunction(() => document.querySelector("#preview").videoWidth > 0);
  await page.locator("#basis").fill("synthetic-test-only");
  await page.locator("#origin").fill("synthetic-browser-camera");
  await page.locator("#permission").check();
  await page.locator("#food-only").check();
  await page.getByRole("button", {name:"Chụp và lưu ảnh"}).click();
  await page.getByText("Đã lưu ảnh gốc cục bộ.", {exact:false}).waitFor();
  await page.locator('select[data-class-name="chicken"]').selectOption("present");
  await page.locator("#scope").selectOption("supported_raw");
  await page.locator("#person").fill("labeler-test");
  await page.locator("#blind").check();
  await page.getByRole("button", {name:"Khóa nhãn ban đầu"}).click();
  await page.getByText("Đã khóa nhãn ban đầu.", {exact:false}).waitFor();
  await page.locator("#person").fill("labeler-test");
  await page.locator("#independent").check();
  await page.locator("#duplicates").check();
  await page.locator("#selected").check();
  await page.getByRole("button", {name:"Lưu rà soát độc lập"}).click();
  await page.getByText("Reviewer must differ", {exact:false}).waitFor();
  await page.locator("#person").fill("reviewer-test");
  await page.getByRole("button", {name:"Lưu rà soát độc lập"}).click();
  await page.getByText("Đã lưu biên bản rà soát.", {exact:false}).waitFor();
  assert.match(await page.locator("#coverage-summary").textContent(), /1 ảnh đã chọn và rà soát/);
  assert.equal(await page.locator("#coverage-classes tr").filter({hasText:"Thịt gà"}).locator("td").first().textContent(), "1/50");
  await page.getByRole("button", {name:"Kiểm tra và xuất CSV"}).click();
  await page.getByText("Đã kiểm tra và xuất danh mục.", {exact:false}).waitFor();
  const result = JSON.parse(await page.locator("#summary").textContent());
  assert.equal(result.counts.selected_images, 1);
  assert.equal(result.counts.class_truth_counts.chicken.present, 1);
  const csv = await readFile(result.file, "utf8");
  assert.ok(csv.includes("labeler-test") && csv.includes("reviewer-test"));
  await page.getByRole("button", {name:"Tắt camera"}).click();
  await context.close();
  console.log("PASS synthetic camera capture, independent-review gate and validated CSV export");
} finally {
  await browser?.close();
  server.kill();
  await new Promise(resolve => server.exitCode !== null ? resolve() : server.once("exit", resolve));
  await rm(root, {recursive:true, force:true});
}
