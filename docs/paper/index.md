---
file_format: mystnb
kernelspec:
  name: python3
  display_name: Python 3
---

# The paper

Radar DataTree is described in a research paper, under review:

> Ladino-Rincón, A., et al. (2026). *Radar DataTree: A Cloud-Native AI-Ready Data Model for Accessible, Time-Aware Weather Radar Datasets.* Submitted to *IEEE Transactions on Big Data*.

This page has its two case studies, what they measure and what they do not. Each has a notebook that you can run. To cite the paper or its preprint, see {ref}`citation`.

```{note}
The paper uses the **V1** dataset of the radar KVNX in Oklahoma, which is on the Open Storage Network. The guides and the reference on this site describe **V2**. {doc}`/concepts/v1-to-v2` compares them.
```

## The question

Most radar studies start in the same way: find the files, download them, decode them, and put them in order. Only then does the science begin. The paper asks how much of that work disappears if the files are arranged once, as a tree with a time axis, in the cloud.

It tests this with the two ways in which people usually read radar data: a few high sweeps for some hours, and the lowest sweep for months. In both, the same calculation runs on the original files and on the dataset.

## Case study 1: a storm in profile

**The science.** A quasi-vertical profile (QVP) is the average of a high sweep over all directions, so each range becomes a height above the radar. With one profile for each volume you see how a storm changes with height and time. The case study reproduces Figure 4 of Ryzhkov et al. (2016): a large storm system over Oklahoma on 20 May 2011, during the MC3E field campaign.

```{figure} /_static/figures/paper-qvp.png
:alt: Four panels with height against time. Reflectivity, differential reflectivity, correlation coefficient and differential phase show a bright band near 3 km
:width: 100%

The result, computed from the dataset. The band near 3 km is the melting layer: snow becomes rain, so reflectivity and $Z_{DR}$ rise and $\rho_{HV}$ falls. Black lines are reflectivity. The last panel, labelled $\theta_{DP}$, is $\Phi_{DP}$.
```

**The calculation.** For a variable $X$ at range $r$ and time $t$, over $N$ azimuths:

$$\mathrm{QVP}(r, t) = \frac{1}{N} \sum_{i=1}^{N} X(r, \phi_i, t), \qquad h \approx r \sin\theta$$

Variables in decibels are averaged in linear units and converted back.

| | |
|---|---|
| Radar and time | KVNX, 20 May 2011, 08:30 to 12:30 UTC |
| Data | 55 volumes of `VCP-12`, sweep at $\theta$ = 19.5° |
| Variables | `DBZH`, `ZDR`, `RHOHV`, `PHIDP` |
| Computer | one Amazon EC2 `m5.xlarge` |

```{code-cell} python
---
tags: [hide-input]
mystnb:
  code_prompt_show: "Show the code of this figure"
  code_prompt_hide: "Hide the code of this figure"
---

import matplotlib.pyplot as plt

# Values reported in the paper.
panels = {"Total time [s]": (308.5, 6.5), "Data transferred [MB]": (809, 139)}
fig, axes = plt.subplots(1, 2, figsize=(9, 1.9), sharey=True)
for ax, (title, values) in zip(axes, panels.items(), strict=True):
    bars = ax.barh(["files", "Radar DataTree"], values, height=0.55, color=["#94A3B8", "#0A7FB0"])
    ax.bar_label(bars, labels=[f"{value:g}" for value in values], padding=4)
    ax.set_title(title, loc="left", fontsize=11)
    ax.set_xticks([])
    ax.margins(x=0.12)
    ax.spines[["top", "right", "bottom"]].set_visible(False)
axes[0].invert_yaxis()
fig.tight_layout()
plt.show()
```

**48 times faster, with 5.8 times less data.**

**Is it the same result?** Yes, and the notebook checks it. It pairs the scans of both workflows, compares every point of the profiles, and stops if a difference is above 0.1 dB in `DBZH` or `ZDR`, 0.05 in `RHOHV`, or 0.5° in `PHIDP`.

{doc}`Run it: notebook 3 </3.QVP-Workflow-Comparison>`

## Case study 2: rainfall, from one day to six months

**The science.** Rainfall is estimated from the reflectivity $Z$ of the lowest sweep with the relation of Marshall and Palmer (1948), and added up in time:

$$Z = 200\,R^{1.6} \quad\Longrightarrow\quad R = \left(\frac{Z}{200}\right)^{1/1.6}, \qquad \text{depth} = \sum_t R_t\,\Delta t$$

with $Z$ in mm⁶ m⁻³ and $R$ in mm h⁻¹.

```{figure} /_static/figures/paper-rainfall.png
:alt: Map of rainfall on 20 May 2011 around the radar KVNX, with bands of more than 100 mm in Oklahoma and Kansas
:width: 80%

Rainfall of 20 May 2011 around KVNX, from notebook 4. The data of that day ends at about 15:48 UTC.
```

**The test.** The same total for four periods, on the same cluster of 20 `m7i.xlarge` machines in `us-east-1`:

```{code-cell} python
---
tags: [hide-input]
mystnb:
  code_prompt_show: "Show the code of this figure"
  code_prompt_hide: "Hide the code of this figure"
---

import pandas as pd

# Speedups reported in the paper, and the time it took from files.
scaling = pd.DataFrame(
    {"faster": [112, 545, 1193, 1565], "from files [s]": [468, 2069, 6883, 36003]},
    index=["1 day", "7 days", "30 days", "6 months"],
)
fig, ax = plt.subplots(figsize=(9, 2.6))
bars = ax.barh(scaling.index, scaling["faster"], height=0.6, color="#0A7FB0")
ax.bar_label(
    bars,
    labels=[
        f"{row.faster:,}×   (files: {row[2] / 60:,.0f} min)"
        for row in scaling.itertuples()
    ],
    padding=5,
)
ax.invert_yaxis()
ax.set_xticks([])
ax.margins(x=0.25)
ax.set_title("Times faster than reading files", loc="left", fontsize=11)
ax.spines[["top", "right", "bottom"]].set_visible(False)
plt.show()
```

| Period | Files | Size of the files | Time from files | Time from the dataset |
|---|---|---|---|---|
| 1 day | 320 | 3.2 GB | 8 min | about 4 s |
| 7 days | 1,723 | 10.5 GB | 34 min | about 4 s |
| 30 days | 6,462 | 32.9 GB | 1.9 h | about 6 s |
| 6 months | 37,321 | 183.8 GB | 10 h | about 23 s |

The last column is the time from files divided by the speedup.

**The longer the period, the larger the gain.** With files, the work grows with every file. With the dataset, one selection reads only the lowest sweep of `DBZH`, in parallel.

{doc}`Run it: notebook 4 </4.QPE-Scaling-Benchmark>`. It computes one day, and has the code for the longer periods.

(paper-data-moved)=
## What "less data" means

"Size" has several meanings, and they must not be mixed. For case study 1:

| | Size | What it is |
|---|---|---|
| Files, as downloaded | 809 MB | all sweeps and variables of 55 volumes, compressed |
| Files, once decoded | about 3.2 GB | the same, in memory, taking a compression of 4 to 1 |
| Dataset, as read | 139 MB | one sweep and four variables. V1 is not compressed, so it is the same in memory |

- **On the network** the saving is 809 to 139, or **5.8 times**. This is the number to quote.
- **In memory** it is about 23 times. It is larger only because the files are compressed.

The gain comes from **reading less**, not from better compression.

A related point about views. The V1 dataset `KLOT-lowsweeps` and the V2 views hold references to chunks that already exist. So they avoid a *second* copy of the data. The first one, from the files to the dataset, was still made.

## Limits

What to keep in mind when you use these numbers:

- **Times depend on the network.** In the paper, the computers, the files and the dataset for the rainfall test were all in the same Amazon region. The notebooks read a KVNX dataset on the Open Storage Network, so the two workflows read from different places. Notebook 3 measures again each time it runs, and your ratio will be different.
- **The work of making the dataset is not counted.** It is done once, and all readers share it.
- **A task that needs every sweep and variable gains less.** Both case studies read a small part of each volume.
- **The rainfall is a simple estimate.** It uses one relation for all rain. It has no limit for hail, no correction for height or attenuation, and no comparison with gauges. Each scan has the same weight, the median time between scans, so gaps are not filled. It tests the access to the data, and is not a rainfall product.
- **One radar.** Both case studies use KVNX in 2011.

## Open and reusable

The design follows the [FAIR principles](https://doi.org/10.1038/sdata.2016.18) (Wilkinson et al., 2016):

| | How |
|---|---|
| **Findable** | listed in the [AWS Open Data Registry](https://registry.opendata.aws/nexrad-arco/), with attributes that say what it is |
| **Accessible** | over HTTPS, without an account |
| **Interoperable** | names from WMO FM 301 and CF, in the open format Zarr |
| **Reusable** | license, source and versions inside the dataset |

## References

- Abernathey, R. P., et al., 2021: Cloud-Native Repositories for Big Scientific Data. *Computing in Science & Engineering*, **23**, 26–35. [doi:10.1109/MCSE.2021.3059437](https://doi.org/10.1109/MCSE.2021.3059437)
- Marshall, J. S., and W. M. Palmer, 1948: The distribution of raindrops with size. *J. Meteor.*, **5**, 165–166.
- Ryzhkov, A., et al., 2016: Quasi-Vertical Profiles—A New Way to Look at Polarimetric Radar Data. *J. Atmos. Oceanic Technol.*, **33**, 551–562. [doi:10.1175/JTECH-D-15-0020.1](https://doi.org/10.1175/JTECH-D-15-0020.1)
- Wilkinson, M. D., et al., 2016: The FAIR Guiding Principles for scientific data management and stewardship. *Scientific Data*, **3**, 160018. [doi:10.1038/sdata.2016.18](https://doi.org/10.1038/sdata.2016.18)

The same results without equations: [the benchmarks](https://atmoscale.ai/insights/radar-datatree-benchmarks.html) on the AtmoScale website.
