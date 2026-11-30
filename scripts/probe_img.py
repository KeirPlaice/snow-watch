import urllib.request, rasterio, time
for e in (4300000, 4350000):
    u = f"https://data.bev.gv.at/download/ALS/DTM/20240915/ALS_DTM_CRS3035RES50000mN2650000E{e}.tif"
    r = urllib.request.urlopen(urllib.request.Request(u, method="HEAD"), timeout=60)
    print("RES", e, r.status, r.headers.get("Content-Length"), r.headers.get("Accept-Ranges"))
    t0 = time.time()
    with rasterio.open("/vsicurl/" + u) as d:
        print("RES", e, d.crs, d.res, d.width, d.height, d.dtypes, d.nodata, "tiled", d.profile.get("tiled"), d.block_shapes[:1], "overviews", d.overviews(1), "compress", d.profile.get("compress"))
        a = d.read(1, window=((25000, 25200), (25000, 25200)))
        print("RES", e, "window read", a.min(), a.max(), f"{time.time()-t0:.1f}s")
