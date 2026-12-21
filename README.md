# ICARDA Small-Ruminant Household Analytics

A Streamlit portfolio dashboard for exploring aggregated household baseline indicators.

## Run locally
1. Install Python 3.10 or later.
2. Open a terminal in this folder.
3. Run:
   ```bash
   pip install -r requirements.txt
   streamlit run app.py
   ```
4. Upload the authorized `Small_ruminant_baseline_data.csv` in the app.

## Privacy
Do not commit or publish the original raw dataset. It may contain names, phone numbers,
GPS coordinates, respondent identifiers, and confidential research information.
The app avoids displaying direct identifiers, but the original CSV should remain private.
Before public deployment, obtain authorization and create a reviewed, de-identified dataset.
