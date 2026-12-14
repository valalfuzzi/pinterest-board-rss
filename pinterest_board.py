#!/usr/bin/env python3
"""Read a public Pinterest board through its RSS feed. No API token, no login.

    python3 pinterest_board.py someone/their-board
    python3 pinterest_board.py https://www.pinterest.com/someone/their-board/ --json
    python3 pinterest_board.py someone/their-board --sheet board.png

Fetching and parsing use the Python standard library only. The contact sheet
(--sheet) needs Pillow; everything else works without it.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)
TIMEOUT = 30
SMALL, LARGE = "/236x/", "/736x/"


def parse_board(arg: str) -> tuple[str, str]:
    """Turn 'user/board' or any pinterest.<tld> board URL into (user, board)."""
    text = arg.strip()
    if "://" in text or text.startswith(("www.", "pinterest.")):
        if "://" not in text:
            text = "https://" + text
        parsed = urllib.parse.urlparse(text)
        if "pinterest." not in parsed.netloc:
            raise ValueError(f"not a Pinterest URL: {arg}")
        text = parsed.path
    parts = [p for p in text.strip("/").split("/") if p]
    if parts and parts[-1].endswith(".rss"):
        parts[-1] = parts[-1][: -len(".rss")]
    if len(parts) != 2 or parts[0] == "pin":
        raise ValueError(f"expected a board like 'user/board', got: {arg}")
    return parts[0], parts[1]


def feed_url(user: str, board: str) -> str:
    return f"https://www.pinterest.com/{user}/{board}.rss"


def upscale(url: str | None) -> str | None:
    """The feed gives 236 px images; the same path at /736x/ is the bigger copy."""
    return url.replace(SMALL, LARGE, 1) if url else url


def _clean_text(fragment: str) -> str:
    text = re.sub(r"<[^>]+>", " ", fragment)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def parse_feed(xml_text: str) -> dict:
    """Parse the RSS XML into {'title', 'link', 'pins': [...]}."""
    root = ET.fromstring(xml_text)
    channel = root.find("channel")
    if channel is None:
        raise ValueError("this doesn't look like an RSS feed")
    pins = []
    for item in channel.findall("item"):
        desc_html = item.findtext("description") or ""
        img = re.search(r'<img[^>]+src="([^"]+)"', desc_html)
        image = html.unescape(img.group(1)) if img else None
        pins.append({
            "title": (item.findtext("title") or "").strip(),
            "description": _clean_text(desc_html),
            "link": (item.findtext("link") or "").strip(),
            "published": (item.findtext("pubDate") or "").strip(),
            "image": image,
            "image_large": upscale(image),
        })
    return {
        "title": (channel.findtext("title") or "").strip(),
        "link": (channel.findtext("link") or "").strip(),
        "pins": pins,
    }


def _get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        return resp.read()


def fetch_board(user: str, board: str) -> dict:
    """Download and parse one board. Raises RuntimeError with a plain message."""
    try:
        raw = _get(feed_url(user, board))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise RuntimeError(f"board not found: {user}/{board} (is it public?)") from e
        raise RuntimeError(f"Pinterest answered {e.code} for {user}/{board}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"couldn't reach Pinterest: {e.reason}") from e
    return parse_feed(raw.decode("utf-8", "replace"))


def download_images(pins: list[dict], folder: str) -> list[str]:
    """Save each pin's image as 01.jpg, 02.jpg… Tries 736 px, falls back to 236 px."""
    os.makedirs(folder, exist_ok=True)
    saved = []
    for n, pin in enumerate(pins, 1):
        for url in (pin.get("image_large"), pin.get("image")):
            if not url:
                continue
            try:
                data = _get(url)
            except (urllib.error.URLError, OSError):
                continue
            ext = os.path.splitext(urllib.parse.urlparse(url).path)[1] or ".jpg"
            path = os.path.join(folder, f"{n:02d}{ext}")
            with open(path, "wb") as fh:
                fh.write(data)
            saved.append(path)
            break
        else:
            why = "couldn't download its image" if pin.get("image") else "the feed has no image for it"
            print(f"  pin {n}: {why}", file=sys.stderr)
    return saved


def contact_sheet(paths: list[str], out: str, title: str = "",
                  columns: int = 6, cell: int = 240) -> str:
    """Lay the images out in a numbered grid and save it as a PNG."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        raise RuntimeError(
            "the contact sheet needs Pillow. Install it with:\n"
            "    python3 -m pip install --user Pillow"
        ) from None
    if not paths:
        raise RuntimeError("no images to put on the sheet")

    def font(size):
        try:
            return ImageFont.load_default(size=size)
        except TypeError:  # Pillow older than 10.1
            return ImageFont.load_default()

    gap, label_h = 12, 26
    header = 56 if title else 0
    columns = max(1, min(columns, len(paths)))
    rows = -(-len(paths) // columns)
    width = gap + columns * (cell + gap)
    height = header + gap + rows * (cell + label_h + gap)
    sheet = Image.new("RGB", (width, height), (245, 242, 236))
    draw = ImageDraw.Draw(sheet)
    if title:
        draw.text((gap, 16), title, fill=(20, 17, 16), font=font(26))

    for i, path in enumerate(paths):
        x = gap + (i % columns) * (cell + gap)
        y = header + gap + (i // columns) * (cell + label_h + gap)
        draw.rectangle([x, y, x + cell - 1, y + cell - 1], fill=(255, 255, 255))
        try:
            with Image.open(path) as im:
                im = im.convert("RGB")
                im.thumbnail((cell, cell))
                sheet.paste(im, (x + (cell - im.width) // 2, y + (cell - im.height) // 2))
        except OSError:
            draw.text((x + 10, y + 10), "unreadable", fill=(150, 0, 0), font=font(16))
        label = os.path.splitext(os.path.basename(path))[0]
        draw.text((x + 2, y + cell + 4), label, fill=(20, 17, 16), font=font(16))

    sheet.save(out)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Read a public Pinterest board via RSS (no token).")
    ap.add_argument("board", help="'user/board' or the board's URL")
    ap.add_argument("--json", action="store_true", help="print the pins as JSON")
    ap.add_argument("--download", metavar="DIR", help="save the images (736 px) in DIR")
    ap.add_argument("--sheet", metavar="OUT.png", help="build a contact sheet PNG (needs Pillow)")
    ap.add_argument("--columns", type=int, default=6, help="columns in the contact sheet (default 6)")
    args = ap.parse_args(argv)

    try:
        user, board = parse_board(args.board)
        data = fetch_board(user, board)
    except (ValueError, RuntimeError, ET.ParseError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    pins = data["pins"]

    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(f"{data['title'] or board} · {len(pins)} pins · {feed_url(user, board)}\n")
        for n, pin in enumerate(pins, 1):
            title = pin["title"] or "(no title)"
            print(f"{n:02d}  {title if len(title) <= 90 else title[:89] + '…'}")
            print(f"    {pin['link']}")
            if pin["image_large"]:
                print(f"    {pin['image_large']}")

    if args.download or args.sheet:
        folder = args.download or tempfile.mkdtemp(prefix="pinterest-board-")
        paths = download_images(pins, folder)
        print(f"\nSaved {len(paths)} images in {folder}", file=sys.stderr)
        if args.sheet:
            try:
                contact_sheet(paths, args.sheet, f"{data['title'] or board} · {len(pins)} pins",
                              columns=args.columns)
            except RuntimeError as e:
                print(f"Error: {e}", file=sys.stderr)
                return 2
            print(f"Contact sheet: {args.sheet}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
