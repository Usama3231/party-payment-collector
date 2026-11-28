from __future__ import annotations

from urllib.parse import quote

import streamlit as st

from storage import StorageError, append_submission, csv_path, ensure_storage

ORGANIZER_EMAIL = "usakhan3231@gmail.com"

st.set_page_config(page_title="Party payment submission", page_icon=":material/receipt:")

if "form_nonce" not in st.session_state:
    st.session_state["form_nonce"] = 0

if "success_message" in st.session_state:
    st.success(st.session_state["success_message"], icon=":material/check_circle:")
    if "mail_subject" in st.session_state:
        subject = quote(st.session_state["mail_subject"])
        st.link_button(
            "Email payment screenshot",
            f"mailto:{ORGANIZER_EMAIL}?subject={subject}",
            icon=":material/mail:",
            width="stretch",
        )
        del st.session_state["mail_subject"]
    del st.session_state["success_message"]

st.title("Party payment submission")
st.write("Enter your details to confirm your payment for the welcome party.")
st.info(
    f"After submitting, email your payment screenshot to {ORGANIZER_EMAIL} "
    "with the subject: NAME – ROLL NUMBER – SEMESTER.",
    icon=":material/mail:",
)

try:
    ensure_storage()
except StorageError as exc:
    st.error(str(exc), icon=":material/error:")
    st.stop()

nonce = st.session_state.form_nonce

with st.form("payment_form", border=True):
    name = st.text_input(
        "Full name",
        key=f"name_{nonce}",
        placeholder="e.g. Iqbal Hussain",
        required=True,
    )
    roll_col, semester_col = st.columns([2, 1])
    roll_number = roll_col.text_input(
        "Roll number",
        key=f"roll_{nonce}",
        required=True,
    )
    semester = semester_col.selectbox(
        "Semester",
        ["1st", "2nd", "3rd", "4th", "5th", "6th", "7th", "8th"],
        index=2,
        key=f"semester_{nonce}",
    )
    amount = st.number_input(
        "Amount paid",
        min_value=1,
        step=1,
        value=2000,
        key=f"amount_{nonce}",
        required=True,
    )
    method = st.segmented_control(
        "Payment method",
        ["Cash", "Easypaisa"],
        default="Cash",
        required=True,
        key=f"method_{nonce}",
    )
    submitted = st.form_submit_button(
        "Submit details",
        type="primary",
        icon=":material/send:",
        width="stretch",
    )

if submitted:
    try:
        row, _ = append_submission(
            name=name or "",
            semester=semester or "",
            roll_number=roll_number or "",
            amount=float(amount or 0),
            method=method or "Cash",
        )
    except (StorageError, ValueError) as exc:
        st.error(str(exc), icon=":material/error:")
    else:
        st.session_state["success_message"] = (
            f"Thanks, {row['Name']}! Payment #{row['S.No']} is recorded "
            f"({row['Payment Method']} {row['Total Amount']}). "
            "Now email your screenshot using the button below."
        )
        st.session_state["mail_subject"] = (
            f"{row['Name']} - {row['Roll Number']} - {row['Semester']}"
        )
        st.session_state["form_nonce"] += 1
        st.rerun()

st.caption(f"Submissions go to {csv_path()}. Screenshots are sent by email.")
