"""
Ride Booking Fraud Detection & Driver Performance Dashboard.

Run: streamlit run app.py
"""

from __future__ import annotations

import json
from datetime import datetime

import pandas as pd
import streamlit as st

from dashboard import analytics, charts, components
from dashboard.config import SUSPICIOUS_FARE_THRESHOLD
from dashboard.data_loader import load_dashboard_data

st.set_page_config(
    page_title="Ride Fraud & Performance Dashboard",
    page_icon="🚖",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_data(show_spinner="Loading ride analytics...")
def get_data():
    return load_dashboard_data()


def filter_enriched_rides(df: pd.DataFrame, filters: dict) -> pd.DataFrame:
    """Apply sidebar filters to enriched valid rides."""
    if df.empty:
        return df

    result = df.copy()

    if filters.get("driver_id") and filters["driver_id"] != "All":
        result = result[result["driver_id"] == filters["driver_id"]]

    if filters.get("ride_status") and filters["ride_status"] != "All":
        result = result[result["ride_status"] == filters["ride_status"]]

    if filters.get("suspicious_only"):
        result = result[result["fraud_flag"].astype(str).str.len() > 0]

    if filters.get("date_range") and len(filters["date_range"]) == 2:
        start, end = filters["date_range"]
        result = result[
            (result["ride_time"].dt.date >= start)
            & (result["ride_time"].dt.date <= end)
        ]

    fare_min, fare_max = filters.get("fare_range", (0.0, float("inf")))
    result = result[
        (result["fare_amount"] >= fare_min) & (result["fare_amount"] <= fare_max)
    ]

    return result


def filter_suspicious_table(df: pd.DataFrame, search: str, driver: str) -> pd.DataFrame:
    if df.empty:
        return df
    result = df.copy()
    if driver and driver != "All":
        result = result[result["driver_id"] == driver]
    if search:
        mask = result.astype(str).apply(
            lambda row: row.str.contains(search, case=False, na=False).any(),
            axis=1,
        )
        result = result[mask]
    return result


def render_sidebar(data, enriched) -> dict:
    """Sidebar navigation, theme, and global filters."""
    st.sidebar.title("🚖 Ride Analytics")
    st.sidebar.markdown("---")

    page = st.sidebar.radio(
        "Navigation",
        [
            "Overview",
            "Driver Insights",
            "Fraud Detection",
            "Revenue Analysis",
            "Rapid Activity",
            "Data Tables",
            "Advanced Analytics",
        ],
        label_visibility="collapsed",
    )

    dark_mode = st.sidebar.toggle("🌙 Dark Mode", value=False)
    st.session_state["dark_mode"] = dark_mode

    st.sidebar.markdown("---")
    st.sidebar.subheader("🔍 Global Filters")

    driver_options = ["All"] + sorted(enriched["driver_id"].unique().tolist()) if not enriched.empty else ["All"]
    driver_filter = st.sidebar.selectbox("Driver ID", driver_options)

    status_options = ["All", "Normal", "Suspicious", "Rapid Activity"]
    status_filter = st.sidebar.selectbox("Ride Status", status_options)

    suspicious_only = st.sidebar.checkbox("Suspicious rides only", value=False)

    if not enriched.empty:
        min_date = enriched["ride_time"].min().date()
        max_date = enriched["ride_time"].max().date()
        date_range = st.sidebar.date_input(
            "Date range",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date,
        )
        fare_min = float(enriched["fare_amount"].min())
        fare_max = float(enriched["fare_amount"].max())
        fare_range = st.sidebar.slider(
            "Fare range (₹)",
            min_value=fare_min,
            max_value=max(fare_max, fare_min + 1),
            value=(fare_min, fare_max),
        )
    else:
        date_range = ()
        fare_range = (0.0, 10000.0)

    st.sidebar.markdown("---")
    if st.sidebar.button("🔄 Refresh Data", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

    return {
        "page": page,
        "dark_mode": dark_mode,
        "driver_id": driver_filter,
        "ride_status": status_filter,
        "suspicious_only": suspicious_only,
        "date_range": date_range,
        "fare_range": fare_range,
    }


def render_realtime_alerts(kpis: dict, suspicious_df: pd.DataFrame) -> None:
    """Optional real-time style fraud alerts."""
    if kpis["suspicious_count"] > 0:
        st.markdown(
            f'<div class="alert-box alert-fraud">🚨 {kpis["suspicious_count"]} suspicious '
            f"ride(s) detected — review fraud insights immediately.</div>",
            unsafe_allow_html=True,
        )
    if kpis["rapid_activity_cases"] > 0:
        st.markdown(
            f'<div class="alert-box alert-rapid">⚡ {kpis["rapid_activity_cases"]} rapid activity '
            f"case(s) flagged in the last processing run.</div>",
            unsafe_allow_html=True,
        )
    elif not suspicious_df.empty:
        latest = suspicious_df.iloc[-1]
        st.markdown(
            f'<div class="alert-box alert-fraud">Latest flag: {latest.get("ride_id", "N/A")} '
            f'({latest.get("fraud_flag", "")})</div>',
            unsafe_allow_html=True,
        )


def page_overview(data, kpis, enriched_filtered) -> None:
    components.section_header("Executive Overview", "📊")
    components.render_kpi_row(kpis)
    render_realtime_alerts(kpis, data.suspicious_report)

    col1, col2 = st.columns(2)
    with col1:
        st.plotly_chart(
            charts.bar_suspicious_vs_normal(analytics.suspicious_vs_normal_counts(enriched_filtered)),
            use_container_width=True,
        )
    with col2:
        st.plotly_chart(
            charts.pie_fraud_distribution(analytics.fraud_category_distribution(data.suspicious_report)),
            use_container_width=True,
        )


def page_driver_insights(data, enriched_filtered) -> None:
    components.section_header("Driver Search & Profile", "🚖")

    search_col1, search_col2 = st.columns([2, 1])
    drivers = data.driver_master.copy()
    driver_labels = {
        row.driver_id: f"{row.driver_id} — {row.driver_name}"
        for row in drivers.itertuples()
    }

    with search_col1:
        selected_label = st.selectbox(
            "Search / Select Driver",
            options=list(driver_labels.values()),
            index=0,
        )
    selected_id = selected_label.split(" — ")[0] if " — " in selected_label else selected_label

    with search_col2:
        text_search = st.text_input("Or type Driver ID", value=selected_id)

    driver_id = text_search.strip().upper() if text_search else selected_id
    profile = analytics.get_driver_profile(data, driver_id)

    if profile is None:
        st.warning(f"No record found for driver **{driver_id}**. Please check the Driver ID.")
        return

    st.success(f"Showing profile for **{profile['driver_name']}** ({profile['driver_id']})")
    components.render_driver_profile(profile)

    driver_rides = enriched_filtered[enriched_filtered["driver_id"] == driver_id]
    if not driver_rides.empty:
        st.dataframe(driver_rides, use_container_width=True, hide_index=True)
    else:
        st.info("No rides match current filters for this driver.")


def page_fraud_detection(data, enriched_filtered) -> None:
    components.section_header("Fraud Detection Insights", "🚨")

    c1, c2 = st.columns(2)
    with c1:
        st.plotly_chart(
            charts.bar_suspicious_vs_normal(analytics.suspicious_vs_normal_counts(enriched_filtered)),
            use_container_width=True,
        )
    with c2:
        st.plotly_chart(
            charts.pie_fraud_distribution(analytics.fraud_category_distribution(data.suspicious_report)),
            use_container_width=True,
        )

    top = analytics.top_suspicious_drivers(data.suspicious_report)
    if not top.empty:
        st.plotly_chart(charts.bar_top_suspicious_drivers(top), use_container_width=True)
        st.markdown("**High-risk drivers** (most flagged rides):")
        st.dataframe(top, use_container_width=True, hide_index=True)


def page_revenue_analysis(data, enriched_filtered) -> None:
    components.section_header("Revenue Analysis", "💰")

    perf = data.performance_df
    c1, c2 = st.columns(2)
    with c1:
        if not perf.empty:
            st.plotly_chart(charts.bar_revenue_per_driver(perf), use_container_width=True)
    with c2:
        st.plotly_chart(
            charts.line_revenue_trend(analytics.revenue_trend(enriched_filtered)),
            use_container_width=True,
        )

    st.subheader("Top Earning Drivers")
    if not perf.empty:
        st.dataframe(
            perf.sort_values("total_revenue", ascending=False).head(5),
            use_container_width=True,
            hide_index=True,
        )

    high_fare = analytics.high_fare_drivers(enriched_filtered, SUSPICIOUS_FARE_THRESHOLD)
    st.subheader(f"Drivers with Fares Above ₹{SUSPICIOUS_FARE_THRESHOLD:,.0f}")
    if high_fare.empty:
        st.info("No unusually high fare rides in the current filter set.")
    else:
        st.dataframe(high_fare, use_container_width=True, hide_index=True)


def page_rapid_activity(data, enriched_filtered) -> None:
    components.section_header("Rapid Activity Monitoring", "⚡")
    st.caption(
        "Flags drivers with **more than 2 rides within 5 minutes** (3+ rides in a sliding window)."
    )

    timeline = analytics.build_rapid_activity_timeline(enriched_filtered)
    rapid_drivers = analytics.rapid_activity_by_driver(enriched_filtered)

    c1, c2 = st.columns(2)
    with c1:
        st.plotly_chart(charts.timeline_rapid_activity(timeline), use_container_width=True)
    with c2:
        if not rapid_drivers.empty:
            st.plotly_chart(charts.bar_rapid_by_driver(rapid_drivers), use_container_width=True)
        else:
            st.info("No rapid activity patterns detected in filtered data.")

    if not timeline.empty:
        st.dataframe(timeline, use_container_width=True, hide_index=True)


def page_data_tables(data, enriched_filtered, filters) -> None:
    components.section_header("Data Tables", "📋")

    table_search = st.text_input("🔎 Search tables", placeholder="Search ride ID, driver, location...")
    table_driver = st.selectbox(
        "Filter suspicious report by driver",
        ["All"] + sorted(data.suspicious_report["driver_id"].unique().tolist())
        if not data.suspicious_report.empty
        else ["All"],
        key="suspicious_driver_filter",
    )

    tab1, tab2, tab3 = st.tabs(["Suspicious Rides", "Driver Performance", "All Valid Rides"])

    suspicious_filtered = filter_suspicious_table(
        data.suspicious_report, table_search, table_driver
    )

    with tab1:
        st.dataframe(suspicious_filtered, use_container_width=True, hide_index=True)
        st.download_button(
            "📥 Download Suspicious Rides (CSV)",
            suspicious_filtered.to_csv(index=False),
            file_name="suspicious_rides_filtered.csv",
            mime="text/csv",
        )

    with tab2:
        perf = data.performance_df
        if table_search and not perf.empty:
            perf = perf[
                perf.astype(str)
                .apply(lambda r: r.str.contains(table_search, case=False, na=False).any(), axis=1)
            ]
        st.dataframe(perf, use_container_width=True, hide_index=True)
        st.download_button(
            "📥 Download Performance Summary (JSON)",
            json.dumps(data.performance_summary, indent=2),
            file_name="driver_performance_summary.json",
            mime="application/json",
        )

    with tab3:
        st.dataframe(enriched_filtered, use_container_width=True, hide_index=True)
        st.download_button(
            "📥 Download Valid Rides (CSV)",
            enriched_filtered.to_csv(index=False),
            file_name="valid_rides_filtered.csv",
            mime="text/csv",
        )


def page_advanced(data, enriched_filtered) -> None:
    components.section_header("Advanced Analytics", "📈")

    perf = data.performance_df
    c1, c2 = st.columns(2)

    with c1:
        st.subheader("🏆 Top Performing Drivers")
        if not perf.empty:
            leaderboard = perf.sort_values(
                ["total_revenue", "total_completed_rides"], ascending=False
            ).head(5)
            st.dataframe(leaderboard, use_container_width=True, hide_index=True)

    with c2:
        st.subheader("🚨 Most Suspicious Drivers")
        top = analytics.top_suspicious_drivers(data.suspicious_report)
        if not top.empty:
            st.dataframe(top, use_container_width=True, hide_index=True)

    c3, c4 = st.columns(2)
    with c3:
        if not perf.empty:
            st.plotly_chart(charts.revenue_distribution(perf), use_container_width=True)
    with c4:
        st.plotly_chart(
            charts.line_ride_frequency(analytics.ride_frequency_trend(enriched_filtered)),
            use_container_width=True,
        )

    st.plotly_chart(
        charts.line_fraud_trend(analytics.fraud_trend_over_time(data.suspicious_report)),
        use_container_width=True,
    )
    st.plotly_chart(
        charts.fraud_heatmap(analytics.build_fraud_heatmap_data(enriched_filtered)),
        use_container_width=True,
    )


def main() -> None:
    data = get_data()
    enriched = data.enriched_valid_rides
    kpis = analytics.compute_kpis(data)

    filters = render_sidebar(data, enriched)
    components.apply_theme_css(filters["dark_mode"])

    enriched_filtered = filter_enriched_rides(enriched, filters)

    st.title("Ride Booking Fraud Detection & Driver Performance")
    st.caption(
        f"Last loaded: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} · "
        "Monitoring suspicious rides and driver analytics"
    )

    page = filters["page"]
    if page == "Overview":
        page_overview(data, kpis, enriched_filtered)
    elif page == "Driver Insights":
        page_driver_insights(data, enriched_filtered)
    elif page == "Fraud Detection":
        page_fraud_detection(data, enriched_filtered)
    elif page == "Revenue Analysis":
        page_revenue_analysis(data, enriched_filtered)
    elif page == "Rapid Activity":
        page_rapid_activity(data, enriched_filtered)
    elif page == "Data Tables":
        page_data_tables(data, enriched_filtered, filters)
    elif page == "Advanced Analytics":
        page_advanced(data, enriched_filtered)

    st.sidebar.markdown("---")
    st.sidebar.caption("Data: suspicious_rides_report.csv · driver_performance_summary.json")


if __name__ == "__main__":
    main()
