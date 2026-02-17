import os
import re
import pandas as pd
from sklearn.preprocessing import MinMaxScaler

# === CONFIGURATION ===
input_folder = r"C:\sam\Treepedia_Public-master\india_city_shapefiles\Nellore\shape\GVI_SLS_SP_METADATA"
output_folder = r"C:\sam\Treepedia_Public-master\india_city_shapefiles\Nellore\shape\street_walkability_score_and_class_final"
os.makedirs(output_folder, exist_ok=True)

# === Parse single line ===
def parse_line(line):
    pattern = re.compile(r'(\w+):\s?([^:\n]+?)(?=\s+\w+:|$)')
    parts = {match[0].strip(): match[1].strip() for match in pattern.findall(line)}

    # Ensure required keys exist
    if "status_street_light" not in parts or "street_id" not in parts:
        return None

    try:
        return {
            "panoID": parts.get("panoID"),
            "panoDate": parts.get("panoDate"),
            "lat": float(parts.get("lat", 0)),
            "lon": float(parts.get("lon", 0)),
            "street_id": int(parts["street_id"]),
            "street_name": parts.get("street_name", "None"),
            "point_id": int(parts.get("point_id", 0)),
            "greenview": float(parts.get("greenview", 0)),
            "status_street_light": int(parts["status_street_light"]),
            "sky_percentage": float(parts.get("sky_percentage", 0))  # NEW FIELD
        }
    except Exception as e:
        print(f"⚠️ Skipped line due to parsing error: {e}\n{line}")
        return None

# === Read all files ===
data = []
for file in os.listdir(input_folder):
    file_path = os.path.join(input_folder, file)
    if os.path.isfile(file_path) and file.endswith(".txt"):
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                parsed = parse_line(line)
                if parsed:
                    data.append(parsed)

df = pd.DataFrame(data)
if df.empty:
    print("No valid data found.")
    exit()

# === Group by street ===
grouped = df.groupby("street_id").agg(
    total_streetlights=('status_street_light', 'sum'),
    avg_greenview=('greenview', 'mean'),
    avg_status_light=('status_street_light', 'mean'),
    avg_sky_percentage=('sky_percentage', 'mean'),  # NEW
    min_point=('point_id', 'min'),
    max_point=('point_id', 'max')
).reset_index()

# === Calculate walkability score (Now includes sky_percentage) ===
# Example weighting: GVI 0.4, Street Light 0.3, Sky Percentage 0.3
grouped["walkability_score"] = (
    0.4 * grouped["avg_greenview"] +
    0.3 * grouped["avg_status_light"] +
    0.3 * grouped["avg_sky_percentage"]
)

# === Normalize walkability score ===
scaler = MinMaxScaler()
grouped["norm_walkability_score"] = scaler.fit_transform(grouped[["walkability_score"]])

# === Classify street ===
def classify(score):
    if score >= 0.66:
        return "highly walkable"
    elif score >= 0.33:
        return "moderate walkable"
    else:
        return "low walkable"

grouped["walkability_class"] = grouped["norm_walkability_score"].apply(classify)

# === Format final output ===
grouped["point_id_range"] = grouped["min_point"].astype(str) + "-" + grouped["max_point"].astype(str)
final = grouped[["street_id", "point_id_range", "total_streetlights", "norm_walkability_score", "walkability_class"]]
final = final.rename(columns={
    "norm_walkability_score": "street_walkability_score",
    "walkability_class": "street_class"
})

# === Write results to text files ===
batch_size = 1000
for i in range(0, len(final), batch_size):
    batch = final.iloc[i:i+batch_size]
    file_path = os.path.join(output_folder, f"street_walkability_result_{i//batch_size + 1}.txt")
    with open(file_path, "w", encoding="utf-8") as f:
        for _, row in batch.iterrows():
            street_id = row['street_id']
            street_data = df[df['street_id'] == street_id]
            point_ids = street_data['point_id']
            statuses = street_data['status_street_light'].tolist()
            light_expr = '+'.join(map(str, statuses))
            total_lights = sum(statuses)
            min_pid, max_pid = min(point_ids), max(point_ids)

            f.write(
                f"street_id: {street_id}  point_id_range: {min_pid} - {max_pid}  "
                f"total_number_of_streetlights: {total_lights}  "
                f"street_walkability_score: {row['street_walkability_score']:.4f}  "
                f"street_class: {row['street_class']}\n"
            )

            print(f"street_id: {street_id}  total_number_of_streetlights: {light_expr} = {total_lights}  "
                  f"point_id_range: {min_pid} - {max_pid}")
    print(f"✅ Written {file_path}")

# === Compute overall city walkability score ===
city_score = grouped["walkability_score"].mean()
city_score_norm = scaler.transform([[city_score]])[0][0]
city_class = classify(city_score_norm)

city_result = (
    f"\n\n===== Overall City Walkability Summary =====\n"
    f"Overall City Walkability Score: {city_score_norm:.4f}\n"
    f"City Class: {city_class}\n"
)

# Append to the last result file
last_file_index = (len(final) - 1) // batch_size + 1
last_file_path = os.path.join(output_folder, f"street_walkability_result_{last_file_index}.txt")
with open(last_file_path, "a", encoding="utf-8") as f:
    f.write(city_result)

print("✅ All processing complete.")
print(city_result)
