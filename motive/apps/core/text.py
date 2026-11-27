"""Minimal, safe formatting for owner-edited text.

Input is always HTML-escaped first; only a handful of markdown-like constructs are
converted afterwards, so CMS content can never inject script or markup.
"""
import re

from django.utils.html import escape
from django.utils.safestring import mark_safe

_LINK = re.compile(r"\[([^\]]+)\]\(((?:https?://|/|mailto:|tel:)[^)\s]+)\)")
_BOLD = re.compile(r"\*\*(.+?)\*\*")
_ITALIC = re.compile(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)")


def _inline(s):
    s = _LINK.sub(lambda m: f'<a href="{m.group(2)}">{m.group(1)}</a>', s)
    s = _BOLD.sub(r"<strong>\1</strong>", s)
    s = _ITALIC.sub(r"<em>\1</em>", s)
    return s


def render_rich_text(text):
    if not text:
        return mark_safe("")
    blocks = re.split(r"\n\s*\n", escape(text).replace("\r\n", "\n").strip())
    out = []
    for block in blocks:
        lines = block.split("\n")
        if all(re.match(r"^\s*[-•] ", ln) for ln in lines):
            items = "".join(f"<li>{_inline(re.sub(r'^\s*[-•] ', '', ln))}</li>" for ln in lines)
            out.append(f"<ul>{items}</ul>")
        elif all(re.match(r"^\s*\d+[.)] ", ln) for ln in lines):
            items = "".join(f"<li>{_inline(re.sub(r'^\s*\d+[.)] ', '', ln))}</li>" for ln in lines)
            out.append(f"<ol>{items}</ol>")
        elif lines[0].startswith("### "):
            out.append(f"<h4>{_inline(lines[0][4:])}</h4>" + (f"<p>{_inline('<br>'.join(lines[1:]))}</p>" if lines[1:] else ""))
        elif lines[0].startswith("## "):
            out.append(f"<h3>{_inline(lines[0][3:])}</h3>" + (f"<p>{_inline('<br>'.join(lines[1:]))}</p>" if lines[1:] else ""))
        else:
            out.append(f"<p>{_inline('<br>'.join(lines))}</p>")
    return mark_safe("\n".join(out))
