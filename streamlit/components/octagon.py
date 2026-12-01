"""Octagon Pro display components; no external assets or data mutations."""

from html import escape

import pandas as pd

import streamlit as st


def archive_hero(fights):
    dates = pd.to_datetime(fights["event_date"], errors="coerce").dropna()
    period = "ARCHIVE" if dates.empty else f"{dates.min().year} — {dates.max().year}"
    st.markdown(
        f'''<div class="fi-hero">
        <svg class="fi-cage" viewBox="0 0 400 280" aria-hidden="true">
        <defs><pattern id="mesh" width="14" height="14" patternUnits="userSpaceOnUse"
        patternTransform="rotate(45)"><path d="M0 0H14V14" fill="none"
        stroke="#555b65" stroke-width="1"/></pattern></defs>
        <polygon points="130,12 270,12 388,100 388,180 270,268 130,268 12,180 12,100"
        fill="url(#mesh)" stroke="#e31837" stroke-width="3"/>
        <polygon points="140,36 260,36 358,108 358,172 260,244 140,244 42,172 42,108"
        fill="#08090b" stroke="#555b65" stroke-width="2"/>
        <path d="M200 36V244 M42 140H358" stroke="#555b65" stroke-dasharray="4 8"/>
        <text x="200" y="157" text-anchor="middle" fill="#f4f4f5"
        font-size="56" font-weight="900" font-style="italic">FI</text></svg>
        <div class="fi-hero-copy"><div class="fi-kicker">THE COMBAT ARCHIVE / {period}</div>
        <div class="fi-headline">EVERY FIGHT.<br><span>EVERY METRIC.</span></div>
        <div class="fi-description">Historical MMA intelligence · Explore the data behind combat.</div>
        </div></div>''',
        unsafe_allow_html=True,
    )


def section_label(number, title, detail):
    st.markdown(
        f'<div class="fi-section"><b>{escape(number)}</b>'
        f'<strong>{escape(title)}</strong><span>{escape(detail)}</span></div>',
        unsafe_allow_html=True,
    )


def fighter_card(row, corner="profile"):
    """Render official summary values without changing their meaning."""
    name = str(row['fighter_name']) if pd.notna(row['fighter_name']) else 'Unknown fighter'
    initials = ''.join(word[0] for word in name.split()[:2]).upper()
    record = ' – '.join(str(int(row[k])) for k in ('wins', 'losses', 'draws'))
    rate = 'N/A' if pd.isna(row['win_pct']) else f"{row['win_pct']:.1f}%"
    accent = 'blue' if corner == 'blue' else 'red'
    st.markdown(
        f'<div class="fi-fighter fi-{accent}">'
        f'<div class="fi-kicker">{escape(corner.upper())} / ATHLETE INTELLIGENCE</div>'
        f'<div class="fi-athlete"><div class="fi-monogram">{escape(initials)}</div>'
        f'<div><div class="fi-athlete-name">{escape(name)}</div>'
        f'<div class="fi-id">ID / {escape(str(row["fighter_id"]))}</div></div></div>'
        f'<div class="fi-record">{record}</div><div class="fi-id">WINS / LOSSES / DRAWS</div>'
        f'<div class="fi-rate">{rate} <small>WIN RATE</small></div>'
        f'<div class="fi-id">{int(row["fights"])} FIGHTS · {int(row["no_contests"])} NC · '
        f'{int(row["stats_fights"])} WITH STATS · {int(row["timed_stats_fights"])} TIMED</div></div>',
        unsafe_allow_html=True,
    )
