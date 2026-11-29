import json
from pathlib import Path
from datetime import datetime

import pandas as pd
import streamlit as st


# Dashboard configuration
st.set_page_config(
    page_title="Mockbuster Security Monitoring",
    page_icon="🛡️",
    layout="wide"
)

LOG_DIR = Path(__file__).resolve().parents[1] / "backend" / "logs"


# Read existing audit logs without modifying them
def load_logs():
    records = []
    skipped = 0

    files = [
        LOG_DIR / "audit.jsonl",
        *LOG_DIR.glob("audit.jsonl.[0-9]*")
    ]

    for file in files:
        if not file.is_file():
            continue

        try:
            with file.open("r", encoding="utf-8") as log:
                for line in log:
                    if not line.strip():
                        continue

                    try:
                        record = json.loads(line)

                        if isinstance(record, dict):
                            records.append(record)
                        else:
                            skipped += 1

                    except json.JSONDecodeError:
                        skipped += 1

        except OSError:
            st.warning(f"Unable to read {file.name}")

    return pd.DataFrame(records), skipped


# Dashboard header
st.title("Mockbuster | Security Monitoring")
st.caption("Audit logging and security activity dashboard")

st.sidebar.header("Dashboard Controls")
st.sidebar.button("Refresh Dashboard")

df, skipped = load_logs()

if df.empty:
    st.warning("No audit records found.")
    st.stop()

if skipped:
    st.warning(f"{skipped} invalid log entries were skipped.")


# Normalize log fields
columns = [
    "timestamp", "event", "user", "role",
    "capability", "report", "reason",
    "outcome", "categories", "endpoint"
]

for column in columns:
    if column not in df.columns:
        df[column] = None

df["timestamp"] = pd.to_datetime(
    df["timestamp"],
    errors="coerce",
    utc=True
)

df["role"] = df["role"].fillna("Unknown")
df["user"] = df["user"].fillna("Unknown")
df["event"] = df["event"].fillna("Unknown")

df["report_name"] = df["capability"].fillna(df["report"])

df = df.sort_values("timestamp", ascending=False)


# Sidebar filters
roles = sorted(df["role"].unique().tolist())
events = sorted(df["event"].unique().tolist())

selected_roles = st.sidebar.multiselect(
    "Filter by Role",
    roles,
    default=roles
)

selected_events = st.sidebar.multiselect(
    "Filter by Event",
    events,
    default=events
)

df = df[
    df["role"].isin(selected_roles)
    & df["event"].isin(selected_events)
]

st.sidebar.caption(
    "Last refreshed: "
    + datetime.now().strftime("%H:%M:%S")
)

st.sidebar.caption("Local, read-only monitoring")


# Security metrics
successful = df["event"].isin([
    "report_success",
    "chat_report_success",
    "pagination_success"
]).sum()

denied = df["event"].isin([
    "report_denied",
    "chat_report_denied",
    "chat_denied"
]).sum()

suspicious = (
    df["event"] == "suspicious_activity"
).sum()

violations = df["event"].isin([
    "rate_limit_exceeded",
    "concurrency_limit_exceeded"
]).sum()


# Display metrics
c1, c2, c3, c4, c5 = st.columns(5)

c1.metric("Total Audit Events", len(df))
c2.metric("Successful Reports", int(successful))
c3.metric("Denied Operations", int(denied))
c4.metric("Suspicious Activity", int(suspicious))
c5.metric("Limit Violations", int(violations))

st.divider()


# Activity charts
left, right = st.columns(2)

with left:
    st.subheader("Audit Events by Type")

    event_counts = df["event"].value_counts()
    st.bar_chart(event_counts)

with right:
    st.subheader("Activity by Role")

    role_counts = df["role"].value_counts()
    st.bar_chart(role_counts)


# Activity over time
st.subheader("Audit Activity Over Time (UTC)")

timeline = (
    df.dropna(subset=["timestamp"])
    .set_index("timestamp")
    .resample("D")
    .size()
)

st.line_chart(timeline)


# Suspicious activity
st.divider()
st.subheader("Suspicious Activity")

threats = df[
    df["event"] == "suspicious_activity"
].copy()

if not threats.empty:
    categories = (
        threats["categories"]
        .explode()
        .dropna()
        .value_counts()
    )

    if not categories.empty:
        st.bar_chart(categories)

    st.dataframe(
        threats[
            ["timestamp", "user", "role", "categories"]
        ].head(50),
        width="stretch",
        hide_index=True
    )

else:
    st.info("No suspicious activity in the selected records.")


# Recent audit events
st.divider()
st.subheader("Recent Audit Events")

display_columns = [
    "timestamp",
    "event",
    "user",
    "role",
    "report_name",
    "reason",
    "outcome"
]

st.dataframe(
    df[display_columns].head(100),
    width="stretch",
    hide_index=True
)

st.caption(
    "Mockbuster AI | Read-only audit log monitoring"
)