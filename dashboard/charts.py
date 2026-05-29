"""Plotly chart builders for the dashboard."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from dashboard.config import (
    COLOR_NEUTRAL,
    COLOR_NORMAL,
    COLOR_RAPID,
    COLOR_REVENUE,
    COLOR_SUSPICIOUS,
)


def bar_suspicious_vs_normal(df: pd.DataFrame) -> go.Figure:
    colors = [COLOR_NORMAL, COLOR_SUSPICIOUS]
    fig = px.bar(
        df,
        x="type",
        y="count",
        color="type",
        color_discrete_sequence=colors,
        title="Suspicious vs Normal Rides",
        labels={"type": "Ride Type", "count": "Count"},
    )
    fig.update_layout(showlegend=False, height=380, margin=dict(t=50, b=40))
    return fig


def pie_fraud_distribution(df: pd.DataFrame) -> go.Figure:
    color_map = {
        "High Fare": COLOR_SUSPICIOUS,
        "Rapid Activity": COLOR_RAPID,
    }
    colors = [color_map.get(c, COLOR_NEUTRAL) for c in df["category"]]
    fig = px.pie(
        df,
        names="category",
        values="count",
        title="Fraud Category Distribution",
        color="category",
        color_discrete_map=color_map,
    )
    fig.update_traces(textposition="inside", textinfo="percent+label")
    fig.update_layout(height=380, margin=dict(t=50, b=40))
    return fig


def bar_revenue_per_driver(df: pd.DataFrame) -> go.Figure:
    fig = px.bar(
        df.sort_values("total_revenue", ascending=True),
        x="total_revenue",
        y="driver_id",
        orientation="h",
        title="Revenue per Driver",
        color_discrete_sequence=[COLOR_REVENUE],
        labels={"total_revenue": "Revenue (₹)", "driver_id": "Driver"},
        hover_data=["driver_name", "total_completed_rides"],
    )
    fig.update_layout(height=400, margin=dict(t=50, b=40))
    return fig


def line_revenue_trend(df: pd.DataFrame) -> go.Figure:
    fig = px.line(
        df,
        x="period",
        y="revenue",
        markers=True,
        title="Revenue Trend Over Time",
        color_discrete_sequence=[COLOR_REVENUE],
        labels={"period": "Time", "revenue": "Revenue (₹)"},
    )
    fig.update_layout(height=380, margin=dict(t=50, b=40))
    return fig


def bar_top_suspicious_drivers(df: pd.DataFrame) -> go.Figure:
    fig = px.bar(
        df,
        x="driver_id",
        y="suspicious_rides",
        title="Drivers with Most Suspicious Rides",
        color_discrete_sequence=[COLOR_SUSPICIOUS],
        labels={"driver_id": "Driver", "suspicious_rides": "Suspicious Rides"},
    )
    fig.update_layout(height=380, margin=dict(t=50, b=40))
    return fig


def timeline_rapid_activity(df: pd.DataFrame) -> go.Figure:
    if df.empty:
        fig = go.Figure()
        fig.update_layout(title="Rapid Activity Timeline (No events)", height=350)
        return fig

    fig = px.scatter(
        df,
        x="ride_time",
        y="driver_id",
        size="fare_amount",
        color="driver_name",
        hover_data=["ride_id", "fare_amount"],
        title="Rapid Activity Timeline",
        color_discrete_sequence=[COLOR_RAPID],
        labels={"ride_time": "Time", "driver_id": "Driver"},
    )
    fig.update_layout(height=400, margin=dict(t=50, b=40))
    return fig


def bar_rapid_by_driver(df: pd.DataFrame) -> go.Figure:
    fig = px.bar(
        df,
        x="driver_id",
        y="rapid_ride_count",
        color="driver_name",
        title="Frequent Rapid Activity by Driver",
        color_discrete_sequence=[COLOR_RAPID],
        labels={"rapid_ride_count": "Rapid Activity Rides"},
    )
    fig.update_layout(height=380, margin=dict(t=50, b=40))
    return fig


def line_fraud_trend(df: pd.DataFrame) -> go.Figure:
    fig = px.line(
        df,
        x="period",
        y="fraud_cases",
        markers=True,
        title="Fraud Trend Over Time",
        color_discrete_sequence=[COLOR_SUSPICIOUS],
        labels={"fraud_cases": "Fraud Cases"},
    )
    fig.update_layout(height=350, margin=dict(t=50, b=40))
    return fig


def line_ride_frequency(df: pd.DataFrame) -> go.Figure:
    fig = px.line(
        df,
        x="period",
        y="ride_count",
        markers=True,
        title="Ride Frequency Trend",
        color_discrete_sequence=[COLOR_NORMAL],
    )
    fig.update_layout(height=350, margin=dict(t=50, b=40))
    return fig


def fraud_heatmap(df: pd.DataFrame) -> go.Figure:
    if df.empty:
        fig = go.Figure()
        fig.update_layout(title="Fraud Activity Heatmap", height=400)
        return fig

    pivot = df.pivot(index="driver_id", columns="hour", values="ride_count").fillna(0)
    fig = px.imshow(
        pivot,
        labels=dict(x="Hour of Day", y="Driver", color="Rides"),
        title="Ride Activity Heatmap (Driver × Hour)",
        color_continuous_scale="Blues",
        aspect="auto",
    )
    fig.update_layout(height=420, margin=dict(t=50, b=40))
    return fig


def revenue_distribution(df: pd.DataFrame) -> go.Figure:
    fig = px.histogram(
        df,
        x="total_revenue",
        nbins=10,
        title="Revenue Distribution Across Drivers",
        color_discrete_sequence=[COLOR_REVENUE],
        labels={"total_revenue": "Total Revenue (₹)"},
    )
    fig.update_layout(height=350, margin=dict(t=50, b=40))
    return fig
