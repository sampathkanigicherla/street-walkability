import time
import os
import numpy as np
from PIL import Image
import requests
from io import BytesIO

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

def load_log(log_path):
    done = set()
    if os.path.exists(log_path):
        with open(log_path, "r") as f:
            for line in f:
                parts = line.strip().split(" | ")
                if len(parts) >= 2:
                    done.add(parts[1])  # panoID
    return done

def append_log(log_path, folder, panoID, count):
    with open(log_path, "a") as f:
        f.write(f"{folder} | {panoID} | {count}\n")

def GreenViewComputing_ogr_6Horizon(GSVinfoFolder, outTXTRoot, greenmonth, key_file, image_save_root, log_file):
    with open(key_file, "r") as f:
        keylist = [line.strip() for line in f if line.strip()]
    print('✅ API key list loaded:', len(keylist))

    headingArr = 360 / 6 * np.array([0, 1, 2, 3, 4, 5])
    numGSVImg = float(len(headingArr))
    pitch = 0

    if not os.path.exists(outTXTRoot):
        os.makedirs(outTXTRoot)

    allTxtFiles = sorted(f for f in os.listdir(GSVinfoFolder) if f.endswith('.txt'))
    completed_panoIDs = load_log(log_file)

    for batch_index, txtfile in enumerate(allTxtFiles, start=1):
        txtfilename = os.path.join(GSVinfoFolder, txtfile)
        print(f"\n📂 [PROCESSING FILE] Batch: {batch_index} | File: {txtfile}")
        
        with open(txtfilename, "r", encoding="utf-8") as f:
            lines = f.readlines()

        panoData = []
        for line in lines:
            line = line.strip()
            if not line or 'panoID' not in line:
                continue
            try:
                parts = dict(item.strip().split(": ", 1) for item in line.split("  ") if ": " in item)
                panoID = parts["panoID"]
                panoDate = parts["panoDate"]
                if panoDate[-2:] not in greenmonth:
                    continue
                panoData.append({
                    "panoID": panoID,
                    "panoDate": panoDate,
                    "lat": parts["lat"],
                    "lon": parts["lon"],
                    "street_id": parts.get("street_id", "NA"),
                    "street_name": parts.get("street_name", "NA"),
                    "point_id": parts.get("point_id", "NA")
                })
            except Exception as e:
                print(f"[WARN] Skipping line due to error: {e}")

        print(f"📊 Total panoIDs in file: {len(panoData)}")
        gvTxt = 'GV_' + os.path.basename(txtfile)
        GreenViewTxtFile = os.path.join(outTXTRoot, gvTxt)
        batch_folder = os.path.join(image_save_root, f"batch_{batch_index}")
        os.makedirs(batch_folder, exist_ok=True)

        with open(GreenViewTxtFile, "a", encoding='utf-8') as gvResTxt:
            for i, data in enumerate(panoData):
                panoID = data["panoID"]
                if panoID in completed_panoIDs:
                    print(f"⏭️ Skipping already processed panoID: {panoID}")
                    continue

                key = keylist[i % len(keylist)]
                pano_folder = os.path.join(batch_folder, panoID)
                os.makedirs(pano_folder, exist_ok=True)
                greenPercent = 0.0

                for heading in headingArr:
                    try:
                        URL = (
                            f"https://maps.googleapis.com/maps/api/streetview?"
                            f"size=400x400&pano={panoID}&fov=60&heading={heading}&pitch={pitch}"
                            f"&sensor=false&key={key}"
                        )
                        time.sleep(1)
                        response = requests.get(URL)
                        if response.status_code != 200:
                            print(f"[ERROR] Failed to fetch pano: {panoID}, status: {response.status_code}")
                            greenPercent = -1000
                            break

                        im = Image.open(BytesIO(response.content))
                        percent = VegetationClassification(im)
                        if percent == -1:
                            greenPercent = -1000
                            break
                        greenPercent += percent
                        im.save(os.path.join(pano_folder, f"heading_{int(heading)}.jpg"))

                    except Exception as e:
                        print(f"[ERROR] Fetch/Classify failed: {e}")
                        greenPercent = -1000
                        break

                greenViewVal = greenPercent / numGSVImg if greenPercent >= 0 else -1
                print(f"✅ [GVI DONE] {greenViewVal:.2f} | panoID: {panoID} | point_id: {data['point_id']}")

                gvResTxt.write(
                    f'panoID: {panoID}  panoDate: {data["panoDate"]}  lat: {data["lat"]}  lon: {data["lon"]}  '
                    f'street_id: {data["street_id"]}  street_name: {data["street_name"]}  '
                    f'point_id: {data["point_id"]}  greenview: {greenViewVal:.2f}\n'
                )

                append_log(log_file, f"batch_{batch_index}", panoID, i + 1)

# ------------------------------ Main function -------------------------------
if __name__ == "__main__":
    GSVinfoRoot = r"C:\sam\Treepedia_Public-master\india_city_shapefiles\Tirupathi\metadata"
    outputTextPath = r"C:\sam\Treepedia_Public-master\india_city_shapefiles\Tirupathi\Green_view_index"
    image_save_root = r"D:\Sampath\citys\Tirupathi\green_view_images"
    greenmonth = ['01','02','03','04','05','06','07','08','09','10','11','12']
    key_file = r'C:\sam\Treepedia_Public-master\Treepedia\key2.txt'
    log_file = r'C:\Treepedia_Public-master\logs\progress.log'

    os.makedirs(os.path.dirname(log_file), exist_ok=True)
    GreenViewComputing_ogr_6Horizon(GSVinfoRoot, outputTextPath, greenmonth, key_file, image_save_root, log_file)
