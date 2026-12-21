import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Small-Ruminant Household Analytics", page_icon="🐑", layout="wide")

st.title("Small-Ruminant Household Analytics")
st.caption("ICARDA small-ruminant household baseline | Exploratory portfolio dashboard")

st.info(
    "Upload the authorized CSV file to explore aggregated household indicators. "
    "This dashboard intentionally excludes names, phone numbers, respondent IDs, GPS coordinates, "
    "and other direct identifiers from displayed outputs."
)

uploaded = st.file_uploader("Upload the baseline CSV file", type=["csv"])

if uploaded is None:
    st.markdown("### Getting started")
    st.write("Upload `Small_ruminant_baseline_data.csv` to load the dashboard.")
    st.write("The dashboard calculates livestock totals from the survey's `g7_*_totowned` fields "
             "and uses the survey's credit and food-access questions.")
    st.stop()

try:
    df = pd.read_csv(uploaded, low_memory=False)
except Exception as exc:
    st.error(f"Could not read the CSV file: {exc}")
    st.stop()

required = ["r1_credit", "w2_nofd", "w4_slphngry", "w6_nofd"]
missing = [c for c in required if c not in df.columns]
if missing:
    st.error("This file is missing expected survey fields: " + ", ".join(missing))
    st.stop()

def clean_location(series, mapping):
    s = series.astype("string").str.strip().str.lower()
    return s.map(mapping).fillna(s.str.title()).fillna("Not recorded")

# Standardize only known spelling variants observed in the supplied file.
if "a8_zone" in df.columns:
    df["Zone"] = clean_location(df["a8_zone"], {
        "kaffa": "Kaffa", "kafa": "Kaffa", "keffa": "Kaffa",
        "kaff": "Kaffa", "koffa": "Kaffa", "kaffa zone": "Kaffa",
        "kafaa": "Kaffa", "kaafa": "Kaffa", "kaffaf": "Kaffa"
    })
else:
    df["Zone"] = "Not recorded"

if "a10_district" in df.columns:
    df["District"] = clean_location(df["a10_district"], {
        "adiyo": "Adiyo", "adyo": "Adiyo", "adio": "Adiyo"
    })
else:
    df["District"] = "Not recorded"

if "a7_kebele_new" in df.columns:
    df["Kebele"] = clean_location(df["a7_kebele_new"], {
        "boka": "Boka", "shuta": "Shuta"
    })
else:
    df["Kebele"] = "Not recorded"

# Livestock totals: sum recorded age/sex categories for each species.
sheep_cols = [c for c in df.columns if c.startswith("g7_sheeptyp") and c.endswith("_totowned")]
goat_cols = [c for c in df.columns if c.startswith("g7_goattyp") and c.endswith("_totowned")]

for c in sheep_cols + goat_cols:
    df[c] = pd.to_numeric(df[c], errors="coerce")

df["Sheep owned"] = df[sheep_cols].sum(axis=1, min_count=1) if sheep_cols else pd.NA
df["Goats owned"] = df[goat_cols].sum(axis=1, min_count=1) if goat_cols else pd.NA
df["Total small ruminants"] = df[["Sheep owned", "Goats owned"]].sum(axis=1, min_count=1)

# Keep explicit survey responses; do not reinterpret missing responses as "No".
for c in required:
    df[c] = df[c].astype("string").str.strip().str.title()

st.sidebar.header("Filters")
zones = sorted(df["Zone"].dropna().unique().tolist())
selected_zones = st.sidebar.multiselect("Zone", zones, default=zones)
districts = sorted(df.loc[df["Zone"].isin(selected_zones), "District"].dropna().unique().tolist())
selected_districts = st.sidebar.multiselect("District", districts, default=districts)
kebeles = sorted(df.loc[df["District"].isin(selected_districts), "Kebele"].dropna().unique().tolist())
selected_kebeles = st.sidebar.multiselect("Kebele", kebeles, default=kebeles)

filtered = df[
    df["Zone"].isin(selected_zones)
    & df["District"].isin(selected_districts)
    & df["Kebele"].isin(selected_kebeles)
].copy()

n = len(filtered)
credit_valid = filtered["r1_credit"].isin(["Yes", "No"])
credit_yes = (filtered.loc[credit_valid, "r1_credit"] == "Yes").sum()
credit_n = int(credit_valid.sum())
credit_pct = (credit_yes / credit_n * 100) if credit_n else 0

c1, c2, c3, c4 = st.columns(4)
c1.metric("Household records", f"{n:,}")
c2.metric("Reported credit access", f"{credit_pct:.1f}%", help=f"{credit_yes} Yes out of {credit_n} valid responses")
c3.metric("Mean sheep owned", f"{filtered['Sheep owned'].mean():.1f}" if filtered["Sheep owned"].notna().any() else "N/A")
c4.metric("Mean goats owned", f"{filtered['Goats owned'].mean():.1f}" if filtered["Goats owned"].notna().any() else "N/A")

st.divider()
left, right = st.columns(2)

with left:
    st.subheader("Credit access responses")
    credit_counts = filtered["r1_credit"].value_counts().reindex(["Yes", "No"]).dropna()
    if len(credit_counts):
        fig = px.bar(x=credit_counts.index, y=credit_counts.values, labels={"x": "Response", "y": "Households"})
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.warning("No valid credit responses in this filter.")

with right:
    st.subheader("Small-ruminant ownership")
    livestock = pd.DataFrame({
        "Species": ["Sheep", "Goats"],
        "Average owned per household": [filtered["Sheep owned"].mean(), filtered["Goats owned"].mean()]
    }).dropna()
    if not livestock.empty:
        fig = px.bar(livestock, x="Species", y="Average owned per household")
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.warning("No recorded livestock totals in this filter.")

st.divider()
st.subheader("Survey food-access indicators")
st.caption("These are individual survey questions, not a validated composite food-insecurity score.")
food_questions = {
    "No food of any kind in the household": "w2_nofd",
    "Went to sleep hungry": "w4_slphngry",
    "Went a whole day and night without eating": "w6_nofd",
}
food_rows = []
for label, col in food_questions.items():
    valid = filtered[col].isin(["Yes", "No"])
    yes = int((filtered.loc[valid, col] == "Yes").sum())
    denom = int(valid.sum())
    food_rows.append({"Survey indicator": label, "Yes": yes, "No": int((filtered.loc[valid, col] == "No").sum()),
                      "Valid responses": denom, "Yes (%)": (yes / denom * 100) if denom else None})
food_summary = pd.DataFrame(food_rows)
st.dataframe(food_summary, hide_index=True, use_container_width=True)

fig = px.bar(food_summary, x="Survey indicator", y="Yes (%)", range_y=[0, 100])
st.plotly_chart(fig, use_container_width=True)

st.divider()
st.subheader("Household-level livestock distribution")
livestock_col = st.selectbox("Select livestock measure", ["Total small ruminants", "Sheep owned", "Goats owned"])
plot_data = filtered[livestock_col].dropna()
if not plot_data.empty:
    fig = px.histogram(plot_data, nbins=20, labels={"value": "Animals owned", "count": "Households"})
    st.plotly_chart(fig, use_container_width=True)
    st.write(f"Median: {plot_data.median():.1f} | 75th percentile: {plot_data.quantile(.75):.1f} | "
             f"Households with recorded values: {len(plot_data):,}")
else:
    st.warning("No recorded values for this measure.")

st.divider()
st.subheader("Data quality notes")
quality = pd.DataFrame({
    "Field": ["Credit access", "No food in household", "Sleep hungry", "Whole day/night without eating",
              "Sheep total fields", "Goat total fields"],
    "Non-missing records": [
        int(filtered["r1_credit"].isin(["Yes", "No"]).sum()),
        int(filtered["w2_nofd"].isin(["Yes", "No"]).sum()),
        int(filtered["w4_slphngry"].isin(["Yes", "No"]).sum()),
        int(filtered["w6_nofd"].isin(["Yes", "No"]).sum()),
        len(sheep_cols), len(goat_cols)
    ]
})
st.dataframe(quality, hide_index=True, use_container_width=True)
st.caption("Interpretation caution: missing responses are excluded from denominators. Livestock totals are sums of the survey's recorded species-category fields. Confirm the questionnaire codebook before treating these as final research indicators.")
