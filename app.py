import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Small-Ruminant Household Analytics", page_icon="🐑", layout="wide")
st.title("Small-Ruminant Household Analytics")
st.caption("Synthetic demonstration data | Agricultural household analytics portfolio")

uploaded = st.file_uploader("Upload the synthetic demonstration CSV", type=["csv"])
if uploaded is None:
    st.info("Upload synthetic_demo_household_data.csv to explore the dashboard.")
    st.stop()

df = pd.read_csv(uploaded, low_memory=False)
required = ["r1_credit", "w2_nofd", "w4_slphngry", "w6_nofd"]
missing = [c for c in required if c not in df.columns]
if missing:
    st.error("Missing expected columns: " + ", ".join(missing))
    st.stop()

for c in required:
    df[c] = df[c].astype("string").str.strip().str.title()

sheep_cols = [c for c in df.columns if c.startswith("g7_sheeptyp") and c.endswith("_totowned")]
goat_cols = [c for c in df.columns if c.startswith("g7_goattyp") and c.endswith("_totowned")]
for c in sheep_cols + goat_cols:
    df[c] = pd.to_numeric(df[c], errors="coerce")
df["Sheep owned"] = df[sheep_cols].sum(axis=1, min_count=1)
df["Goats owned"] = df[goat_cols].sum(axis=1, min_count=1)
df["Total small ruminants"] = df[["Sheep owned", "Goats owned"]].sum(axis=1, min_count=1)

st.warning("This is synthetic demonstration data. Do not present these figures as ICARDA research findings.")
c1, c2, c3, c4 = st.columns(4)
valid_credit = df["r1_credit"].isin(["Yes", "No"])
credit_yes = int((df.loc[valid_credit, "r1_credit"] == "Yes").sum())
credit_n = int(valid_credit.sum())
c1.metric("Demonstration households", f"{len(df):,}")
c2.metric("Credit access: Yes", f"{credit_yes:,}")
c3.metric("Mean sheep owned", f"{df['Sheep owned'].mean():.1f}")
c4.metric("Mean goats owned", f"{df['Goats owned'].mean():.1f}")

left, right = st.columns(2)
with left:
    st.subheader("Credit access responses")
    counts = df.loc[valid_credit, "r1_credit"].value_counts().reindex(["Yes", "No"], fill_value=0)
    chart_df = pd.DataFrame({"Response": counts.index.astype(str), "Households": counts.values.astype(int)})
    fig = px.bar(chart_df, x="Response", y="Households", text="Households")
    fig.update_yaxes(rangemode="tozero")
    fig.update_traces(textposition="outside", cliponaxis=False)
    st.plotly_chart(fig, use_container_width=True)

with right:
    st.subheader("Average small-ruminant ownership")
    livestock = pd.DataFrame({
        "Species": ["Sheep", "Goats"],
        "Average owned per household": [df["Sheep owned"].mean(), df["Goats owned"].mean()]
    })
    fig = px.bar(livestock, x="Species", y="Average owned per household", text_auto=".1f")
    fig.update_yaxes(rangemode="tozero")
    st.plotly_chart(fig, use_container_width=True)

st.subheader("Food-access survey questions")
food_map = {
    "No food of any kind in household": "w2_nofd",
    "Went to sleep hungry": "w4_slphngry",
    "Whole day and night without eating": "w6_nofd",
}
rows = []
for label, col in food_map.items():
    valid = df[col].isin(["Yes", "No"])
    denom = int(valid.sum())
    yes = int((df.loc[valid, col] == "Yes").sum())
    rows.append({"Survey question": label, "Yes": yes, "No": int((df.loc[valid, col] == "No").sum()),
                 "Valid responses": denom, "Yes (%)": round(100 * yes / denom, 1) if denom else None})
food = pd.DataFrame(rows)
st.dataframe(food, hide_index=True, use_container_width=True)
fig = px.bar(food, x="Survey question", y="Yes (%)", text="Yes (%)", range_y=[0, 100])
st.plotly_chart(fig, use_container_width=True)
st.caption("These are separate survey questions, not a validated composite food-insecurity score.")

st.subheader("Livestock ownership distribution")
measure = st.selectbox("Choose a measure", ["Total small ruminants", "Sheep owned", "Goats owned"])
fig = px.histogram(df, x=measure, nbins=20, labels={measure: "Animals owned", "count": "Households"})
st.plotly_chart(fig, use_container_width=True)
