from pathlib import Path

import pydicom
from app.dicom.extractor import extract_from_dataset, extract_from_file
from pydicom.data import get_testdata_file


def test_extracts_required_tags_from_real_dcm():
    path = Path(get_testdata_file("MR_small.dcm"))
    ds = pydicom.dcmread(str(path))
    meta = extract_from_dataset(ds, str(path))
    assert meta.modality
    assert meta.series_uid
    assert meta.study_uid

    file_meta = extract_from_file(path)
    assert file_meta.modality == meta.modality
