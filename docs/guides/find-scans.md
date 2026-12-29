---
file_format: mystnb
kernelspec:
  name: python3
  display_name: Python 3
---

# Find scans

Each pattern has one row per volume, with facts about it: when it started, how high it went, whether it is complete. You can search these facts in a moment, because no radar image is read.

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

```{tip}
Do you only need the lowest sweep? Then you do not have to look in every pattern. Use the [view](low-level-series.md), which has all of them in order of time.
```

## By date, in every pattern

The radar changes pattern with the weather, so look in all of them:

```{code-cell} python
def find_volumes(radar, start, end):
    """One row per volume between two times, whatever the pattern was."""
    columns = ["n_sails_inserts", "top_elevation", "volume_status"]
    tables = []
    for name in radar.children:
        if not name.startswith("VCP-"):
            continue
        volumes = radar[name].to_dataset()[columns].sel(vcp_time=slice(start, end))
        if volumes.sizes["vcp_time"]:
            table = volumes.reset_coords(drop=True).to_dataframe()
            table.insert(0, "pattern", name)
            tables.append(table)
    return pd.concat(tables).sort_index() if tables else pd.DataFrame()


volumes = find_volumes(radar, "2021-06-20T12:00", "2021-06-21T12:00")
volumes
```

That night a tornado hit Naperville, near Chicago. The radar used more than one pattern, so looking only in `VCP-212` would miss part of the event:

```{code-cell} python
times = volumes.index.to_series().groupby(volumes["pattern"])
times.agg(["size", "min", "max"]).set_axis(["volumes", "first", "last"], axis=1)
```

```{code-cell} python
---
tags: [hide-input]
mystnb:
  code_prompt_show: "Show the code of this figure"
  code_prompt_hide: "Hide the code of this figure"
---

import matplotlib.dates as mdates
import matplotlib.pyplot as plt

fig, ax = plt.subplots(figsize=(9, 2.2))
ax.plot(volumes.index, volumes["pattern"], "|", color="#0A7FB0", ms=16, mew=1.2)
ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b\n%H:%M"))
ax.set_title("One mark for each volume, 20 to 21 June 2021 (UTC)", loc="left")
ax.margins(y=0.4)
ax.spines[["top", "right"]].set_visible(False)
plt.show()
```

## The volume nearest to a time

```{code-cell} python
wanted = pd.Timestamp("2021-06-21T04:00")
nearest = volumes.iloc[abs(volumes.index - wanted).argmin()]
print(nearest["pattern"], nearest.name)
```

The pattern and the time are all you need to read the scan:

```{code-cell} python
def low_scan(volume):
    """The lowest reflectivity scan of one row of the table."""
    sweep = radar[f"{volume['pattern']}/sweep_0"].to_dataset(inherit="all_coords")
    return sweep[["DBZH"]].sel(vcp_time=volume.name).xradar.georeference()


hours = pd.to_datetime(["2021-06-21T03:30", "2021-06-21T04:00", "2021-06-21T04:30"])
scans = [low_scan(volumes.iloc[abs(volumes.index - hour).argmin()]) for hour in hours]
```

```{code-cell} python
---
tags: [hide-input]
mystnb:
  code_prompt_show: "Show the code of this figure"
  code_prompt_hide: "Hide the code of this figure"
---

import cmweather  # noqa: F401

fig, axes = plt.subplots(1, 3, figsize=(12, 4.4), sharey=True, layout="constrained")
for ax, scan in zip(axes, scans, strict=True):
    image = scan["DBZH"].plot(
        x="x", y="y", cmap="ChaseSpectral", vmin=-10, vmax=70, ax=ax, add_colorbar=False
    )
    ax.plot(0, 0, "k^", ms=6)
    ax.set(xlim=(-80_000, 80_000), ylim=(-80_000, 80_000), aspect="equal", xlabel="", ylabel="")
    for axis in (ax.xaxis, ax.yaxis):  # metres, written in km
        axis.set_major_formatter(lambda metres, _: f"{metres / 1000:g}")
    ax.set_title(f"{scan.vcp_time.dt.strftime('%H:%M').item()} UTC")
fig.colorbar(image, ax=axes, label="dBZ", shrink=0.8)
fig.supxlabel("km east of the radar (triangle)")
axes[0].set_ylabel("km north of the radar")
plt.show()
```


## By what the radar was doing

For example, the volumes of `VCP-212` in which the radar went back three times to the lowest angle, which it does when severe weather is near:

```{code-cell} python
root = radar["VCP-212"].to_dataset()
busy = root["vcp_time"].where(root["n_sails_inserts"].load() == 3, drop=True)
print(busy.size, "volumes")
busy.dt.year.to_series().value_counts().sort_index().rename("volumes").to_frame()
```

## Leave out damaged volumes

`volume_status` is 0 for a volume with nothing to report. **Do not keep only the zeros**: some flags are only notes, and the data is good. In `VCP-12` they mark almost half of the volumes.

Choose the problems that matter to you instead:

```{code-cell} python
def has_flag(variable, *names):
    """True where any of the named flags is set."""
    meanings = variable.attrs["flag_meanings"].split()
    masks = dict(zip(meanings, variable.attrs["flag_masks"], strict=True))
    return (variable & sum(masks[name] for name in names)) > 0


status = radar["VCP-12"].to_dataset()["volume_status"].load()
damaged = has_flag(
    status, "partial_start", "partial_end", "incomplete_cut", "corrupt", "unreadable"
)
pd.Series(
    {
        "volumes": status.size,
        "status is not 0": int((status != 0).sum()),
        "really damaged": int(damaged.sum()),
    }
).to_frame("VCP-12")
```

The flags are listed in {ref}`volume-status`.

## Go deeper

- Every variable of a volume: {doc}`/reference/variables`
- Why each pattern has its own time axis: {doc}`/concepts/data-model`
