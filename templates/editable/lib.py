"""Native slide primitives. All measurements, including font sizes, use source pixels."""
import sys
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches

ED = Path(__file__).resolve().parent
sys.path.insert(0, str(ED.parent / "scripts"))
from deck import CONFIG, ROOT

ACCENT = CONFIG["accent_hex"]
INK = "#172033"
SLIDE_WIDTH = Inches(40 / 3)
W, H = 1536, 1024  # Updated before each page module loads.


def canvas(pid):
    global W, H
    with Image.open(ROOT / "renders" / f"{pid}.png") as source:
        W, H = source.size


def px(value):
    """Convert a pixel length to PowerPoint's internal units."""
    return Emu(round(value * SLIDE_WIDTH / W))


def rgb(color):
    if isinstance(color, str):
        return RGBColor.from_string(color.lstrip("#").upper())
    return RGBColor(*color)


def new_deck(pid):
    canvas(pid)
    prs = Presentation()
    prs.slide_width, prs.slide_height = px(W), px(H)
    return prs


def text(slide, x, y, w, h, content, size=36, color=INK, bold=False,
         font="Arial", east_asian="Microsoft YaHei", align="left",
         anchor="top", wrap=True, spacing=1.0):
    """Create a native, zero-inset text box. A newline starts a paragraph."""
    box = slide.shapes.add_textbox(px(x), px(y), px(w), px(h))
    frame = box.text_frame
    frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
    frame.auto_size = MSO_AUTO_SIZE.NONE
    frame.word_wrap = wrap
    frame.vertical_anchor = {"top": MSO_ANCHOR.TOP, "middle": MSO_ANCHOR.MIDDLE,
                             "bottom": MSO_ANCHOR.BOTTOM}[anchor]
    for i, value in enumerate(content.split("\n")):
        para = frame.add_paragraph() if i else frame.paragraphs[0]
        para.alignment = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER,
                          "right": PP_ALIGN.RIGHT}[align]
        para.space_before = para.space_after = px(0)
        para.line_spacing = float(spacing)
        run = para.add_run()
        run.text = value
        run.font.name = font
        run.font.size = px(size)
        run.font.bold = bold
        run.font.color.rgb = rgb(color)
        # The public font API only sets the Latin face.
        props = run._r.get_or_add_rPr()
        props.append(props.makeelement(qn("a:ea"), {"typeface": east_asian}))
    return box


def rect(slide, x, y, w, h, fill=ACCENT, border=None, stroke=1, radius=0):
    kind = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(kind, px(x), px(y), px(w), px(h))
    if radius:
        shape.adjustments[0] = min(0.5, radius / min(w, h))
    if fill is None:
        shape.fill.background()
    else:
        shape.fill.solid()
        shape.fill.fore_color.rgb = rgb(fill)
    if border is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = rgb(border)
        shape.line.width = px(stroke)
    shape.shadow.inherit = False
    return shape


def card(slide, x, y, w, h, fill="#F5F7FA", border="#DEE3EB", radius=14):
    return rect(slide, x, y, w, h, fill, border, radius=radius)


def banner(slide, x, y, w, h, content, size=32, fill=ACCENT, color="#FFFFFF"):
    panel = rect(slide, x, y, w, h, fill)
    label = text(slide, x, y, w, h, content, size, color, bold=True,
                 align="center", anchor="middle")
    return panel, label


def line(slide, x1, y1, x2, y2, color=INK, stroke=2, arrow=False):
    shape = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, px(x1), px(y1), px(x2), px(y2))
    shape.line.color.rgb = rgb(color)
    shape.line.width = px(stroke)
    shape.shadow.inherit = False
    if arrow:
        style = shape.line._get_or_add_ln()
        style.append(style.makeelement(qn("a:tailEnd"), {"type": "triangle"}))
    return shape


def image(slide, x, y, w, h, path):
    """Center an original image in a box without stretching or clipping it."""
    with Image.open(path) as source:
        iw, ih = source.size
    scale = min(w / iw, h / ih)
    width, height = iw * scale, ih * scale
    return slide.shapes.add_picture(str(path), px(x + (w - width) / 2),
                                    px(y + (h - height) / 2), px(width), px(height))


def progress(slide, current, total, height=6, color=ACCENT):
    """Optional shared decoration. Enable only when present in the reference."""
    if not 1 <= current <= total:
        raise ValueError("Expected a one-based slide number within the deck")
    rect(slide, 0, H - height, W, height, "#E2E6EC")
    rect(slide, 0, H - height, W * current / total, height, color)
