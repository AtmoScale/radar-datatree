---
file_format: mystnb
kernelspec:
  name: python3
  display_name: Python 3
---

# Quickstart

In five minutes you will open 15 years of radar data and plot a storm. [Install the packages](installation.md) first.

## 1. Connect

```{code-cell} python
import warnings

import icechunk
import xarray as xr

# Two harmless warnings, about empty gates and about plots of round data.
warnings.filterwarnings("ignore", message=".*(multiple fill values|cell centers)")

storage = icechunk.s3_storage(
    bucket="nexrad-arco",
    prefix="v2/materialized/KLOT",  # KLOT is the radar near Chicago
    region="us-east-1",
    anonymous=True,  # public data, no account needed
)
# Lets the ready-made time series of step 4 point to data in the same dataset
access = icechunk.containers_credentials(
    {"s3://nexrad-arco/v2/materialized/KLOT/": icechunk.s3_anonymous_credentials()}
)
repo = icechunk.Repository.open(storage, authorize_virtual_chunk_access=access)
session = repo.readonly_session("main")
radar = xr.open_datatree(
    session.store, engine="rustytree", chunks=None, lazy_indexes=True
)

print(radar.attrs["title"])
print(list(radar.children))
```

`radar` now holds the whole dataset, but nothing has been downloaded except its description. Data is read only when you use it.

Each `VCP-…` is a **scan pattern**: a recipe of angles that the radar repeats every few minutes. `VCP-212` is a common one for storms.

## 2. Choose a scan

A pattern is made of **sweeps**, one turn of the antenna at one angle. `sweep_0` is the lowest one, closest to the ground.

On 10 August 2020 a line of destructive winds, a [derecho](https://www.weather.gov/dvn/summary_081020), crossed the Midwest. Take the scan nearest to 20:20 UTC:

```{code-cell} python
import xradar  # adds .xradar to xarray objects

sweep = radar["VCP-212/sweep_0"].to_dataset(inherit="all_coords")
scan = sweep.sel(vcp_time="2020-08-10T20:20", method="nearest")
scan = scan.xradar.georeference()  # adds x and y, in metres from the radar
scan["DBZH"]
```

`DBZH` is **reflectivity**: how strong the echo is. Light rain is about 20 dBZ, and heavy rain is above 45.

`inherit="all_coords"` brings along the position of the radar, which `georeference()` needs.

## 3. Plot it

```{code-cell} python
import cmweather  # color maps for radar
import matplotlib.pyplot as plt

fig, ax = plt.subplots(figsize=(7.5, 6))
scan["DBZH"].plot(x="x", y="y", cmap="ChaseSpectral", vmin=-10, vmax=70, ax=ax)
ax.set(
    title=f"KLOT, {str(scan.scan_time.values)[:16]} UTC",
    xlabel="km east of the radar",
    ylabel="km north of the radar",
    xlim=(-200_000, 200_000),
    ylim=(-200_000, 200_000),
    aspect="equal",
)
# x and y are in metres: write the ticks in km
for axis in (ax.xaxis, ax.yaxis):
    axis.set_major_formatter(lambda metres, _: f"{metres / 1000:g}")
plt.show()
```

The radar is at the center. The red and orange arc to the west is the front of the storm, about to reach it.

That is all: you read one scan out of more than a million, and no file was saved.

## 4. Follow the lowest sweep in time

For a time series near the ground, do not collect the lowest sweep of each pattern. It is ready for you in `views/sweep_0`: **every low scan since 2011, in order of time.**

```{code-cell} python
view = radar["views/sweep_0"].to_dataset(inherit="all_coords")
place = view["DBZH"].sel(azimuth=270, range=100_000, method="nearest")  # 100 km to the west
storm = place.sel(scan_time=slice("2020-08-10T18:00", "2020-08-10T22:30"))

fig, ax = plt.subplots(figsize=(8, 3.5))
storm.plot(x="scan_time", marker="o", ms=4, color="#0A7FB0", ax=ax)
ax.set(title="100 km west of the radar", xlabel="UTC", ylabel="Reflectivity [dBZ]")
plt.show()
```

Each dot is one scan. The storm arrives at about 19:35, with the strongest echoes in its first 15 minutes, and it is gone by 21:35. Where there is no dot, the radar saw no echo.

The time axis here is `scan_time`, the start of **each scan**, and not `vcp_time`, the start of the volume. In severe weather one volume has several low scans, and each needs its own time. {doc}`concepts/virtual-references` explains it, and how this works without a second copy of the data.

## Try it yourself

- Change the time to `"2020-08-10T20:50"` and run steps 2 and 3 again. The storm is now over the radar.
- Change `"DBZH"` to `"RHOHV"` with `vmin=0.7, vmax=1`. [Which moment shows what](guides/moments.md) explains it.
- If your own date returns a scan from another day, the radar was using another pattern. [Find scans](guides/find-scans.md) shows how to look in all of them.

## Next

New to radar
: {doc}`radar-basics` explains sweeps, patterns and moments with pictures.

Ready to work
: The {doc}`guides/index` answer one question each.

Curious
: {doc}`concepts/data-model` explains why the data has this shape.
