// Injected into a copy of slides.html: visits every slide with all fragments shown, measures every
// block (in 1280x720 slide pixels) and writes the result as JSON into <pre id="layout">.
const LEAF_SELECTOR = "h1, h2, h3, p, pre, img, table, .operator";
const BOX_SELECTOR = ".card";

function slideRectOf(element, section) {
  const outer = section.getBoundingClientRect();
  const scale = outer.width / 1280;
  const r = element.getBoundingClientRect();
  return { x: (r.left - outer.left) / scale, y: (r.top - outer.top) / scale, w: r.width / scale, h: r.height / scale };
}

function styleOf(element) {
  const s = getComputedStyle(element);
  return {
    color: s.color, background: s.backgroundColor, size: parseFloat(s.fontSize),
    bold: parseInt(s.fontWeight) >= 600, italic: s.fontStyle === "italic",
    mono: /mono|courier|consol/i.test(s.fontFamily), align: s.textAlign,
  };
}

const NESTED_LIST = "UL, OL";

function skipNestedLists(node) {
  const isList = node.nodeType === Node.ELEMENT_NODE && node.matches(NESTED_LIST);
  return isList ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT;
}

function runsOf(element) {
  const runs = [];
  const walker = document.createTreeWalker(element, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT, skipNestedLists);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    if (node.nodeType === Node.ELEMENT_NODE && node.tagName === "BR") runs.push({ br: true });
    else if (node.nodeType === Node.TEXT_NODE && node.textContent) runs.push({ text: node.textContent, ...styleOf(node.parentElement) });
  }
  return runs;
}

function tableOf(table, section) {
  return [...table.rows].map(row => [...row.cells].map(cell => ({
    ...styleOf(cell), rect: slideRectOf(cell, section), runs: runsOf(cell),
    header: cell.tagName === "TH", background: getComputedStyle(row).backgroundColor,
  })));
}

function leafOf(element, section) {
  const leaf = { kind: element.tagName.toLowerCase(), classes: [...element.classList], rect: slideRectOf(element, section), ...styleOf(element) };
  if (leaf.kind === "img") leaf.src = element.getAttribute("src");
  else if (leaf.kind === "table") leaf.rows = tableOf(element, section);
  else leaf.runs = runsOf(element);
  if (leaf.kind === "pre") leaf.background = getComputedStyle(element.querySelector("code") || element).backgroundColor;
  if (element.classList.contains("operator")) leaf.kind = "operator";
  return leaf;
}

// Bullets are drawn by CSS (ul: ::before "●") or by the browser (ol: numbers), so they are added as a text run.
function markerRunOf(item) {
  if (item.parentElement.tagName === "OL") return { text: `${[...item.parentElement.children].indexOf(item) + 1}. `, ...styleOf(item) };
  const marker = getComputedStyle(item, "::before");
  return { text: "● ", ...styleOf(item), color: marker.color, size: parseFloat(marker.fontSize) };
}

function listItemOf(item, section) {
  const leaf = { kind: "li", classes: [], rect: slideRectOf(item, section), ...styleOf(item) };
  leaf.rect.h = leaf.size * 1.3;
  leaf.runs = [markerRunOf(item), ...runsOf(item)];
  const nested = [...item.children].filter(child => child.matches(NESTED_LIST));
  return [leaf, ...nested.flatMap(list => blocksOf(list, section))];
}

function blocksOf(element, section) {
  if (element.tagName === "ASIDE" || getComputedStyle(element).display === "none") return [];
  if (element.tagName === "LI") return listItemOf(element, section);
  if (element.matches(LEAF_SELECTOR)) return [leafOf(element, section)];
  const children = [...element.children].flatMap(child => blocksOf(child, section));
  if (!element.matches(BOX_SELECTOR)) return children;
  const s = getComputedStyle(element);
  const box = { kind: "box", rect: slideRectOf(element, section), background: s.backgroundColor, border: s.borderTopColor, borderWidth: parseFloat(s.borderTopWidth) };
  return [box, ...children];
}

function slideOf(section) {
  const notes = section.querySelector("aside.notes");
  return {
    classes: [...section.classList],
    blocks: [...section.children].flatMap(child => blocksOf(child, section)),
    notes: notes ? notes.textContent.trim() : "",
  };
}

const ALL_FRAGMENTS = 999;

function measuredSlide(section) {
  const { h, v } = Reveal.getIndices(section);
  Reveal.slide(h, v, ALL_FRAGMENTS);
  return slideOf(section);
}

function extractLayout() {
  const sections = [...document.querySelectorAll(".slides section")].filter(s => !s.querySelector("section"));
  const output = document.createElement("pre");
  output.id = "layout";
  const footer = document.querySelector(".riken-footer").textContent.trim();
  output.textContent = JSON.stringify({ footer, slides: sections.map(measuredSlide) });
  document.body.appendChild(output);
}

const extractLater = () => setTimeout(extractLayout, 500);
if (Reveal.isReady()) extractLater(); else Reveal.on("ready", extractLater);
