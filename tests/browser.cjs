const layout = require("./layout.cjs");
const { chromium, firefox, webkit } = require("playwright"),
  assert = require("node:assert");
(async () => {
  const engine = process.env.BROWSER_ENGINE || "chrome";
  const engines = new Map([
    ["chrome", chromium],
    ["firefox", firefox],
    ["webkit", webkit],
  ]);
  assert.ok(
    engines.has(engine),
    "BROWSER_ENGINE must be chrome, firefox or webkit",
  );
  const browser = await engines
      .get(engine)
      .launch(
        engine === "chrome"
          ? { channel: "chrome" }
          : { executablePath: process.env.BROWSER_PATH },
      ),
    p = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  console.log(engine, browser.version());
  p.setDefaultTimeout(30000);
  const errors = [];
  p.on("pageerror", (e) => errors.push(e.message));
  const click = (s) => p.click(s),
    wait = (s) => p.waitForSelector(s),
    url = process.argv[2];
  if (engine === "chrome")
    await p
      .context()
      .grantPermissions(["clipboard-read", "clipboard-write"], { origin: url });
  await p.goto(url);
  async function reset() {
    await click(".storage");
    await click("#erase");
    await wait(".start");
  }
  await wait(".start");
  async function inspect(n) {
    await p.waitForTimeout(1000);
    await p.evaluate(require("axe-core").source);
    assert.deepEqual(
      await p.evaluate(async () =>
        (await axe.run()).violations.map((x) => [x.id, x.nodes[0].target]),
      ),
      [],
      n,
    );
    await layout(p, n);
    for (let width of [320, 390, 768, 1024, 1440]) {
      await p.setViewportSize({ width, height: 900 });
      await p.waitForTimeout(400);
      assert.ok(
        await p.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth,
        ),
        n + width,
      );
      if (process.env.CAPTURE && [390, 1440].includes(width))
        await p.screenshot({ path: "work/new" + n + width + ".png" });
    }
  }
  await inspect("start");
  async function upload(i) {
    if (i > 1) await click(".orange");
    await p.setInputFiles("[type=file]", "data/reports-week" + i + ".txt");
    await click("form .primary");
    await p.waitForFunction(
      (i) => Number(document.querySelector("#asof")?.value) === i,
      i,
    );
    const counts = [
      [37, 0, 0, 0],
      [4, 36, 0, 1],
      [1, 37, 1, 3],
      [0, 36, 0, 6],
    ][i - 1];
    for (const [index, status] of ["New", "Ongoing", "Back", "Quiet"].entries())
      assert.equal(
        await p.locator(".issue[data-state=" + status + "]").count(),
        counts[index],
      );
    const text = await p.innerText(".ledger .receipt summary");
    const [added, duplicates] = [
      [5525, 54],
      [6275, 71],
      [6272, 52],
      [6338, 76],
    ][i - 1];
    assert.ok(
      text.includes(
        added + " added · " + duplicates + " duplicates · 19 invalid",
      ),
    );
    assert.equal(await p.locator(".issue").count(), [37, 41, 42, 42][i - 1]);
    console.log(text);
  }
  for (let i = 1; i <= 4; i++) {
    await upload(i);
    if (i === 2) {
      await click(".receipt summary");
      await click(".receipt summary");
      await p.selectOption("#status", "Ongoing");
      await p.locator("h1").click();
      await p.keyboard.press("/");
      assert.ok(await p.locator("input[type=search]:focus").count());
      await p.fill("[type=search]", "FeedAdapter");
      await click(".issue:visible");
      await wait("#panel:not([aria-busy]) .trace summary");
      await click(".trace summary");
      await wait(".diff");
      await wait(".call-path li code");
      assert.match(await p.innerText(".why"), /at import/);
      await layout(p, "comparison");
      await click(".trace summary");
      await p.locator(".event").nth(1).click();
      await p.waitForURL(/key=/);
      await wait(".event[aria-current=true]");
      await p.goBack();
      await p.waitForFunction(() => !location.search.includes("key="));
      await wait("#panel:not([aria-busy]) article");
      await p.goForward();
      await p.waitForURL(/key=/);
      await p.waitForFunction(() =>
        document
          .querySelector(".event[aria-current=true]")
          ?.href.includes(
            "key=" + new URLSearchParams(location.search).get("key") + "#",
          ),
      );
      await wait("#panel:not([aria-busy]) article");
      await p.locator(".bars").press("ArrowRight");
      assert.match(await p.innerText(".interval"), /UTC/);
      const selected = await p.innerText(".event[aria-current=true] b");
      assert.ok((await p.innerText(".selection")).includes(selected));
      // Firefox and WebKit require user interaction for clipboard reads.
      // Record successful native writes without prompting for paste access.
      if (engine !== "chrome")
        await p.evaluate(() => {
          const clipboard = navigator.clipboard;
          const write = clipboard.writeText.bind(clipboard);
          clipboard.writeText = async (value) => {
            await write(value);
            window.lastCopy = value;
          };
        });
      for (const type of ["id", "trace"]) {
        const expected =
          type === "id"
            ? await p.getAttribute("article", "data-code")
            : (
                await p.locator("pre[aria-label] > span").allTextContents()
              ).join("\n");
        await click("[data-copy=" + type + "]");
        await wait("[data-copy=" + type + ']:has-text("Copied")');
        assert.equal(
          engine === "chrome"
            ? await p.evaluate(() => navigator.clipboard.readText())
            : await p.evaluate(() => window.lastCopy),
          expected,
        );
      }
      await click("#clear");
    }
    if (i === 3) {
      await inspect("list");
      await click(".ranking summary");
      await wait(".ranking p");
      await click(".ranking summary");
      assert.equal(await p.locator(".totals tbody tr").count(), 2);
      for (const state of ["New", "Ongoing", "Back", "Quiet"]) {
        const label = p.locator(".status-label." + state).first();
        await label.hover();
        const t = p.locator("#tip-" + state);
        await t.waitFor();
        console.log(await t.innerText());
        await p.keyboard.press("Escape");
        await t.waitFor({ state: "hidden" });
        await p.selectOption("#status", state);
        await t.waitFor();
        await p.selectOption("#status", "");
      }

      await p.selectOption("#status", "Back");
      await click(".issue:visible");
      await p.setViewportSize({ width: 390, height: 850 });
      await wait("#return");
      await inspect("detail");
      await p.setViewportSize({ width: 390, height: 850 });
      await click("#return");
      await click("#clear");
      await p.setViewportSize({ width: 1440, height: 900 });
    }
  }
  await p.reload();
  await wait(".issue");
  await p.click(".storage");
  await layout(p, "reset");
  await p.click("#reset [data-close]");
  await p.click('a.tab:has-text("Next")');
  await p.waitForSelector('#reports:has-text("51")');
  await p.click('a.tab:has-text("Previous")');
  await p.waitForSelector('#reports:has-text("1–50")');
  await p.click('.tab:has-text("W1")');
  await p.waitForSelector('.tab.active:has-text("W1")');
  await p.click(".orange");
  await p.setInputFiles("input[type=file]", {
    name: "very-long-weekly-export-".repeat(6) + "report.txt",
    mimeType: "text/plain",
    buffer: Buffer.from("test"),
  });
  await layout(p, "upload");
  assert.match(await p.innerText("#filename"), /report.txt/);
  async function drop(content) {
    await p.evaluate((content) => {
      const dt = new DataTransfer();
      dt.items.add(new File([content], "test.txt"));
      document
        .querySelector(".drop")
        .dispatchEvent(new DragEvent("drop", { dataTransfer: dt }));
    }, content);
    await p.click(".primary");
  }
  await drop("wrong");
  await p.waitForSelector('#feedback:has-text("extracted")');
  p.once("dialog", (d) => d.dismiss());
  await drop("=== report malformed ===\n");
  await p.waitForSelector('#feedback:has-text("unchanged")');
  await p.keyboard.press("Escape");
  await p.fill("input[type=search]", "notfoundbythisterm");
  await p.waitForSelector("#none");
  await p.click("#clear");
  await p.reload();
  assert.equal(await p.inputValue("#asof"), "4");
  console.log(
    "pagination, weekly report filters, reset cancel, drag drop, invalid file, empty week cancellation, no results, reload OK",
  );

  await p.selectOption("#asof", "1");
  await p.waitForFunction(
    () => document.querySelectorAll(".issue").length === 37,
  );
  assert.equal(await p.locator(".issue[data-state=New]").count(), 37);
  await p.selectOption("#cause", { index: 1 });
  await click("#clear");
  await p.locator(".issue").first().focus();
  await p.keyboard.press("ArrowDown");
  await wait(".issue:nth-of-type(2)[aria-current=true]");
  await reset();
  await wait("#notice:has-text('History cleared')");
  await upload(1);
  await p.setViewportSize({ width: 320, height: 568 });
  await p.locator(".issue").first().click();
  await wait("#return");
  await click(".trace summary");
  await wait(".diff");
  await click(".trace summary");
  await click("#return");
  await click('button.mobile[data-open="upload"]');
  await p.setViewportSize({ width: 568, height: 320 });
  await click("#upload [data-close]");
  await wait(".issue");
  assert.deepEqual(errors, []);
  await browser.close();
})().catch((e) => {
  console.error(e);
  process.exit(1);
});
