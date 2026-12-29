---
file_format: mystnb
kernelspec:
  name: python3
  display_name: Python 3
---

# Follow a place in time

The lowest sweep is the one most studies need, but it is spread over the patterns, and in severe weather there are extra ones in the middle of a volume. **Views** put them all in one place, in order of time.

| View | Holds | For |
|---|---|---|
| `views/sweep_0` | every surveillance scan at the lowest angle | rain and polarimetric moments |
| `views/sweep_1` | every Doppler scan at the lowest angle | wind |

To read a view, open the dataset with one more permission. Expand the code to see it.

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
# The views point to other data of the dataset: allow icechunk to follow them.
access = icechunk.containers_credentials(
    {
        "s3://nexrad-arco/v2/materialized/KLOT/": icechunk.s3_anonymous_credentials()
    }
)
session = icechunk.Repository.open(
    storage, authorize_virtual_chunk_access=access
).readonly_session("main")
radar = xr.open_datatree(
    session.store, engine="rustytree", chunks=None, lazy_indexes=True
)
```

```{code-cell} python
view = radar["views/sweep_0"].to_dataset(inherit="all_coords")
print(f"{view.sizes['scan_time']:,} scans")
print(str(view.scan_time.values[0])[:10], "to", str(view.scan_time.values[-1])[:10])
```

```{important}
In a view the time axis is `scan_time`, the start of **each scan**. In a pattern it is `vcp_time`, the start of the volume. Always select in a view with `scan_time`. {ref}`Why? <why-scan-time>`
```

## Reflectivity over one point

Choose the time first, then the point. Only then is anything read:

```{code-cell} python
storm = view.sel(scan_time=slice("2020-08-10T18:00", "2020-08-10T22:30"))
series = storm["DBZH"].sel(azimuth=20, range=50_000, method="nearest").load()
series.sizes
```

```{code-cell} python
---
tags: [hide-input]
mystnb:
  code_prompt_show: "Show the plotting code"
  code_prompt_hide: "Hide the plotting code"
---

import matplotlib.dates as mdates
import matplotlib.pyplot as plt

extra = storm["scan_kind"].values != 1  # 1 is a regular scan
fig, ax = plt.subplots(figsize=(8, 3.6))
ax.plot(series.scan_time, series, color="#CBD5E1", zorder=1)
ax.scatter(series.scan_time[~extra], series[~extra], s=22, color="#0E7490", label="regular")
ax.scatter(series.scan_time[extra], series[extra], s=22, color="#F08F2E", label="extra")
ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
ax.set(
    ylabel="Reflectivity [dBZ]",
    xlabel="10 August 2020, UTC",
    title="50 km from KLOT, toward 20° (north-northeast)",
)
ax.legend(frameon=False)
ax.spines[["top", "right"]].set_visible(False)
plt.show()
```

The derecho arrives a little after 20:45. From 20:30 the radar adds extra low scans, and the points get closer together.

```{note}
Reading one point costs the same as reading the whole scans that contain it. A few hours take seconds, and a year takes much longer. See {doc}`performance`.
```

## Where does a scan come from?

Each scan remembers its pattern and its volume, so you can go back for the higher sweeps:

```{code-cell} python
one = storm.isel(scan_time=storm["scan_kind"].values != 1).isel(scan_time=0)  # an extra scan
print("scan started  ", one.scan_time.values)
print("volume started", one.vcp_time.values)

volume = radar[f"VCP-{int(one.vcp)}"].sel(vcp_time=one.vcp_time.values)
print("highest angle ", round(float(volume["top_elevation"]), 1), "degrees")
```

## Go deeper

- Get these scans as training batches: {doc}`machine-learning`
- Why views exist, and how they work without a copy: {doc}`/concepts/virtual-references`
- What the extra scans are: {doc}`extra-cuts`
