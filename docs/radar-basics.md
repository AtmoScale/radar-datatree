---
file_format: mystnb
kernelspec:
  name: python3
  display_name: Python 3
---

# Radar basics

What you need to know to use the data, and no more. If you already work with radar, go to {doc}`concepts/data-model`.

## How a radar scans

The antenna turns in a full circle at a fixed angle above the horizon. One turn is a **sweep** (also called a cut). Then it tilts up and turns again. After 7 to 20 sweeps it has scanned the sky around it, which is one **volume**, and it starts over. A volume takes from 4 to 10 minutes.

```{code-cell} python
---
tags: [hide-input]
mystnb:
  code_prompt_show: "Show the code of this figure"
  code_prompt_hide: "Hide the code of this figure"
---

import matplotlib.pyplot as plt
import numpy as np

angles = [0.5, 0.9, 1.3, 1.8, 2.4, 3.1, 4.0, 5.1, 6.4, 8.0, 10.0, 12.5, 15.6, 19.5]
distance = np.linspace(0, 230, 400)  # km along the beam
earth = 6371 * 4 / 3  # usual correction for the bending of the beam

fig, ax = plt.subplots(figsize=(8, 4))
for angle in angles:
    tilt = np.deg2rad(angle)
    height = (
        np.sqrt(distance**2 + earth**2 + 2 * distance * earth * np.sin(tilt)) - earth
    )
    ax.plot(
        distance * np.cos(tilt),
        height,
        lw=2.5 if angle == 0.5 else 1,
        color="#0E7490" if angle == 0.5 else "#94A3B8",
    )
ax.annotate("0.5°, the lowest sweep", (170, 3.3), (115, 0.6), color="#0E7490")
ax.annotate("19.5°, the highest", (45, 15.2), (6, 16.2), color="#4A5C6E")
ax.set(
    xlabel="Distance from the radar [km]",
    ylabel="Height above the radar [km]",
    xlim=(0, 230),
    ylim=(0, 18),
    title="Center of the beam in each sweep of VCP-212",
)
ax.spines[["top", "right"]].set_visible(False)
plt.show()
```

Two things follow from this picture:

- **Far from the radar, even the lowest sweep is high up.** At 170 km it is about 3 km above the ground, so it can miss what happens below.
- **Near the radar, only the high sweeps see the top of a storm.**

## Scan patterns (VCP)

The list of angles is a **Volume Coverage Pattern**, or VCP. The operators change it with the weather: patterns such as `VCP-212` and `VCP-215` for storms and rain, and slower ones such as `VCP-35` for clear air.

This is why the dataset starts with a list of `VCP-…` groups. At any moment the radar is using one of them. {doc}`reference/vcps` lists the angles of each.

## What is measured

Each sweep is a grid of **azimuth** (the direction, in degrees from north) and **range** (the distance, in metres). In each cell, or **gate**, there are several measurements called **moments**:

| Name | Measures | Useful for |
|---|---|---|
| `DBZH` | strength of the echo, in dBZ | where it rains, and how hard |
| `VRADH` | speed toward (−) or away from (+) the radar | wind, rotation |
| `WRADH` | how mixed those speeds are | turbulence |
| `ZDR` | whether the targets are flat or round | big drops, hail |
| `RHOHV` | how alike the targets are, from 0 to 1 | rain or something else: hail, birds, debris |
| `PHIDP` | delay between two polarizations | heavy rain along the path |

## Two sweeps at the same angle

The lowest angles are scanned twice, because one setting cannot measure everything well:

- a **surveillance** sweep sees far, and gives the best `DBZH` and polarimetric moments;
- a **Doppler** sweep gives the velocity, but sees less far.

So `sweep_0` and `sweep_1` are both at 0.5°. Take reflectivity from the first and velocity from the second. {doc}`guides/moments` shows how.

## Extra low sweeps

In severe weather, waiting five minutes for the next low sweep is too long. The radar can then go back down in the middle of a volume. This is called **SAILS** or **MRLE**, and those extra sweeps have their own place in the tree: {doc}`guides/extra-cuts`.

For a time series of the lowest sweep, with the extra ones included, use a view: {doc}`concepts/virtual-references`.

## Time

All times are in **UTC**. Chicago is 6 hours behind in winter and 5 in summer.

## Go deeper

- The equations, the limits and the sources: {doc}`concepts/measurements`
- Every term: {doc}`glossary`
