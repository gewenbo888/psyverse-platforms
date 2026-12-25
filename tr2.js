const task = await useTaskSpace("tr976");
const page = task.page("p1");
const r = await page.evaluate((m) => {
  const ed = document.querySelector("textarea") || document.querySelector("[contenteditable=true]");
  if (!ed) return "noeditor";
  if (ed.tagName === "TEXTAREA") {
    const d = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, "value").set;
    d.call(ed, "Psyverse " + m + " — A civilization is not a work; it is a running compiler. Verification marker: " + m);
    ed.dispatchEvent(new Event("input", {bubbles: true}));
  } else {
    ed.focus(); ed.innerText = "Psyverse " + m + " — A civilization is not a work; it is a running compiler. Verification marker: " + m;
    ed.dispatchEvent(new Event("input", {bubbles: true}));
  }
  return "filled:" + ed.tagName;
}, "MARKER");
const btns = await page.evaluate(() => [...document.querySelectorAll("button")].map(b => (b.textContent||"").trim().slice(0, 24)).filter(Boolean).slice(0, 10));
console.log("R:" + r + " BTNS:" + JSON.stringify(btns));
