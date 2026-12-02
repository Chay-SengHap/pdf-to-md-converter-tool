/* eslint-disable @typescript-eslint/no-require-imports */
const assert = require("node:assert/strict");
const fs = require("node:fs/promises");
const path = require("node:path");
const { chromium } = require("playwright-core");

(async () => {
  const browser = await chromium.launch({ channel: "chrome", headless: true });
  try {
    const context = await browser.newContext({ viewport: { width: 1440, height: 1100 }, permissions: ["clipboard-read", "clipboard-write"] });
    const page = await context.newPage();
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.goto("http://127.0.0.1:3000");
    await page.getByRole("heading", { name: /Your words\.\s*A new canvas\./ }).waitFor();
    const convert = page.getByRole("button", { name: "Convert to Markdown" });
    assert(await convert.isDisabled());
    await page.locator("input[type=file]").setInputFiles(path.join(__dirname, "fixtures/report.pdf"));
    await convert.click();
    await page.getByRole("heading", { name: "Project Report" }).waitFor();
    await page.getByText("2 source pages", { exact: true }).waitFor();
    await page.getByText("1 without text", { exact: true }).waitFor();
    await page.getByText(/No selectable text on pages 2/).waitFor();
    await page.getByRole("tab", { name: "Preview", exact: true }).focus();
    await page.keyboard.press("ArrowRight");
    const editor = page.getByRole("textbox", { name: "Edit Markdown" });
    await editor.waitFor();
    assert((await editor.inputValue()).startsWith("# Project Report"));
    const edited = "# My edited document\n\nCafé — ready to export.\n\n- Edited item\n";
    await editor.fill(edited);
    await page.getByText("Unexported edits", { exact: true }).waitFor();
    await page.getByRole("tab", { name: "Preview", exact: true }).click();
    await page.getByRole("heading", { name: "My edited document" }).waitFor();
    await page.getByRole("tab", { name: "Edit source" }).click();
    assert.equal(await editor.inputValue(), edited);
    page.once("dialog", dialog => dialog.dismiss());
    await page.getByRole("button", { name: "Remove selected file" }).click();
    assert.equal(await editor.inputValue(), edited);
    page.once("dialog", dialog => dialog.dismiss());
    await convert.click();
    assert.equal(await editor.inputValue(), edited);
    await page.locator("input[type=file]").setInputFiles({ name: "notes.txt", mimeType: "text/plain", buffer: Buffer.from("invalid") });
    await page.getByRole("alert").filter({ hasText: "Choose one PDF file." }).waitFor();
    assert.equal(await editor.inputValue(), edited);
    await page.getByRole("button", { name: "Copy", exact: true }).click();
    assert.equal((await page.evaluate(() => navigator.clipboard.readText())).replace(/\r\n/g, "\n"), edited);
    await page.getByText("Edits exported", { exact: true }).waitFor();
    const downloadPromise = page.waitForEvent("download");
    await page.getByRole("button", { name: "Download .md" }).click();
    const download = await downloadPromise;
    assert.equal(download.suggestedFilename(), "report.md");
    assert.equal(await fs.readFile(await download.path(), "utf8"), edited);
    // Preserve the draft when a retry fails after the user permits replacement.
    await editor.fill(edited + "\nAnother change.");
    await page.route("**/api/v1/convert", route => route.fulfill({ status: 503, contentType: "application/json", body: JSON.stringify({ error: { message: "The converter is busy. Try again shortly." } }) }));
    page.once("dialog", dialog => dialog.accept());
    await convert.click();
    await page.getByRole("alert").filter({ hasText: "The converter is busy." }).waitFor();
    assert.equal(await editor.inputValue(), edited + "\nAnother change.");
    await page.unroute("**/api/v1/convert");
    // Edited Markdown remains untrusted: no raw HTML, remote images, or script links.
    await editor.fill('# Safe preview\n\n<script>alert(1)</script>\n\n![remote](https://example.com/image.png)\n\n[unsafe](javascript:alert(1))');
    await page.getByRole("tab", { name: "Preview", exact: true }).click();
    const preview = page.getByRole("tabpanel", { name: "Preview" });
    assert.equal(await preview.locator("script, img, a[href^='javascript:']").count(), 0);
    for (const viewport of [{ width: 375, height: 812 }, { width: 812, height: 375 }, { width: 768, height: 1024 }]) {
      await page.setViewportSize(viewport);
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `overflow at ${viewport.width}px`);
    }
    await page.setViewportSize({ width: 375, height: 812 });
    await page.emulateMedia({ reducedMotion: "reduce" });
    assert.equal(await page.evaluate(() => getComputedStyle(document.documentElement).scrollBehavior), "auto");
    await page.getByRole("tab", { name: "Edit source" }).click();
    page.once("dialog", dialog => dialog.accept());
    await page.getByRole("button", { name: "Remove selected file" }).click();
    assert(await convert.isDisabled());
    await page.locator("input[type=file]").setInputFiles({ name: "invalid.pdf", mimeType: "application/pdf", buffer: Buffer.from("bad") });
    await convert.click();
    await page.getByRole("alert").filter({ hasText: "Choose a PDF file." }).waitFor();
    assert.deepEqual(errors, []);
    console.log("PASS: real PDF conversion, page summary, warnings, keyboard tabs, editing, preview, exact copy/download, discard guards, failed retry preservation, invalid upload preservation, safe rendering, 375/768/812px layouts, reduced motion, invalid PDF feedback; no browser errors.");
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });


