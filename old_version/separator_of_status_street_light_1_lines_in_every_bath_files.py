import os

# === CONFIGURATION ===
input_folder = r'C:\sam\Treepedia_Public-master\india_city_shapefiles\Nellore\shape\street_light_status_metadata'    # 🔁 change this to your input .txt files folder
output_folder =r"C:\sam\Treepedia_Public-master\india_city_shapefiles\Nellore\shape\street_light_status_metadata\street_light_status_1_files_final1"   # 🔁 change this to where you want the status_street_light:1 lines saved

# Create output folder if it doesn't exist
os.makedirs(output_folder, exist_ok=True)

# Process each .txt file in input folder
for filename in os.listdir(input_folder):
    if filename.endswith(".txt"):
        input_path = os.path.join(input_folder, filename)

        # Collect lines with status_street_light:1
        matching_lines = []
        with open(input_path, "r", encoding="utf-8") as f:
            for line in f:
                if "status_street_light:1" in line:
                    matching_lines.append(line)

        # If matching lines found, write them to a separate file
        if matching_lines:
            output_filename = f"{os.path.splitext(filename)[0]}_status1.txt"
            output_path = os.path.join(output_folder, output_filename)
            with open(output_path, "w", encoding="utf-8") as out_f:
                out_f.writelines(matching_lines)

print("✅ Extraction complete.")