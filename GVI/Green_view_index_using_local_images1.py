import os
import numpy as np
from PIL import Image

def VegetationClassification(img):
    try:
        img = np.asarray(img)
        if img.shape[2] == 4:
            img = img[:, :, :3]
        img = img.astype('float')
        R, G, B = img[:, :, 0], img[:, :, 1], img[:, :, 2]
        ExG = 2 * G - R - B
        binary_mask = ExG > 20
        green_pixel_count = np.count_nonzero(binary_mask)
        total_pixels = img.shape[0] * img.shape[1]
        green_percent = (green_pixel_count / total_pixels) * 100
        return green_percent
    except Exception as e:
        print(f"[ERROR] Vegetation classification failed: {e}")
        return -1

def load_log_file(log_path):
    if not os.path.exists(log_path):
        return None, None, 0
    try:
        with open(log_path, "r") as f:
            lines = f.readlines()
        if len(lines) < 3:
            return None, None, 0
        return lines[0].strip(), lines[1].strip(), int(lines[2].strip())
    except:
        return None, None, 0

def update_log_file(log_path, last_file, last_panoid, count):
    try:
        with open(log_path, "w") as f:
            f.write(f"{last_file}\n{last_panoid}\n{count}\n")
    except Exception as e:
        print(f"[ERROR] Failed to update log file: {e}")

def build_panoid_file_map(meta_folder):
    mapping = {}
    for txt_file in sorted(os.listdir(meta_folder)):
        if not txt_file.endswith(".txt"):
            continue
        with open(os.path.join(meta_folder, txt_file), "r") as f:
            for line in f:
                if "panoID" in line:
                    try:
                        parts = dict(item.strip().split(": ", 1) for item in line.strip().split("  "))
                        panoid = parts.get("panoID")
                        if panoid:
                            mapping[panoid] = txt_file
                    except:
                        continue
    return mapping

def GreenViewFromImages(meta_folder, image_root, output_folder, log_path):
    headingArr = [0, 60, 120, 180, 240, 300]
    num_images = float(len(headingArr))

    os.makedirs(output_folder, exist_ok=True)
    all_txt_files = sorted(f for f in os.listdir(meta_folder) if f.endswith(".txt"))

    last_file, last_panoid, processed_count = load_log_file(log_path)
    skip_files = bool(last_file)
    missing_counter = 0

    panoid_file_map = build_panoid_file_map(meta_folder)

    for txt_file in all_txt_files:
        if skip_files:
            if txt_file == last_file:
                skip_files = False
            else:
                continue

        txt_path = os.path.join(meta_folder, txt_file)
        with open(txt_path, "r") as f:
            lines = f.readlines()

        if not lines:
            print(f"[WARN] Empty metadata file: {txt_file}")
            continue

        pano_dicts = []
        for line in lines:
            if not line.strip() or "panoID" not in line:
                continue
            try:
                parts = dict(item.strip().split(": ", 1) for item in line.strip().split("  "))
                pano_dicts.append(parts)
            except Exception as e:
                print(f"[WARN] Skipping malformed line in {txt_file}: {line} -> {e}")
                continue

        skip_panos = last_file == txt_file and last_panoid
        consecutive_missing_panos = 0

        for pano in pano_dicts:
            panoID = pano.get("panoID")
            panoDate = pano.get("panoDate", "")
            lat = pano.get("lat", "")
            lon = pano.get("lon", "")
            street_id = pano.get("street_id", "")
            street_name = pano.get("street_name", "")
            point_id = pano.get("point_id", "")

            if skip_panos:
                if panoID == last_panoid:
                    skip_panos = False
                continue

            # Locate actual pano folder
            pano_folder = None
            for batch in sorted(os.listdir(image_root)):
                batch_path = os.path.join(image_root, batch)
                if not os.path.isdir(batch_path):
                    continue
                candidate = os.path.join(batch_path, panoID)
                if os.path.isdir(candidate):
                    pano_folder = candidate
                    break

            if not pano_folder:
                print(f"[WARN] Missing pano folder: {panoID}")
                consecutive_missing_panos += 1
                if consecutive_missing_panos >= 10:
                    print("[FATAL] 10 consecutive missing pano folders. Exiting.")
                    update_log_file(log_path, txt_file, panoID, processed_count)
                    return
                continue
            else:
                consecutive_missing_panos = 0  # reset

            green_sum = 0
            valid = True
            for heading in headingArr:
                img_path = os.path.join(pano_folder, f"heading_{heading}.jpg")
                if not os.path.exists(img_path):
                    print(f"[WARN] Missing image: {img_path}")
                    valid = False
                    break
                try:
                    with Image.open(img_path) as im:
                        percent = VegetationClassification(im)
                    if percent == -1:
                        valid = False
                        break
                    green_sum += percent
                except Exception as e:
                    print(f"[ERROR] Image error {img_path}: {e}")
                    valid = False
                    break

            gvi = green_sum / num_images if valid else -1
            if not valid:
                missing_counter += 1
                if missing_counter >= 10:
                    print("[FATAL] Too many image errors. Exiting.")
                    update_log_file(log_path, txt_file, panoID, processed_count)
                    return
            else:
                missing_counter = 0

            result_line = (
                f"panoID: {panoID}  panoDate: {panoDate}  lat: {lat}  lon: {lon}  "
                f"street_id: {street_id}  street_name: {street_name}  point_id: {point_id}  GVI: {gvi:.2f}"
            )
            print("[✓] " + result_line)

            # Get original metadata file for this panoID
            original_file = panoid_file_map.get(panoID, txt_file)
            result_file_path = os.path.join(output_folder, f"GV_{original_file}")
            with open(result_file_path, "a") as out:
                out.write(result_line + "\n")
                out.flush()

            processed_count += 1
            update_log_file(log_path, txt_file, panoID, processed_count)

# --------------------- MAIN ---------------------
if __name__ == "__main__":
    metadata_root = r"C:\Treepedia_Public-master\india_city_shapefiles\Nellore\shape\metadata"
    image_root = r"C:\Treepedia_Public-master\india_city_shapefiles\Nellore\shape\images"
    output_folder = r"C:\Treepedia_Public-master\india_city_shapefiles\Nellore\shape\green_view_index1"
    log_file_path = r"C:\Treepedia_Public-master\Treepedia\gvi_resume_log.txt"

    GreenViewFromImages(metadata_root, image_root, output_folder, log_file_path)
