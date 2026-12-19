const assert = require("node:assert/strict");
const sizes = [
  [280, 653],
  [344, 882],
  [480, 740],
  [960, 540],
  [1152, 648],
  [320, 568],
  [360, 640],
  [375, 667],
  [390, 844],
  [412, 915],
  [430, 932],
  [568, 320],
  [590, 800],
  [591, 800],
  [640, 360],
  [680, 850],
  [681, 850],
  [720, 540],
  [768, 1024],
  [820, 1180],
  [844, 390],
  [912, 1368],
  [920, 670],
  [921, 670],
  [932, 430],
  [1024, 768],
  [1100, 710],
  [1101, 710],
  [1120, 720],
  [1121, 720],
  [1280, 720],
  [1366, 768],
  [1440, 900],
  [1536, 864],
  [1920, 1080],
  [2560, 1440],
  [3440, 1440],
];
module.exports = async function check(page, view) {
  const initial = page.viewportSize();
  const failures = [];
  await page.emulateMedia({ reducedMotion: "reduce" });
  for (const [width, height] of sizes) {
    await page.setViewportSize({ width, height });
    const issues = await page.evaluate(() => {
      const errors = [];
      const visible = (s) =>
        [...document.querySelectorAll(s)].filter(
          (x) =>
            x.getClientRects().length &&
            getComputedStyle(x).visibility !== "hidden",
        );
      for (const el of visible(
        "html,body,main,.ledger,aside,dialog[open],.actions,.filters,.trace,.diff,.selection,.totals,.status-label,.history,.tools,.brand,header,footer,.line,.grid,.grid b,.drop,button",
      )) {
        if (el.scrollWidth > el.clientWidth + 1)
          errors.push(el.className || el.tagName);
      }
      for (const row of visible(
        "header,.tools,.line,.filters,.actions,.selection,.trace,.workspace,.start",
      )) {
        const boxes = [...row.children]
          .filter(
            (el) =>
              el.getClientRects().length &&
              getComputedStyle(el).visibility !== "hidden",
          )
          .map((el) => el.getBoundingClientRect());
        for (const [i, a] of boxes.entries())
          for (const b of boxes.slice(i + 1)) {
            if (
              Math.min(a.right, b.right) - Math.max(a.left, b.left) > 1 &&
              Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 1
            )
              errors.push("overlap " + (row.className || row.tagName));
          }
      }
      for (const [left, right] of [
        [".code .copy", ".tools .orange"],
        [".trace a", ".trace summary"],
      ]) {
        const a = visible(left)[0]?.getBoundingClientRect(),
          b = visible(right)[0]?.getBoundingClientRect();
        if (a && b && a.right > b.left && a.bottom > b.top && a.top < b.bottom)
          errors.push("collision " + left);
      }
      for (const dialog of visible("dialog[open]")) {
        if (dialog.scrollHeight > dialog.clientHeight + 1)
          errors.push("dialog height");
      }
      return [...new Set(errors)];
    });
    if (issues.length) failures.push([width, issues]);
    if (
      process.env.LAYOUT_SHOTS &&
      [280, 320, 681, 844, 921, 1101, 1366, 2560].includes(width)
    )
      await page.screenshot({ path: "work/" + view + width + ".png" });
  }
  await page.setViewportSize(initial);
  await page.emulateMedia({ reducedMotion: "no-preference" });
  console.log(view, sizes.length, JSON.stringify(failures));
  assert.deepEqual(failures, [], view);
};
