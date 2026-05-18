# Sample DICOM files

Bundled de-identified DICOM test images (from pydicom `data/test_files`: `MR_small.dcm`, `CT_small.dcm`, `MR_small_implicit.dcm`), committed for local ingest and QC demos.

| File | Purpose |
|------|---------|
| `clean_baseline.dcm` | Valid baseline MR submission |
| `missing_date.dcm` | QC R001 – missing StudyDate |
| `wrong_modality.dcm` | QC R002 – modality US (study allows MR, CT) |
| `missing_description.dcm` | QC R003 – empty SeriesDescription |
| `phi_present.dcm` | QC R007 – PatientName / Institution present |
| `duplicate_subject.dcm` | Same PatientID as baseline in batch |

License: pydicom test files are intended for redistribution; see pydicom `data/test_files/README.txt`.
