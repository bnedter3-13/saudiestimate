"""Small synthetic MOJ-style CSV fixtures (not real data)."""
import pytest

HEADER = "المنطقة,المدينة,المدينة / الحي,الرقم المرجعي للصفقة,تاريخ الصفقة ميلادي,تاريخ الصفقة هجري,تصنيف العقار,عدد العقارات,السعر,المساحة"

# Keyed by reference number so tests can look rows up by it
ROWS = [
    # 1001 clean single-property residential
    'منطقة الرياض,الرياض,الرياض/الزهراء,1001,2025/01/01,1446/07/01,سكني,1,"1,800,000",348.75',
    # 1002 trailing space in district, region spelled with ة (REGION_MAP variant), حى prefix
    'منطقة مكة المكرمة,مكة المكرمة,مكة المكرمة/ حى العزيزية ,1002,2025/01/02,1446/07/02,سكني,1,"523,335",360.00',
    # 1003 multi-property, comma-grouped area
    'منطقة الرياض,الرياض,الرياض/ السحاب,1003,2025/02/10,1446/08/11,سكني,2,"2,490,000","1,250.00"',
    # 1004 invalid price text
    "منطقة الرياض,الرياض,الرياض/الزهراء,1004,2025/02/11,1446/08/12,سكني,1,abc,300.00",
    # 1005 empty area
    'منطقة الرياض,الرياض,الرياض/الزهراء,1005,2025/02/12,1446/08/13,سكني,1,"500,000",',
    # 1006 badly grouped price, zero property count
    "منطقة الرياض,الرياض,الرياض/الزهراء,1006,2025/02/13,1446/08/14,سكني,0,\"1,2,3\",300.00",
    # 1007 + 1008 identical except reference number
    'منطقة القصيم,بريده,بريده/ التيسير,1007,2025/03/25,1446/09/25,سكني,1,"353,666",500.00',
    'منطقة القصيم,بريده,بريده/ التيسير,1008,2025/03/25,1446/09/25,سكني,1,"353,666",500.00',
    # 1009 commercial (out of training scope), district "Other"
    'منطقة الشرقية,الدمام,الدمام/أخرى,1009,2025/03/30,1446/10/01,تجاري,1,"2,000,000",800.00',
    # 1010 price at the audited 5,000 floor, date outside Q1, bad Hijri month
    "منطقة الرياض,عفيف,عفيف/ حى الشلال,1010,2025/04/01,1446/13/03,سكني,1,\"5,000\",300.00",
    # 1011 valid sale at the 5,000 price floor: out of training, in evaluation
    "منطقة الرياض,الرياض,الرياض/الزهراء,1011,2025/03/02,1446/09/02,سكني,1,\"5,000\",300.00",
    # trailing blank row, as in the real file
    ",,,,,,,,,",
]


def write_csv(path, rows, bom=True):
    text = "\r\n".join([HEADER, *rows]) + "\r\n"
    path.write_bytes((b"\xef\xbb\xbf" if bom else b"") + text.encode("utf-8"))
    return path


@pytest.fixture
def sample_csv(tmp_path):
    # File name carries the period used for the date-range check
    return write_csv(tmp_path / "MOJ-Sales-2025-Q1.csv", ROWS)
