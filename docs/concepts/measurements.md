---
file_format: mystnb
kernelspec:
  name: python3
  display_name: Python 3
---

# What the numbers mean

The definitions, equations and limits behind the variables, with their sources. If you only want to use the data, {doc}`/radar-basics` is enough.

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

## Reflectivity

A raindrop much smaller than the wavelength sends back power in proportion to the sixth power of its diameter $D$. The **reflectivity factor** adds up all the drops in a unit of volume, where $N(D)$ is the number of drops of each size:

$$Z = \int_0^\infty N(D)\, D^6\, \mathrm{d}D \qquad [\mathrm{mm^6\,m^{-3}}]$$

It covers many orders of magnitude, so it is given on a logarithmic scale:

$$\mathtt{DBZH} = 10 \log_{10}\!\left(\frac{Z_H}{1\ \mathrm{mm^6\,m^{-3}}}\right) \qquad [\mathrm{dBZ}]$$

Three things follow:

- **A few big drops count more than many small ones.** One drop of 4 mm gives the same $Z$ as 4,096 drops of 1 mm. This is why rain computed from $Z$ alone is uncertain.
- **Average in linear units, not in dBZ.** Convert with $Z = 10^{\mathtt{DBZH}/10}$, average, and convert back. The mean of 20 and 50 dBZ is 47 dBZ, not 35.
- The radar assumes liquid water. For ice, snow and large hail the value is an *equivalent* reflectivity.

## Two polarizations

The radar sends and receives horizontal (H) and vertical (V) waves. Comparing them tells about the shape and the variety of the targets.

| Variable | Definition | How to read it |
|---|---|---|
| `ZDR` | $Z_{DR} = 10 \log_{10}(Z_H / Z_V)$ | 0 dB for spheres; positive for drops, which flatten as they grow |
| `PHIDP` | $\Phi_{DP}$, the phase of H minus the phase of V, plus an offset of the radar | grows along a path through heavy rain |
| `RHOHV` | $\rho_{HV} = \dfrac{\lvert\langle S_{VV}\, S_{HH}^{*}\rangle\rvert}{\sqrt{\langle\lvert S_{HH}\rvert^2\rangle\,\langle\lvert S_{VV}\rvert^2\rangle}}$ | above about 0.98 in pure rain; lower when targets are mixed |

$S$ is the backscattering amplitude of each target and $\langle\,\rangle$ is the mean over the gate.

The **specific differential phase** is the slope of $\Phi_{DP}$ along the range:

$$K_{DP} = \frac{1}{2} \frac{\mathrm{d}\Phi_{DP}}{\mathrm{d}r} \qquad [\mathrm{°\,km^{-1}}]$$

It is **not** in the dataset, because it depends on how you smooth `PHIDP`. Tools such as [Py-ART](https://arm-doe.github.io/pyart/) and [wradlib](https://docs.wradlib.org/) compute it.

## Velocity, and why it has a limit

A Doppler radar compares the phase of one pulse with the next. The phase is only known within one turn, so there is a highest speed it can measure, the **Nyquist velocity**. Pulses also need time to come back before the next one leaves, so there is a longest distance, the **unambiguous range**. With $\lambda$ the wavelength, $c$ the speed of light and PRF the number of pulses per second:

$$v_N = \frac{\lambda\,\mathrm{PRF}}{4} \qquad\qquad r_{max} = \frac{c}{2\,\mathrm{PRF}} \qquad\qquad v_N\, r_{max} = \frac{c\,\lambda}{8}$$

The product is fixed by the wavelength. To measure faster winds the radar must see less far, and no setting gives both. This is the **Doppler dilemma**, and it is why the lowest angles are scanned twice.

The dataset has all three quantities, so you can check it. The line below is the equation, and the points are the sweeps of one real volume:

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
c = 299_792_458  # m/s
frequency = float(pattern["frequency"].sel(vcp_time=when, method="nearest"))
wavelength = c / frequency

rows = []
for k in range(17):
    node = pattern[f"sweep_{k}"]
    sweep = node.to_dataset().sel(vcp_time=when, method="nearest")
    rows.append(
        {
            "role": node.attrs["cut_role"],
            "range": float(sweep["unambiguous_range"].median()) / 1000,
            "nyquist": float(sweep["nyquist_velocity"].median()),
        }
    )
sweeps = pd.DataFrame(rows)

reach = np.linspace(90, 500, 300)
fig, ax = plt.subplots(figsize=(8, 4.2))
ax.plot(reach, c * wavelength / 8 / (reach * 1000), color="#94A3B8", lw=2, zorder=1)
ax.annotate("$v_N\\, r_{max} = c\\lambda/8$", (255, 16.5), color="#4A5C6E", fontsize=12)
marks = {"surveillance": ("#0A7FB0", "o"), "doppler": ("#D9661A", "s"), "batch": ("#7C5CBF", "^")}
for role, (color, marker) in marks.items():
    group = sweeps[sweeps["role"] == role]
    ax.scatter(group["range"], group["nyquist"], s=70, color=color, marker=marker, edgecolor="white", label=role)
ax.set(xlabel="Unambiguous range [km]", ylabel="Nyquist velocity [m/s]", xlim=(90, 500), ylim=(0, 42))
ax.legend(frameon=False, title="Role of the sweep")
ax.set_title(f"Sweeps of VCP-212, wavelength {100 * wavelength:.1f} cm", loc="left")
ax.spines[["top", "right"]].set_visible(False)
plt.show()

error = (sweeps["nyquist"] * sweeps["range"] * 1000 / (c * wavelength / 8) - 1).abs().max()
print(f"Largest difference from the equation: {error:.1%}")
```

### Aliasing

A speed above the limit is not lost. It is shifted by a whole number $n$ of intervals of $2v_N$:

$$v_{measured} = v_{true} + 2\,n\,v_N$$

Here is one ray of the derecho, toward the northwest. The measured velocity jumps from strong wind *toward* the radar to strong wind *away* from it in one gate, which air cannot do. Without the jumps, the wind is continuous and faster than the limit:

```{code-cell} python
---
tags: [hide-input]
mystnb:
  code_prompt_show: "Show the code of this figure"
  code_prompt_hide: "Hide the code of this figure"
---

sweep = pattern["sweep_1"].to_dataset().sel(vcp_time=when, method="nearest")
ray = sweep[["VRADH", "nyquist_velocity"]].sel(azimuth=312, method="nearest").load()
limit = float(ray["nyquist_velocity"])
velocity = ray["VRADH"].dropna("range").sel(range=slice(30_000, 160_000))
unfolded = np.unwrap(velocity, period=2 * limit)

fig, ax = plt.subplots(figsize=(9, 4.2))
distance = velocity["range"] / 1000
ax.axhspan(-limit, limit, color="#F1F5F9", zorder=0)
ax.plot(distance, unfolded, "o", ms=3.5, color="#D9661A", label="without the jumps")
ax.plot(distance, velocity, "o", ms=3.5, color="#0A7FB0", label="measured")
ax.axhline(0, color="#94A3B8", lw=0.8)
ax.annotate(f"what this sweep can measure: ±{limit:.0f} m/s", (32, 2), color="#4A5C6E")
ax.set(xlabel="Distance from the radar [km]", ylabel="Radial velocity [m/s]\n− toward, + away")
ax.legend(frameon=False, loc="center right")
ax.set_title("One ray to the northwest (312°), 0.5°, 10 August 2020, 20:22 UTC", loc="left")
ax.spines[["top", "right"]].set_visible(False)
plt.show()
```

```{warning}
This figure follows one ray with `numpy.unwrap`, to show the idea. Real dealiasing must agree with the neighbouring rays and with the wind of the area. Use a tested tool.
```

### Range folding

An echo from beyond $r_{max}$ arrives after the next pulse has left, and looks as if it were near. Where the radar cannot tell the two apart, it marks the gate as **range folded**. The dataset keeps that mark: {doc}`/guides/missing-data` shows a map of it.

### Spectrum width

`WRADH` is the standard deviation of the velocities inside a gate, weighted by the power that they return. Turbulence, wind shear and a mix of falling speeds all make it larger.

## Where the beam is

The beam bends down a little in the atmosphere, but less than the Earth curves. The usual model gives the Earth a radius 4/3 larger. The height above the antenna, at range $r$ and elevation $\theta$, is then

$$h = \sqrt{r^2 + a_e^2 + 2\,r\,a_e \sin\theta}\; - a_e, \qquad a_e = \tfrac{4}{3} \times 6371\ \mathrm{km}$$

The figure in {doc}`/radar-basics` uses this equation. It is for a standard atmosphere: in a strong inversion the beam can bend to the ground.

The beam also gets wider. Its width is about $r\,\theta_b$, with $\theta_b$ in radians. The dataset has it in `radar_beam_width_h`:

```{code-cell} python
width = np.deg2rad(float(pattern["radar_beam_width_h"]))
pd.Series({f"{r} km": r * width for r in (25, 50, 100, 200)}).round(1).to_frame("beam width [km]")
```

So a gate is always 250 m long, but at 100 km it is about 1.5 km wide. Rays every half degree are sampled closer than the beam is wide, and neighbours are not independent.

## What the dataset does not do

It keeps the values that the radar produced. It does **not** correct attenuation, dealias velocity, remove birds or insects, or recalibrate. It keeps what you need to do it: the limits of each ray, the calibration, and the clutter filter in `CCORH`.

## References

- Doviak, R. J., and D. S. Zrnić, 1993: *Doppler Radar and Weather Observations*, 2nd ed. Academic Press. For reflectivity, the Doppler limits, spectrum width and the path of the beam.
- Kumjian, M. R., 2013: Principles and applications of dual-polarization weather radar. Part I: Description of the polarimetric radar variables. *J. Operational Meteor.*, **1** (19), 226–242. [doi:10.15191/nwajom.2013.0119](https://doi.org/10.15191/nwajom.2013.0119)
- Zittel, W. D., 2019: [*Theory and Concept of Operations for Multi-PRF Dealiasing Algorithm's VCP 112*](https://roc.noaa.gov/WSR88D/PublicDocs/NewTechnology/Theory_ConOps_VCP112.pdf). NWS Radar Operations Center.
- Curtis, M., M. J. Dixon, D. Michelson, and P. Rodriguez, 2023: [*Towards a single global standard for polar weather radar data representation with FM301 – CfRadial2*](https://ams.confex.com/ams/40RADAR/webprogram/Paper426023.html). 40th Conf. on Radar Meteorology, Amer. Meteor. Soc.
