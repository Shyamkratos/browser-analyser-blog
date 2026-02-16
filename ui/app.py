"""
Simple UI: load scraped conferences from output/, filter and segregate, export.
No database - reads/writes JSON in output folder.
"""

import json
from pathlib import Path

import streamlit as st
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = PROJECT_ROOT / "output"
CONF_PATH = OUTPUT_DIR / "conferences.json"
SEGREGATED_DIR = OUTPUT_DIR / "segregated"
SEGREGATED_DIR.mkdir(parents=True, exist_ok=True)

st.set_page_config(page_title="Conference list", layout="wide")
st.title("Conference list – view & segregate")

if not CONF_PATH.exists():
    st.warning("No data yet. Run: `./run.sh scrape` to scrape conferences into `output/`.")
    st.stop()

with open(CONF_PATH, encoding="utf-8") as f:
    rows = json.load(f)

if not rows:
    st.info("`output/conferences.json` is empty. Run `./run.sh scrape` first.")
    st.stop()

for r in rows:
    r.setdefault("category", "")
    r.setdefault("location", "")
    r.setdefault("start_date", "")

# Sidebar filters
st.sidebar.header("Filters")
date_min = st.sidebar.text_input("Start date from (YYYY-MM-DD)", "")
date_max = st.sidebar.text_input("Start date to (YYYY-MM-DD)", "")
search = st.sidebar.text_input("Search name / URL", "")
category_contains = st.sidebar.text_input("Category contains", "")

def keep(r):
    if search:
        q = search.lower()
        if q not in (r.get("name") or "").lower() and q not in (r.get("url") or "").lower():
            return False
    if category_contains and category_contains.lower() not in (r.get("category") or "").lower():
        return False
    sd = r.get("start_date") or ""
    if date_min and sd < date_min:
        return False
    if date_max and sd > date_max:
        return False
    return True

filtered = [r for r in rows if keep(r)]
st.sidebar.caption("Showing **%d** of **%d** conferences" % (len(filtered), len(rows)))

# Segregate: assign one category to all filtered, or load existing categories
st.subheader("Segregate")
cats = ["Tech", "Research", "Industry", "Other", "Academic", "Business"]
existing = sorted(set(r.get("category") or "" for r in rows if (r.get("category") or "").strip()))
category_options = [c for c in cats if c not in existing] + existing

bulk_category = st.selectbox("Assign category to all filtered rows", options=[""] + category_options, key="bulk_cat")
if bulk_category and st.button("Apply category to filtered"):
    for r in filtered:
        r["category"] = bulk_category
    with open(CONF_PATH, "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=2, ensure_ascii=False)
    st.success("Category '%s' applied to %d rows. Data saved." % (bulk_category, len(filtered)))
    st.rerun()

if st.button("Save segregated files (by category)"):
    by_cat = {}
    for r in rows:
        c = (r.get("category") or "Uncategorized").strip() or "Uncategorized"
        by_cat.setdefault(c, []).append(r)
    for cat, list_r in by_cat.items():
        safe = "".join(x if x.isalnum() or x in " -_" else "_" for x in cat)[:50]
        path = SEGREGATED_DIR / ("%s.json" % safe)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(list_r, f, indent=2, ensure_ascii=False)
    st.success("Saved %d categories to folder: %s" % (len(by_cat), SEGREGATED_DIR))

# Table
df = pd.DataFrame(filtered)
if not df.empty:
    cols = [c for c in ["name", "start_date", "date_str", "category", "url"] if c in df.columns]
    st.dataframe(df[cols] if cols else df, use_container_width=True, height=400)
else:
    st.caption("No rows match the filters.")

# Download
st.download_button(
    "Download filtered as JSON",
    data=json.dumps(filtered, indent=2, ensure_ascii=False),
    file_name="conferences_filtered.json",
    mime="application/json",
)
