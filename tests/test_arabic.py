import pytest

from saudiestimate.arabic import district_key, normalize_arabic, split_city_district


@pytest.mark.parametrize(
    "a, b",
    [
        ("منطقة مكة المكرمة", "منطقة مكة المكرمه"),  # ة / ه
        ("أبها", "ابها"),  # hamza-on-alef variants
        ("إسكان", "اسكان"),
        ("آل", "ال"),
        ("حى الشلال", "حي الشلال"),  # ى / ي
        ("الرياض/ السحاب ", "الرياض/السحاب"),  # spaces around slash, trailing space
        ("الـرياض", "الرياض"),  # tatweel
        ("الرِّيَاض", "الرياض"),  # diacritics
        ("مخطط ٣٤", "مخطط 34"),  # Arabic-Indic digits
        ("  جده   الشمالية ", "جده الشمالية"),  # internal whitespace
    ],
)
def test_variants_share_a_key(a, b):
    assert normalize_arabic(a) == normalize_arabic(b)


def test_distinct_names_stay_distinct():
    assert normalize_arabic("الشرقية") != normalize_arabic("الغربية")
    assert normalize_arabic("مسؤول") != normalize_arabic("مسوول")  # ؤ deliberately kept


def test_none_and_empty():
    assert normalize_arabic(None) == ""
    assert normalize_arabic("   ") == ""


def test_district_key_drops_hay_prefix():
    assert district_key("حى الشلال") == district_key("الشلال") == "الشلال"
    assert district_key("حي") == "حي"  # never reduced to empty


def test_split_city_district():
    assert split_city_district("الطائف/ الشهداء الجنوبية ") == ("الطائف", "الشهداء الجنوبية")
    assert split_city_district("المدينة المنورة/ الخالدية منطقة اللابة") == (
        "المدينة المنورة",
        "الخالدية منطقة اللابة",
    )
    assert split_city_district("بلا مدينة") == ("", "بلا مدينة")
