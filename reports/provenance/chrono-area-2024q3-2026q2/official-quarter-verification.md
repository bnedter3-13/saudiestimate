# SaudiEstimate — official quarterly source verification

Verified: 2026-11-20. This is a read-only source audit. No ingestion, model training, holdout evaluation, or source-file replacement was performed.

## Result

- All 25 Ministry of Justice quarterly datasets from 2020-Q1 through 2026-Q1 were downloaded from the Saudi Open Data Platform. The official resources contain 1,439,719 CSV rows, including 13 blank trailing rows.
- Each nonblank row in each official file belongs to the quarter stated by its dataset. There were no bad date values or malformed-width rows in the official CSVs.
- The 23 quarters present locally (26 file copies across the main checkout and Conductor worktree) match the official downloadable CSV byte for byte by SHA-256. The two missing local quarters are 2020-Q4 and 2021-Q1.
- No repeated nonempty transaction reference was found within an official quarter or across the 23 locally available quarters (1,264,500 distinct references). This checks reference identity, not whether separate transactions share property details.
- The quarantined file formerly labeled 2025-Q2 contains 47,518 rows dated 2024-Q2. It does not match the official 2025-Q2 CSV, and it does not match the official 2024-Q2 CSV either. Keep it quarantined.

## Quarter-by-quarter evidence

| Quarter | Official rows | Date range | Columns | Official SHA-256 prefix | Local status | Source |
|---|---:|---|---:|---|---|---|
| 2020-Q1 | 80,635 | 2020-01-01 to 2020-03-31 | 10 | `fe863179817ad19d` | Exact match (main) | [official CSV](https://open.data.gov.sa/data/api/v1/datasets/f360086f-8356-4e89-a06d-d0bc7885df72/resources/202a250f-f981-44c5-93cb-5f161a262239/download) |
| 2020-Q2 | 49,618 | 2020-04-01 to 2020-06-30 | 10 | `c97a2792b4e402ef` | Exact match (main) | [official CSV](https://open.data.gov.sa/data/api/v1/datasets/76bbe761-fa5f-4a32-b957-d16c3fe937b8/resources/017b1ff7-4d72-48d8-97c9-4381a9d1a804/download) |
| 2020-Q3 | 64,317 | 2020-07-01 to 2020-09-30 | 10 | `fc1603bbed2f5235` | Exact match (main) | [official CSV](https://open.data.gov.sa/data/api/v1/datasets/ab9f7da6-ed0e-4374-ae88-00212a1e85d4/resources/35647886-ba61-40b2-b2c2-5d0db27712ef/download) |
| 2020-Q4 | 82,244 | 2020-10-01 to 2020-12-31 | 10 | `caef54b6efd853bb` | Missing locally | [official CSV](https://open.data.gov.sa/data/api/v1/datasets/ea0d756b-6340-4f8f-b6be-77b90136a459/resources/d1ce2be3-b2c4-4a99-82d9-6528688b0b6f/download) |
| 2021-Q1 | 92,963 | 2021-01-01 to 2021-03-31 | 10 | `84443bb55de3359f` | Missing locally | [official CSV](https://open.data.gov.sa/data/api/v1/datasets/ffc8e463-77c4-478a-b6e0-d7776c807fb1/resources/8471a739-9571-470c-a6ae-97f57797ca25/download) |
| 2021-Q2 | 66,672 | 2021-04-01 to 2021-06-30 | 10 | `3529e082359b56c1` | Exact match (main) | [official CSV](https://open.data.gov.sa/data/api/v1/datasets/a16043a1-0a6e-430c-84d9-9570d0150991/resources/53904dcd-9abd-4328-87e0-f02a032fed6c/download) |
| 2021-Q3 | 55,911 | 2021-07-01 to 2021-09-30 | 10 | `59dcf22fa157f46e` | Exact match (main) | [official CSV](https://open.data.gov.sa/data/api/v1/datasets/ff1354eb-a252-4af6-aa6a-48465f23cfae/resources/e01cbb36-618a-4a0c-8205-fce89e06149c/download) |
| 2021-Q4 | 66,339 | 2021-10-01 to 2021-12-31 | 10 | `18da5b247e22eb08` | Exact match (main) | [official CSV](https://open.data.gov.sa/data/api/v1/datasets/ed3fcb12-0c4d-4726-a162-ccca0b458862/resources/cfdd5fb4-ac24-443a-831a-07aa4022472c/download) |
| 2022-Q1 | 71,252 | 2022-01-01 to 2022-03-31 | 10 | `3e264c2bc422751c` | Exact match (main) | [official CSV](https://open.data.gov.sa/data/api/v1/datasets/5cd85ee3-eebb-4c3c-903d-c8fdcf66dfaf/resources/83e5b213-74f6-4ebb-9cb3-c5e37ade1f6e/download) |
| 2022-Q2 | 53,016 | 2022-04-01 to 2022-06-30 | 10 | `d1b0c12db44ccced` | Exact match (main) | [official CSV](https://open.data.gov.sa/data/api/v1/datasets/bb7db946-705b-46ee-82d0-d4f010c45c5d/resources/76094f9a-b0d8-4d00-9db9-c551d48e5bd0/download) |
| 2022-Q3 | 45,976 | 2022-07-01 to 2022-09-30 | 10 | `51ca2842247d5dba` | Exact match (main) | [official CSV](https://open.data.gov.sa/data/api/v1/datasets/79ae5941-a23e-424a-8af1-0c0501691dba/resources/b7b37008-97c0-4d48-9a9f-9014c9942dc7/download) |
| 2022-Q4 | 43,512 | 2022-10-01 to 2022-12-31 | 10 | `7903616209a25439` | Exact match (main) | [official CSV](https://open.data.gov.sa/data/api/v1/datasets/3ca33a02-3ba2-497a-a331-a0f7442009f7/resources/34a44a8c-6742-4b43-875f-4bc806e6836f/download) |
| 2023-Q1 | 44,091 | 2023-01-01 to 2023-03-31 | 13 | `9202daf6c951252a` | Exact match (main) | [official CSV](https://open.data.gov.sa/data/api/v1/datasets/ed818df9-71ec-4cd7-99ea-8613405e9684/resources/c1c42fc6-74ae-468f-bee4-142b587a30b6/download) |
| 2023-Q2 | 38,811 | 2023-04-01 to 2023-06-30 | 11 | `bb79c8500b0d9f9d` | Exact match (main) | [official CSV](https://open.data.gov.sa/data/api/v1/datasets/35840b98-250d-4e50-bc8a-b561aa3de026/resources/1f79755e-ba64-4d43-a015-f7030fb634bf/download) |
| 2023-Q3 | 48,545 | 2023-07-01 to 2023-09-30 | 11 | `614953b99e92ac70` | Exact match (main) | [official CSV](https://open.data.gov.sa/data/api/v1/datasets/a530f315-f5b7-4693-9d12-e46c7208cb18/resources/445d6982-3b87-4ce3-aaed-0d2687fd262f/download) |
| 2023-Q4 | 52,342 | 2023-10-01 to 2023-12-31 | 10 | `f1472143f5e3fa4a` | Exact match (main) | [official CSV](https://open.data.gov.sa/data/api/v1/datasets/e0e477d7-753d-4fee-98de-a474987079e6/resources/b9df9302-e8ad-43e8-9ce1-3fafc6cf20d9/download) |
| 2024-Q1 | 59,099 | 2024-01-01 to 2024-03-31 | 10 | `9a75ed611f68abef` | Exact match (main); 2 portal CSV resources, identical bytes | [official CSV](https://open.data.gov.sa/data/api/v1/datasets/bb9624d4-17f1-446e-b14b-44604f9939d0/resources/6d9534ac-7ce6-4ce0-b24d-bfb8b85684d6/download) |
| 2024-Q2 | 48,272 | 2024-04-01 to 2024-06-30 | 10 | `ec63e815af6d0228` | Exact match (main); 2 portal CSV resources, identical bytes | [official CSV](https://open.data.gov.sa/data/api/v1/datasets/ec57c751-35c1-457c-b770-1b912bb0c705/resources/1a59c07f-ecd3-4419-ab5a-4fa5cec3d516/download) |
| 2024-Q3 | 69,021 | 2024-07-01 to 2024-09-30 | 10 | `ebe150d3fca4dd43` | Exact match (main) | [official CSV](https://open.data.gov.sa/data/api/v1/datasets/b6ee330e-9bb0-4174-ad94-42dd27faadf0/resources/ae3adc2d-63d8-45f1-bc91-67509b5ce3a3/download) |
| 2024-Q4 | 72,939 | 2024-10-01 to 2024-12-31 | 10 | `f7a12d5d4708566a` | Exact match (main + Conductor) | [official CSV](https://open.data.gov.sa/data/api/v1/datasets/65b73189-cd27-4afa-9afd-b3a62ccdafaa/resources/03a04085-293a-4c7a-af05-93cabc3d4e0e/download) |
| 2025-Q1 | 65,729 | 2025-01-01 to 2025-03-31 | 10 | `1791ffb992ba7790` | Exact match (main + Conductor) | [official CSV](https://open.data.gov.sa/data/api/v1/datasets/0fd9a088-8bd9-4d8a-8d69-63eac103238d/resources/5121cedb-4ce3-4628-b09f-d53b1d651471/download) |
| 2025-Q2 | 42,518 | 2025-04-01 to 2025-06-30 | 10 | `de0d53a171a05f4a` | Exact match (Conductor) | [official CSV](https://open.data.gov.sa/data/api/v1/datasets/ad218919-2014-4917-a85d-d4ec1a43c050/resources/99eb8144-610d-4460-9d4d-54372a659c23/download) |
| 2025-Q3 | 48,820 | 2025-07-01 to 2025-09-30 | 10 | `37388aebd1bdb7e3` | Exact match (main + Conductor) | [official CSV](https://open.data.gov.sa/data/api/v1/datasets/5948497a-d84f-45a4-944c-50c59cff9629/resources/0c60620f-fc62-4994-8bbb-b25bc79ee74a/download) |
| 2025-Q4 | 44,490 | 2025-10-01 to 2025-12-31 | 10 | `0af69b0962325d60` | Exact match (main) | [official CSV](https://open.data.gov.sa/data/api/v1/datasets/596f7335-afa5-4cb3-80a3-a1a67b947c35/resources/ce73fbce-c63b-409a-9562-68324ec8e51c/download) |
| 2026-Q1 | 32,587 | 2026-01-01 to 2026-03-31 | 10 | `db1f89126a918b65` | Exact match (main) | [official CSV](https://open.data.gov.sa/data/api/v1/datasets/543ceeeb-4c3d-410e-a43a-dd2bdef1ab3c/resources/25824f74-127d-4798-9c2b-4bda4c62a53c/download) |

## Handling before using these data

1. Download the official 2020-Q4 and 2021-Q1 resources into the project only when the ingestion work for those years starts. Their official hashes and exact download URLs are in the JSON evidence file; verify the bytes and date range after download.
2. Adapt ingestion for the official 2023-Q1 13-column schema (`التاريخ` uses month/day/year), and 2023-Q2/Q3 11-column schema. All other audited quarters have 10 columns. Preserve source fields and define a documented mapping before combining quarters.
3. Use the verified 2025-Q2 file in the Conductor worktree (42,518 rows, 2025-04-01 through 2025-06-30, SHA-256 `de0d53a171a05f4af6a15817df15b3239e1f5d337fedf44c80af76d2ff828b97`). The main checkout currently has no `MOJ-Sales-2025-Q2.csv` in `data/raw` after quarantine.
4. Keep the quarantined 47,518-row 2024-Q2 export out of the 2025 holdout. Since it is a different export from the official 48,272-row 2024-Q2 resource, do not silently relabel it for training.
5. The 13 blank trailing rows are publisher file content. Existing ingestion policy can preserve and flag them; do not count them as sales.

## Evidence and limits

- Full SHA-256 hashes, headers, counts, period distributions, official download URLs, and local paths: [`official-quarter-verification.json`](/Users/bk/Documents/Codex/2026-11-18/referenced-chatgpt-conversation-this-is-an/outputs/official-quarter-verification.json).
- Exact byte matching confirms that the local files are the same as the current portal downloads. This does not prove every published sale is a clean market sale, that the publisher never revises a resource, or that the 2023 fields have identical meaning across schemas.
- Publisher metadata for these dataset IDs was checked on the official platform and identified the Ministry of Justice. For 2023-Q4, the generic dataset title lacked the quarter; its CSV dates establish the quarter.
