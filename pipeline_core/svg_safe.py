"""Clean a Claude-drawn SVG into layers the renderer can reveal one by one.

The illustration scene lets Claude draw a one-off picture for each topic. The
SVG is untrusted model output, so only plain shape elements and presentation
attributes survive: no scripts, links, images, styles, filters or event handlers.
Each top-level <g> becomes one layer; the renderer pops them in in order.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET

ALLOWED_TAGS = {"g", "path", "rect", "circle", "ellipse", "line", "polyline", "polygon", "text", "tspan"}
ALLOWED_ATTRS = {
    "d", "x", "y", "x1", "y1", "x2", "y2", "cx", "cy", "r", "rx", "ry", "width", "height", "points",
    "fill", "fill-opacity", "stroke", "stroke-width", "stroke-linecap", "stroke-linejoin", "stroke-opacity",
    "stroke-dasharray", "opacity", "transform", "font-size", "font-weight", "text-anchor", "letter-spacing",
    "dx", "dy",
}
# Colours: hex, a few names, or none. No url(...) references.
_COLOR_ATTRS = {"fill", "stroke"}
_SAFE_VALUE = re.compile(r"^[-#\w\s.,()%]*$")
MAX_BYTES = 40_000
MAX_LAYERS = 8


class SvgError(ValueError):
    pass


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _clean(el: ET.Element) -> ET.Element | None:
    tag = _local(el.tag)
    if tag not in ALLOWED_TAGS:
        return None
    out = ET.Element(tag)
    for k, v in el.attrib.items():
        k = _local(k)
        if k not in ALLOWED_ATTRS or not _SAFE_VALUE.match(v) or "url" in v.lower():
            continue
        if k in _COLOR_ATTRS and "(" in v and not v.lower().startswith("rgb"):
            continue
        out.set(k, v)
    out.text = el.text if tag in {"text", "tspan"} else None
    for child in el:
        c = _clean(child)
        if c is not None:
            c.tail = child.tail if tag in {"text", "tspan"} else None
            out.append(c)
    return out


def svg_to_layers(svg: str) -> list[str]:
    """Return sanitized inner-SVG strings, one per top-level <g>. Raises SvgError."""
    if len(svg.encode()) > MAX_BYTES:
        raise SvgError(f"SVG is {len(svg.encode())} bytes; keep it under {MAX_BYTES}")
    try:
        root = ET.fromstring(svg)
    except ET.ParseError as e:
        raise SvgError(f"SVG does not parse ({e})") from e
    if _local(root.tag) != "svg":
        raise SvgError("root element must be <svg>")
    groups = [c for c in root if _local(c.tag) == "g"]
    if not 2 <= len(groups) <= MAX_LAYERS:
        raise SvgError(f"expected 2-{MAX_LAYERS} top-level <g> layers, got {len(groups)}")
    layers = []
    for g in groups:
        clean = _clean(g)
        if clean is None or not len(clean):
            raise SvgError("a layer has no drawable shapes")
        layers.append(ET.tostring(clean, encoding="unicode"))
    return layers
