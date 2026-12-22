"""Streamlit review and local records search."""

import hashlib
import io
import sqlite3

import streamlit as st

from digitiser.app import db
from digitiser.datagen.person import REQUEST_TYPES
from digitiser.datagen.template import FIELDS
from digitiser.pipeline import run_pipeline
from digitiser.pipeline.cleanup import PhotoError, read_photo
from digitiser.pipeline.extract import OcrError, crop
from digitiser.pipeline.normalise import clean
from digitiser.pipeline.validate import validate

LABELS = {
    "full_name": "Full name", "date_of_birth": "Date of birth", "nic": "NIC number",
    "address": "Address", "request_type": "Purpose of request", "date": "Request date",
}


def read_upload(photo):
    key = hashlib.sha256(photo).hexdigest()
    if st.session_state.get("photo_key") != key:
        with st.spinner("Aligning the page and reading the fields…"):
            original = read_photo(io.BytesIO(photo))
            fields, page = run_pipeline(original, return_page=True)
        st.session_state.photo_key = key
        st.session_state.reading = fields, page
    return key, *st.session_state.reading


def edit_field(key, field, reading, page, problems, edited):
    label = LABELS[field]
    confidence = reading["confidence"]
    if problems:
        badge = ":red-badge[Check]"
    elif edited:
        badge = ":green-badge[Edited]"
    elif reading["flagged"]:
        badge = ":orange-badge[Review]"
    else:
        badge = ""
    st.markdown(f"**{label}**  {badge}  :small[:gray[OCR {confidence:.0%}]]")
    st.image(crop(page, FIELDS[field]["box"], margin=5), width="stretch")
    if field == "request_type":
        st.selectbox(label, ["", *REQUEST_TYPES], key=key, label_visibility="collapsed",
                     format_func=lambda value: value.title() if value else "Select one purpose")
    else:
        st.text_input(label, key=key, label_visibility="collapsed")
    if problems:
        st.caption(":red[" + " ".join(problems) + "]")
    elif not edited and reading["flagged"]:
        reason = "The two readers disagree." if reading["swapped"] else "Low OCR confidence."
        st.caption(f":orange[{reason} Check against the photo.]")


def review():
    if "saved" in st.session_state:
        st.success(f"Record #{st.session_state.pop('saved')} saved. You can upload another form.")
    generation = st.session_state.setdefault("generation", 0)
    left, right = st.columns([1, 1], gap="large")
    with left:
        st.subheader("Form photo")
        upload = st.file_uploader("Upload a JPEG or PNG", type=["jpg", "jpeg", "png"],
                                  key=f"upload-{generation}", label_visibility="collapsed")
        if upload is None:
            st.session_state.pop("reading", None)
            st.session_state.pop("photo_key", None)
            right.subheader("Review details")
            right.info("Upload a photo to see the six fields here. Check each one before approval.")
            st.caption("Keep the whole page visible. Use the character certificate specimen.")
            return
        photo = upload.getvalue()
        try:
            key, fields, page = read_upload(photo)
        except (PhotoError, OcrError) as exc:
            st.error(str(exc))
            return
        original = st.toggle("Show original photo")
        st.image(photo if original else page, width="stretch")

    with right:
        st.subheader("Review details")
        st.caption("Check each field against the photo. Use DD/MM/YYYY for both dates.")
        keys = {f: f"{generation}-{key}-{f}" for f in fields}
        values = {f: clean(st.session_state.setdefault(keys[f], item["value"]))
                  for f, item in fields.items()}
        problems = validate(values)
        for pair in (("full_name",), ("nic", "date_of_birth"), ("address",), ("request_type", "date")):
            columns = st.columns(len(pair))
            for field, column in zip(pair, columns):
                with column:
                    edit_field(keys[field], field, fields[field], page, problems[field],
                               values[field] != fields[field]["value"])
        blocked = any(problems.values())
        override = False
        if blocked:
            # An override applies only to the exact edits that were reviewed.
            revision = hashlib.sha256(str(values).encode()).hexdigest()
            override = st.checkbox("I checked the paper. Save anyway with the errors recorded.",
                                   key=f"override-{generation}-{key}-{revision}")
        if st.button("Approve and save", type="primary", width="stretch",
                     disabled=blocked and not override):
            saved = db.save_record(values, fields, photo, override=override)
            st.session_state.saved = saved
            st.session_state.generation += 1
            st.session_state.pop("reading")
            st.session_state.pop("photo_key")
            st.rerun()


def search():
    term = st.text_input("Search records", placeholder="Enter a name or NIC number")
    records = db.search_records(term)
    if not records:
        st.info("No matching records." if term else "Approved records will appear here.")
        return
    st.download_button(f"Export results ({len(records)})", db.export_csv(records),
                       file_name="records.csv", mime="text/csv")
    st.dataframe([{k: row[k] for k in db.COLUMNS} for row in records],
                 hide_index=True, width="stretch")
    by_id = {row["id"]: row for row in records}
    selected = st.selectbox("View saved form", list(by_id), index=None,
                            format_func=lambda i: f"#{i} · {by_id[i]['full_name']} · {by_id[i]['nic']}")
    if selected is None:
        return
    row = by_id[selected]
    details, photo = st.columns(2)
    with details:
        if row["saved_with_problems"]:
            st.warning("Approved with a validation override.")
        for field, label in LABELS.items():
            st.caption(label)
            st.text(row["request_date" if field == "date" else field])
        st.caption(f"Saved {row['created_at']} UTC")
    path = db.storage() / row["image_path"]
    if path.is_file():
        photo.image(str(path), width="stretch")
    else:
        photo.warning("The saved photo is missing.")


def main():
    st.set_page_config(page_title="Form register", layout="wide")
    st.title("Character certificate register")
    st.caption("Grama Niladhari  /  English and Sinhala  /  Local storage")
    try:
        db.init_db()
        review_tab, records_tab = st.tabs(["Review form", "Saved records"])
        with review_tab:
            review()
        with records_tab:
            search()
    except (OSError, sqlite3.Error):
        st.error("Could not access local storage. Check the data folder permissions and available space.")


if __name__ == "__main__":
    main()
