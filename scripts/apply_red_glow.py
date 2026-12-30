#!/usr/bin/env python3
"""Apply the dual outer neon halo and centered inner ember glow to BreezeX-Red bitmaps."""

import glob
from PIL import Image, ImageChops, ImageFilter

# Outer glow settings
OUTER_COLOR = (255, 0, 0)
OUTER_RADIUS = 18
OUTER_OPACITY = 1.0
OUTER_PASSES = 4

# Centered inner ember glow settings
INNER_COLOR = (255, 25, 25)
INNER_BLUR = 6
INNER_OPACITY = 0.86


def is_charcoal(r: int, g: int, b: int, a: int) -> bool:
    return a > 128 and r < 65 and g < 65 and b < 65


def main() -> None:
    files = glob.glob("bitmaps/BreezeX-Red/*.png")
    if not files:
        raise SystemExit("No PNGs found in bitmaps/BreezeX-Red/. Run 'npm run render' first.")

    for path in files:
        img = Image.open(path).convert("RGBA")
        w, h = img.size
        alpha = img.split()[3]

        # 1. Outer halo
        outer_mask = alpha.filter(ImageFilter.GaussianBlur(OUTER_RADIUS))
        outer_layer = Image.new("RGBA", (w, h), OUTER_COLOR + (0,))
        outer_layer.putalpha(outer_mask.point(lambda a: int(a * OUTER_OPACITY)))

        out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        for _ in range(OUTER_PASSES):
            out = Image.alpha_composite(out, outer_layer)
        out = Image.alpha_composite(out, img)

        # 2. Isolate charcoal interior
        px = img.load()
        fill_mask = Image.new("L", (w, h), 0)
        fpx = fill_mask.load()
        for y in range(h):
            for x in range(w):
                if is_charcoal(*px[x, y]):
                    fpx[x, y] = 255

        if fill_mask.getbbox():
            # Two-pass inward erosion to preserve the dark charcoal ring
            shrunk_mask = fill_mask.filter(ImageFilter.MinFilter(23)).filter(
                ImageFilter.MinFilter(21)
            )

            if shrunk_mask.getbbox():
                center_mask = shrunk_mask.filter(ImageFilter.GaussianBlur(INNER_BLUR))
                clipped = ImageChops.multiply(center_mask, fill_mask)
                core_alpha = clipped.point(
                    lambda a: int(((a / 255.0) ** 1.4) * 255 * INNER_OPACITY)
                )

                inner_layer = Image.new("RGBA", (w, h), INNER_COLOR + (0,))
                inner_layer.putalpha(core_alpha)
                out = Image.alpha_composite(out, inner_layer)

        out.save(path)

    print(f"Applied dual red glow to {len(files)} PNGs.")


if __name__ == "__main__":
    main()
