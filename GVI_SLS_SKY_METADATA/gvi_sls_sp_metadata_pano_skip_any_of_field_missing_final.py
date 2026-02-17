import os
import re

# ==========================
# === CONFIGURE PATHS ===
# ==========================
metadata_folder = r"C:\sam\Treepedia_Public-master\india_city_shapefiles\Nellore\shape\metadata"
gvi_folder      = r"C:\sam\Treepedia_Public-master\india_city_shapefiles\Nellore\shape\green_view_index"
light_folder    = r"C:\sam\Treepedia_Public-master\india_city_shapefiles\Nellore\shape\street_light_status_metadata"
sky_folder      = r"C:\sam\Treepedia_Public-master\india_city_shapefiles\Nellore\shape\sky_percentage"

FIELDS = [
    "panoID", "panoDate", "lat", "lon",
    "street_id", "street_name", "point_id",
    "greenview", "status_street_light", "sky_percentage"
]

# ==========================
# === PARSING HELPERS ===
# ==========================
def extract_fields(line):
    line = line.strip()
    if not line:
        return {}
    key_pattern = re.compile(r'([A-Za-z0-9_]+):')
    matches = list(key_pattern.finditer(line))
    out = {}
    for i, m in enumerate(matches):
        key = m.group(1)
        start = m.end()
        end = matches[i+1].start() if i + 1 < len(matches) else len(line)
        value = line[start:end].strip()
        out[key] = value if value != "" else "NA"
    return out

def normalize_status(s):
    if s is None:
        return "NA"
    s = s.strip().upper()
    if s in ("ON", "YES", "TRUE"):
        return "1"
    if s in ("OFF", "NO", "FALSE"):
        return "0"
    if s.isdigit():
        return s
    return "NA"

def safe_val(v):
    if v is None: return "NA"
    v = str(v).strip()
    return v if v != "" else "NA"

# ==========================
# === LOAD BASE METADATA ===
# ==========================
data = {}
if os.path.isdir(metadata_folder):
    for fname in os.listdir(metadata_folder):
        if not fname.endswith(".txt"):
            continue
        path = os.path.join(metadata_folder, fname)
        with open(path, 'r', encoding='utf-8') as f:
            for line in f:
                entry = extract_fields(line)
                pano = entry.get("panoID")
                if not pano:
                    continue
                rec = {k: "NA" for k in FIELDS}
                for key in ("panoID","panoDate","lat","lon","street_id","street_name","point_id"):
                    if key in entry:
                        rec[key] = safe_val(entry[key])
                data[pano] = rec
else:
    print(f"[WARN] metadata_folder not found: {metadata_folder}\n       Falling back to using gvi_folder as base.")
    if os.path.isdir(gvi_folder):
        for fname in os.listdir(gvi_folder):
            if not fname.endswith(".txt"):
                continue
            path = os.path.join(gvi_folder, fname)
            with open(path, 'r', encoding='utf-8') as f:
                for line in f:
                    entry = extract_fields(line)
                    pano = entry.get("panoID")
                    if not pano:
                        continue
                    rec = {k: "NA" for k in FIELDS}
                    for key in ("panoID","panoDate","lat","lon","street_id","street_name","point_id","greenview"):
                        if key in entry:
                            rec[key] = safe_val(entry[key])
                    data[pano] = rec
    else:
        raise FileNotFoundError("Neither metadata_folder nor gvi_folder exist. Set paths correctly at top of script.")

# ==========================
# === MERGE greenview ===
# ==========================
if os.path.isdir(gvi_folder):
    for fname in os.listdir(gvi_folder):
        if not fname.endswith(".txt"):
            continue
        path = os.path.join(gvi_folder, fname)
        with open(path, 'r', encoding='utf-8') as f:
            for line in f:
                entry = extract_fields(line)
                pano = entry.get("panoID")
                if not pano:
                    continue
                if pano not in data:
                    data[pano] = {k: "NA" for k in FIELDS}
                    data[pano]["panoID"] = pano
                if "greenview" in entry:
                    data[pano]["greenview"] = safe_val(entry["greenview"])
                for key in ("panoDate","lat","lon","street_id","street_name","point_id"):
                    if key in entry and data[pano].get(key) in ("NA",""):
                        data[pano][key] = safe_val(entry[key])

# ==========================
# === MERGE street light ===
# ==========================

if os.path.isdir(light_folder):
    for fname in os.listdir(light_folder):
        if not fname.endswith(".txt"):
            continue
        path = os.path.join(light_folder, fname)
        with open(path, 'r', encoding='utf-8') as f:
            for line in f:
                entry = extract_fields(line)
                pano = entry.get("panoID")
                if not pano:
                    continue
                if pano not in data:
                    data[pano] = {k: "NA" for k in FIELDS}
                    data[pano]["panoID"] = pano
                val = entry.get("status_street_light", entry.get("status", entry.get("status_light")))
                data[pano]["status_street_light"] = normalize_status(val) if val is not None else "NA"

# ==========================
# === MERGE sky percentage ===
# ==========================
if os.path.isdir(sky_folder):
    for fname in os.listdir(sky_folder):
        if not fname.endswith(".txt"):
            continue
        path = os.path.join(sky_folder, fname)
        with open(path, 'r', encoding='utf-8') as f:
            for line in f:
                entry = extract_fields(line)
                pano = entry.get("panoID")
                if not pano:
                    continue
                if pano not in data:
                    data[pano] = {k: "NA" for k in FIELDS}
                    data[pano]["panoID"] = pano
                sky_val = entry.get("sky_percentage") or entry.get("sky") or entry.get("sky_pct")
                data[pano]["sky_percentage"] = safe_val(sky_val)

# ==========================
# === FILTER: skip incomplete lines ===
# ==========================
filtered_data = {
    pano: rec for pano, rec in data.items()
    if all(rec.get(field, "NA") != "NA" for field in FIELDS)
}

# ==========================
# === WRITE OUTPUT ===
# ==========================
# ==========================
# === WRITE OUTPUT in Chunks ===
# ==========================
# ==========================
# === WRITE OUTPUT in Chunks ===
# ==========================
OUTPUT_FOLDER = r"C:\sam\Treepedia_Public-master\india_city_shapefiles\Nellore\shape\GVI_SLS_SP_METADATA"
os.makedirs(OUTPUT_FOLDER, exist_ok=True)
# Filter complete records
filtered_data = {
    pano: rec for pano, rec in data.items()
    if all(rec.get(field, "NA") != "NA" for field in FIELDS)
}

# Prepare lines
all_results = [
    "  ".join(f"{field}: {rec[field]}" for field in FIELDS)
    for rec in filtered_data.values()
]

# Write in chunks of 1000 lines
LINES_PER_FILE = 1000
for i in range(0, len(all_results), LINES_PER_FILE):
    chunk = all_results[i:i + LINES_PER_FILE]
    start = i
    end = i + len(chunk)
    filename = f"GVI_SLS_SP_start{start}_end{end}.txt"
    output_path = os.path.join(OUTPUT_FOLDER, filename)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(chunk))

print(f"Chunked metadata written to: {OUTPUT_FOLDER}")