"""Accessible, responsive presentation shared by the Streamlit views."""

from html import escape

import streamlit as st


TRUST_COLORS = {
    "High": ("#DAEEE4", "#124735"),
    "Medium": ("#FFEECF", "#674400"),
    "Low": ("#EEF0F2", "#404B57"),
    "No clear signal": ("#E8EFF6", "#243D57"),
    "Unavailable": ("#EEF0F2", "#404B57"),
}


def trust_badge(label):
    background, foreground = TRUST_COLORS[label]
    return (f'<span class="mr-badge" style="background:{background};color:{foreground}">'
            f'{escape(label)}</span>')


def metric_cards(items):
    cards = []
    for label, value, note in items:
        cards.append(f'<div class="mr-metric"><dt>{escape(label)}</dt>'
                     f'<dd>{escape(str(value))}</dd><small>{escape(note)}</small></div>')
    st.html(f'<dl class="mr-metrics">{"".join(cards)}</dl>')


def labelled_fields(items):
    fields = []
    for label, value in items:
        fields.append(f'<div><dt>{escape(label)}</dt><dd>{escape(str(value))}</dd></div>')
    return f'<dl class="mr-fields">{"".join(fields)}</dl>'


def bar_chart(title, rows, *, maximum, axis, ticks):
    """Draw fixed-height rows with readable values, independent of iframe sizing."""
    bars = []
    for label, value, display, note, colour in rows:
        width = 100 * value / maximum
        bars.append(f'<div class="mr-bar"><div class="mr-bar-label">'
                    f'<span>{escape(label)}</span><strong>{escape(display)}</strong></div>'
                    f'<div class="mr-bar-track" aria-hidden="true"><span '
                    f'style="width:{width:.6f}%;background:{colour}"></span></div>'
                    f'{f"<small>{escape(note)}</small>" if note else ""}</div>')
    scale = "".join(f"<span>{escape(tick)}</span>" for tick in ticks)
    st.html(f'<figure class="mr-chart"><figcaption>{escape(title)}</figcaption>'
            f'{"".join(bars)}<div class="mr-axis" aria-hidden="true">{scale}</div>'
            f'<div class="mr-axis-title">{escape(axis)}</div></figure>')
