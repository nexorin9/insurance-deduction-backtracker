"""扣款记录数据模型"""
import csv
import json
from dataclasses import dataclass, field
from typing import List, Optional
from pathlib import Path


@dataclass
class DeductionRecord:
    """医保扣款记录"""
    patient_id: str
    visit_id: str
    deduction_id: str
    drg_code: str
    surgery_codes: List[str] = field(default_factory=list)
    diagnosis_codes: List[str] = field(default_factory=list)
    deduction_amount: float = 0.0
    deduction_reason: str = ""
    hospital_dept: str = ""

    @classmethod
    def from_dict(cls, data: dict) -> "DeductionRecord":
        """从字典加载"""
        return cls(
            patient_id=data.get("patient_id", ""),
            visit_id=data.get("visit_id", ""),
            deduction_id=data.get("deduction_id", ""),
            drg_code=data.get("drg_code", ""),
            surgery_codes=data.get("surgery_codes", []),
            diagnosis_codes=data.get("diagnosis_codes", []),
            deduction_amount=float(data.get("deduction_amount", 0.0)),
            deduction_reason=data.get("deduction_reason", ""),
            hospital_dept=data.get("hospital_dept", "")
        )

    @classmethod
    def from_csv(cls, filepath: str) -> List["DeductionRecord"]:
        """从 CSV 文件加载扣款记录"""
        records = []
        with open(filepath, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                # 解析列表字段
                surgery_codes = []
                if row.get("surgery_codes"):
                    surgery_codes = [s.strip() for s in row["surgery_codes"].split(";") if s.strip()]

                diagnosis_codes = []
                if row.get("diagnosis_codes"):
                    diagnosis_codes = [d.strip() for d in row["diagnosis_codes"].split(";") if d.strip()]

                record = cls(
                    patient_id=row.get("patient_id", ""),
                    visit_id=row.get("visit_id", ""),
                    deduction_id=row.get("deduction_id", ""),
                    drg_code=row.get("drg_code", ""),
                    surgery_codes=surgery_codes,
                    diagnosis_codes=diagnosis_codes,
                    deduction_amount=float(row.get("deduction_amount", 0.0)),
                    deduction_reason=row.get("deduction_reason", ""),
                    hospital_dept=row.get("hospital_dept", "")
                )
                records.append(record)
        return records

    @classmethod
    def from_json(cls, filepath: str) -> List["DeductionRecord"]:
        """从 JSON 文件加载扣款记录"""
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)

        if isinstance(data, list):
            return [cls.from_dict(item) for item in data]
        elif isinstance(data, dict) and "records" in data:
            return [cls.from_dict(item) for item in data["records"]]
        else:
            return [cls.from_dict(data)]

    def to_dict(self) -> dict:
        """转为字典"""
        return {
            "patient_id": self.patient_id,
            "visit_id": self.visit_id,
            "deduction_id": self.deduction_id,
            "drg_code": self.drg_code,
            "surgery_codes": self.surgery_codes,
            "diagnosis_codes": self.diagnosis_codes,
            "deduction_amount": self.deduction_amount,
            "deduction_reason": self.deduction_reason,
            "hospital_dept": self.hospital_dept
        }

    def to_csv(self, filepath: str):
        """导出为 CSV"""
        with open(filepath, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=[
                "patient_id", "visit_id", "deduction_id", "drg_code",
                "surgery_codes", "diagnosis_codes", "deduction_amount",
                "deduction_reason", "hospital_dept"
            ])
            writer.writeheader()
            row = self.to_dict()
            row["surgery_codes"] = ";".join(self.surgery_codes)
            row["diagnosis_codes"] = ";".join(self.diagnosis_codes)
            writer.writerow(row)