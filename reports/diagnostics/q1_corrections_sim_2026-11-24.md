# 2023-Q1 correction scenarios: read-only diagnostic

## Pre-registered criteria (verbatim)

- C1 (legitimacy of correction a): median area_m2 of (شقة x agricultural) is within +/-30% of median area_m2 of (شقة x residential), 2023-Q1.
- C2 (eligible share): 2023-Q1 eligible share under scenario (abc) is within [78.5%, 83.5%].
- C3 (eligible median): 2023-Q1 median ppm (eligible) under scenario (abc) is within [725, 1019].

## Header

- Inputs: the 26 processed v2 files 2020-Q1 through 2026-Q2, selected by filename. No 2026-Q3 file opened.
- Additional read-only inputs for exact repeat-key reconstruction: raw source files for 2022-Q4, 2023-Q1, and 2023-Q2. These are aligned to the processed rows by source_line; no raw file for any other quarter was opened.
- Quarter = source filename. ppm = price_sar / area_m2, area_m2 == 0 -> NaN; medians skip NaN.
- "Eligible" = is_training_eligible recomputed in memory for each scenario using the existing FLAGS/COHORTS logic, changing only the scenario rule.

### Stored values used

`property_type_ar == "شقة"`; `property_class == "agricultural"`; `property_class == "residential"`; `property_type_ar == "أرض زراعية"`; `property_type_ar == "قطعة أرض"`. Exact observed values are checked in item 5.

### Pipeline definitions reused

`src/saudiestimate/ingest_v2.py:67-67`

```python
RAW_FIELDS = list(SOURCE_COLUMNS.values())
```

`src/saudiestimate/ingest_v2.py:127-127`

```python
    bulk_cluster_min_rows: int = 20  # identical-except-reference groups this big
```

`src/saudiestimate/ingest_v2.py:134-158`

```python
FLAGS: list[tuple[str, bool, bool, str]] = [
    ("flag_blank_row", True, True, "every field empty"),
    ("flag_malformed_row", True, True, "wrong number of fields"),
    ("flag_missing_value", True, True, "a required field is empty"),
    ("flag_invalid_date", True, True, "Gregorian date not parseable in the source quarter's format"),
    ("flag_date_outside_period", True, True, "date outside the quarter named in the file name"),
    ("flag_invalid_hijri_date", True, True, "Hijri date not a valid YYYY/MM/DD"),
    ("flag_invalid_price", True, True, "price missing, malformed or not positive"),
    ("flag_invalid_area", True, True, "area missing, malformed or not positive"),
    ("flag_invalid_property_count", True, True, "property count missing, malformed or < 1"),
    ("flag_unknown_class", True, True, "property class not in KEPT_CLASSES"),
    ("flag_duplicate_reference", True, True, "reference number appears more than once"),
    ("flag_multi_property", True, True, "more than one property; price/area meaning unverified"),
    ("flag_bulk_cluster", True, False, "in a large group of rows identical except reference"),
    ("flag_price_at_floor", True, False, "price at or below the audited 5,000 floor"),
    ("flag_price_extreme", True, False, "price at or above the extreme threshold"),
    ("flag_area_tiny", True, False, "area below the tiny threshold"),
    ("flag_area_huge", True, False, "area at or above the huge threshold"),
    ("flag_ppm_low", True, False, "price per m² below the low threshold"),
    ("flag_ppm_high", True, False, "price per m² above the high threshold"),
    ("flag_repeated_row", False, False, "identical to another row except reference (informational)"),
    ("flag_district_unknown", False, False, "district is 'أخرى' (Other); city still usable"),
    ("flag_district_city_mismatch", False, False, "city part of city/district differs from city"),
]
OUT_OF_SCOPE = "out_of_scope_class"
```

`src/saudiestimate/ingest_v2.py:259-260`

```python
    source_fields = list(columns.values())
    extra_fields = [name for name in source_fields if name not in RAW_FIELDS]
```

`src/saudiestimate/ingest_v2.py:391-398`

```python
    same_fields = [c for c in RAW_FIELDS if c != "reference_id"] + extra_fields
    repeat_values = pd.concat([pd.concat(s, axis=1), raw[extra_fields].apply(lambda col: col.str.strip())], axis=1)
    group_size = (
        repeat_values.groupby(same_fields, sort=False)["reference_id"].transform("size").where(live, 0)
    )
    out["repeat_group_size"] = group_size.astype("int64")
    f["flag_repeated_row"] = live & (group_size >= 2)
    f["flag_bulk_cluster"] = live & (group_size >= t.bulk_cluster_min_rows)
```

`src/saudiestimate/ingest_v2.py:417-423`

```python
    in_scope = s["property_class_raw"].isin(TRAINING_CLASSES)
    scope = np.where(live & ~in_scope, OUT_OF_SCOPE, "")
    for ok_col, reasons_col, idx in COHORTS.values():
        parts = [scope] + [np.where(out[fl[0]], fl[0].removeprefix("flag_"), "") for fl in FLAGS if fl[idx]]
        joined = [";".join(x for x in row if x) for row in zip(*parts)]
        out[reasons_col] = pd.Series(joined, index=raw.index, dtype="str")
        out[ok_col] = out[reasons_col] == ""
```

### Diagnostic reimplementation used in memory

```python
def load(q,cols=None):
    return pd.read_parquet(V2/f'moj_sales_{q[:4]}_q{q[-1]}.parquet',columns=cols)
def ppm(d): return d.price_sar/d.area_m2.replace(0,np.nan)
def eligible(d,scope_override=None,floor_override=None,bulk_override=None):
    # Reimplementation of ingest_v2.py eligibility block, using its imported FLAGS/COHORTS.
    live=~d.flag_blank_row.fillna(False).astype(bool)
    in_scope=d.property_class_ar.fillna('').str.strip().isin(iv.TRAINING_CLASSES)
    if scope_override is not None: in_scope=in_scope | scope_override
    scope=np.where(live & ~in_scope, iv.OUT_OF_SCOPE, '')
    ok_col,reasons_col,idx=iv.COHORTS['training']
    parts=[scope]
    for name,train_excludes,*_ in iv.FLAGS:
        if not train_excludes: continue
        values=d[name].fillna(False).astype(bool)
        if name=='flag_price_at_floor' and floor_override is not None: values=floor_override
        if name=='flag_bulk_cluster' and bulk_override is not None: values=bulk_override
        parts.append(np.where(values,name.removeprefix('flag_'),''))
    joined=[';'.join(x for x in row if x) for row in zip(*parts)]
    return pd.Series(joined,index=d.index,dtype='str').eq('')
def metrics(d,mask):
    return int(mask.sum()),float(mask.mean()),float(ppm(d)[mask].median())
```

## 0. Baseline guard

| Quarter | Rows | Baseline eligibility mismatches |
| --- | --- | --- |
| 2022-Q4 | 43512 | 0 |
| 2023-Q1 | 44091 | 0 |
| 2023-Q2 | 38811 | 0 |

## 1. Price floor check, all 26 quarters

| Quarter | Min price_sar excluding blank | price_sar < 10000 | price_sar <= 5000 | price_sar == 10000 |
| --- | --- | --- | --- | --- |
| 2020-Q1 | 5000.000000 | 308 | 131 | 600 |
| 2020-Q2 | 5000.000000 | 241 | 200 | 420 |
| 2020-Q3 | 5000.000000 | 666 | 420 | 991 |
| 2020-Q4 | 5000.000000 | 1593 | 1333 | 2348 |
| 2021-Q1 | 5000.000000 | 1667 | 1500 | 2273 |
| 2021-Q2 | 5000.000000 | 1617 | 1449 | 1851 |
| 2021-Q3 | 5000.000000 | 1498 | 1020 | 1233 |
| 2021-Q4 | 5000.000000 | 949 | 766 | 1153 |
| 2022-Q1 | 5000.000000 | 614 | 524 | 851 |
| 2022-Q2 | 5000.000000 | 673 | 522 | 805 |
| 2022-Q3 | 5000.000000 | 675 | 518 | 951 |
| 2022-Q4 | 5000.000000 | 730 | 570 | 898 |
| 2023-Q1 | 10000.000000 | 0 | 0 | 1408 |
| 2023-Q2 | 5000.000000 | 629 | 491 | 857 |
| 2023-Q3 | 5000.000000 | 824 | 673 | 888 |
| 2023-Q4 | 5000.000000 | 731 | 600 | 806 |
| 2024-Q1 | 5000.000000 | 743 | 595 | 697 |
| 2024-Q2 | 5000.000000 | 502 | 396 | 628 |
| 2024-Q3 | 5000.000000 | 655 | 575 | 1035 |
| 2024-Q4 | 5000.000000 | 766 | 689 | 1150 |
| 2025-Q1 | 5000.000000 | 661 | 618 | 887 |
| 2025-Q2 | 5000.000000 | 593 | 507 | 769 |
| 2025-Q3 | 5000.000000 | 685 | 617 | 1029 |
| 2025-Q4 | 5000.000000 | 594 | 534 | 1082 |
| 2026-Q1 | 5000.000000 | 599 | 536 | 769 |
| 2026-Q2 | 5000.000000 | 627 | 583 | 889 |

### Diagnostic repeat-key reconstruction and scenario selectors

```python
def raw_and_bulk(q):
    if q not in rawcache:
        d=focus[q]
        path=RAW/f'MOJ-Sales-{q}.csv'
        raw=iv.read_raw_rows(path)
        if len(raw)!=len(d) or not raw.source_line.reset_index(drop=True).eq(d.source_line.reset_index(drop=True)).all():
            raise ValueError(f'{q}: raw/processed row alignment failed')
        s={c:raw[c].str.strip() for c in iv.RAW_FIELDS}
        extra=[c for c in raw.columns if c in iv.EXTRA_OUTPUT_COLUMNS]
        live=~d.flag_blank_row.fillna(False).astype(bool)
        common=[c for c in iv.RAW_FIELDS if c!='reference_id']
        common_values=pd.concat(s,axis=1)
        size=common_values.groupby(common,sort=False)['reference_id'].transform('size').where(live,0).astype('int64')
        current_fields=common+extra
        all_values=pd.concat([common_values,raw[extra].apply(lambda col:col.str.strip())],axis=1)
        full_size=all_values.groupby(current_fields,sort=False)['reference_id'].transform('size').where(live,0).astype('int64')
        if not full_size.eq(d.repeat_group_size).all():
            raise ValueError(f'{q}: recomputed current repeat_group_size differs from stored on {int(full_size.ne(d.repeat_group_size).sum())} rows')
        t=iv.Thresholds()
        rawcache[q]=(raw,extra,size,full_size,size.ge(t.bulk_cluster_min_rows)&live)
    return rawcache[q]

def scenarios():
    d=focus['2023-Q1']
    a=d.property_type_ar.eq('شقة').fillna(False)&d.property_class.eq('agricultural').fillna(False)
    b=d.price_sar.eq(10000).fillna(False)&(~d.flag_blank_row.fillna(False).astype(bool))
    c=raw_and_bulk('2023-Q1')[4]
    base=eligible(d)
    return d,a,b,c,base

own_lines=Path(__file__).read_text().splitlines()
own_start=next(i for i,x in enumerate(own_lines) if x.startswith('def raw_and_bulk(q):'))
own_end=next(i for i,x in enumerate(own_lines) if x.startswith('scenario_cache={}'))
report.extend(['### Diagnostic repeat-key reconstruction and scenario selectors','',
              '```python\n'+'\n'.join(own_lines[own_start:own_end]).rstrip()+'\n```','',
              'Scenario eligibility overrides used in item 2:','',
              '```python\n'+"scenario_masks = {\n    'baseline': base,\n    'a': eligible(d, scope_override=a),\n    'b': eligible(d, floor_override=old_floor | b),\n    'c': eligible(d, bulk_override=c),\n    'abc': eligible(d, scope_override=a, floor_override=old_floor | b, bulk_override=c),\n}"+'\n```',''])
```

Scenario eligibility overrides used in item 2:

```python
scenario_masks = {
    'baseline': base,
    'a': eligible(d, scope_override=a),
    'b': eligible(d, floor_override=old_floor | b),
    'c': eligible(d, bulk_override=c),
    'abc': eligible(d, scope_override=a, floor_override=old_floor | b, bulk_override=c),
}
```

## 2. 2023-Q1 in-memory scenarios

| Quarter | Scenario | Rows changed by rule | Rows with changed eligibility | Eligible rows | Eligible share (%) | Median ppm eligible |
| --- | --- | --- | --- | --- | --- | --- |
| 2022-Q4 | unchanged | 0 | 0 | 35045 | 80.541000 | 806.451613 |
| 2023-Q1 | baseline | 0 | 0 | 30714 | 69.660475 | 561.790741 |
| 2023-Q1 | a | 5424 | 5389 | 36103 | 81.882924 | 800.000000 |
| 2023-Q1 | b | 1408 | 1090 | 29624 | 67.188315 | 600.489070 |
| 2023-Q1 | c | 110 | 110 | 30604 | 69.410991 | 559.538084 |
| 2023-Q1 | abc | 6934 | 6581 | 34895 | 79.143136 | 875.000000 |
| 2023-Q2 | unchanged | 0 | 0 | 31635 | 81.510397 | 925.925926 |

## 3. Repeat key without extra fields

| Quarter | Extra fields | Names | Current bulk rows | Without-extra bulk rows | Bulk-flag changes | Keys identical if no extra fields |
| --- | --- | --- | --- | --- | --- | --- |
| 2022-Q4 | 0 | <none> | 72 | 72 | 0 | True |
| 2023-Q1 | 5 | source_district_raw,plan_raw,parcel_raw,property_type_raw,reported_price_per_m2_raw | 41 | 151 | 110 | N/A |
| 2023-Q2 | 1 | property_type_raw | 213 | 213 | 0 | N/A |

## 4. Scenario a breakdown

| Measure | Rows |
| --- | --- |
| Total reclassified rows | 5424 |
| Become eligible | 5389 |
| Stay excluded | 35 |
| Stay excluded: area_tiny | 35 |

Remaining-reason counts overlap when a row has multiple reasons.

## 5. 2023-Q1 area profile

| property_type_ar | property_class | Rows | area p10 | area p25 | area p50 | area p75 | area p90 | Median ppm |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| شقة | agricultural | 5424 | 99.480000 | 120.722500 | 144.890000 | 178.335000 | 220.874000 | 3863.931821 |
| شقة | residential | 1636 | 96.485000 | 122.737500 | 155.445000 | 199.095000 | 254.880000 | 2524.233492 |
| أرض زراعية | agricultural | 1461 | 2000.000000 | 5406.000000 | 20000.000000 | 89000.000000 | 574428.540000 | 13.379493 |
| قطعة أرض | residential | 29080 | 312.500000 | 400.000000 | 554.445000 | 700.000000 | 900.000000 | 500.000000 |

## Criteria

| Criterion | Measured value | Status | Check |
| --- | --- | --- | --- |
| C1 | 0.932098 | PASS | agricultural median=144.890000; residential median=155.445000; ratio range=[0.7,1.3] |
| C2 | 79.143136 | PASS | range=[78.5%,83.5%] |
| C3 | 875.000000 | PASS | range=[725,1019] ppm |

## Unexpected

| Observation |
| --- |
| None recorded |
