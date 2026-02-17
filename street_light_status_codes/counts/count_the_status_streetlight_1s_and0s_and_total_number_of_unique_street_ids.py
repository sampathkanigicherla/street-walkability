import os
import re

folder_path = r'C:\sam\Treepedia_Public-master\india_city_shapefiles\Nellore\shape\street_light_status_metadata'  # Change this to your actual folder path

count_0 = 0
count_1 = 0
street_ids = set()

status_pattern = r"status_street_light:(\d)"
street_id_pattern = r"street_id:\s*(\d+)"

for filename in os.listdir(folder_path):
    filepath = os.path.join(folder_path, filename)
    if os.path.isfile(filepath) and filename.endswith('.txt'):
        with open(filepath, 'r', encoding='utf-8') as file:
            for line in file:
                status_match = re.search(status_pattern, line)
                street_id_match = re.search(street_id_pattern, line)

                if status_match:
                    value = int(status_match.group(1))
                    if value == 0:
                        count_0 += 1
                    elif value == 1:
                        count_1 += 1

                if street_id_match:
                    street_ids.add(int(street_id_match.group(1)))

print(f"status_street_light = 0 → {count_0}")
print(f"status_street_light = 1 → {count_1}")
print(f"Total unique street IDs → {len(street_ids)}")
