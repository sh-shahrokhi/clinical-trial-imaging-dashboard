import pandas as pd
import streamlit as st
from api_client import (
    get_audit_events,
    get_qc_flags,
    get_site_summary,
    get_studies,
    get_subjects,
    get_visit_submissions,
    qc_flags_to_csv,
    upload_files,
)

st.set_page_config(page_title="Imaging Operations Dashboard", layout="wide")
st.title("Clinical Trial Imaging Operations Dashboard")

try:
    studies = get_studies()
except Exception as e:
    st.error(f"Cannot reach API. Start FastAPI first. ({e})")
    st.stop()

study_codes = ["All"] + [s["code"] for s in studies]
selected_study = st.sidebar.selectbox("Study", study_codes)
study_filter = None if selected_study == "All" else selected_study

tab_dashboard, tab_upload = st.tabs(["Dashboard", "Upload DICOMs"])

with tab_dashboard:
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Enrollment by Site")
        summary = get_site_summary(study_filter)
        if summary:
            df = pd.DataFrame(summary)
            st.bar_chart(df.set_index("site_code")["enrolled_subjects"])
        else:
            st.info("No site data.")

    with col2:
        st.subheader("Imaging Submissions by Visit")
        visits = get_visit_submissions()
        if visits:
            vdf = pd.DataFrame(visits)
            st.bar_chart(vdf.set_index("visit_name")["submission_count"])
        else:
            st.info("No submissions yet.")

    st.subheader("QC Pass / Fail Rate")
    summary = get_site_summary(study_filter)
    if summary:
        avg_pass = sum(s["qc_pass_rate"] for s in summary) / len(summary)
        total_flags = len(get_qc_flags())
        c1, c2, c3 = st.columns(3)
        c1.metric("Avg QC Pass Rate", f"{avg_pass:.1f}%")
        c2.metric("Open QC Flags", total_flags)
        c3.metric("Sites", len(summary))
        st.progress(min(avg_pass / 100.0, 1.0))
    else:
        st.info("No QC data.")

    col3, col4 = st.columns(2)

    with col3:
        st.subheader("Missing Scans (R006)")
        flags = get_qc_flags(rule_code="R006")
        if flags:
            st.dataframe(pd.DataFrame(flags), use_container_width=True)
        else:
            st.success("No missing baseline scans flagged.")

    with col4:
        st.subheader("Protocol Deviations (R005)")
        flags = get_qc_flags(rule_code="R005")
        if flags:
            st.dataframe(pd.DataFrame(flags), use_container_width=True)
        else:
            st.success("No visit window deviations.")

    st.subheader("Subject Roster")
    subjects = get_subjects(study=study_filter)
    if subjects:
        st.dataframe(pd.DataFrame(subjects), use_container_width=True)

    st.subheader("Download QC Report")
    all_flags = get_qc_flags()
    if all_flags:
        csv = qc_flags_to_csv(all_flags)
        st.download_button("Download CSV", csv, file_name="qc_report.csv", mime="text/csv")
    else:
        st.info("No QC flags to export.")

    st.subheader("Recent Activity (Audit Trail)")
    events = get_audit_events(limit=20)
    if events:
        edf = pd.DataFrame(events)[["created_at", "event_type", "actor", "message"]]
        st.dataframe(edf, use_container_width=True, hide_index=True)
    else:
        st.info("No audit events recorded yet.")

with tab_upload:
    st.subheader("Upload DICOM files for a visit")
    st.caption(
        "Files are saved server-side, ingested, de-id checked, and run through all QC rules. "
        "Result is recorded in the audit trail."
    )

    study_options = [s["code"] for s in studies] or ["STUDY01"]
    default_study = (
        study_filter if study_filter in study_options else study_options[0]
    )

    with st.form("upload_form", clear_on_submit=False):
        c1, c2 = st.columns(2)
        with c1:
            study_code = st.selectbox(
                "Study", study_options, index=study_options.index(default_study)
            )
            site_code = st.text_input("Site code", value="SITE001")
        with c2:
            subject_code = st.text_input("Subject code", value="SUB001")
            visit_name = st.text_input("Visit name", value="baseline")

        actor = st.text_input("Actor (recorded in audit trail)", value="ui_user")
        uploaded = st.file_uploader(
            "DICOM files (.dcm)",
            type=["dcm"],
            accept_multiple_files=True,
        )
        submit = st.form_submit_button("Upload and ingest")

    if submit:
        if not uploaded:
            st.warning("Select at least one .dcm file to upload.")
        else:
            with st.spinner(f"Uploading {len(uploaded)} file(s) and running QC..."):
                try:
                    result = upload_files(
                        uploaded,
                        study_code=study_code,
                        site_code=site_code,
                        subject_code=subject_code,
                        visit_name=visit_name,
                        actor=actor or "ui_user",
                    )
                except RuntimeError as e:
                    st.error(f"Upload failed: {e}")
                else:
                    st.success("Ingest complete.")
                    m1, m2, m3, m4 = st.columns(4)
                    m1.metric("Series ingested", result["series_ingested"])
                    m2.metric("Files processed", result["instances_processed"])
                    m3.metric("QC flags created", result["qc_flags_created"])
                    m4.metric("De-id failures", result["deid_failures"])
                    st.caption("Switch to the Dashboard tab to see updated metrics.")
