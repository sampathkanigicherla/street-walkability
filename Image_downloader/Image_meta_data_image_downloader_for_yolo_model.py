import os
import time
import requests
from PIL import Image
from io import BytesIO

def download_GSV_images(metadata_root, output_root, key_file, city_name, log_file="resume_status.log"):
    # ✅ Load API keys
    with open(key_file, "r") as f:
        keylist = [line.strip() for line in f if line.strip()]
    if not keylist:
        print("❌ No API keys found.")
        return

    # ✅ Filter metadata files
    metadata_files = sorted([
        f for f in os.listdir(metadata_root)
        if f.endswith('.txt') and 'Pnt_start' in f and 'end' in f
    ])
    if not metadata_files:
        print("❌ No matching metadata files found in:", metadata_root)
        return

    # ✅ Read resume status
    resume_file = ""
    resume_pano_count = 0
    log_path = os.path.join(output_root, log_file)
    if os.path.exists(log_path):
        with open(log_path, "r") as f:
            parts = f.read().strip().split(",")
            if len(parts) == 2:
                resume_file, resume_pano_count = parts[0], int(parts[1])
        print(f"🔁 Resuming from: {resume_file} after {resume_pano_count} panoIDs")
    else:
        print("🚀 Starting fresh download...")

    headingArr = [0, 60, 120, 180, 240, 300]
    pitch = 0
    key_index = 0
    resume_triggered = not resume_file  # start immediately if no resume needed

    try:
        for metadata_file in metadata_files:
            if not resume_triggered:
                if metadata_file == resume_file:
                    resume_triggered = True
                else:
                    print(f"⏩ Skipping {metadata_file} (before resume point)")
                    continue

            metadata_path = os.path.join(metadata_root, metadata_file)
            print(f"\n📦 Processing: {metadata_path}")

            batch_name = os.path.splitext(metadata_file)[0]
            batch_folder = os.path.join(output_root, batch_name)
            os.makedirs(batch_folder, exist_ok=True)

            with open(metadata_path, "r") as f:
                lines = f.readlines()

            pano_processed_in_this_file = 0
            current_resume_index = resume_pano_count if metadata_file == resume_file else 0

            for idx, line in enumerate(lines):
                if not line.strip().startswith("panoID:"):
                    continue

                if pano_processed_in_this_file < current_resume_index:
                    pano_processed_in_this_file += 1
                    continue

                try:
                    parts = dict(
                        item.split(": ", 1) for item in line.strip().split("  ") if ": " in item
                    )
                    panoID = parts["panoID"]
                    lat = parts["lat"]
                    lon = parts["lon"]
                except Exception as e:
                    print(f"⚠️ Failed to parse metadata line:\n{line}\nReason: {e}")
                    continue

                key = keylist[key_index % len(keylist)]
                key_index += 1

                pano_folder = os.path.join(batch_folder, panoID)
                os.makedirs(pano_folder, exist_ok=True)

                valid_download = True
                for heading in headingArr:
                    try:
                        url = (
                            f"https://maps.googleapis.com/maps/api/streetview"
                            f"?size=640x640&pano={panoID}&fov=60&heading={heading}&pitch={pitch}"
                            f"&key={key}"
                        )
                        print(f"🔎 Downloading: {url}")
                        response = requests.get(url)

                        if response.status_code != 200 or len(response.content) < 5000:
                            print(f"❌ Skipping {panoID} heading {heading}: invalid or empty response (status {response.status_code})")
                            valid_download = False
                            break

                        im = Image.open(BytesIO(response.content))
                        img_path = os.path.join(pano_folder, f"heading_{heading}.jpg")
                        im.save(img_path)
                        print(f"✅ Saved: {img_path}")
                        time.sleep(1)  # Rate limiting protection
                    except Exception as e:
                        print(f"⚠️ Error saving image for {panoID} heading {heading}: {e}")
                        valid_download = False
                        break

                if valid_download:
                    pano_processed_in_this_file += 1
                    # ✅ Save resume status after every successful panoID
                    with open(log_path, "w") as log:
                        log.write(f"{metadata_file},{pano_processed_in_this_file}\n")

    except KeyboardInterrupt:
        print("🛑 Interrupted by user.")
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
    finally:
        print(f"\n📝 Resume info written to: {log_path}")
        print(f"   ➤ File: {metadata_file}")
        print(f"   ➤ PanoIDs completed in this file: {pano_processed_in_this_file}")

    print("\n✅ Script finished.")

# ---------------------- MAIN ------------------------
if __name__ == "__main__":
    metadata_root = r"C:\sam\Treepedia_Public-master\india_city_shapefiles\Tirupathi\metadata"
    output_root = r"C:\sam\Treepedia_Public-master\india_city_shapefiles\Tirupathi\panorama_images"
    key_file = r"C:\sam\Treepedia_Public-master\Treepedia\keys1.txt"
    city_name = "Nellore"

    download_GSV_images(metadata_root, output_root, key_file, city_name)
