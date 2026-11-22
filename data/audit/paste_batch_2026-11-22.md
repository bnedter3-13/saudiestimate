# Processed v2 diagnostic batch: 2026-11-22

Results only. Selected processed v2 Parquet files named 2020-Q1 through 2026-Q2. No Parquet file named 2026-Q3 was opened.

## Item 0: Input inventory and provenance

| Parquet file / header field / metric | Source quarter label or value | Rows |
| --- | --- | --- |
| moj_sales_2020_q1.parquet | 2020-Q1 | 80635 |
| moj_sales_2020_q2.parquet | 2020-Q2 | 49618 |
| moj_sales_2020_q3.parquet | 2020-Q3 | 64317 |
| moj_sales_2020_q4.parquet | 2020-Q4 | 82244 |
| moj_sales_2021_q1.parquet | 2021-Q1 | 92963 |
| moj_sales_2021_q2.parquet | 2021-Q2 | 66672 |
| moj_sales_2021_q3.parquet | 2021-Q3 | 55911 |
| moj_sales_2021_q4.parquet | 2021-Q4 | 66339 |
| moj_sales_2022_q1.parquet | 2022-Q1 | 71252 |
| moj_sales_2022_q2.parquet | 2022-Q2 | 53016 |
| moj_sales_2022_q3.parquet | 2022-Q3 | 45976 |
| moj_sales_2022_q4.parquet | 2022-Q4 | 43512 |
| moj_sales_2023_q1.parquet | 2023-Q1 | 44091 |
| moj_sales_2023_q2.parquet | 2023-Q2 | 38811 |
| moj_sales_2023_q3.parquet | 2023-Q3 | 48545 |
| moj_sales_2023_q4.parquet | 2023-Q4 | 52342 |
| moj_sales_2024_q1.parquet | 2024-Q1 | 59099 |
| moj_sales_2024_q2.parquet | 2024-Q2 | 48272 |
| moj_sales_2024_q3.parquet | 2024-Q3 | 69021 |
| moj_sales_2024_q4.parquet | 2024-Q4 | 72939 |
| moj_sales_2025_q1.parquet | 2025-Q1 | 65729 |
| moj_sales_2025_q2.parquet | 2025-Q2 | 42518 |
| moj_sales_2025_q3.parquet | 2025-Q3 | 48820 |
| moj_sales_2025_q4.parquet | 2025-Q4 | 44490 |
| moj_sales_2026_q1.parquet | 2026-Q1 | 32587 |
| moj_sales_2026_q2.parquet | 2026-Q2 | 34664 |
| TOTAL IN SELECTED FILES (2020-Q1 TO 2026-Q2 BY FILENAME) |  | 1474383 |
| DIFFERENCE FROM 1,474,383 |  | 0 |
| Python | 3.11.7 |  |
| pandas | 3.1.0 |  |
| Distinct quarters present (from filenames) | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q1, 2023-Q2, 2023-Q3, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 |  |
| 2025-Q2 present / rows | yes / 42518 |  |
| 2026-Q3 rows | UNAVAILABLE: quarter column absent; quarter-column-only rule prohibits another row field |  |
| 2026-Q3 named Parquet files | 0 |  |
| Normalized district column | district_key |  |
| Unknown district marker | flag_district_unknown; district_key in UNKNOWN_DISTRICT_KEYS = {"اخري", "اخرى"} |  |
| Eligible mechanism | is_training_eligible = training_exclusion_reasons == ""; reasons combine out_of_scope_class and these training-exclusion FLAGS: flag_blank_row, flag_malformed_row, flag_missing_value, flag_invalid_date, flag_date_outside_period, flag_invalid_hijri_date, flag_invalid_price, flag_invalid_area, flag_invalid_property_count, flag_unknown_class, flag_duplicate_reference, flag_multi_property, flag_bulk_cluster, flag_price_at_floor, flag_price_extreme, flag_area_tiny, flag_area_huge, flag_ppm_low, flag_ppm_high |  |
| Quarter assignment | source file name via file_period(name); no processed quarter column; transaction_date parsed separately |  |

## Item 1: Date bounds

| Quarter | Rows | NaT | Min date | Max date | Out of quarter | Ingest format |
| --- | --- | --- | --- | --- | --- | --- |
| 2020-Q1 | 80635 | 1 | 2020-01-01 | 2020-03-31 | 0 | %Y/%m/%d |
| 2020-Q2 | 49618 | 0 | 2020-04-01 | 2020-06-30 | 0 | %Y/%m/%d |
| 2020-Q3 | 64317 | 1 | 2020-07-01 | 2020-09-30 | 0 | %Y/%m/%d |
| 2020-Q4 | 82244 | 1 | 2020-10-01 | 2020-12-31 | 0 | %Y/%m/%d |
| 2021-Q1 | 92963 | 0 | 2021-01-01 | 2021-03-31 | 0 | %Y/%m/%d |
| 2021-Q2 | 66672 | 1 | 2021-04-01 | 2021-06-30 | 0 | %Y/%m/%d |
| 2021-Q3 | 55911 | 0 | 2021-07-01 | 2021-09-30 | 0 | %Y/%m/%d |
| 2021-Q4 | 66339 | 1 | 2021-10-01 | 2021-12-31 | 0 | %Y/%m/%d |
| 2022-Q1 | 71252 | 1 | 2022-01-01 | 2022-03-31 | 0 | %Y/%m/%d |
| 2022-Q2 | 53016 | 0 | 2022-04-01 | 2022-06-30 | 0 | %Y/%m/%d |
| 2022-Q3 | 45976 | 0 | 2022-07-01 | 2022-09-30 | 0 | %Y/%m/%d |
| 2022-Q4 | 43512 | 1 | 2022-10-01 | 2022-12-31 | 0 | %Y/%m/%d |
| 2023-Q1 | 44091 | 0 | 2023-01-01 | 2023-03-31 | 0 | %m/%d/%Y |
| 2023-Q2 | 38811 | 0 | 2023-04-01 | 2023-06-30 | 0 | %Y/%m/%d |
| 2023-Q3 | 48545 | 0 | 2023-07-01 | 2023-09-30 | 0 | %Y/%m/%d |
| 2023-Q4 | 52342 | 1 | 2023-10-01 | 2023-12-31 | 0 | %Y/%m/%d |
| 2024-Q1 | 59099 | 0 | 2024-01-01 | 2024-03-31 | 0 | %Y/%m/%d |
| 2024-Q2 | 48272 | 1 | 2024-04-01 | 2024-06-30 | 0 | %Y/%m/%d |
| 2024-Q3 | 69021 | 1 | 2024-07-01 | 2024-09-30 | 0 | %Y/%m/%d |
| 2024-Q4 | 72939 | 1 | 2024-10-01 | 2024-12-31 | 0 | %Y/%m/%d |
| 2025-Q1 | 65729 | 1 | 2025-01-01 | 2025-03-31 | 0 | %Y/%m/%d |
| 2025-Q2 | 42518 | 0 | 2025-04-01 | 2025-06-30 | 0 | %Y/%m/%d |
| 2025-Q3 | 48820 | 0 | 2025-07-01 | 2025-09-30 | 0 | %Y/%m/%d |
| 2025-Q4 | 44490 | 0 | 2025-10-01 | 2025-12-31 | 0 | %Y/%m/%d |
| 2026-Q1 | 32587 | 1 | 2026-01-01 | 2026-03-31 | 0 | %Y/%m/%d |
| 2026-Q2 | 34664 | 0 | 2026-04-01 | 2026-06-30 | 0 | %Y/%m/%d |

Code: `date_format = "%m/%d/%Y" if period == "2023-Q1" else "%Y/%m/%d"`

## Item 2: Cross-quarter reference_id recurrence

| Type | reference_id or count | Quarter | price_sar | area_m2 |
| --- | --- | --- | --- | --- |
| Values in >1 quarter, including empty/null keys | 1 |  |  |  |
| Nonempty reference IDs in >1 quarter | 0 |  |  |  |
| Empty-string keys in >1 quarter | 1 |  |  |  |
| Null keys in >1 quarter | 0 |  |  |  |
| Example | <EMPTY STRING> | 2020-Q1 | NaN | NaN |
| Example | <EMPTY STRING> | 2020-Q3 | NaN | NaN |
| Example | <EMPTY STRING> | 2020-Q4 | NaN | NaN |
| Example | <EMPTY STRING> | 2021-Q2 | NaN | NaN |
| Example | <EMPTY STRING> | 2021-Q4 | NaN | NaN |
| Example | <EMPTY STRING> | 2022-Q1 | NaN | NaN |
| Example | <EMPTY STRING> | 2022-Q4 | NaN | NaN |
| Example | <EMPTY STRING> | 2023-Q4 | NaN | NaN |
| Example | <EMPTY STRING> | 2024-Q2 | NaN | NaN |
| Example | <EMPTY STRING> | 2024-Q3 | NaN | NaN |

## Item 3: 2023-Q3 exact price 120900

| Measure | Key | Count |
| --- | --- | --- |
| Total matching rows |  | 2427 |
| City column | city_key | normalized |
| Top city | الرياض | 2427 |
| Top district | الوسام | 1631 |
| Top district | السحاب | 796 |
| Top area_key | 300 | 2417 |
| Top area_key | 299 | 2 |
| Top area_key | 409 | 1 |
| Top area_key | 428 | 1 |
| Top area_key | 432 | 1 |
| Total clusters (all non-empty groups after specified row exclusions) |  | 11 |
| Clusters fired (>=10 in inclusive 14-day window) |  | 2 |
| Rows excluded, union |  | 0 |
| Rows excluded, unknown district |  | 0 |
| Rows excluded, NaN area |  | 0 |
| Rows excluded, NaT date |  | 0 |
| Null key rows among included |  | 0 |

Date-dependent item. No training-eligibility filter applied. Quarter 2023-Q3 has zero NaT and zero out-of-quarter dates in Item 1.

## Item 4: 2023-Q1 exact price 10000 by city

| City key (normalized) | 10k rows | 10k share | Md ppm all | Md ppm excl 10k | Md ppm eligible | Md ppm eligible excl 10k |
| --- | --- | --- | --- | --- | --- | --- |
| شقراء | 172 | 0.123475 | 60.000000 | 70.000000 | 68.217893 | 70.000000 |
| عفيف | 152 | 0.466258 | 33.333333 | 63.746032 | 33.333333 | 63.492063 |
| رنيه | 127 | 0.635000 | 27.204468 | 200.000000 | 25.284450 | 165.750000 |
| بريده | 63 | 0.034370 | 390.909091 | 402.154032 | 400.277629 | 419.998627 |
| بقعاء | 63 | 0.160714 | 45.766860 | 51.428571 | 50.666667 | 56.089394 |
| نجران | 63 | 0.113718 | 132.262216 | 142.857143 | 131.680947 | 140.428951 |
| يدمه | 58 | 0.580000 | 12.500000 | 29.519331 | 26.666667 | 30.303030 |
| عرعر | 53 | 0.092657 | 95.238095 | 102.431729 | 85.411548 | 97.402597 |
| تثليت | 43 | 0.184549 | 33.333333 | 41.666667 | 33.333333 | 40.000000 |
| حائل | 36 | 0.030508 | 175.940189 | 192.401961 | 197.973266 | 200.000000 |

Null city-key rows: 0. ppm recomputed as price_sar / area_m2 with zero area set to NaN.

## Item 5: 2023-Q1 plan and parcel combinations

Key: (city_ar, plan_ar, parcel_ar); all three values as stored in processed data; no normalization; dropna=False.

| Measure | Count |
| --- | --- |
| Distinct combinations | 36160 |
| Combinations with count >1 | 3776 |
| Rows inside repeated combinations | 11707 |
| duplicated(keep=first) rows | 7931 |
| Null-key rows | 0 |

## Item 6: Quarterly median price per m2

| Quarter | Cut | Rows | Median ppm |
| --- | --- | --- | --- |
| 2020-Q1 | all | 80635 | 381.196547 |
| 2020-Q1 | eligible | 70127 | 383.333333 |
| 2020-Q1 | eligible excluding 10k | 69656 | 387.940360 |
| 2020-Q2 | all | 49618 | 570.870256 |
| 2020-Q2 | eligible | 41732 | 599.980283 |
| 2020-Q2 | eligible excluding 10k | 41379 | 604.524181 |
| 2020-Q3 | all | 64317 | 300.000000 |
| 2020-Q3 | eligible | 54048 | 318.658333 |
| 2020-Q3 | eligible excluding 10k | 53278 | 326.320451 |
| 2020-Q4 | all | 82244 | 350.000000 |
| 2020-Q4 | eligible | 67086 | 377.777778 |
| 2020-Q4 | eligible excluding 10k | 65200 | 400.000000 |
| 2021-Q1 | all | 92963 | 386.847195 |
| 2021-Q1 | eligible | 75450 | 420.720487 |
| 2021-Q1 | eligible excluding 10k | 73692 | 444.444444 |
| 2021-Q2 | all | 66672 | 428.627951 |
| 2021-Q2 | eligible | 51799 | 472.222222 |
| 2021-Q2 | eligible excluding 10k | 50390 | 500.000000 |
| 2021-Q3 | all | 55911 | 500.000000 |
| 2021-Q3 | eligible | 43273 | 555.555556 |
| 2021-Q3 | eligible excluding 10k | 42379 | 586.080586 |
| 2021-Q4 | all | 66339 | 566.376831 |
| 2021-Q4 | eligible | 52833 | 625.000000 |
| 2021-Q4 | eligible excluding 10k | 51990 | 646.723167 |
| 2022-Q1 | all | 71252 | 690.476190 |
| 2022-Q1 | eligible | 58364 | 714.285714 |
| 2022-Q1 | eligible excluding 10k | 57688 | 726.190476 |
| 2022-Q2 | all | 53016 | 700.000000 |
| 2022-Q2 | eligible | 42818 | 730.333333 |
| 2022-Q2 | eligible excluding 10k | 42200 | 750.000000 |
| 2022-Q3 | all | 45976 | 665.105994 |
| 2022-Q3 | eligible | 36449 | 745.968899 |
| 2022-Q3 | eligible excluding 10k | 35752 | 767.813333 |
| 2022-Q4 | all | 43512 | 750.000000 |
| 2022-Q4 | eligible | 35045 | 806.451613 |
| 2022-Q4 | eligible excluding 10k | 34336 | 856.875143 |
| 2023-Q1 | all | 44091 | 720.351310 |
| 2023-Q1 | eligible | 30714 | 561.790741 |
| 2023-Q1 | eligible excluding 10k | 29624 | 600.489070 |
| 2023-Q2 | all | 38811 | 867.321494 |
| 2023-Q2 | eligible | 31635 | 925.925926 |
| 2023-Q2 | eligible excluding 10k | 30932 | 986.791389 |
| 2023-Q3 | all | 48545 | 761.780506 |
| 2023-Q3 | eligible | 38039 | 954.773869 |
| 2023-Q3 | eligible excluding 10k | 37315 | 1000.000000 |
| 2023-Q4 | all | 52342 | 936.819172 |
| 2023-Q4 | eligible | 41878 | 1020.000000 |
| 2023-Q4 | eligible excluding 10k | 41213 | 1048.387097 |
| 2024-Q1 | all | 59099 | 1004.273504 |
| 2024-Q1 | eligible | 48303 | 1111.111111 |
| 2024-Q1 | eligible excluding 10k | 47732 | 1142.857143 |
| 2024-Q2 | all | 48272 | 1152.000000 |
| 2024-Q2 | eligible | 40541 | 1215.530000 |
| 2024-Q2 | eligible excluding 10k | 40007 | 1250.000000 |
| 2024-Q3 | all | 69021 | 1000.000000 |
| 2024-Q3 | eligible | 58392 | 1075.018813 |
| 2024-Q3 | eligible excluding 10k | 57474 | 1111.111111 |
| 2024-Q4 | all | 72939 | 1118.363639 |
| 2024-Q4 | eligible | 63053 | 1128.842832 |
| 2024-Q4 | eligible excluding 10k | 61996 | 1175.099621 |
| 2025-Q1 | all | 65729 | 1072.535514 |
| 2025-Q1 | eligible | 55795 | 1133.333333 |
| 2025-Q1 | eligible excluding 10k | 54973 | 1166.666667 |
| 2025-Q2 | all | 42518 | 1000.073418 |
| 2025-Q2 | eligible | 37130 | 1049.323953 |
| 2025-Q2 | eligible excluding 10k | 36446 | 1095.094565 |
| 2025-Q3 | all | 48820 | 982.009584 |
| 2025-Q3 | eligible | 41587 | 1039.610939 |
| 2025-Q3 | eligible excluding 10k | 40644 | 1096.010519 |
| 2025-Q4 | all | 44490 | 1128.306305 |
| 2025-Q4 | eligible | 38973 | 1181.650000 |
| 2025-Q4 | eligible excluding 10k | 37972 | 1249.906226 |
| 2026-Q1 | all | 32587 | 928.069425 |
| 2026-Q1 | eligible | 28492 | 1000.000000 |
| 2026-Q1 | eligible excluding 10k | 27797 | 1056.218737 |
| 2026-Q2 | all | 34664 | 863.636364 |
| 2026-Q2 | eligible | 30509 | 948.930297 |
| 2026-Q2 | eligible excluding 10k | 29700 | 1000.000000 |

ppm recomputed as price_sar / area_m2 with zero area set to NaN.

## Item 7: Source and processed schema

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

Processed pandas df.columns / df.dtypes; each schema variant read as a full DataFrame from the named representative quarter:

| Schema variant | Quarters with this schema | df.columns entry | df.dtypes entry |
| --- | --- | --- | --- |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | source_file | str |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | source_line | int64 |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | reference_id | str |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | region_ar | str |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | city_ar | str |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | city_district_ar | str |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | district_ar | str |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | region_key | str |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | city_key | str |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | district_key | str |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | transaction_date | datetime64[us] |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | hijri_date | str |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | property_class_ar | str |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | property_class | str |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | property_count | Int64 |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | price_sar | float64 |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | area_m2 | float64 |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | price_per_m2 | float64 |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | repeat_group_size | int64 |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | flag_blank_row | bool |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | flag_malformed_row | bool |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | flag_missing_value | bool |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | flag_invalid_date | bool |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | flag_date_outside_period | bool |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | flag_invalid_hijri_date | bool |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | flag_invalid_price | bool |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | flag_invalid_area | bool |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | flag_invalid_property_count | bool |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | flag_unknown_class | bool |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | flag_duplicate_reference | bool |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | flag_multi_property | bool |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | flag_bulk_cluster | bool |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | flag_price_at_floor | bool |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | flag_price_extreme | bool |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | flag_area_tiny | bool |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | flag_area_huge | bool |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | flag_ppm_low | bool |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | flag_ppm_high | bool |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | flag_repeated_row | bool |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | flag_district_unknown | bool |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | flag_district_city_mismatch | bool |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | training_exclusion_reasons | str |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | is_training_eligible | bool |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | evaluation_exclusion_reasons | str |
| 1 | 2020-Q1, 2020-Q2, 2020-Q3, 2020-Q4, 2021-Q1, 2021-Q2, 2021-Q3, 2021-Q4, 2022-Q1, 2022-Q2, 2022-Q3, 2022-Q4, 2023-Q4, 2024-Q1, 2024-Q2, 2024-Q3, 2024-Q4, 2025-Q1, 2025-Q2, 2025-Q3, 2025-Q4, 2026-Q1, 2026-Q2 | is_evaluation_eligible | bool |
| 2 | 2023-Q1 | source_file | str |
| 2 | 2023-Q1 | source_line | int64 |
| 2 | 2023-Q1 | reference_id | str |
| 2 | 2023-Q1 | source_district_ar | str |
| 2 | 2023-Q1 | plan_ar | str |
| 2 | 2023-Q1 | parcel_ar | str |
| 2 | 2023-Q1 | property_type_ar | str |
| 2 | 2023-Q1 | reported_price_per_m2_raw | str |
| 2 | 2023-Q1 | region_ar | str |
| 2 | 2023-Q1 | city_ar | str |
| 2 | 2023-Q1 | city_district_ar | str |
| 2 | 2023-Q1 | district_ar | str |
| 2 | 2023-Q1 | region_key | str |
| 2 | 2023-Q1 | city_key | str |
| 2 | 2023-Q1 | district_key | str |
| 2 | 2023-Q1 | transaction_date | datetime64[us] |
| 2 | 2023-Q1 | hijri_date | str |
| 2 | 2023-Q1 | property_class_ar | str |
| 2 | 2023-Q1 | property_class | str |
| 2 | 2023-Q1 | property_count | Int64 |
| 2 | 2023-Q1 | price_sar | float64 |
| 2 | 2023-Q1 | area_m2 | float64 |
| 2 | 2023-Q1 | price_per_m2 | float64 |
| 2 | 2023-Q1 | repeat_group_size | int64 |
| 2 | 2023-Q1 | flag_blank_row | bool |
| 2 | 2023-Q1 | flag_malformed_row | bool |
| 2 | 2023-Q1 | flag_missing_value | bool |
| 2 | 2023-Q1 | flag_invalid_date | bool |
| 2 | 2023-Q1 | flag_date_outside_period | bool |
| 2 | 2023-Q1 | flag_invalid_hijri_date | bool |
| 2 | 2023-Q1 | flag_invalid_price | bool |
| 2 | 2023-Q1 | flag_invalid_area | bool |
| 2 | 2023-Q1 | flag_invalid_property_count | bool |
| 2 | 2023-Q1 | flag_unknown_class | bool |
| 2 | 2023-Q1 | flag_duplicate_reference | bool |
| 2 | 2023-Q1 | flag_multi_property | bool |
| 2 | 2023-Q1 | flag_bulk_cluster | bool |
| 2 | 2023-Q1 | flag_price_at_floor | bool |
| 2 | 2023-Q1 | flag_price_extreme | bool |
| 2 | 2023-Q1 | flag_area_tiny | bool |
| 2 | 2023-Q1 | flag_area_huge | bool |
| 2 | 2023-Q1 | flag_ppm_low | bool |
| 2 | 2023-Q1 | flag_ppm_high | bool |
| 2 | 2023-Q1 | flag_repeated_row | bool |
| 2 | 2023-Q1 | flag_district_unknown | bool |
| 2 | 2023-Q1 | flag_district_city_mismatch | bool |
| 2 | 2023-Q1 | training_exclusion_reasons | str |
| 2 | 2023-Q1 | is_training_eligible | bool |
| 2 | 2023-Q1 | evaluation_exclusion_reasons | str |
| 2 | 2023-Q1 | is_evaluation_eligible | bool |
| 3 | 2023-Q2, 2023-Q3 | source_file | str |
| 3 | 2023-Q2, 2023-Q3 | source_line | int64 |
| 3 | 2023-Q2, 2023-Q3 | reference_id | str |
| 3 | 2023-Q2, 2023-Q3 | property_type_ar | str |
| 3 | 2023-Q2, 2023-Q3 | region_ar | str |
| 3 | 2023-Q2, 2023-Q3 | city_ar | str |
| 3 | 2023-Q2, 2023-Q3 | city_district_ar | str |
| 3 | 2023-Q2, 2023-Q3 | district_ar | str |
| 3 | 2023-Q2, 2023-Q3 | region_key | str |
| 3 | 2023-Q2, 2023-Q3 | city_key | str |
| 3 | 2023-Q2, 2023-Q3 | district_key | str |
| 3 | 2023-Q2, 2023-Q3 | transaction_date | datetime64[us] |
| 3 | 2023-Q2, 2023-Q3 | hijri_date | str |
| 3 | 2023-Q2, 2023-Q3 | property_class_ar | str |
| 3 | 2023-Q2, 2023-Q3 | property_class | str |
| 3 | 2023-Q2, 2023-Q3 | property_count | Int64 |
| 3 | 2023-Q2, 2023-Q3 | price_sar | float64 |
| 3 | 2023-Q2, 2023-Q3 | area_m2 | float64 |
| 3 | 2023-Q2, 2023-Q3 | price_per_m2 | float64 |
| 3 | 2023-Q2, 2023-Q3 | repeat_group_size | int64 |
| 3 | 2023-Q2, 2023-Q3 | flag_blank_row | bool |
| 3 | 2023-Q2, 2023-Q3 | flag_malformed_row | bool |
| 3 | 2023-Q2, 2023-Q3 | flag_missing_value | bool |
| 3 | 2023-Q2, 2023-Q3 | flag_invalid_date | bool |
| 3 | 2023-Q2, 2023-Q3 | flag_date_outside_period | bool |
| 3 | 2023-Q2, 2023-Q3 | flag_invalid_hijri_date | bool |
| 3 | 2023-Q2, 2023-Q3 | flag_invalid_price | bool |
| 3 | 2023-Q2, 2023-Q3 | flag_invalid_area | bool |
| 3 | 2023-Q2, 2023-Q3 | flag_invalid_property_count | bool |
| 3 | 2023-Q2, 2023-Q3 | flag_unknown_class | bool |
| 3 | 2023-Q2, 2023-Q3 | flag_duplicate_reference | bool |
| 3 | 2023-Q2, 2023-Q3 | flag_multi_property | bool |
| 3 | 2023-Q2, 2023-Q3 | flag_bulk_cluster | bool |
| 3 | 2023-Q2, 2023-Q3 | flag_price_at_floor | bool |
| 3 | 2023-Q2, 2023-Q3 | flag_price_extreme | bool |
| 3 | 2023-Q2, 2023-Q3 | flag_area_tiny | bool |
| 3 | 2023-Q2, 2023-Q3 | flag_area_huge | bool |
| 3 | 2023-Q2, 2023-Q3 | flag_ppm_low | bool |
| 3 | 2023-Q2, 2023-Q3 | flag_ppm_high | bool |
| 3 | 2023-Q2, 2023-Q3 | flag_repeated_row | bool |
| 3 | 2023-Q2, 2023-Q3 | flag_district_unknown | bool |
| 3 | 2023-Q2, 2023-Q3 | flag_district_city_mismatch | bool |
| 3 | 2023-Q2, 2023-Q3 | training_exclusion_reasons | str |
| 3 | 2023-Q2, 2023-Q3 | is_training_eligible | bool |
| 3 | 2023-Q2, 2023-Q3 | evaluation_exclusion_reasons | str |
| 3 | 2023-Q2, 2023-Q3 | is_evaluation_eligible | bool |

## Item 8: Coverage definition

```python
def error_metrics(actual: pd.Series, pred: pd.Series) -> dict:
    """Headline metrics (see HEADLINE_METRICS). Percentage error is the same for
    price per m² and price because both use the sale's own area."""
    ok = pred.notna() & actual.notna()
    pe = pred[ok] / actual[ok] - 1
    ape = pe.abs()
    tol = 1e-9  # so an error of exactly 20% counts as within 20% despite float rounding
    nan = float("nan")
    n = int(len(actual))
    return {
        "n": n,
        "n_predicted": int(ok.sum()),
        "coverage": float(ok.sum() / n) if n else nan,
        "mdape": float(ape.median()) if ok.any() else nan,
        "within_20pct": float((ape <= 0.20 + tol).mean()) if ok.any() else nan,
        "median_pct_error": float(pe.median()) if ok.any() else nan,
        "within_10pct": float((ape <= 0.10 + tol).mean()) if ok.any() else nan,  # secondary
    }
```

```python
"metrics": {m: {c: error_metrics(scored[m][c]["price_per_m2"], scored[m][c]["pred_ppm"]) for c in ("primary", "filtered")} for m in MODELS},
def _row(label: str, m: dict) -> str:
    return (f"| {label} | {m['n']:,} | {_p(m['coverage'])} | {_p(m['mdape'])} | {_p(m['within_20pct'])} | "
            f"{_s(m['median_pct_error'])} | {_p(m['within_10pct'])} |")
HEAD = ["| | Sales | Coverage | MdAPE | Within ±20% | Median signed error | Within ±10% |",
        "|---|---:|---:|---:|---:|---:|---:|"]
         "## Headline results", "", *ce.HEAD]
            L.append(ce._row(f"`{m}`{' **(frozen model)**' if m == SELECTED_MODEL else ' (comparator)'}, {c}", v[m][c]))
```

Report text:

| | Sales | Coverage | MdAPE | Within ±20% | Median signed error | Within ±10% |
| `area_hierarchical` **(frozen model)**, primary | 27,785 | 100.0% | 31.1% | 38.8% | +4.0% | 23.1% |

Definition: (b) share of rows with an estimate and a non-null actual; not interval coverage. The evaluated primary rows have non-null actual price per m2.

## Item 9: Multiple-property rows

| Quarter | Field exists | All rows | Null property_count | Rows >1 | Share >1 / all | Md ppm ==1 | Md ppm >1 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2020-Q1 | yes | 80635 | 1 | 805 | 0.009983 | 377.777778 | 1050.060003 |
| 2020-Q2 | yes | 49618 | 0 | 661 | 0.013322 | 561.666667 | 1089.743590 |
| 2020-Q3 | yes | 64317 | 1 | 615 | 0.009562 | 295.770482 | 1000.000000 |
| 2020-Q4 | yes | 82244 | 1 | 966 | 0.011746 | 344.827586 | 1200.000000 |
| 2021-Q1 | yes | 92963 | 0 | 1099 | 0.011822 | 378.787879 | 1200.000000 |
| 2021-Q2 | yes | 66672 | 1 | 881 | 0.013214 | 419.354839 | 1244.209133 |
| 2021-Q3 | yes | 55911 | 0 | 723 | 0.012931 | 500.000000 | 1109.848917 |
| 2021-Q4 | yes | 66339 | 1 | 904 | 0.013627 | 560.000000 | 1000.000000 |
| 2022-Q1 | yes | 71252 | 1 | 843 | 0.011831 | 680.272109 | 1600.000000 |
| 2022-Q2 | yes | 53016 | 0 | 657 | 0.012392 | 689.195709 | 1700.000000 |
| 2022-Q3 | yes | 45976 | 0 | 545 | 0.011854 | 650.887574 | 1714.285714 |
| 2022-Q4 | yes | 43512 | 1 | 532 | 0.012227 | 742.574257 | 1756.389900 |
| 2023-Q1 | yes | 44091 | 0 | 503 | 0.011408 | 708.165149 | 1717.418990 |
| 2023-Q2 | yes | 38811 | 0 | 340 | 0.008760 | 855.855856 | 2009.574562 |
| 2023-Q3 | yes | 48545 | 0 | 507 | 0.010444 | 750.000000 | 1600.000000 |
| 2023-Q4 | yes | 52342 | 1 | 536 | 0.010240 | 925.925926 | 1800.000000 |
| 2024-Q1 | yes | 59099 | 0 | 611 | 0.010339 | 1000.000000 | 1768.292683 |
| 2024-Q2 | yes | 48272 | 1 | 454 | 0.009405 | 1142.857143 | 2134.785887 |
| 2024-Q3 | yes | 69021 | 1 | 556 | 0.008056 | 1000.000000 | 2091.666667 |
| 2024-Q4 | yes | 72939 | 1 | 612 | 0.008391 | 1111.111111 | 1890.699526 |
| 2025-Q1 | yes | 65729 | 1 | 549 | 0.008352 | 1065.059948 | 2250.000127 |
| 2025-Q2 | yes | 42518 | 0 | 367 | 0.008632 | 1000.000000 | 1716.001716 |
| 2025-Q3 | yes | 48820 | 0 | 391 | 0.008009 | 979.996244 | 1600.000000 |
| 2025-Q4 | yes | 44490 | 0 | 310 | 0.006968 | 1122.136155 | 1902.380952 |
| 2026-Q1 | yes | 32587 | 1 | 206 | 0.006322 | 921.495687 | 1717.641317 |
| 2026-Q2 | yes | 34664 | 0 | 217 | 0.006260 | 857.612502 | 1399.977670 |

RAW_FIELDS includes `property_count_raw` (via SOURCE_COLUMNS); processed field is `property_count`. ppm recomputed as price_sar / area_m2 with zero area set to NaN.

## Unexpected

| Observation |
| --- |
| No quarter column exists in any selected processed v2 Parquet schema; a row-level 2026-Q3 count cannot be verified under the quarter-column-only seal rule. |
| Required load-time quarter != 2026-Q3 filter could not be applied because the quarter column is absent; period-specific filenames and source-file-based ingest were used to select 2020-Q1 through 2026-Q2. |
| data/audit/ is ignored by .gitignore (data/ rule); the report requires git add -f for its standalone commit. |
| 2020-Q1: NaT=1, out_of_bounds=0 |
| 2020-Q3: NaT=1, out_of_bounds=0 |
| 2020-Q4: NaT=1, out_of_bounds=0 |
| 2021-Q2: NaT=1, out_of_bounds=0 |
| 2021-Q4: NaT=1, out_of_bounds=0 |
| 2022-Q1: NaT=1, out_of_bounds=0 |
| 2022-Q4: NaT=1, out_of_bounds=0 |
| 2023-Q4: NaT=1, out_of_bounds=0 |
| 2024-Q2: NaT=1, out_of_bounds=0 |
| 2024-Q3: NaT=1, out_of_bounds=0 |
| 2024-Q4: NaT=1, out_of_bounds=0 |
| 2025-Q1: NaT=1, out_of_bounds=0 |
| 2026-Q1: NaT=1, out_of_bounds=0 |
| Empty-string reference_id appears in more than one quarter; this is not a nonempty transaction reference. |
