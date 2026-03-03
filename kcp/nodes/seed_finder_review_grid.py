from __future__ import annotations

import math

from kcp.util.image_io import comfy_image_to_pil, pil_to_comfy_image, pillow_available


def _to_hwc_list(image_obj):
    data = image_obj
    if hasattr(data, "detach"):
        data = data.detach()
    if hasattr(data, "cpu"):
        data = data.cpu()
    if hasattr(data, "numpy"):
        data = data.numpy()
    if hasattr(data, "tolist"):
        data = data.tolist()

    if not isinstance(data, list) or not data:
        raise ValueError("unsupported IMAGE type")

    # [B,H,W,C] -> first batch item
    if isinstance(data[0], list) and data and isinstance(data[0][0], list) and data[0] and isinstance(data[0][0][0], list):
        data = data[0]

    if not isinstance(data, list) or not data or not isinstance(data[0], list) or not data[0]:
        raise ValueError("invalid IMAGE data")

    return data


def _u8_to_f01(v):
    fv = float(v)
    if fv > 1.0:
        fv = fv / 255.0
    return max(0.0, min(1.0, fv))


def _build_grid_no_pillow(tiles, seeds, cols, pad, show_labels):
    count = len(tiles)
    tile_h = len(tiles[0])
    tile_w = len(tiles[0][0])
    rows = int(math.ceil(count / float(cols)))
    label_h = 0  # no text rendering without Pillow

    grid_w = (cols * tile_w) + ((cols + 1) * pad)
    grid_h = (rows * (tile_h + label_h)) + ((rows + 1) * pad)

    bg = [24 / 255.0, 24 / 255.0, 24 / 255.0]
    canvas = [[bg[:] for _ in range(grid_w)] for _ in range(grid_h)]

    lines = []
    for i in range(count):
        r = i // cols
        c = i % cols
        x0 = pad + c * (tile_w + pad)
        y0 = pad + r * (tile_h + label_h + pad)
        tile = tiles[i]
        for y in range(tile_h):
            for x in range(tile_w):
                px = tile[y][x]
                canvas[y0 + y][x0 + x] = [_u8_to_f01(px[0]), _u8_to_f01(px[1]), _u8_to_f01(px[2])]
        lines.append(f"[{i}] seed={int(seeds[i])}")

    _ = show_labels
    return [canvas], lines


def _image_to_pil_any(image_obj):
    try:
        return comfy_image_to_pil(image_obj).convert("RGB")
    except Exception:
        from PIL import Image

        tile = _to_hwc_list(image_obj)
        h = len(tile)
        w = len(tile[0]) if h > 0 else 0
        if h <= 0 or w <= 0:
            raise ValueError("invalid IMAGE data")
        pixels = []
        for row in tile:
            for px in row:
                r = int(round(_u8_to_f01(px[0]) * 255.0))
                g = int(round(_u8_to_f01(px[1]) * 255.0))
                b = int(round(_u8_to_f01(px[2]) * 255.0))
                pixels.append((r, g, b))
        img = Image.new("RGB", (w, h))
        img.putdata(pixels)
        return img


class KCP_SeedFinderReviewGrid:
    INPUT_IS_LIST = True

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "images": ("IMAGE",),
                "seeds": ("INT",),
                "columns": ("INT", {"default": 4, "min": 1, "max": 64}),
                "tile_padding": ("INT", {"default": 8, "min": 0, "max": 128}),
                "show_labels": ("BOOLEAN", {"default": True}),
            }
        }

    RETURN_TYPES = ("IMAGE", "STRING", "INT")
    RETURN_NAMES = ("grid_image", "seed_text", "count")
    FUNCTION = "run"
    CATEGORY = "KCP"

    def run(self, images, seeds, columns=4, tile_padding=8, show_labels=True):
        if isinstance(columns, list):
            columns = columns[0] if columns else 4
        if isinstance(tile_padding, list):
            tile_padding = tile_padding[0] if tile_padding else 8
        if isinstance(show_labels, list):
            show_labels = show_labels[0] if show_labels else True

        img_list = list(images or [])
        seed_values = seeds if isinstance(seeds, list) else [seeds]
        if len(seed_values) == 1 and isinstance(seed_values[0], list):
            seed_values = seed_values[0]
        seed_list = [int(s) for s in (seed_values or [])]

        count = min(len(img_list), len(seed_list))
        warning = ""
        if len(img_list) != len(seed_list):
            warning = f"warning: image/seed length mismatch images={len(img_list)} seeds={len(seed_list)} using={count}"

        if count <= 0:
            return ([[[[0.0, 0.0, 0.0] for _ in range(64)] for _ in range(64)]], warning or "warning: no tiles", 0)

        cols = max(1, int(columns))
        pad = max(0, int(tile_padding))

        lines = []
        if warning:
            lines.append(warning)

        if pillow_available():
            from PIL import Image, ImageDraw

            pil_tiles = [_image_to_pil_any(img_list[i]) for i in range(count)]
            tile_w, tile_h = pil_tiles[0].size
            rows = int(math.ceil(count / float(cols)))
            label_h = 44 if bool(show_labels) else 0

            grid_w = (cols * tile_w) + ((cols + 1) * pad)
            grid_h = (rows * (tile_h + label_h)) + ((rows + 1) * pad)
            canvas = Image.new("RGB", (grid_w, grid_h), (24, 24, 24))
            draw = ImageDraw.Draw(canvas)

            for i in range(count):
                r = i // cols
                c = i % cols
                x = pad + c * (tile_w + pad)
                y = pad + r * (tile_h + label_h + pad)
                canvas.paste(pil_tiles[i], (x, y))
                label = f"[{i}] seed={seed_list[i]}"
                lines.append(label)
                if bool(show_labels):
                    from PIL import ImageFont

                    font = ImageFont.load_default()
                    bbox = draw.textbbox((0, 0), label, font=font)
                    lw = max(1, bbox[2] - bbox[0])
                    lh = max(1, bbox[3] - bbox[1])
                    scale = 3
                    label_img = Image.new("RGBA", (lw + 4, lh + 4), (0, 0, 0, 0))
                    ld = ImageDraw.Draw(label_img)
                    ld.text((2, 2), label, font=font, fill=(255, 255, 255, 255))
                    resample_nearest = getattr(getattr(Image, "Resampling", Image), "NEAREST")
                    label_big = label_img.resize(((lw + 4) * scale, (lh + 4) * scale), resample=resample_nearest)

                    tx = x + 2
                    ty = y + tile_h + 2
                    tw, th = label_big.size
                    overlay = Image.new("RGBA", (tw + 6, th + 4), (0, 0, 0, 160))
                    canvas.paste(overlay, (tx - 2, ty - 1), overlay)
                    canvas.paste(label_big, (tx, ty), label_big)
            return (pil_to_comfy_image(canvas), "\n".join(lines), count)

        tiles = [_to_hwc_list(img_list[i]) for i in range(count)]
        grid, seed_lines = _build_grid_no_pillow(tiles, seed_list, cols, pad, bool(show_labels))
        lines.extend(seed_lines)
        return (grid, "\n".join(lines), count)
