"""单元测试：扣款记录数据模型"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.engine.deduction_record import DeductionRecord


def test_from_dict():
    """测试从字典加载"""
    data = {
        "patient_id": "P001",
        "visit_id": "V001",
        "deduction_id": "D001",
        "drg_code": "F11B",
        "surgery_codes": ["S01", "S02"],
        "diagnosis_codes": ["E11.9", "I10"],
        "deduction_amount": 1200.0,
        "deduction_reason": "DRG分组歧义",
        "hospital_dept": "心外科"
    }
    record = DeductionRecord.from_dict(data)
    assert record.patient_id == "P001"
    assert record.drg_code == "F11B"
    assert record.deduction_amount == 1200.0
    assert len(record.surgery_codes) == 2
    print("test_from_dict passed")


def test_to_dict():
    """测试转为字典"""
    record = DeductionRecord(
        patient_id="P001",
        visit_id="V001",
        deduction_id="D001",
        drg_code="F11B",
        surgery_codes=["S01", "S02"],
        diagnosis_codes=["E11.9"],
        deduction_amount=1200.0,
        deduction_reason="测试",
        hospital_dept="心外科"
    )
    d = record.to_dict()
    assert d["patient_id"] == "P001"
    assert d["surgery_codes"] == ["S01", "S02"]
    print("test_to_dict passed")


def test_csv_round_trip():
    """测试 CSV 读写往返"""
    record = DeductionRecord(
        patient_id="P001",
        visit_id="V001",
        deduction_id="D001",
        drg_code="F11B",
        surgery_codes=["S01", "S02"],
        diagnosis_codes=["E11.9", "I10"],
        deduction_amount=1200.0,
        deduction_reason="测试",
        hospital_dept="心外科"
    )

    test_file = "/tmp/test_deduction.csv"
    record.to_csv(test_file)

    records = DeductionRecord.from_csv(test_file)
    assert len(records) == 1
    assert records[0].patient_id == "P001"
    assert records[0].surgery_codes == ["S01", "S02"]
    assert records[0].diagnosis_codes == ["E11.9", "I10"]
    print("test_csv_round_trip passed")


if __name__ == "__main__":
    test_from_dict()
    test_to_dict()
    test_csv_round_trip()
    print("All deduction record tests passed!")