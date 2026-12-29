---
file_format: mystnb
kernelspec:
  name: python3
  display_name: Python 3
---

# Understand missing data

A NaN can mean that there was no rain, that the radar could not tell, or that there was no scan at all. The dataset keeps them apart.

| Question | Look at |
|---|---|
| Is there a scan here? | `scan_kind` |
| Is the volume complete? | `volume_status` of the pattern |
| Why is this gate NaN? | the stored codes, below |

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

## Is there a scan?

Do not test for NaN: on a clear day a good scan is almost all NaN. Use `scan_kind`:

```{code-cell} python
top = radar["VCP-212/sweep_16"].to_dataset()  # 19.5°, the highest
top = top.sel(vcp_time=slice("2020-08-10T19:00", "2020-08-10T23:30"))
kind = top["scan_kind"].load()

names = dict(
    zip(kind.attrs["flag_values"], kind.attrs["flag_meanings"].split(), strict=True)
)
kind.to_series().map(names).value_counts().to_frame("volumes")
```

Before and after the storm the radar skipped the highest angle, because there was nothing up there to see. This is AVSET, {ref}`explained below <avset>`, and nothing is wrong.

| `scan_kind` | A scan? | Meaning |
|---|---|---|
| `regular` | yes | a sweep of the pattern |
| `sails`, `mrle` | yes | an extra sweep |
| `not_scanned` | no | this volume did not plan it |
| `avset` | no | the radar ended the volume early, on purpose |
| `missing` | no | it was planned, but it is lost or damaged in the source file |

To keep only real scans:

```{code-cell} python
real = top.isel(vcp_time=np.isin(kind, [1, 2, 3]))
print(real.sizes["vcp_time"], "of", top.sizes["vcp_time"])
```

(avset)=
## AVSET: when the radar stops early

AVSET means *Automated Volume Scan Evaluation and Termination*. After each sweep above 5°, the radar checks how much echo it found and how strong it is. If there is too little, higher sweeps would see only empty sky. So it ends the volume there and starts the next one.

The gain is time: the radar is back near the ground sooner. The price is that the highest sweeps of that volume do not exist.

Here is the day of the derecho. Each point is one volume:

```{code-cell} python
---
tags: [hide-input]
mystnb:
  code_prompt_show: "Show the code of this figure"
  code_prompt_hide: "Hide the code of this figure"
---

import matplotlib.dates as mdates
import matplotlib.pyplot as plt

day = radar["VCP-212"].to_dataset().sel(vcp_time=slice("2020-08-10T17:00", "2020-08-11T00:30"))
early = day["avset_terminated"].values == 2
minutes = (day["time_coverage_end"] - day["time_coverage_start"]) / np.timedelta64(1, "m")

fig, (top, bottom) = plt.subplots(2, 1, figsize=(9, 5.2), sharex=True, layout="constrained")
for ax, values in ((top, day["top_elevation"]), (bottom, minutes)):
    ax.plot(day.vcp_time[~early], values[~early], "o", ms=6, color="#0A7FB0", label="complete")
    ax.plot(day.vcp_time[early], values[early], "s", ms=5, color="#D9661A", label="ended early by AVSET")
    ax.set_ylim(bottom=0)
    ax.spines[["top", "right"]].set_visible(False)
top.set_title("Highest angle scanned [°]", loc="left")
top.legend(frameon=False, loc="lower right")
bottom.set_title("Length of the volume [minutes]", loc="left")
bottom.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
bottom.set_xlabel("10 August 2020, UTC")
plt.show()
```

While the storm was far away, the radar stopped at 6.4° and a volume took about 3 minutes. As the storm came near, its top was seen at higher and higher angles, until the radar needed all of them. The volumes then took up to 7 minutes, also because SAILS added its [extra sweeps](extra-cuts.md).

This is common. In `VCP-212`, most volumes end early:

```{code-cell} python
ended_early = radar["VCP-212"].to_dataset()["avset_terminated"].load() == 2
print(f"{float(ended_early.mean()):.0%} of the volumes of VCP-212")
```

In your work:

- **To choose volumes**, use `avset_terminated` (2 means ended early) or `top_elevation`, both in the pattern.
- **An `avset` sweep is not zero rain, and not an error.** The radar did not look there. It found little echo just below.
- **For a vertical profile above the radar**, which needs the highest sweep, keep only the volumes that have it: `top_elevation > 19` in `VCP-212`.

Source: Daniel, A. E., J. N. Chrisman, S. D. Smith, and M. W. Miller, [*New WSR-88D Operational Techniques: Responding to Recent Weather Events*](https://www.weather.gov/media/roc/Papers/New_WSR-88D_Techniques_Final.pdf), NOAA Radar Operations Center.

## Why is a gate NaN?

There are two reasons in the source data, and xarray shows both as NaN:

- **below threshold** (code 0): no echo strong enough. For rain, this is a real "nothing here";
- **range folded** (code 1): there was an echo, but the radar could not tell from how far. This is *not* "nothing here".

To see which, open the dataset without decoding:

```{code-cell} python
codes = xr.open_datatree(
    session.store,
    engine="rustytree",
    chunks=None,
    lazy_indexes=True,
    mask_and_scale=False,
)
velocity = codes["VCP-212/sweep_1/VRADH"]
velocity = velocity.sel(vcp_time="2020-08-10T20:20", method="nearest").load()

pd.Series(
    {
        "a value": float((velocity > 1).mean()),
        "below threshold": float((velocity == 0).mean()),
        "range folded": float((velocity == 1).mean()),
    }
).map("{:.0%}".format).to_frame("gates")
```

On a map, the difference is clear. The range-folded gates are inside the storm, where there certainly was something to measure. The ring begins at 162 km, the `unambiguous_range` of this sweep. Echoes from just beyond it arrive together with the strong echoes near the radar from the next pulse:

```{code-cell} python
---
tags: [hide-input]
mystnb:
  code_prompt_show: "Show the code of this figure"
  code_prompt_hide: "Hide the code of this figure"
---

import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch

place = (
    radar["VCP-212/sweep_1"]
    .to_dataset(inherit="all_coords")
    .sel(vcp_time="2020-08-10T20:20", method="nearest")
    .xradar.georeference()
)
kinds = {"a value": "#0A7FB0", "below threshold": "#E2E8F0", "range folded": "#D9661A"}
which = place["VRADH"].copy(data=np.select([velocity == 0, velocity == 1], [1, 2], 0))

fig, ax = plt.subplots(figsize=(6.4, 6))
colors = ListedColormap(list(kinds.values()))
which.plot(x="x", y="y", cmap=colors, vmin=0, vmax=2, ax=ax, add_colorbar=False)
for axis in (ax.xaxis, ax.yaxis):  # metres, written in km
    axis.set_major_formatter(lambda metres, _: f"{metres / 1000:g}")
ax.set(aspect="equal", xlabel="km east of the radar", ylabel="km north of the radar")
ax.set_title("Velocity at 0.5°, 10 August 2020, 20:22 UTC")
ax.legend(
    handles=[Patch(color=color, label=name) for name, color in kinds.items()],
    loc="upper left", bbox_to_anchor=(1, 1), frameon=False,
)
plt.show()
```

```{tip}
This matters for averages. If you count NaN as zero rain, use only the gates with code 0.
```

A ray that the radar did not send also has code 0. Those have no `time`: `sweep["time"].isnull()`.

## Go deeper

- All codes: {doc}`/reference/codes`
- Why a radar has range folding: {doc}`/concepts/measurements`
- How values are stored: {doc}`/concepts/storage`
