# 📍 Lead Address Verification System

Bulk address verification, postal code enrichment, and lead cleaning for Google Maps exports and similar lead CSVs.

---

## Features

| Feature | Detail |
|---|---|
| **Address Geocoding** | Nominatim (OpenStreetMap) primary, Photon fallback |
| **Postal Code Enrichment** | Auto-retrieves missing ZIP/postal codes |
| **Country Detection** | Auto-detects US vs Canada from state abbreviations |
| **Verification Status** | VERIFIED / PARTIALLY VERIFIED / INVALID / NOT FOUND |
| **Confidence Score** | 0–100 fuzzy-match quality score per record |
| **Deduplication** | Fuzzy matching on company name, address, and phone |
| **Concurrency** | Async processing (asyncio + aiohttp), rate-limited |
| **Output Files** | All leads / Verified only / Invalid only |
| **GUI** | Streamlit web interface |
| **CLI** | Headless CLI for server/batch usage |

---

## Setup

```bash
pip install -r requirements.txt
```

Python 3.12+ required.

---

## Usage

### GUI (Streamlit)

```bash
streamlit run app.py
```

Open [http://localhost:8501](http://localhost:8501) in your browser.

1. Upload a lead CSV file
2. (Optional) Enable/disable deduplication in the sidebar
3. Click **▶ Start Processing**
4. Monitor progress in real time
5. Download enriched CSVs when done

### CLI (headless)

```bash
python run_cli.py --input leads.csv --output ./results
```

Options:
- `--input / -i` — Path to CSV file (required)
- `--output / -o` — Output directory (default: `./output`)
- `--no-dedup` — Skip deduplication
- `--log-level` — DEBUG / INFO / WARNING / ERROR

---

## Input CSV Format

Columns are auto-detected by fuzzy name matching. Supported column names:

| Field | Aliases accepted |
|---|---|
| Company Name | company, business name, name, organization |
| Street Address | address, street, addr, address line 1 |
| City | city, town, municipality, locality |
| State/Province | state, province, region, county |
| Country | country, nation *(optional — auto-detected)* |
| Phone Number | phone, telephone, tel, mobile *(optional)* |
| Website | website, url, site, web *(optional)* |

---

## Output Columns

```
Company Name, Original Address, Standardized Address, City, State/Province,
Country, Postal/ZIP Code, Latitude, Longitude, Phone Number, Website,
Verification Status, Confidence Score, Remarks
```

---

## Architecture

```
lead_verifier/
├── app.py              — Streamlit GUI
├── run_cli.py          — CLI entry point
├── requirements.txt
└── src/
    ├── models.py       — Lead, VerificationStatus, ProcessingStats
    ├── csv_handler.py  — CSV loading & column detection
    ├── geocoder.py     — Async Nominatim + Photon geocoding
    ├── validator.py    — Confidence scoring & status assignment
    ├── deduplicator.py — Fuzzy deduplication
    ├── processor.py    — Async orchestration engine
    ├── output_handler.py — CSV output generation
    └── log_config.py  — Rotating file + console logging
```

---

## Geocoding API Notes

- **Nominatim** (OpenStreetMap): Free, 1 request/second limit enforced automatically
- **Photon** (komoot): Free fallback, no strict rate limit
- No API keys required
- For 10,000+ records, expect ~3–4 hours runtime (due to 1 req/sec ToS)
- For faster processing at scale, replace with a commercial API (Google Maps, HERE, etc.)

---

## Confidence Score Thresholds

| Score | Status |
|---|---|
| ≥ 70 + postal code + lat/lon | VERIFIED |
| ≥ 40 | PARTIALLY VERIFIED |
| > 0 but < 40 | INVALID |
| 0 / no result | NOT FOUND |
