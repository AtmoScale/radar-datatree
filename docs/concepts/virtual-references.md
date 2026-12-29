---
file_format: mystnb
kernelspec:
  name: python3
  display_name: Python 3
---

# Virtual references

**If you need a time series of the lowest angle, use a view: `views/sweep_0` for rain, `views/sweep_1` for wind.** This page says why, and what is behind them. For the recipe, go to {doc}`/guides/low-level-series`.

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

## The problem: one series, many places

The dataset is arranged by scan pattern, because scans of the same pattern have the same shape. This is right for the study of a volume. But the lowest sweep exists in every pattern, and severe weather adds SAILS and MRLE repeats, which have their own place.

So a simple question, *"what did the radar see near the ground that day?"*, has its answer in several groups. Here are the lowest scans of the night of the Naperville tornado:

```{code-cell} python
---
tags: [hide-input]
mystnb:
  code_prompt_show: "Show the code of this figure"
  code_prompt_hide: "Hide the code of this figure"
---

import matplotlib.dates as mdates
import matplotlib.pyplot as plt

view = radar["views/sweep_0"].to_dataset(inherit="all_coords")
night = view[["vcp", "scan_kind"]].sel(scan_time=slice("2021-06-20T12:00", "2021-06-21T12:00")).load()
extra = night["scan_kind"].values != 1  # 1 is a regular sweep

rows = {}
for number in np.unique(night["vcp"]):
    rows[f"VCP-{number}/sweep_0"] = (night["vcp"].values == number) & ~extra
    repeats = (night["vcp"].values == number) & extra
    if repeats.any():
        rows[f"VCP-{number}/supplemental/sweep_0"] = repeats
rows["views/sweep_0"] = np.ones(night.sizes["scan_time"], bool)

fig, ax = plt.subplots(figsize=(9, 3))
for name, chosen in rows.items():
    color = "#D9661A" if name.startswith("views") else "#0A7FB0"
    times = night["scan_time"].values[chosen]
    ax.plot(times, [f"{name}  ({chosen.sum()})"] * len(times), "|", color=color, ms=15, mew=1)
ax.invert_yaxis()
ax.margins(y=0.15)
ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
ax.set_title("Lowest scans of 20 to 21 June 2021, UTC. One mark is one scan", loc="left")
ax.spines[["top", "right"]].set_visible(False)
plt.show()
```

Without the last row you would open each group, select in each one, join the pieces and sort them by time. It is easy to forget one, and a series that lacks the SAILS repeats does not look wrong. The view has them all, already in order.

## The idea: an address instead of a copy

One solution is to write all the low scans a second time, in order of time. That is a second copy: more storage, and two versions that can become different.

A view does something else. In each place it holds a **virtual reference**, the address of a piece of data that is already in the dataset. When you read it, you get the original bytes.

```{image} /_static/diagrams/storage.svg
:alt: Chunks are grouped in shards by scan pattern, and a view holds only references to the same chunks in order of time
:width: 100%
```

It works like a playlist. The songs are stored once, and the playlist only says which ones to play and in what order.

You can check that both give the same values:

```{code-cell} python
scan = view.sel(scan_time=slice("2021-06-21T04:00", "2021-06-21T04:10")).isel(scan_time=0)
if int(scan["scan_kind"]) == 1:
    path, where = f"VCP-{int(scan.vcp)}/sweep_0", {}
else:
    path, where = f"VCP-{int(scan.vcp)}/supplemental/sweep_0", {"sequence_number": int(scan.sequence_number)}
original = radar[path].to_dataset().sel(vcp_time=scan.vcp_time.values, **where)

print("from the view:", scan.scan_time.values)
print("from", path)
print("same values: ", np.array_equal(scan["DBZH"], original["DBZH"], equal_nan=True))
```

(why-scan-time)=
## Why `scan_time` and not `vcp_time`

A pattern has one step for each **volume**, so its time axis is `vcp_time`, the moment when the volume began. A view has one step for each **scan**, so its time axis is `scan_time`, the moment when that scan began.

With SAILS, one volume has up to four low scans. All four have the same `vcp_time`:

```{code-cell} python
---
tags: [hide-input]
mystnb:
  code_prompt_show: "Show the code of this figure"
  code_prompt_hide: "Hide the code of this figure"
---

start, end = "2020-08-10T20:15", "2020-08-10T20:43"
some = view[["scan_kind", "vcp_time"]].sel(scan_time=slice(start, end)).load()
regular = some["scan_kind"].values == 1

fig, ax = plt.subplots(figsize=(9, 2.6))
for scan, volume in zip(some["scan_time"].values, some["vcp_time"].values, strict=True):
    ax.plot([volume, scan], [1, 0], color="#94A3B8", lw=1, zorder=1)
ax.scatter(some["vcp_time"], np.ones(some.sizes["scan_time"]), s=90, marker="D", color="#0F2F4D", zorder=2)
times = some["scan_time"].values
ax.scatter(times[regular], 0 * regular[regular], s=70, color="#0A7FB0", label="regular", zorder=2)
ax.scatter(times[~regular], 0 * regular[~regular], s=70, color="#D9661A", label="SAILS", zorder=2)
ax.set_yticks([1, 0], ["vcp_time\n(volume)", "scan_time\n(each scan)"])
ax.set_ylim(-0.4, 1.4)
ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
ax.set_title("Low scans and their volumes, 10 August 2020, UTC", loc="left")
ax.legend(frameon=False, ncols=2, loc="lower right", bbox_to_anchor=(1, 1))
ax.spines[["top", "right"]].set_visible(False)
plt.show()

late = (some["scan_time"] - some["vcp_time"]).max() / np.timedelta64(1, "m")
print(f"The last repeat begins {float(late):.1f} minutes after its volume")
```

If a view used `vcp_time`:

- **four different images would have the same time**, and you could not put them in order or choose one of them;
- **the time would be wrong by several minutes** for the repeats. A storm that moves at 95 km/h travels 8 km in five minutes;
- a movie or a series would stop and jump, although the radar kept looking.

The view still remembers the volume: `vcp`, `vcp_time` and `sequence_number` say where each scan comes from, so you can go back for the higher sweeps.

| You study | Read | Select with |
|---|---|---|
| the lowest sweep in time | `views/sweep_0`, `views/sweep_1` | `scan_time` |
| whole volumes, profiles, several angles together | `VCP-…` | `vcp_time` |

## What you gain

| | Joining the patterns yourself | A view |
|---|---|---|
| Groups to open | one for each pattern, and one more for its repeats | one |
| Scans that you can miss | the patterns and repeats that you did not think of | none: all patterns and repeats are in it |
| Order in time | you sort it | sorted |
| Extra copy of the data | none, but you do the work again in each study | none |
| Reading one scan | one chunk for each moment | the same |

Views do not make one scan faster to read. They remove the work before it, and the mistakes that come with it.

## What it looks like in use

With one time axis, xarray does the rest. Take the derecho of August 2020, and look only along the line that goes from the radar to the west:

```{code-cell} python
storm = view["DBZH"].sel(scan_time=slice("2020-08-10T18:00", "2020-08-10T22:30"))
west = storm.sel(azimuth=270, method="nearest").sel(range=slice(0, 250_000)).load()
print(west.sizes["scan_time"], "scans")
```

```{code-cell} python
---
tags: [hide-input]
mystnb:
  code_prompt_show: "Show the code of this figure"
  code_prompt_hide: "Hide the code of this figure"
---

import cmweather  # noqa: F401

colors = {"cmap": "ChaseSpectral", "vmin": -10, "vmax": 70, "add_colorbar": False}
km = lambda metres, _: f"{metres / 1000:g}"
moments = ["2020-08-10T18:40", "2020-08-10T19:30", "2020-08-10T20:20"]

fig = plt.figure(figsize=(9, 7.6), layout="constrained")
grid = fig.add_gridspec(2, 3, height_ratios=[1, 1.35])
maps = [fig.add_subplot(grid[0, k]) for k in range(3)]
below = fig.add_subplot(grid[1, :])
image = west.plot(x="scan_time", y="range", ax=below, **colors)

for number, (ax, moment) in enumerate(zip(maps, moments, strict=True), start=1):
    scan = storm.sel(scan_time=moment, method="nearest").to_dataset().xradar.georeference()
    scan["DBZH"].plot(x="x", y="y", ax=ax, **colors)
    ax.plot([-250_000, 0], [0, 0], color="black", lw=2)
    ax.plot(0, 0, "o", color="black", ms=7)
    time = scan["scan_time"].values
    ax.set(xlim=(-260_000, 100_000), ylim=(-180_000, 180_000), aspect="equal",
           title=f"{number}.  {pd.Timestamp(time):%H:%M}", xlabel="km from the radar", ylabel="")
    ax.xaxis.set_major_formatter(km)
    ax.yaxis.set_major_formatter(km)
    below.axvline(time, color="black", lw=1.5)
    below.text(time, 253_000, number, ha="center", va="bottom", weight="bold")

box = {"facecolor": "white", "edgecolor": "none", "alpha": 0.9}
below.text(np.datetime64("2020-08-10T18:06"), 135_000, "the storm comes closer", bbox=box)
below.annotate("it reaches the radar", (np.datetime64("2020-08-10T20:46"), 3_000), ha="center",
               xytext=(np.datetime64("2020-08-10T21:20"), 30_000), bbox=box, arrowprops={"arrowstyle": "->", "lw": 1.5})
below.yaxis.set_major_formatter(km)
below.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
below.tick_params(axis="x", rotation=0)
below.set(xlabel="10 August 2020, UTC", ylabel="km from the radar, on the black line", ylim=(0, 250_000))
below.set_title("The black line of every scan, side by side", pad=20)
fig.colorbar(image, ax=[*maps, below], label="Reflectivity [dBZ]", shrink=0.6, aspect=30)
plt.show()
```

**How to read it.** The maps show three scans. The dot is the radar, and the black line goes 250 km to the west. The image below keeps only that line: **each column is the black line of one scan**, with the radar at the bottom and the far end at the top. The columns are in order of time, and 1, 2 and 3 are the three maps.

The red band goes down because the storm comes closer in each scan. It covers the last 250 km in a little more than two and a half hours, about 95 km/h, and arrives at the radar at about 20:45. From 20:15 the columns are narrower, because SAILS adds scans. The blue dots near the radar, before the storm, are weak echoes and not rain.

## Which view to use

| You want | Use | It has |
|---|---|---|
| rain, hail, type of target at the lowest angle | `views/sweep_0` | `DBZH`, `ZDR`, `RHOHV`, `PHIDP`, `CCORH` |
| wind at the lowest angle | `views/sweep_1` | `VRADH`, `WRADH`, and a `DBZH` that sees less far |
| higher angles, or whole volumes | the patterns, `VCP-…` | everything |

At KLOT, every scan of both views is at 0.5°.

```{code-cell} python
pd.Series(
    {
        name: f"{radar[f'views/{name}'].sizes['scan_time']:,} scans, "
        f"{np.unique(radar[f'views/{name}/sweep_fixed_angle'].values.round(1))}°"
        for name in ("sweep_0", "sweep_1")
    }
).to_frame("KLOT")
```

## What to keep in mind

- **Select with a period, `slice(start, end)`.** A few times are repeated, because the source has the same volume twice, so `method="nearest"` does not work on a whole view. Select a period first.
- **The steps are not equal.** A scan can come after one minute or after ten. For a mean or a total in time, give each scan the weight of the time it stands for. A simple mean counts severe weather more, because the radar scans more often then.
- **The angle comes from the pattern.** `views/sweep_0` is the first sweep of every pattern. For another radar, check `sweep_fixed_angle` first.
- **Opening needs one more permission.** Icechunk follows an address only if you allow it. The first cell of this page has the lines.
- **A year is still a lot of scans.** A view makes the series simple, but reading one point needs the whole scans that contain it: {doc}`/guides/performance`.
- **It avoids a second copy, not the first.** The references point to data that was already converted from the source files.

In V1, the separate dataset `KLOT-lowsweeps` has this role. In V2 the views are inside the dataset, so they always belong to the same version.

## Go deeper

- The recipe, step by step: {doc}`/guides/low-level-series`
- Chunks and shards: {doc}`storage`
- Virtual references in [Icechunk](https://icechunk.io/)
