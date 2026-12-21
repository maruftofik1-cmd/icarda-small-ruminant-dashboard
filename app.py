import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title="Small-Ruminant Household Analytics",
    page_icon="🐑",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown("""
<style>
.block-container {padding-top: 1.5rem; padding-bottom: 2rem; max-width: 1200px;}
[data-testid="stMetric"] {background: rgba(128,128,128,.08); padding: 14px; border-radius: 12px;}
[data-testid="stDataFrame"] {width: 100%;}
h1 {letter-spacing: -0.03em;}
</style>
""", unsafe_allow_html=True)

st.title("Small-Ruminant Household Analytics")
st.caption("Agricultural household indicators | Interactive portfolio demonstration")

uploaded = st.file_uploader("Upload synthetic demonstration data (CSV)", type=["csv"])
if uploaded is None:
    st.info("Upload `synthetic_demo_household_data.csv` to explore the dashboard.")
    st.stop()

try:
    df = pd.read_csv(uploaded, low_memory=False)
except Exception as exc:
    st.error(f"Could not read the CSV: {exc}")
    st.stop()

required = ["a10_district", "r1_credit", "w2_nofd", "w4_slphngry", "w6_nofd"]
missing = [c for c in required if c not in df.columns]
if missing:
    st.error("The uploaded file is missing required fields: " + ", ".join(missing))
    st.stop()

st.warning(
    "SYNTHETIC DEMONSTRATION DATA — all figures on this page are illustrative, "
    "not findings from ICARDA or actual household respondents."
)

df["District"] = df["a10_district"].astype("string").str.strip().str.title()
for col in ["r1_credit", "w2_nofd", "w4_slphngry", "w6_nofd"]:
    df[col] = df[col].astype("string").str.strip().str.title()

sheep_cols = [c for c in df.columns if c.startswith("g7_sheeptyp") and c.endswith("_totowned")]
goat_cols = [c for c in df.columns if c.startswith("g7_goattyp") and c.endswith("_totowned")]
for col in sheep_cols + goat_cols:
    df[col] = pd.to_numeric(df[col], errors="coerce")
df["Sheep owned"] = df[sheep_cols].sum(axis=1, min_count=1) if sheep_cols else pd.NA
df["Goats owned"] = df[goat_cols].sum(axis=1, min_count=1) if goat_cols else pd.NA
df["Total small ruminants"] = df[["Sheep owned", "Goats owned"]].sum(axis=1, min_count=1)

st.sidebar.header("Explore the data")
district_options = sorted(df["District"].dropna().unique().tolist())
selected = st.sidebar.multiselect("District", district_options, default=district_options)
view = df[df["District"].isin(selected)].copy()

credit_valid = view["r1_credit"].isin(["Yes", "No"])
credit_n = int(credit_valid.sum())
credit_yes = int((view.loc[credit_valid, "r1_credit"] == "Yes").sum())
credit_rate = credit_yes / credit_n * 100 if credit_n else 0

st.subheader("Executive overview")
m1, m2, m3, m4 = st.columns(4)
m1.metric("Household records", f"{len(view):,}")
m2.metric("Credit access — Yes", f"{credit_rate:.1f}%", help=f"{credit_yes} of {credit_n} valid responses")
m3.metric("Mean sheep owned", f"{view['Sheep owned'].mean():.1f}" if view["Sheep owned"].notna().any() else "N/A")
m4.metric("Mean goats owned", f"{view['Goats owned'].mean():.1f}" if view["Goats owned"].notna().any() else "N/A")

st.markdown("### Key observations")
food_fields = [
    ("No food of any kind in household", "w2_nofd"),
    ("Went to sleep hungry", "w4_slphngry"),
    ("Whole day and night without eating", "w6_nofd"),
]
observations = []
for label, col in food_fields:
    valid = view[col].isin(["Yes", "No"])
    denom = int(valid.sum())
    yes = int((view.loc[valid, col] == "Yes").sum())
    pct = yes / denom * 100 if denom else None
    observations.append({"Indicator": label, "Yes responses": yes, "Valid responses": denom,
                         "Yes (%)": round(pct, 1) if pct is not None else None})
food = pd.DataFrame(observations)
if not food.empty and food["Yes (%)"].notna().any():
    highest = food.dropna(subset=["Yes (%)"]).sort_values("Yes (%)", ascending=False).iloc[0]
    st.write(
        f"The highest 'Yes' share among the three displayed food-access questions is "
        f"**{highest['Yes (%)']:.1f}%** for **{highest['Indicator']}**. "
        "These are separate questions and should not be combined into a validated score without a documented method."
    )
else:
    st.write("There are no valid responses for the selected filters.")

st.divider()
st.subheader("Food-access indicators")
food_chart = food.dropna(subset=["Yes (%)"]).sort_values("Yes (%)", ascending=True)
if not food_chart.empty:
    fig = px.bar(
        food_chart, x="Yes (%)", y="Indicator", orientation="h",
        text="Yes (%)", range_x=[0, 100],
        labels={"Yes (%)": "Yes responses (%)", "Indicator": ""},
    )
    fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside", cliponaxis=False)
    fig.update_layout(height=330, margin=dict(l=10, r=35, t=15, b=15), yaxis=dict(automargin=True))
    st.plotly_chart(fig, use_container_width=True)
st.dataframe(food, hide_index=True, use_container_width=True)

left, right = st.columns(2)
with left:
    st.subheader("Credit access")
    credit_counts = view.loc[credit_valid, "r1_credit"].value_counts().reindex(["Yes", "No"], fill_value=0)
    credit_plot = pd.DataFrame({"Response": credit_counts.index, "Households": credit_counts.values})
    fig = px.bar(credit_plot, x="Response", y="Households", text="Households",
                 labels={"Response": "Response", "Households": "Households"})
    fig.update_yaxes(rangemode="tozero")
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_layout(height=300, margin=dict(l=10, r=20, t=20, b=10))
    st.plotly_chart(fig, use_container_width=True)

with right:
    st.subheader("Average livestock ownership")
    livestock = pd.DataFrame({
        "Species": ["Sheep", "Goats"],
        "Average animals per household": [view["Sheep owned"].mean(), view["Goats owned"].mean()],
    }).dropna()
    fig = px.bar(livestock, x="Species", y="Average animals per household", text_auto=".1f")
    fig.update_yaxes(rangemode="tozero")
    fig.update_layout(height=300, margin=dict(l=10, r=20, t=20, b=10))
    st.plotly_chart(fig, use_container_width=True)

st.divider()
st.subheader("District comparison")
district_rows = []
for district, group in view.groupby("District", dropna=True):
    valid = group["r1_credit"].isin(["Yes", "No"])
    denom = int(valid.sum())
    yes = int((group.loc[valid, "r1_credit"] == "Yes").sum())
    district_rows.append({
        "District": district,
        "Household records": len(group),
        "Credit access — Yes (%)": round(yes / denom * 100, 1) if denom else None,
        "Mean sheep": round(group["Sheep owned"].mean(), 1) if group["Sheep owned"].notna().any() else None,
        "Mean goats": round(group["Goats owned"].mean(), 1) if group["Goats owned"].notna().any() else None,
    })
district_table = pd.DataFrame(district_rows)
if not district_table.empty:
    st.dataframe(district_table, hide_index=True, use_container_width=True)
    chartable = district_table.dropna(subset=["Credit access — Yes (%)"])
    if not chartable.empty:
        fig = px.bar(chartable, x="District", y="Credit access — Yes (%)",
                     text="Credit access — Yes (%)", range_y=[0, 100])
        fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside", cliponaxis=False)
        fig.update_layout(height=330, margin=dict(l=10, r=20, t=20, b=10))
        st.plotly_chart(fig, use_container_width=True)

st.caption(
    "Method note: percentages use valid Yes/No responses only; missing and other response codes are excluded. "
    "Livestock totals sum the available species-category total-owned fields. "
    "All records in this portfolio demonstration are synthetic."
)
