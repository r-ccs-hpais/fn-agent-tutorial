"""Convert the reveal.js deck to PPTX on top of the RIKEN PPT_BLUE.pptx template.

Usage: python tools/build_pptx.py [slides.html] [PPT_BLUE.pptx] [slides.pptx]

Positions, sizes and colors are measured in the browser (tools/extract_layout.sh),
so the PPTX follows the HTML layout; fragments are shown in their final state.
"""
import argparse
import copy
import json
import re
import subprocess
import tempfile
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, PP_PLACEHOLDER
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt
from lxml.etree import SubElement

EMU_PER_PX = 9525  # 1280x720 reveal pixels == 12192000x6858000 EMU of the template
SLIDE_HEIGHT_PX = 720
MONO_FONT = "Courier New"
WIDTH_SLACK = 1.06  # PowerPoint fonts may run slightly wider than the browser's
CODE_PADDING_PX = 5
CODE_BORDER = RGBColor(0xDD, 0xDD, 0xDD)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FOOTER_GRAY = RGBColor(0x55, 0x55, 0x55)
TOOLS_DIR = Path(__file__).resolve().parent
HTML_WHITESPACE_CHARS = " \t\r\n"  # unlike str.strip()/\s, keeps &nbsp; used for indentation
HTML_WHITESPACE = f"[{HTML_WHITESPACE_CHARS}]+"

LAYOUT_BY_CLASS = {
    "title-slide": "タイトル スライド_入力エリア少",
    "section-slide": "中表紙",
    "side-bar": "白背景_タイトルとテキスト_横のコピー",
}
CONTENT_LAYOUT = "白背景_タイトルとテキスト_横"
ALIGNMENT = {"center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT}


def px(value):
    return Emu(round(value * EMU_PER_PX))


def emu_box(rect):
    return px(rect["x"]), px(rect["y"]), px(rect["w"]), px(rect["h"])


def font_size(css_px):
    return Pt(round(css_px * 0.75, 1))


def css_color(css):
    """RGBColor for rgb()/rgba()/color(srgb ...) values; None when transparent."""
    if not css:
        return None
    numbers = [float(n) for n in re.findall(r"[\d.]+", css)]
    if len(numbers) == 4 and numbers[3] == 0:
        return None
    channels = numbers[:3] if css.startswith("rgb") else [n * 255 for n in numbers[:3]]
    return RGBColor(*(round(c) for c in channels))


def extract_layout(deck):
    script = TOOLS_DIR / "extract_layout.sh"
    output = subprocess.run([str(script), str(deck)], capture_output=True, text=True, check=True)
    return json.loads(output.stdout)


def drop_template_slides(presentation):
    slide_ids = presentation.slides._sldIdLst
    for slide_id in list(slide_ids):
        presentation.part.drop_rel(slide_id.rId)
        slide_ids.remove(slide_id)


def layout_named(presentation, name):
    return next(layout for layout in presentation.slide_layouts if layout.name == name)


def layout_for(presentation, classes):
    name = next((LAYOUT_BY_CLASS[c] for c in classes if c in LAYOUT_BY_CLASS), CONTENT_LAYOUT)
    return layout_named(presentation, name)


def title_placeholder(slide):
    """The title layout keeps its big title in body placeholder idx 1; the others use a real title."""
    wanted = 1 if slide.shapes.title is None else slide.shapes.title.placeholder_format.idx
    return next(ph for ph in slide.placeholders if ph.placeholder_format.idx == wanted)


def remove_placeholders_except(slide, keep):
    for placeholder in list(slide.placeholders):
        if placeholder.shape_id != keep.shape_id:
            placeholder._element.getparent().remove(placeholder._element)


def add_slide_number(slide, number):
    """Copy the layout's slide-number field; its cached text is what viewers show before refreshing fields."""
    for placeholder in slide.slide_layout.placeholders:
        if placeholder.placeholder_format.type == PP_PLACEHOLDER.SLIDE_NUMBER:
            element = copy.deepcopy(placeholder._element)
            element.nvSpPr.cNvPr.id = slide.shapes._next_shape_id
            SubElement(element.find(".//" + qn("a:fld")), qn("a:t")).text = str(number)
            slide.shapes._spTree.append(element)
            place_wider(slide.shapes[-1], placeholder)


def place_wider(shape, layout_placeholder):
    """The template's slide-number box only fits one digit: double it leftwards (layout geometry may come from the master)."""
    left, top = layout_placeholder.left, layout_placeholder.top
    width, height = layout_placeholder.width, layout_placeholder.height
    shape.left, shape.top, shape.width, shape.height = left - width, top, width * 2, height


def place(shape, rect, align="left"):
    width = rect["w"] * WIDTH_SLACK
    shift = {"center": (width - rect["w"]) / 2, "right": width - rect["w"]}.get(align, 0)
    shape.left, shape.top = px(rect["x"] - shift), px(rect["y"])
    shape.width, shape.height = px(width), px(rect["h"])


def prepare_frame(text_frame, margin_px=0):
    text_frame.clear()
    text_frame.word_wrap = True
    text_frame.vertical_anchor = MSO_ANCHOR.TOP
    for side in ("left", "right", "top", "bottom"):
        setattr(text_frame, f"margin_{side}", px(margin_px))


def style_run(run, style):
    font = run.font
    font.size = font_size(style["size"])
    font.bold, font.italic = style["bold"], style["italic"]
    color = css_color(style["color"])
    if color is not None:
        font.color.rgb = color
    highlight(font, css_color(style.get("background")))
    if style["mono"]:
        use_mono_font(font)


def highlight(font, background):
    """Run background (e.g. white text on a blue token); <a:highlight> must follow the fill, precede the fonts."""
    if background is None or background == WHITE:
        return
    color = SubElement(SubElement(font._rPr, qn("a:highlight")), qn("a:srgbClr"))
    color.set("val", str(background))


def use_mono_font(font):
    """Also set the East Asian/complex-script fonts: otherwise box-drawing characters (├──) fall back to the
    template's Japanese font and render full-width."""
    font.name = MONO_FONT
    properties = font._rPr
    for tag in ("a:ea", "a:cs"):
        SubElement(properties, qn(tag)).set("typeface", MONO_FONT)


def paragraphs_of(runs, keep_whitespace):
    """Split runs into lines at <br> (and at newlines inside code)."""
    lines = [[]]
    for run in runs:
        if run.get("br"):
            lines.append([])
            continue
        text = run["text"] if keep_whitespace else re.sub(HTML_WHITESPACE, " ", run["text"])
        for index, piece in enumerate(text.split("\n")):
            if index:
                lines.append([])
            lines[-1].append({**run, "text": piece})
    return lines


def strip_line(line):
    """Drop the whitespace HTML indentation leaves at both ends of a line."""
    if line:
        line[0] = {**line[0], "text": line[0]["text"].lstrip(HTML_WHITESPACE_CHARS)}
        line[-1] = {**line[-1], "text": line[-1]["text"].rstrip(HTML_WHITESPACE_CHARS)}
    return [run for run in line if run["text"]]


def fill_text(text_frame, runs, align, keep_whitespace=False):
    lines = paragraphs_of(runs, keep_whitespace)
    if not keep_whitespace:
        lines = [strip_line(line) for line in lines]
    for index, line in enumerate(lines):
        paragraph = text_frame.paragraphs[0] if index == 0 else text_frame.add_paragraph()
        paragraph.alignment = ALIGNMENT.get(align, PP_ALIGN.LEFT)
        for piece in line:
            run = paragraph.add_run()
            run.text = piece["text"]
            style_run(run, piece)


def add_text_block(slide, block):
    box = slide.shapes.add_textbox(0, 0, 0, 0)
    place(box, block["rect"], block["align"])
    prepare_frame(box.text_frame)
    fill_text(box.text_frame, block["runs"], block["align"])
    return box


def add_code_block(slide, block):
    rect = block["rect"]
    if "tree" not in block["classes"]:
        frame = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, *emu_box(rect))
        frame.fill.solid()
        frame.fill.fore_color.rgb = css_color(block["background"]) or WHITE
        frame.line.color.rgb = CODE_BORDER
        frame.shadow.inherit = False
    box = slide.shapes.add_textbox(0, 0, 0, 0)
    place(box, rect)
    prepare_frame(box.text_frame, CODE_PADDING_PX)
    box.text_frame.word_wrap = False
    fill_text(box.text_frame, block["runs"], "left", keep_whitespace=True)


def add_card(slide, block):
    rect = block["rect"]
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, *emu_box(rect))
    card.adjustments[0] = 12 / min(rect["w"], rect["h"])
    card.fill.solid()
    card.fill.fore_color.rgb = css_color(block["background"])
    card.line.color.rgb = css_color(block["border"])
    card.line.width = font_size(block["borderWidth"])
    card.shadow.inherit = False


def svg_as_png(svg_path, work_dir):
    png_path = Path(work_dir) / (Path(svg_path).stem + ".png")
    subprocess.run(["rsvg-convert", "--zoom=3", "-o", str(png_path), str(svg_path)], check=True)
    return png_path


def add_image(slide, block, deck_dir, work_dir):
    source = deck_dir / block["src"]
    image = svg_as_png(source, work_dir) if source.suffix == ".svg" else source
    slide.shapes.add_picture(str(image), *emu_box(block["rect"]))


def style_table_cell(cell, data):
    cell.fill.solid()
    cell.fill.fore_color.rgb = css_color(data["background"]) or WHITE
    prepare_frame(cell.text_frame)
    cell.margin_left = cell.margin_right = px(data["size"] * 0.6)
    cell.margin_top = cell.margin_bottom = px(data["size"] * 0.15)
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    runs = [{**run, "bold": run.get("bold") or data["header"]} for run in data["runs"]]
    fill_text(cell.text_frame, runs, "left")


def add_table(slide, block):
    rows = block["rows"]
    shape = slide.shapes.add_table(len(rows), len(rows[0]), 0, 0, 0, 0)
    place(shape, block["rect"], "center")
    table = shape.table
    table.first_row = table.horz_banding = False
    for column, cell in zip(table.columns, rows[0]):
        column.width = px(cell["rect"]["w"] * WIDTH_SLACK)
    for row, cells in zip(table.rows, rows):
        row.height = px(cells[0]["rect"]["h"])
        for cell, data in zip(row.cells, cells):
            style_table_cell(cell, data)


def fill_title(slide, block):
    placeholder = title_placeholder(slide)
    place(placeholder, block["rect"], block["align"])
    prepare_frame(placeholder.text_frame)
    fill_text(placeholder.text_frame, block["runs"], block["align"])
    remove_placeholders_except(slide, placeholder)


def add_footer(slide, text):
    box = slide.shapes.add_textbox(px(20), px(SLIDE_HEIGHT_PX - 22 - 18), px(800), px(18))
    prepare_frame(box.text_frame)
    run = box.text_frame.paragraphs[0].add_run()
    run.text = text
    run.font.size, run.font.color.rgb = font_size(16), FOOTER_GRAY


def add_block(slide, block, deck_dir, work_dir):
    kind = block["kind"]
    if kind in ("h1", "h2"):
        fill_title(slide, block)
    elif kind == "box":
        add_card(slide, block)
    elif kind == "pre":
        add_code_block(slide, block)
    elif kind == "img":
        add_image(slide, block, deck_dir, work_dir)
    elif kind == "table":
        add_table(slide, block)
    else:
        add_text_block(slide, block)


def add_slide(presentation, data, footer, deck_dir, work_dir):
    slide = presentation.slides.add_slide(layout_for(presentation, data["classes"]))
    for block in data["blocks"]:
        add_block(slide, block, deck_dir, work_dir)
    add_footer(slide, footer)
    add_slide_number(slide, len(presentation.slides))
    if data["notes"]:
        slide.notes_slide.notes_text_frame.text = data["notes"]


def build(deck, template, output):
    layout = extract_layout(deck)
    presentation = Presentation(str(template))
    drop_template_slides(presentation)
    with tempfile.TemporaryDirectory() as work_dir:
        for data in layout["slides"]:
            add_slide(presentation, data, layout["footer"], Path(deck).parent, work_dir)
    presentation.save(str(output))


def parse_arguments():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("deck", nargs="?", type=Path, default=Path("slides.html"))
    parser.add_argument("template", nargs="?", type=Path, default=Path("PPT_BLUE.pptx"))
    parser.add_argument("output", nargs="?", type=Path, default=Path("slides.pptx"))
    return parser.parse_args()


if __name__ == "__main__":
    arguments = parse_arguments()
    build(arguments.deck, arguments.template, arguments.output)
