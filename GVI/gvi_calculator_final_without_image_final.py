import time
import os
import numpy as np
from PIL import Image
import requests
from io import BytesIO
from concurrent.futures import ThreadPoolExecutor, as_completed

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
        return (green_pixel_count / total_pixels) * 100
    except Exception as e:
        print(f"[ERROR] Vegetation classification failed: {e}")
        return -1

def fetch_and_classify(panoID, heading, key):
    try:
        URL = (
            f"https://maps.googleapis.com/maps/api/streetview?"
            f"size=400x400&pano={panoID}&fov=60&heading={heading}&pitch=0"
            f"&sensor=false&key={key}"
        )
        response = requests.get(URL, timeout=5)
        if response.status_code != 200 or len(response.content) < 5000:
            return -1
        im = Image.open(BytesIO(response.content))
        return VegetationClassification(im)
    except Exception as e:
        print(f"[ERROR] Fetch failed for heading {heading} pano {panoID}: {e}")
        return -1

def GreenViewComputing_Parallel(GSVinfoFolder, outTXTRoot, greenmonth, key_file):
    with open(key_file, "r") as f:
        keylist = [line.strip() for line in f if line.strip()]
    print(f"✅ Loaded {len(keylist)} API keys.")

    headingArr = 360 / 6 * np.array([0, 1, 2, 3, 4, 5])
    numGSVImg = float(len(headingArr))

    if not os.path.exists(outTXTRoot):
        os.makedirs(outTXTRoot)

    for txtfile in os.listdir(GSVinfoFolder):
        if not txtfile.endswith(".txt"):
            continue

        txtpath = os.path.join(GSVinfoFolder, txtfile)
        with open(txtpath, "r", encoding='utf-8') as f:
            lines = f.readlines()

        pano_entries = []
        for line in lines:
            if "panoID" not in line:
                continue
            try:
                parts = dict(item.strip().split(": ", 1) for item in line.strip().split("  ") if ": " in item)
                panoDate = parts["panoDate"]
                if panoDate[-2:] not in greenmonth:
                    continue
                pano_entries.append(parts)
            except Exception as e:
                print(f"[WARN] Skipping line: {e}")

        if not pano_entries:
            continue

        out_txt_file = os.path.join(outTXTRoot, f"GV_{txtfile}")
        print(f"⚙️ Processing {txtfile} → {len(pano_entries)} panoIDs")

        with open(out_txt_file, "w", encoding="utf-8") as gv_out:
            for i, meta in enumerate(pano_entries):
                panoID = meta["panoID"]
                key = keylist[i % len(keylist)]
                greenPercent = 0.0
                fail_flag = False

                with ThreadPoolExecutor(max_workers=6) as executor:
                    futures = {
                        executor.submit(fetch_and_classify, panoID, heading, key): heading for heading in headingArr
                    }
                    for future in as_completed(futures):
                        result = future.result()
                        if result == -1:
                            fail_flag = True
                            break
                        greenPercent += result

                greenViewVal = greenPercent / numGSVImg if not fail_flag else -1
                print(f"[RESULT] GVI: {greenViewVal:.2f} | {panoID}")

                # Build line
                out_line = (
                    f'panoID: {panoID}  panoDate: {meta["panoDate"]}  lat: {meta["lat"]}  lon: {meta["lon"]}  '
                    f'street_id: {meta.get("street_id", "NA")}  street_name: {meta.get("street_name", "NA")}  '
                    f'point_id: {meta.get("point_id", "NA")}  greenview: {greenViewVal:.2f}\n'
                )
                gv_out.write(out_line)

# ------------------------------ Main ------------------------------
if __name__ == "__main__":
    GSVinfoRoot = r"C:\Treepedia_Public-master\india_city_shapefiles\Tirupathi\metadata"
    outputTextPath = r"C:\Treepedia_Public-master\india_city_shapefiles\Tirupathi\Green_view_index"
    greenmonth = ['01','02','03','04','05','06','07','08','09','10','11','12']
    key_file = r'C:\sam\Treepedia_Public-master\Treepedia\key2.txt'

    GreenViewComputing_Parallel(GSVinfoRoot, outputTextPath, greenmonth, key_file)
