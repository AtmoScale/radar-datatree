---
file_format: mystnb
kernelspec:
  name: python3
  display_name: Python 3
---

# Scan patterns at KLOT

The patterns in the dataset, and the angle and role of each sweep. This page is made from the dataset itself.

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

## Patterns

```{code-cell} python
---
tags: [hide-input]
mystnb:
  code_prompt_show: "Show the code of this table"
  code_prompt_hide: "Hide the code of this table"
---

patterns = sorted((n for n in radar.children if n.startswith("VCP-")), key=lambda n: int(n[4:]))
rows = []
for name in patterns:
    group = radar[name]
    times = group["vcp_time"].values
    extra = {
        kind: [int(node.sizes["sequence_number"]) for node in group[kind].children.values()]
        for kind in ("supplemental", "mpda")
        if kind in group.children
    }
    rows.append(
        {
            "pattern": name,
            "sweeps": sum(child.startswith("sweep_") for child in group.children),
            "volumes": f"{len(times):,}",
            "first": str(times[0])[:10],
            "last": str(times[-1])[:10],
            "most SAILS repeats": max(extra.get("supplemental", [0])),
            "optional MPDA": "yes" if "mpda" in extra else "",
        }
    )
pd.DataFrame(rows).set_index("pattern")
```

## When each one was used

```{code-cell} python
---
tags: [hide-input]
mystnb:
  code_prompt_show: "Show the code of this figure"
  code_prompt_hide: "Hide the code of this figure"
---

import matplotlib.pyplot as plt

months = pd.DataFrame(
    {
        name: pd.Series(1, index=radar[name]["vcp_time"].values).resample("MS").sum()
        for name in patterns
    }
).fillna(0)
share = 100 * months.div(months.sum(axis=1), axis=0)

fig, ax = plt.subplots(figsize=(9, 4.2))
image = ax.pcolormesh(
    share.index, share.columns, share.where(share > 0).T, cmap="Blues", vmin=0, vmax=100
)
fig.colorbar(image, ax=ax, label="% of the volumes of the month", ticks=range(0, 101, 20))
ax.invert_yaxis()
ax.set_title("Scan patterns at KLOT, month by month", loc="left")
ax.spines[["top", "right"]].set_visible(False)
plt.show()
```

The patterns themselves changed: in 2018 `VCP-35` and `VCP-215` took the place of `VCP-32`, `VCP-21` and `VCP-11`. A study of many years has to read several of them, or use a [view](/guides/low-level-series.md).

`VCP-112` and `VCP-121` always have the extra Doppler sweeps, as regular sweeps.

## Sweeps of each pattern

**S** is surveillance, **D** is Doppler, **M** is a second Doppler sweep (MPDA) and **B** is batch, one sweep with everything. The number is the angle in degrees.

```{code-cell} python
---
tags: [hide-input]
mystnb:
  code_prompt_show: "Show the code of this table"
  code_prompt_hide: "Hide the code of this table"
---

letters = {"surveillance": "S", "doppler": "D", "mpda": "M", "batch": "B", "staggered": "T"}
columns = {}
for name in patterns:
    cells = {}
    for child, node in radar[name].children.items():
        if child.startswith("sweep_"):
            angle = round(float(node["sweep_fixed_angle"][0]), 2)
            cells[int(child[6:])] = f"{angle:g} {letters[node.attrs['cut_role']]}"
    columns[name[4:]] = cells
table = pd.DataFrame(columns).sort_index().fillna("")
table.index = [f"sweep_{k}" for k in table.index]
table
```

## Size of a sweep

| Sweeps | Rays | Gates | Reaches |
|---|---|---|---|
| surveillance, lowest angles | 720 | 1,832 | 460 km |
| Doppler, lowest angles | 720 | 1,192 | 300 km |
| middle angles | 360 | 1,832 to 936 | 460 to 236 km |
| high angles | 360 | 936 to 468 | 236 to 119 km |

Every gate is 250 m long.
