"""Reusable Streamlit UI components."""

from __future__ import annotations

import streamlit as st

from dashboard.config import (
    COLOR_CARD_DARK,
    COLOR_CARD_LIGHT,
    COLOR_RAPID,
    COLOR_REVENUE,
    COLOR_SUSPICIOUS,
)


def apply_theme_css(dark_mode: bool) -> None:
    """Inject custom CSS for light/dark dashboard themes."""
    bg = "#0f172a" if dark_mode else "#f1f5f9"
    card = COLOR_CARD_DARK if dark_mode else COLOR_CARD_LIGHT
    text = "#f8fafc" if dark_mode else "#0f172a"
    subtext = "#94a3b8" if dark_mode else "#64748b"

    st.markdown(
        f"""
        <style>
        .stApp {{
            background: linear-gradient(135deg, {bg} 0%, {bg} 100%);
        }}
        .kpi-card {{
            background: {card};
            border-radius: 14px;
            padding: 1.1rem 1.25rem;
            box-shadow: 0 4px 14px rgba(0,0,0,0.08);
            border-left: 5px solid #3b82f6;
            min-height: 95px;
        }}
        .kpi-title {{
            color: {subtext};
            font-size: 0.82rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.04em;
        }}
        .kpi-value {{
            color: {text};
            font-size: 1.75rem;
            font-weight: 700;
            margin-top: 0.25rem;
        }}
        .section-header {{
            color: {text};
            font-size: 1.35rem;
            font-weight: 700;
            margin: 1.5rem 0 0.75rem 0;
            padding-bottom: 0.35rem;
            border-bottom: 2px solid #3b82f6;
        }}
        .alert-box {{
            padding: 0.85rem 1rem;
            border-radius: 10px;
            margin: 0.5rem 0;
            font-weight: 500;
        }}
        .alert-fraud {{
            background: rgba(239, 68, 68, 0.15);
            border-left: 4px solid {COLOR_SUSPICIOUS};
            color: {text};
        }}
        .alert-rapid {{
            background: rgba(249, 115, 22, 0.15);
            border-left: 4px solid {COLOR_RAPID};
            color: {text};
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def _render_kpi_cards(cards: list[tuple[str, int | float | str, str]], column_count: int) -> None:
    cols = st.columns(column_count)
    for col, (title, value, accent) in zip(cols, cards):
        with col:
            st.markdown(
                f"""
                <div class="kpi-card" style="border-left-color:{accent};">
                    <div class="kpi-title">{title}</div>
                    <div class="kpi-value">{value}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_kpi_row(kpis: dict[str, int | float]) -> None:
    """Render KPI metric cards in a single row."""
    cards = [
        ("📋 Total Ride Requests", kpis["total_requests"], "#6366f1"),
        ("✅ Total Valid Rides", kpis["total_valid"], "#22c55e"),
        ("❌ Invalid Records", kpis["invalid_records"], "#64748b"),
        ("🚨 Suspicious Rides", kpis["suspicious_count"], COLOR_SUSPICIOUS),
        ("💰 Total Revenue", f"₹{kpis['total_revenue']:,.0f}", COLOR_REVENUE),
        ("👥 Active Drivers", kpis["active_drivers"], "#8b5cf6"),
    ]
    _render_kpi_cards(cards, 6)


def section_header(title: str, icon: str = "") -> None:
    st.markdown(f'<div class="section-header">{icon} {title}</div>', unsafe_allow_html=True)


def render_driver_profile(profile: dict) -> None:
    """Display selected driver metrics."""
    c1, c2, c3 = st.columns(3)
    c1.metric("Driver Status", profile["status"])
    c2.metric("Completed Rides", profile["total_completed_rides"])
    c3.metric("Total Revenue", f"₹{profile['total_revenue']:,.2f}")

    c4, c5, c6 = st.columns(3)
    c4.metric("Suspicious Rides", profile["suspicious_ride_count"])
    c5.metric("Rapid Activity Flags", profile["rapid_activity_flags"])
    c6.metric("Average Fare", f"₹{profile['average_fare']:,.2f}")

    st.caption(f"Rating: {profile['rating']}")
