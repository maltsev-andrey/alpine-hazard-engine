import numpy as np, rasterio
import config as C
for p in sorted((C.RAW / "rapidmapping").rglob("*.tif")):
    with rasterio.open(p) as s:
        k = max(1, max(s.width, s.height) // 2000)
        a = s.read(1, out_shape=(s.height // k, s.width // k)).astype("float64")
        print(f"\n{p.relative_to(C.RAW)}")
        print(f"  dtype {s.dtypes[0]}  bands {s.count}  nodata {s.nodata}  crs {s.crs}")
        print(f"  res {s.res}  size {s.width}x{s.height}")
        print(f"  bounds {tuple(round(v) for v in s.bounds)}")
        f = a[np.isfinite(a)]
        print(f"  finite {f.size / a.size:.3f}  zeros {(f == 0).mean():.3f}  "
              f"below -1000: {(f < -1000).mean():.3f}")
        print("  percentiles 0/1/50/99/100:",
              np.round(np.percentile(f, [0, 1, 50, 99, 100]), 1))
