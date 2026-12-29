---
file_format: mystnb
kernelspec:
  name: python3
  display_name: Python 3
---

# Use the extra sweeps

In severe weather the radar can break its pattern to look again near the ground.

| Name | What the radar does | Where it is |
|---|---|---|
| **SAILS** | repeats the lowest angle, 1 to 3 times in a volume | `supplemental/sweep_0`, `supplemental/sweep_1` |
| **MRLE** | repeats the lowest 2 to 4 angles, once | `supplemental/sweep_0` to `sweep_6` |
| **MPDA** | adds a second Doppler sweep at the same angle, to measure faster winds | `mpda/sweep_1`, `mpda/sweep_3`, `mpda/sweep_5` |

`supplemental/sweep_k` always repeats `sweep_k`. If you only want every low scan in order of time, use a [view](low-level-series.md) instead.

The radar can also do the opposite, and skip high angles to finish sooner. That is **AVSET**: {ref}`avset`.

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

## See it in one volume

This is one volume during the derecho of August 2020. Each bar is one sweep, from its first ray to its last. While it climbs, the radar goes back three times to look near the ground:

```{code-cell} python
---
tags: [hide-input]
mystnb:
  code_prompt_show: "Show the code of this figure"
  code_prompt_hide: "Hide the code of this figure"
---

import matplotlib.pyplot as plt

pattern = radar["VCP-212"]
when = "2020-08-10T20:20"


def sweeps_of(group, label):
    """Start, end and angle of every sweep of a group that was scanned."""
    rows = []
    for name, node in group.children.items():
        if not name.startswith("sweep_"):
            continue
        sweep = node.to_dataset().sel(vcp_time=when, method="nearest")
        repeats = sweep.sizes.get("sequence_number", 1)
        for k in range(repeats):
            one = sweep.isel(sequence_number=k) if "sequence_number" in sweep.sizes else sweep
            if int(one["scan_kind"]) in (1, 2, 3):
                start, end = one["scan_time"].values, one["time"].max().values
                rows.append((label, start, end, float(one["sweep_fixed_angle"])))
    return rows


rows = sweeps_of(pattern, "regular") + sweeps_of(pattern["supplemental"], "extra (SAILS)")
table = pd.DataFrame(rows, columns=["kind", "start", "end", "angle"])
begin = table["start"].min()
minutes = (table[["start", "end"]] - begin) / pd.Timedelta(minutes=1)

fig, ax = plt.subplots(figsize=(9, 4))
for kind, color in {"regular": "#0A7FB0", "extra (SAILS)": "#D9661A"}.items():
    rows = table["kind"] == kind
    ax.hlines(table["angle"][rows], minutes["start"][rows], minutes["end"][rows], color=color, lw=6, label=kind)
ax.set(xlabel="Minutes since the volume began", ylabel="Angle above the horizon [°]", ylim=(-0.5, 21))
ax.legend(frameon=False, loc="upper left")
ax.set_title(f"VCP-212, volume of {begin:%d %B %Y, %H:%M} UTC", loc="left")
ax.spines[["top", "right"]].set_visible(False)
plt.show()
```

At each low angle there are two bars, one after the other: surveillance, then Doppler.

## SAILS

These sweeps have one more dimension, `sequence_number`: 1 is the first extra scan of the volume, 2 the second, 3 the third.

```{code-cell} python
extra = radar["VCP-212/supplemental/sweep_0"].to_dataset(inherit="all_coords")
extra = extra.sel(vcp_time=slice("2020-08-10T20:10", "2020-08-10T20:30"))
extra["scan_time"].to_pandas()
```

Each row is a volume. Where the time is `NaT`, there was no extra scan. This is normal: the place exists in every volume so that all have the same shape.

Here is the volume of 20:22, the third row. On the left is the regular sweep, and then its three SAILS repeats, all at 0.5°:

```{code-cell} python
regular = radar["VCP-212/sweep_0"].to_dataset(inherit="all_coords")
regular = regular.sel(vcp_time="2020-08-10T20:22", method="nearest")
volume = extra.sel(vcp_time="2020-08-10T20:22", method="nearest")

scans = {"Regular": regular}
for number in (1, 2, 3):
    scans[f"SAILS {number}"] = volume.sel(sequence_number=number)
```

```{code-cell} python
---
tags: [hide-input]
mystnb:
  code_prompt_show: "Show the code of this figure"
  code_prompt_hide: "Hide the code of this figure"
---

import cmweather  # noqa: F401


def show(scan, ax, title, line, limits):
    """Map of the reflectivity of one scan, with a dashed line as a fixed mark."""
    near = scan[["DBZH", "scan_time"]].sel(range=slice(0, 90_000))  # only what the map shows
    scan = near.xradar.georeference()
    image = scan["DBZH"].plot(
        x="x", y="y", cmap="ChaseSpectral", vmin=-10, vmax=70, ax=ax, add_colorbar=False
    )
    ax.axvline(line, color="black", ls="--", lw=1.2)
    ax.plot(0, 0, "k^", ms=7)
    ax.set(aspect="equal", xlabel="", ylabel="", **limits)
    ax.set_title(f"{title}\n{scan['scan_time'].dt.strftime('%H:%M:%S').item()} UTC")
    for axis in (ax.xaxis, ax.yaxis):  # metres, written in km
        axis.set_major_formatter(lambda metres, _: f"{metres / 1000:g}")
    return image


fig, axes = plt.subplots(1, 4, figsize=(14, 4), sharey=True, layout="constrained")
limits = {"xlim": (-60_000, 30_000), "ylim": (-45_000, 45_000)}
for ax, (name, scan) in zip(axes, scans.items(), strict=True):
    image = show(scan, ax, name, -20_000, limits)
fig.colorbar(image, ax=axes, label="Reflectivity [dBZ]", shrink=0.85)
fig.supxlabel("km east of the radar (triangle)")
fig.supylabel("km north of the radar")
plt.show()
```

The dashed line is always 20 km west of the radar. The front of the storm crosses it and is several kilometres closer by the last repeat. With SAILS, the radar looked near the ground four times in this volume, instead of once.

`scan_kind` says what each place holds. This small function turns codes into words, and works for any variable with codes:

```{code-cell} python
def words(variable):
    """The codes of a variable, as words."""
    meanings = variable.attrs["flag_meanings"].split()
    names = dict(zip(variable.attrs["flag_values"], meanings, strict=True))
    return variable.to_pandas().map(names.get)


words(extra["scan_kind"])
```

Take the second extra scan of the last volume:

```{code-cell} python
scan = extra.isel(vcp_time=-1).sel(sequence_number=2).xradar.georeference()
print(scan["scan_time"].values)
```

Its velocity is at the same `sequence_number` of `supplemental/sweep_1`.

## MRLE

MRLE repeats several low angles, not only the lowest one. It was designed for lines of storms, where small rotations form quickly near the ground. This line of storms crossed the radar on 10 June 2026, and the radar repeated four angles:

```{code-cell} python
when = "2026-06-10T21:05"
pairs = {}
for k in (0, 2, 4, 6):  # surveillance sweeps at 0.5°, 0.9° and 1.3°, and the 1.8° sweep
    first = radar[f"VCP-212/sweep_{k}"].to_dataset(inherit="all_coords")
    again = radar[f"VCP-212/supplemental/sweep_{k}"].to_dataset(inherit="all_coords")
    pairs[k] = (
        first.sel(vcp_time=when, method="nearest"),
        again.sel(vcp_time=when, method="nearest").sel(sequence_number=1),
    )
```

```{code-cell} python
---
tags: [hide-input]
mystnb:
  code_prompt_show: "Show the code of this figure"
  code_prompt_hide: "Hide the code of this figure"
---

fig, axes = plt.subplots(2, 4, figsize=(14, 7.6), sharex=True, sharey=True, layout="constrained")
limits = {"xlim": (-40_000, 60_000), "ylim": (-50_000, 50_000)}
for column, (first, again) in zip(axes.T, pairs.values(), strict=True):
    angle = f"{float(first['sweep_fixed_angle']):.1f}°"
    show(first, column[0], f"Regular, {angle}", 20_000, limits)
    image = show(again, column[1], f"MRLE, {angle}", 20_000, limits)
fig.colorbar(image, ax=axes, label="Reflectivity [dBZ]", shrink=0.6)
fig.supxlabel("km east of the radar (triangle)")
fig.supylabel("km north of the radar")
plt.show()
```

Each column is one angle: first the regular sweep, and below it the repeat. About three minutes pass between them, and the line of storms has moved east. The dashed line is always 20 km east of the radar. The Doppler sweeps are repeated too, in `supplemental/sweep_1`, `sweep_3` and `sweep_5`.

## MPDA

MPDA is rare at Chicago. Find the volumes that have it:

```{code-cell} python
root = radar["VCP-212"].to_dataset()
with_mpda = root["vcp_time"].where(root["mpda_vcp"].load() == 1, drop=True)
print(with_mpda.size, "volumes, the last at", str(with_mpda.values[-1])[:16])
```

Here `sequence_number` 0 goes with the regular sweep, and 1, 2, 3 go with the SAILS repeats. The two sweeps of a pair have different speed limits, which is what makes them useful together:

```{code-cell} python
when = with_mpda.values[5]
first = radar["VCP-212/sweep_1"].to_dataset().sel(vcp_time=when)
second = radar["VCP-212/mpda/sweep_1"].to_dataset().sel(vcp_time=when, sequence_number=0)
for name, sweep in {"first": first, "second": second}.items():
    print(f"{name:7}{float(sweep['nyquist_velocity'].max()):.1f} m/s")
```

```{warning}
`VCP-112` and `VCP-121` **always** scan the extra Doppler sweeps, so there they are regular sweeps, such as `VCP-112/sweep_2`, and not under `mpda/`. To find them in any pattern, look for `cut_role` 3 where `scan_kind` is 1, 2 or 3.
```

## Go from a sweep to its extra ones

You do not need to build the paths by hand:

```{code-cell} python
attrs = radar["VCP-212/sweep_1"].attrs
print(attrs.get("supplemental_node"), attrs.get("mpda_node"), attrs["pairs_with"])
```

Use `.get()`, because a sweep that has no extra ones does not have the attribute.

## Sources

The Radar Operations Center of the National Weather Service describes these techniques:

- SAILS: Daniel, A. E., J. N. Chrisman, S. D. Smith, and M. W. Miller, [*New WSR-88D Operational Techniques: Responding to Recent Weather Events*](https://www.weather.gov/media/roc/Papers/New_WSR-88D_Techniques_Final.pdf).
- MRLE: [*Mid-Volume Rescan of Low-Level Elevations: General Description*](https://roc.noaa.gov/public-documents/engineering-branch/new-technology/mrle/level-two/pdf/MRLE_General_Description_Doc_May_2016_V01.pdf), 2016.
- MPDA: Zittel, W. D., [*Theory and Concept of Operations for Multi-PRF Dealiasing Algorithm's VCP 112*](https://roc.noaa.gov/WSR88D/PublicDocs/NewTechnology/Theory_ConOps_VCP112.pdf), 2019.

## Go deeper

- Which patterns have extra sweeps, and how many: {doc}`/reference/vcps`
- `scan_kind` and `cut_role`: {doc}`/reference/codes`
