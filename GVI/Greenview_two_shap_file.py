import os
from osgeo import ogr, osr


def parse_line_fields(line):
    try:
        parts = line.strip().split("  ")
        fields = {}
        for part in parts:
            if ": " in part:
                key, value = part.split(": ", 1)
                fields[key.strip()] = value.strip()

        # Only need lat, lon, greenview
        if not all(k in fields for k in ["lat", "lon", "greenview"]):
            return None

        gvi = float(fields["greenview"])
        if gvi < 0:
            return None

        return {
            "lon": fields["lon"],
            "lat": fields["lat"],
            "greenview": fields["greenview"]
        }

    except Exception:
        return None


def Read_GVI_res(GVI_Res):
    LonLst, LatLst, greenViewLst = [], [], []

    for root, dirs, files in os.walk(GVI_Res):
        for file in files:
            if file.endswith('.txt'):
                txt_path = os.path.join(root, file)
                with open(txt_path, "r", encoding="utf-8") as f:
                    for line in f:
                        if "greenview" not in line:
                            continue
                        parsed = parse_line_fields(line)
                        if parsed:
                            LonLst.append(parsed["lon"])
                            LatLst.append(parsed["lat"])
                            greenViewLst.append(parsed["greenview"])

    return LonLst, LatLst, greenViewLst


def CreatePointFeature_ogr(outputShapefile, LonLst, LatLst, greenViewList, lyrname):
    driver = ogr.GetDriverByName("ESRI Shapefile")

    if os.path.exists(outputShapefile):
        driver.DeleteDataSource(outputShapefile)

    data_source = driver.CreateDataSource(outputShapefile)
    spatialRef = osr.SpatialReference()
    spatialRef.ImportFromEPSG(4326)

    outLayer = data_source.CreateLayer(lyrname, spatialRef, ogr.wkbPoint)

    outLayer.CreateField(ogr.FieldDefn('greenView', ogr.OFTReal))

    for idx in range(len(LonLst)):
        try:
            lon = float(LonLst[idx])
            lat = float(LatLst[idx])
            gvi = float(greenViewList[idx])
        except ValueError:
            continue

        point = ogr.Geometry(ogr.wkbPoint)
        point.AddPoint(lon, lat)

        featureDefn = outLayer.GetLayerDefn()
        feature = ogr.Feature(featureDefn)
        feature.SetGeometry(point)
        feature.SetField('greenView', gvi)
        outLayer.CreateFeature(feature)
        feature = None

    data_source = None
    print("✅ Shapefile with only 'greenView' created.")


# ---------------------- MAIN ---------------------- #
if __name__ == "__main__":
    inputGVIres = r'C:\Treepedia_Public-master\india_city_shapefiles\Nellore\shape\green_view_index'
    outputShapefile = r'C:\Treepedia_Public-master\india_city_shapefiles\Nellore\shape\Green_view_only_gvi.shp'
    lyrname = 'greenView'

    LonLst, LatLst, greenViewList = Read_GVI_res(inputGVIres)
    print('✅ Total valid points:', len(greenViewList))

    CreatePointFeature_ogr(outputShapefile, LonLst, LatLst, greenViewList, lyrname)
    print('🎉 Done.')
