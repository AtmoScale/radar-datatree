---
file_format: mystnb
kernelspec:
  name: python3
  display_name: Python 3
---

# Save a piece of the data

You rarely need to, since you can read the dataset again at any time. It helps to share a case, or to work without internet.

```{code-cell} python
---
tags: [hide-input]
mystnb:
  code_prompt_show: "Show the code that opens the dataset"
  code_prompt_hide: "Hide the code that opens the dataset"
---

import warnings

import icechunk
import numpy as np
import pandas as pd
import xarray as xr
import xradar  # adds .xradar to xarray objects

# Two harmless warnings, about empty gates and about plots of round data.
warnings.filterwarnings("ignore", message=".*(multiple fill values|cell centers)")

storage = icechunk.s3_storage(
    bucket="nexrad-arco",
    prefix="v2/materialized/KLOT",
    region="us-east-1",
    anonymous=True,
)
session = icechunk.Repository.open(storage).readonly_session("main")
radar = xr.open_datatree(
    session.store, engine="rustytree", chunks=None, lazy_indexes=True
)
```

## NetCDF

This needs one more package: `pip install h5netcdf`.

```{code-cell} python
piece = radar["VCP-212/sweep_0"].to_dataset(inherit="all_coords")
piece = piece.sel(vcp_time=slice("2020-08-10T20:00", "2020-08-10T20:30"))
piece = piece[["DBZH", "ZDR", "RHOHV"]]

piece.drop_encoding().to_netcdf("derecho.nc", engine="h5netcdf")
```

`drop_encoding()` is needed. Without it xarray stops with *conflicting _FillValue and missing_value*, because the dataset has [two kinds of NaN](missing-data.md) and a plain file has one.

```{code-cell} python
xr.open_dataset("derecho.nc", engine="h5netcdf").sizes
```

## Zarr

```{code-cell} python
piece.drop_encoding().to_zarr("derecho.zarr", mode="w", consolidated=False)
```

## A smaller file that keeps both kinds of NaN

Open without decoding, and save the original integers. The file is several times smaller, and xarray decodes it when you open it:

```{code-cell} python
from pathlib import Path

codes = xr.open_datatree(
    session.store,
    engine="rustytree",
    chunks=None,
    lazy_indexes=True,
    mask_and_scale=False,
)
small = codes["VCP-212/sweep_0"].to_dataset(inherit="all_coords")
small = small.sel(vcp_time=piece.vcp_time)[["DBZH", "ZDR", "RHOHV"]]
compress = {name: {"zlib": True, "complevel": 4} for name in small.data_vars}
small.to_netcdf("derecho_codes.nc", engine="h5netcdf", encoding=compress)

for name in ("derecho.nc", "derecho_codes.nc"):
    print(f"{name:18}{Path(name).stat().st_size / 1e6:6.1f} MB")
```

```{code-cell} python
again = xr.open_dataset("derecho_codes.nc", engine="h5netcdf")
same = np.allclose(again["DBZH"], piece["DBZH"], equal_nan=True)
print("same values:", same)
```

```{code-cell} python
:tags: [remove-cell]

import shutil

assert same
Path("derecho.nc").unlink()
Path("derecho_codes.nc").unlink()
shutil.rmtree("derecho.zarr")
```

## Cite the data

The `license`, `acknowledgement` and `references` attributes of the dataset say how. The {doc}`/about` page has the citation of Radar DataTree.

```{code-cell} python
print(radar.attrs["license"])
```
