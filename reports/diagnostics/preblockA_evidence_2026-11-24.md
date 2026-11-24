# Pre-block A evidence (diagnostic only)

- Inputs: 26 processed v2 files, 2020-Q1 through 2026-Q2, selected by filename; no 2026-Q3 file opened.
- Quarter = source filename.
- Items 4 and 5 additionally read the 2023-Q3 and 2023-Q1 raw source files, respectively, to reconstruct the exact repeat key in memory; no source or processed file was changed.

## 1. Pre-registration proof

| Evidence | Value |
| --- | --- |
| Prompt file path | UNAVAILABLE: no prompt file used for q1_corrections_sim is identified or tracked in the repository; the prior criteria were supplied in chat. |
| Prompt file SHA-256 | UNAVAILABLE: no verifiable prompt file. |
| Prompt file git log (hash \| timestamp \| message) | UNAVAILABLE: no verifiable prompt file path. |
| Report git log (hash \| timestamp \| message) | 1eb2f651bbeb3af37bce0fec9df803d8ccee0ba6 \| 2026-11-24T15:59:20+03:00 \| Record 2023-Q1 correction scenario diagnostic |
| Which commit came first | UNAVAILABLE: prompt file was not committed or identified; order cannot be established |
| Committed report SHA-256 | 79b43875e4d5b7417f8ffec04aeed6f71f82cd04d18459574571ac6bf0ac855a |
| Working report SHA-256 | 79b43875e4d5b7417f8ffec04aeed6f71f82cd04d18459574571ac6bf0ac855a |
| Criteria block prompt-vs-report diff | UNAVAILABLE: original prompt file absent; no file-based diff can be computed |

## 2. Schema metadata for 26 quarters

Raw source headers are the period-specific schema mappings in `ingest_v2.py`; processed Parquet schemas were read as metadata only.

| Quarter | Raw source columns | extra_fields | Count | RAW_FIELDS-only repeat key identical by construction |
| --- | --- | --- | --- | --- |
| 2020-Q1 | المنطقة, المدينة, المدينة / الحي, الرقم المرجعي للصفقة, تاريخ الصفقة ميلادي, تاريخ الصفقة هجري, تصنيف العقار, عدد العقارات, السعر, المساحة | <none> | 0 | yes |
| 2020-Q2 | المنطقة, المدينة, المدينة / الحي, الرقم المرجعي للصفقة, تاريخ الصفقة ميلادي, تاريخ الصفقة هجري, تصنيف العقار, عدد العقارات, السعر, المساحة | <none> | 0 | yes |
| 2020-Q3 | المنطقة, المدينة, المدينة / الحي, الرقم المرجعي للصفقة, تاريخ الصفقة ميلادي, تاريخ الصفقة هجري, تصنيف العقار, عدد العقارات, السعر, المساحة | <none> | 0 | yes |
| 2020-Q4 | المنطقة, المدينة, المدينة / الحي, الرقم المرجعي للصفقة, تاريخ الصفقة ميلادي, تاريخ الصفقة هجري, تصنيف العقار, عدد العقارات, السعر, المساحة | <none> | 0 | yes |
| 2021-Q1 | المنطقة, المدينة, المدينة / الحي, الرقم المرجعي للصفقة, تاريخ الصفقة ميلادي, تاريخ الصفقة هجري, تصنيف العقار, عدد العقارات, السعر, المساحة | <none> | 0 | yes |
| 2021-Q2 | المنطقة, المدينة, المدينة / الحي, الرقم المرجعي للصفقة, تاريخ الصفقة ميلادي, تاريخ الصفقة هجري, تصنيف العقار, عدد العقارات, السعر, المساحة | <none> | 0 | yes |
| 2021-Q3 | المنطقة, المدينة, المدينة / الحي, الرقم المرجعي للصفقة, تاريخ الصفقة ميلادي, تاريخ الصفقة هجري, تصنيف العقار, عدد العقارات, السعر, المساحة | <none> | 0 | yes |
| 2021-Q4 | المنطقة, المدينة, المدينة / الحي, الرقم المرجعي للصفقة, تاريخ الصفقة ميلادي, تاريخ الصفقة هجري, تصنيف العقار, عدد العقارات, السعر, المساحة | <none> | 0 | yes |
| 2022-Q1 | المنطقة, المدينة, المدينة / الحي, الرقم المرجعي للصفقة, تاريخ الصفقة ميلادي, تاريخ الصفقة هجري, تصنيف العقار, عدد العقارات, السعر, المساحة | <none> | 0 | yes |
| 2022-Q2 | المنطقة, المدينة, المدينة / الحي, الرقم المرجعي للصفقة, تاريخ الصفقة ميلادي, تاريخ الصفقة هجري, تصنيف العقار, عدد العقارات, السعر, المساحة | <none> | 0 | yes |
| 2022-Q3 | المنطقة, المدينة, المدينة / الحي, الرقم المرجعي للصفقة, تاريخ الصفقة ميلادي, تاريخ الصفقة هجري, تصنيف العقار, عدد العقارات, السعر, المساحة | <none> | 0 | yes |
| 2022-Q4 | المنطقة, المدينة, المدينة / الحي, الرقم المرجعي للصفقة, تاريخ الصفقة ميلادي, تاريخ الصفقة هجري, تصنيف العقار, عدد العقارات, السعر, المساحة | <none> | 0 | yes |
| 2023-Q1 | رقم مرجعي, المنطقة, المدينة, الحي, المخطط, رقم القطعة, التاريخ, تصنيف العقار, نوع العقار, عدد العقارات, السعر بالريال السعودي, المساحة, سعر المتر المربع | source_district_raw, plan_raw, parcel_raw, property_type_raw, reported_price_per_m2_raw | 5 | no |
| 2023-Q2 | المنطقة, المدينة, المدينة / الحي, الرقم المرجعي للصفقة, تاريخ الصفقة ميلادي, تاريخ الصفقة هجري, تصنيف العقار, نوع العقار, عدد العقارات, السعر, المساحة | property_type_raw | 1 | no |
| 2023-Q3 | المنطقة, المدينة, المدينة / الحي, الرقم المرجعي للصفقة, تاريخ الصفقة ميلادي, تاريخ الصفقة هجري, تصنيف العقار, نوع العقار, عدد العقارات, السعر, المساحة | property_type_raw | 1 | no |
| 2023-Q4 | المنطقة, المدينة, المدينة / الحي, الرقم المرجعي للصفقة, تاريخ الصفقة ميلادي, تاريخ الصفقة هجري, تصنيف العقار, عدد العقارات, السعر, المساحة | <none> | 0 | yes |
| 2024-Q1 | المنطقة, المدينة, المدينة / الحي, الرقم المرجعي للصفقة, تاريخ الصفقة ميلادي, تاريخ الصفقة هجري, تصنيف العقار, عدد العقارات, السعر, المساحة | <none> | 0 | yes |
| 2024-Q2 | المنطقة, المدينة, المدينة / الحي, الرقم المرجعي للصفقة, تاريخ الصفقة ميلادي, تاريخ الصفقة هجري, تصنيف العقار, عدد العقارات, السعر, المساحة | <none> | 0 | yes |
| 2024-Q3 | المنطقة, المدينة, المدينة / الحي, الرقم المرجعي للصفقة, تاريخ الصفقة ميلادي, تاريخ الصفقة هجري, تصنيف العقار, عدد العقارات, السعر, المساحة | <none> | 0 | yes |
| 2024-Q4 | المنطقة, المدينة, المدينة / الحي, الرقم المرجعي للصفقة, تاريخ الصفقة ميلادي, تاريخ الصفقة هجري, تصنيف العقار, عدد العقارات, السعر, المساحة | <none> | 0 | yes |
| 2025-Q1 | المنطقة, المدينة, المدينة / الحي, الرقم المرجعي للصفقة, تاريخ الصفقة ميلادي, تاريخ الصفقة هجري, تصنيف العقار, عدد العقارات, السعر, المساحة | <none> | 0 | yes |
| 2025-Q2 | المنطقة, المدينة, المدينة / الحي, الرقم المرجعي للصفقة, تاريخ الصفقة ميلادي, تاريخ الصفقة هجري, تصنيف العقار, عدد العقارات, السعر, المساحة | <none> | 0 | yes |
| 2025-Q3 | المنطقة, المدينة, المدينة / الحي, الرقم المرجعي للصفقة, تاريخ الصفقة ميلادي, تاريخ الصفقة هجري, تصنيف العقار, عدد العقارات, السعر, المساحة | <none> | 0 | yes |
| 2025-Q4 | المنطقة, المدينة, المدينة / الحي, الرقم المرجعي للصفقة, تاريخ الصفقة ميلادي, تاريخ الصفقة هجري, تصنيف العقار, عدد العقارات, السعر, المساحة | <none> | 0 | yes |
| 2026-Q1 | المنطقة, المدينة, المدينة / الحي, الرقم المرجعي للصفقة, تاريخ الصفقة ميلادي, تاريخ الصفقة هجري, تصنيف العقار, عدد العقارات, السعر, المساحة | <none> | 0 | yes |
| 2026-Q2 | المنطقة, المدينة, المدينة / الحي, الرقم المرجعي للصفقة, تاريخ الصفقة ميلادي, تاريخ الصفقة هجري, تصنيف العقار, عدد العقارات, السعر, المساحة | <none> | 0 | yes |

## 3. Configuration and period-specific rules

`src/saudiestimate/config.py:21-21`

```python
KEPT_CLASSES = ["سكني", "تجاري", "زراعي"]
```

`src/saudiestimate/config.py:25-25`

```python
TRAINING_CLASSES = ["سكني"]
```

`src/saudiestimate/config.py:35-35`

```python
HOLDOUT_PERIODS = ["2025-Q2"]
```

`src/saudiestimate/ingest_v2.py:52-52`

```python
V2_RESERVED_HOLDOUTS = frozenset({"2026-Q3"})
```

`src/saudiestimate/ingest_v2.py:55-67`

```python
SOURCE_COLUMNS = {
    "المنطقة": "region_raw",
    "المدينة": "city_raw",
    "المدينة / الحي": "city_district_raw",
    "الرقم المرجعي للصفقة": "reference_id",
    "تاريخ الصفقة ميلادي": "date_raw",
    "تاريخ الصفقة هجري": "hijri_date_raw",
    "تصنيف العقار": "property_class_raw",
    "عدد العقارات": "property_count_raw",
    "السعر": "price_raw",
    "المساحة": "area_raw",
}
RAW_FIELDS = list(SOURCE_COLUMNS.values())
```

`src/saudiestimate/ingest_v2.py:72-97`

```python
Q1_2023_COLUMNS = {
    "رقم مرجعي": "reference_id",
    "المنطقة": "region_raw",
    "المدينة": "city_raw",
    "الحي": "source_district_raw",
    "المخطط": "plan_raw",
    "رقم القطعة": "parcel_raw",
    "التاريخ": "date_raw",
    "تصنيف العقار": "property_class_raw",
    "نوع العقار": "property_type_raw",
    "عدد العقارات": "property_count_raw",
    "السعر بالريال السعودي": "price_raw",
    "المساحة": "area_raw",
    "سعر المتر المربع": "reported_price_per_m2_raw",
}
Q2_Q3_2023_COLUMNS = {
    **dict(list(SOURCE_COLUMNS.items())[:7]),
    "نوع العقار": "property_type_raw",
    **dict(list(SOURCE_COLUMNS.items())[7:]),
}
SPECIAL_COLUMNS = {
    "2023-Q1": Q1_2023_COLUMNS,
    "2023-Q2": Q2_Q3_2023_COLUMNS,
    "2023-Q3": Q2_Q3_2023_COLUMNS,
}
EXTRA_OUTPUT_COLUMNS = {
```

`src/saudiestimate/ingest_v2.py:121-127`

```python
    price_floor: float = 5_000  # audited hard floor; rows at or below it are suspect
    price_extreme: float = 100_000_000
    area_tiny: float = 50
    area_huge: float = 1_000_000
    ppm_low: float = 10  # price per m²
    ppm_high: float = 50_000
    bulk_cluster_min_rows: int = 20  # identical-except-reference groups this big
```

`src/saudiestimate/ingest_v2.py:178-182`

```python
def check_not_holdout(period: str | None, allow_holdout: bool = False) -> None:
    if period and period.upper() in V2_RESERVED_HOLDOUTS:
        raise HoldoutError(
            f"{period} is reserved for the next model holdout; v2 ingestion is blocked until a new evaluation is frozen."
        )
```

`src/saudiestimate/ingest_v2.py:179-182`

```python
    if period and period.upper() in V2_RESERVED_HOLDOUTS:
        raise HoldoutError(
            f"{period} is reserved for the next model holdout; v2 ingestion is blocked until a new evaluation is frozen."
        )
```

`src/saudiestimate/ingest_v2.py:272-280`

```python
            if period == "2023-Q1":
                # Q1 has no Hijri column. Its district is a separate field of
                # the form "حي/<name>"; construct the common city/district
                # value while retaining the publisher's original field.
                district = re.sub(r"^حي\s*/\s*", "", source["source_district_raw"].strip())
                source["city_district_raw"] = (
                    f"{source['city_raw']}/{district}" if source["city_raw"].strip() and district else ""
                )
                source["hijri_date_raw"] = ""
```

`src/saudiestimate/ingest_v2.py:340-341`

```python
    date_format = "%m/%d/%Y" if period == "2023-Q1" else "%Y/%m/%d"
    out["transaction_date"] = pd.to_datetime(s["date_raw"], format=date_format, errors="coerce")
```

`src/saudiestimate/ingest_v2.py:362-362`

```python
    required = [c for c in RAW_FIELDS if period != "2023-Q1" or c != "hijri_date_raw"]
```

`src/saudiestimate/ingest_v2.py:374-377`

```python
    f["flag_invalid_hijri_date"] = (
        live & ~s["hijri_date_raw"].str.fullmatch(_HIJRI_RE)
        if period != "2023-Q1" else pd.Series(False, index=raw.index)
    )
```

`src/saudiestimate/ingest_v2.py:401-406`

```python
    f["flag_price_at_floor"] = live & price_ok & (price <= t.price_floor)
    f["flag_price_extreme"] = live & price_ok & (price >= t.price_extreme)
    f["flag_area_tiny"] = live & area_ok & (area < t.area_tiny)
    f["flag_area_huge"] = live & area_ok & (area >= t.area_huge)
    f["flag_ppm_low"] = live & ppm.notna() & (ppm < t.ppm_low)
    f["flag_ppm_high"] = live & ppm.notna() & (ppm > t.ppm_high)
```

`src/saudiestimate/ingest.py:76-82`

```python
    price_floor: float = 5_000  # audited hard floor; rows at or below it are suspect
    price_extreme: float = 100_000_000
    area_tiny: float = 50
    area_huge: float = 1_000_000
    ppm_low: float = 10  # price per m²
    ppm_high: float = 50_000
    bulk_cluster_min_rows: int = 20  # identical-except-reference groups this big
```

`src/saudiestimate/ingest.py:134-138`

```python
    if period and period.upper() in {p.upper() for p in HOLDOUT_PERIODS} and not allow_holdout:
        raise HoldoutError(
            f"{period} is reserved for the final evaluation (config.HOLDOUT_PERIODS). "
            "It may only be read by the frozen final-holdout run."
        )
```

`src/saudiestimate/area_freeze.py:22-24`

```python
TRAIN_PERIODS = ("2024-Q4", "2025-Q1", "2025-Q2")
NEXT_HOLDOUT = "2025-Q3"
Q2_SHA256 = "de0d53a171a05f4af6a15817df15b3239e1f5d337fedf44c80af76d2ff828b97"
```

`src/saudiestimate/area_freeze.py:56-56`

```python
        expected = Q2_SHA256 if period == "2025-Q2" else RAW_SHA256[raw.name]
```

`src/saudiestimate/chrono_experiment.py:38-41`

```python
DEV_PERIODS = ("2024-Q3", "2024-Q4", "2025-Q1", "2025-Q2", "2025-Q3", "2025-Q4", "2026-Q1")
VALIDATION_PERIOD = "2026-Q2"
ALLOWED_PERIODS = DEV_PERIODS + (VALIDATION_PERIOD,)
RESERVED_HOLDOUT = "2026-Q3"  # never read by this module
```

## 4. Scenario c in 2023-Q3

| Measure | Rows |
| --- | --- |
| Raw/processed aligned rows | 48545 |
| Baseline eligible mismatches vs stored | 0 |
| Current bulk_cluster rows | 2387 |
| Without-extra bulk_cluster rows | 2387 |
| Bulk flag changes | 0 |
| Eligible rows before | 38039 |
| Eligible rows after | 38039 |
| price_sar == 120900 rows | 2427 |
| price_sar == 120900, bulk before | 2387 |
| price_sar == 120900, bulk after | 2387 |

## 5. Newly flagged 2023-Q1 groups

Newly flagged rows: 110. Without-extra groups containing them: 4. Groups beyond top 15: 0. Group size includes all rows sharing the without-extra key; new rows is the subset newly flagged.

| Without-extra key (RAW_FIELDS except reference_id) | New rows | Group size | Distinct plan_ar | Distinct parcel_ar | Distinct property_type_ar | price_sar | area_m2 | Min date | Max date |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ('منطقة الرياض', 'الرياض', 'الرياض/الخير', '2/12/2023', '', 'سكني', '1', '350000', '375.0') | 41 | 41 | 1 | 41 | 1 | 350000.000000 | 375.000000 | 2023-02-12 | 2023-02-12 |
| ('منطقة الجوف', 'طبرجل', 'طبرجل/18/ 7/ 2/ 1438', '3/5/2023', '', 'سكني', '1', '270000', '600.0') | 25 | 25 | 1 | 24 | 1 | 270000.000000 | 600.000000 | 2023-03-05 | 2023-03-05 |
| ('منطقة الرياض', 'الرياض', 'الرياض/النرجس', '2/28/2023', '', 'سكني', '1', '1330560', '336.0') | 24 | 24 | 1 | 24 | 1 | 1330560.000000 | 336.000000 | 2023-02-28 | 2023-02-28 |
| ('منطقة الرياض', 'الرياض', 'الرياض/النرجس', '3/22/2023', '', 'سكني', '1', '1491840', '336.0') | 20 | 20 | 1 | 20 | 1 | 1491840.000000 | 336.000000 | 2023-03-22 | 2023-03-22 |

## 6. Price mass around 10,000

| Quarter | [5000] | (5000,8000) | [8000,10000) | [10000] | (10000,12000] | (12000,15000] | (15000,20000] |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2022-Q4 | 570 | 57 | 103 | 898 | 32 | 152 | 1086 |
| 2023-Q1 | 0 | 0 | 0 | 1408 | 31 | 261 | 1305 |
| 2023-Q2 | 491 | 36 | 102 | 857 | 25 | 107 | 985 |

## 7. Addendum

"Unexpected: 2023-Q1 min price_sar = 10,000; every other quarter has min 5,000 and 241-1,667 rows below 10,000."

Original report: `reports/diagnostics/q1_corrections_sim_2026-11-24.md`; committed SHA-256: `79b43875e4d5b7417f8ffec04aeed6f71f82cd04d18459574571ac6bf0ac855a`.

## Unexpected

| Observation |
| --- |
| None recorded |
