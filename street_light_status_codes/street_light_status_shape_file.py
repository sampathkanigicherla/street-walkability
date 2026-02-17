import os
from osgeo import ogr, osr

# ✅ Accept multiple typo variations
VALID_STATUS_KEYS = [
    "status_street_light:1",
    "status_sstreet_light:1",
    "status_strreet_light:1",
    "status_sttreet_light:1",
]

def extract_all_light_on_points(folder_path):
    lat_list, lon_list = [], []
    point_id_list, street_id_list, street_name_list = [], [], []

    for filename in os.listdir(folder_path):
        if filename.endswith(".txt"):
            txt_path = os.path.join(folder_path, filename)
            with open(txt_path, 'r', encoding='utf-8') as f:
                for line in f:
                    if any(status_key in line for status_key in VALID_STATUS_KEYS):
                        try:
                            parts = line.strip().split()
                            lat = float(parts[parts.index("lat:") + 1])
                            lon = float(parts[parts.index("lon:") + 1])
                            point_id = int(parts[parts.index("point_id:") + 1])
                            street_id = parts[parts.index("street_id:") + 1]

                            street_name = parts[parts.index("street_name:") + 1]
                            if street_name == "None":
                                street_name = ""

                            # Append to lists
                            lat_list.append(lat)
                            lon_list.append(lon)
                            point_id_list.append(point_id)
                            street_id_list.append(street_id)
                            street_name_list.append(street_name)

                        except Exception as e:
                            print(f"⚠️ Error parsing line in {filename}: {line.strip()} -- {e}")
                            continue

    return lat_list, lon_list, point_id_list, street_id_list, street_name_list


def create_combined_shapefile(output_path, lat_list, lon_list, point_id_list, street_id_list, street_name_list):
    driver = ogr.GetDriverByName("ESRI Shapefile")

    if os.path.exists(output_path):
        driver.DeleteDataSource(output_path)

    data_source = driver.CreateDataSource(output_path)
    srs = osr.SpatialReference()
    srs.ImportFromEPSG(4326)  # WGS84

    layer = data_source.CreateLayer("StreetLights", srs, ogr.wkbPoint)

    layer.CreateField(ogr.FieldDefn("point_id", ogr.OFTInteger))
    layer.CreateField(ogr.FieldDefn("street_id", ogr.OFTString))
    layer.CreateField(ogr.FieldDefn("street_nam", ogr.OFTString))

    for i in range(len(lat_list)):
        point = ogr.Geometry(ogr.wkbPoint)
        point.AddPoint(lon_list[i], lat_list[i])

        feature = ogr.Feature(layer.GetLayerDefn())
        feature.SetGeometry(point)
        feature.SetField("point_id", point_id_list[i])
        feature.SetField("street_id", street_id_list[i])
        feature.SetField("street_nam", street_name_list[i])
        layer.CreateFeature(feature)
        feature.Destroy()

    data_source.Destroy()
    print(f"✅ Combined shapefile created: {output_path}")


# --------------- MAIN EXECUTION ---------------
if __name__ == "__main__":
    input_folder = r"C:\sam\Treepedia_Public-master\india_city_shapefiles\Nellore\shape\street_light_status_metadata\street_light_status_1_files_final1"
    output_shapefile_path = r"C:\sam\Treepedia_Public-master\india_city_shapefiles\Nellore\shape\street_light_status_shape_file"

    lat_list, lon_list, point_id_list, street_id_list, street_name_list = extract_all_light_on_points(input_folder)

    if lat_list:
        create_combined_shapefile(output_shapefile_path, lat_list, lon_list, point_id_list, street_id_list, street_name_list)
    else:
        print("⚠️ No valid status_street_light:1 records found in input folder.")
