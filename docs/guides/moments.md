---
file_format: mystnb
kernelspec:
  name: python3
  display_name: Python 3
---

# Choose the right sweep for each moment

At the lowest angles there are two sweeps, and each is good for different things.

| You want | Moments | At 0.5° use |
|---|---|---|
| rain, hail, type of target | `DBZH`, `ZDR`, `RHOHV`, `PHIDP` | `sweep_0`, surveillance |
| wind, rotation | `VRADH`, `WRADH` | `sweep_1`, Doppler |

```{warning}
The Doppler sweep has a `DBZH` too, but it is not the one to use: it sees less far, and its values can be different by several dB.
```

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

## Let the data tell you

Every sweep says which moments to take from it, in `reference_for`:

```{code-cell} python
rows = []
for k in range(17):
    node = radar[f"VCP-212/sweep_{k}"]
    rows.append(
        {
            "sweep": f"sweep_{k}",
            "angle [°]": round(float(node["sweep_fixed_angle"][0]), 1),
            "role": node.attrs["cut_role"],
            "use it for": ", ".join(node.attrs["reference_for"]),
        }
    )
pd.DataFrame(rows).set_index("sweep")
```

From 1.8° up there is one sweep for each angle, and it gives everything.

## Six moments of one storm

```{code-cell} python
time = "2020-08-10T20:20"
surveillance, doppler = (
    radar[f"VCP-212/{name}"]
    .to_dataset(inherit="all_coords")
    .sel(vcp_time=time, method="nearest")
    .xradar.georeference()
    for name in ("sweep_0", "sweep_1")
)
```

```{code-cell} python
---
tags: [hide-input]
mystnb:
  code_prompt_show: "Show the plotting code"
  code_prompt_hide: "Hide the plotting code"
---

import cmweather  # noqa: F401
import matplotlib.pyplot as plt

panels = [
    (surveillance, "DBZH", "ChaseSpectral", -10, 70),
    (surveillance, "ZDR", "HomeyerRainbow", -2, 6),
    (surveillance, "RHOHV", "Carbone11", 0.7, 1),
    (surveillance, "PHIDP", "PD17", 0, 180),
    (doppler, "VRADH", "balance", -32, 32),
    (doppler, "WRADH", "Carbone11", 0, 12),
]
fig, axes = plt.subplots(2, 3, figsize=(13, 8), sharex=True, sharey=True)
for ax, (scan, name, cmap, low, high) in zip(axes.flat, panels, strict=True):
    scan[name].plot(
        x="x", y="y", cmap=cmap, vmin=low, vmax=high, ax=ax,
        cbar_kwargs={"shrink": 0.8, "label": scan[name].attrs["units"]},
    )
    ax.set(title=name, xlabel="", ylabel="", aspect="equal")
    ax.set(xlim=(-150_000, 150_000), ylim=(-150_000, 150_000))
    for axis in (ax.xaxis, ax.yaxis):  # metres, written in km
        axis.set_major_formatter(lambda metres, _: f"{metres / 1000:g}")
fig.supxlabel("km east of the radar")
fig.supylabel("km north of the radar")
fig.tight_layout()
plt.show()
```

## Velocity has a limit

A Doppler sweep cannot measure speeds above its **Nyquist velocity**. Faster air wraps around and shows with the opposite sign: strong wind toward the radar suddenly looks like wind away from it. This is **aliasing**, and it happens in this storm: the red area west of the radar is wind that blows toward it.

```{code-cell} python
print(f"Limit in this scan: {float(doppler['nyquist_velocity'].max()):.1f} m/s")
```

The dataset keeps the velocity as the radar gave it. Correct it with a dealiasing tool, such as those in [Py-ART](https://arm-doe.github.io/pyart/), before you use it for wind. The limit is stored for each ray because it can change inside one sweep.

## Go deeper

- Why velocity has a limit, with the equations: {doc}`/concepts/measurements`
- A second Doppler sweep that helps against aliasing: {doc}`extra-cuts`
- Angles and roles in the other patterns: {doc}`/reference/vcps`
