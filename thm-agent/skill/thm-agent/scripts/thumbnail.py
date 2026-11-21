"""Compose a YouTube thumbnail from a project asset: a still, or a frame of a video.

    python thumbnail.py --bg take.mp4 --at 3.2 --title "Super Rexy|to the rescue!" --out thumb_v1.png
    python thumbnail.py --list-fonts

The background is cropped, never stretched. A vertical source in a 16:9 frame uses
--fit side by default: a blurred, darkened fill with the sharp picture set to one side
and the text on the other. Text sizes itself to the space it has; '|' breaks a line.
Needs Pillow; ffmpeg only for --at on a video.
"""
import argparse, glob, os, subprocess, sys, tempfile

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

FONT_DIRS = [
    r"C:\Windows\Fonts",
    os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "Windows", "Fonts"),
    "/usr/share/fonts", "/usr/local/share/fonts", os.path.expanduser("~/.fonts"),
    "/Library/Fonts", os.path.expanduser("~/Library/Fonts"),
]


def all_fonts():
    out = []
    for d in FONT_DIRS:
        if d and os.path.isdir(d):
            for ext in ("ttf", "otf", "TTF", "OTF"):
                out += glob.glob(os.path.join(d, "**", "*." + ext), recursive=True)
    return sorted(set(out))


def find_font(name):
    if os.path.isfile(name):
        return name
    key = name.lower().replace(" ", "").replace("-", "")
    hits = [f for f in all_fonts()
            if key in os.path.splitext(os.path.basename(f))[0].lower().replace(" ", "").replace("-", "")]
    if not hits:
        sys.exit(f"font not found: {name} (see --list-fonts)")
    return min(hits, key=lambda f: len(os.path.basename(f)))


def rgb(s):
    s = s.strip().lstrip("#")
    if "," in s:
        return tuple(int(v) for v in s.split(","))
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def load_bg(path, at):
    ext = os.path.splitext(path)[1].lower()
    if ext in (".mp4", ".mov", ".webm", ".mkv", ".gif") or at is not None:
        tmp = os.path.join(tempfile.mkdtemp(), "frame.png")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(at or 0), "-i", path,
                        "-frames:v", "1", tmp], check=True)
        path = tmp
    return Image.open(path).convert("RGB")


def cover(img, w, h, fx, fy):
    """Crop to w:h around the focus point (fractions), then resize. No stretching."""
    sw, sh = img.size
    if sw / sh > w / h:
        cw, ch = round(sh * w / h), sh
    else:
        cw, ch = sw, round(sw * h / w)
    x = min(max(round(fx * sw - cw / 2), 0), sw - cw)
    y = min(max(round(fy * sh - ch / 2), 0), sh - ch)
    return img.crop((x, y, x + cw, y + ch)).resize((w, h), Image.LANCZOS)


def fit_lines(draw, lines, font_path, box_w, box_h, max_size, spacing):
    size = max_size
    while size > 12:
        f = ImageFont.truetype(font_path, size)
        widths = [draw.textbbox((0, 0), l, font=f)[2] for l in lines]
        asc, desc = f.getmetrics()
        total = len(lines) * (asc + desc) * spacing
        if max(widths) <= box_w and total <= box_h:
            return f, asc + desc
        size -= 2
    return ImageFont.truetype(font_path, size), sum(ImageFont.truetype(font_path, size).getmetrics())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bg", help="a still or a video from the project")
    ap.add_argument("--at", type=float, help="seconds into a video for the frame")
    ap.add_argument("--out", default="thumbnail.png")
    ap.add_argument("--size", default="1280x720", help="1280x720 for YouTube; 1080x1920 for a vertical cover")
    ap.add_argument("--fit", choices=["cover", "side"], help="default: side for a tall source in a wide frame, else cover")
    ap.add_argument("--focus", default="0.5,0.5", help="crop centre as x,y fractions of the source")
    ap.add_argument("--side", choices=["left", "right"], default="right", help="where the picture sits with --fit side")
    ap.add_argument("--zoom", type=float, default=1.0, help="with --fit side: >1 crops tighter on the focus")
    ap.add_argument("--title", default="", help="'|' breaks lines")
    ap.add_argument("--sub", default="")
    ap.add_argument("--font", default="impact")
    ap.add_argument("--sub-font", default=None)
    ap.add_argument("--color", default="ffd400")
    ap.add_argument("--sub-color", default="ffffff")
    ap.add_argument("--stroke", type=int, default=None, help="outline width; default scales with the text")
    ap.add_argument("--stroke-color", default="000000")
    ap.add_argument("--box", action="store_true", help="dark backing box behind each line instead of relying on the outline")
    ap.add_argument("--align", choices=["left", "center", "right"], default=None)
    ap.add_argument("--valign", choices=["top", "middle", "bottom"], default="middle")
    ap.add_argument("--text-area", default=None, help="x,y,w,h in pixels; default: the free side, or the left 55%%")
    ap.add_argument("--max-size", type=int, default=170)
    ap.add_argument("--darken", type=float, default=0.0, help="0-1, dims the background behind the text")
    ap.add_argument("--list-fonts", action="store_true")
    a = ap.parse_args()

    if a.list_fonts:
        for f in all_fonts():
            print(os.path.basename(f))
        return
    if not a.bg:
        ap.error("--bg is required")

    W, H = (int(v) for v in a.size.lower().split("x"))
    fx, fy = (float(v) for v in a.focus.split(","))
    src = load_bg(a.bg, a.at)
    fit = a.fit or ("side" if src.size[0] / src.size[1] < 1 and W / H > 1 else "cover")

    if fit == "cover":
        canvas = cover(src, W, H, fx, fy)
        area = [int(v) for v in a.text_area.split(",")] if a.text_area else [round(W * 0.04), round(H * 0.06), round(W * 0.55), round(H * 0.88)]
        align = a.align or "left"
    else:
        canvas = cover(src, W, H, fx, fy).filter(ImageFilter.GaussianBlur(W // 40))
        canvas = ImageEnhance.Brightness(canvas).enhance(0.55)
        pw = round(H * 0.95 * 9 / 16 * 1.25)
        sw, sh = src.size
        cw, ch = sw / a.zoom, sh / a.zoom
        ratio = pw / H
        if cw / ch > ratio:
            cw = ch * ratio
        else:
            ch = cw / ratio
        x0 = min(max(fx * sw - cw / 2, 0), sw - cw)
        y0 = min(max(fy * sh - ch / 2, 0), sh - ch)
        panel = src.crop((round(x0), round(y0), round(x0 + cw), round(y0 + ch))).resize((pw, H), Image.LANCZOS)
        px = W - pw if a.side == "right" else 0
        canvas.paste(panel, (px, 0))
        # soft edge where the sharp picture meets the blur
        edge = Image.new("L", (W, H), 0)
        ed = ImageDraw.Draw(edge)
        ed.rectangle((px, 0, px + pw, H), fill=255)
        edge = edge.filter(ImageFilter.GaussianBlur(14))
        blurred = cover(src, W, H, fx, fy).filter(ImageFilter.GaussianBlur(W // 40))
        blurred = ImageEnhance.Brightness(blurred).enhance(0.55)
        canvas = Image.composite(canvas, blurred, edge)
        free_x = 0 if a.side == "right" else pw
        free_w = W - pw
        area = [int(v) for v in a.text_area.split(",")] if a.text_area else [free_x + round(free_w * 0.06), round(H * 0.06), round(free_w * 0.88), round(H * 0.88)]
        align = a.align or "center"

    if a.darken > 0:
        x, y, w, h = area
        shade = Image.new("L", (W, H), 0)
        ImageDraw.Draw(shade).rectangle((x - 30, y - 30, x + w + 30, y + h + 30), fill=round(255 * a.darken))
        shade = shade.filter(ImageFilter.GaussianBlur(60))
        canvas = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), canvas, shade)

    canvas = canvas.convert("RGBA")
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x, y, w, h = area
    title = [l for l in a.title.split("|") if l] if a.title else []
    sub = [a.sub] if a.sub else []
    tfont_path = find_font(a.font)
    sfont_path = find_font(a.sub_font) if a.sub_font else tfont_path
    sub_h = round(h * 0.22) if sub else 0
    blocks = []
    if title:
        tf, tlh = fit_lines(d, title, tfont_path, w, h - sub_h, a.max_size, 1.0)
        blocks.append((title, tf, tlh, rgb(a.color)))
    if sub:
        sf, slh = fit_lines(d, sub, sfont_path, w, sub_h or h, max(24, a.max_size // 2), 1.0)
        if title:
            sf = ImageFont.truetype(sfont_path, min(sf.size, round(blocks[0][1].size * 0.5)))
            slh = sum(sf.getmetrics())
        blocks.append((sub, sf, slh, rgb(a.sub_color)))
    total = sum(len(b[0]) * b[2] for b in blocks) + (round(blocks[0][2] * 0.15) if len(blocks) > 1 else 0)
    cy = {"top": y, "middle": y + (h - total) // 2, "bottom": y + h - total}[a.valign]
    for i, (lines, f, lh, col) in enumerate(blocks):
        sw_ = a.stroke if a.stroke is not None else max(2, f.size // 14)
        for l in lines:
            bb = d.textbbox((0, 0), l, font=f, stroke_width=sw_)
            tw = bb[2] - bb[0]
            tx = {"left": x, "center": x + (w - tw) // 2, "right": x + w - tw}[align] - bb[0]
            if a.box:
                d.rectangle((tx + bb[0] - 14, cy + bb[1] - 6, tx + bb[2] + 14, cy + bb[3] + 6), fill=(0, 0, 0, 170))
            d.text((tx, cy), l, font=f, fill=col, stroke_width=0 if a.box else sw_, stroke_fill=rgb(a.stroke_color))
            cy += lh
        if i == 0 and len(blocks) > 1:
            cy += round(lh * 0.15)

    out = Image.alpha_composite(canvas, layer).convert("RGB")
    out.save(a.out)
    print(f"wrote {a.out} {W}x{H} fit={fit} font={os.path.basename(tfont_path)}")


if __name__ == "__main__":
    main()
