#!/usr/bin/env python3
"""Render the static hero to PNG as a universal fallback / link-preview image."""
import cairosvg  # type: ignore[import-not-found]

cairosvg.svg2png(url="assets/hero-static.svg", write_to="assets/hero-static.png", output_width=1440)
