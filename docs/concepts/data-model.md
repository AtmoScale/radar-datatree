# The data model

Why the data is a tree, and how to move in it.

## The problem

A radar volume does not fit in one simple grid. Low sweeps have 720 rays and reach 460 km. High sweeps have 360 rays and stop much sooner. And the list of sweeps changes every time the radar changes pattern.

So radar data is usually kept as one file per volume. That is easy to write, but every study has to start by collecting files again.

## The idea

```{image} /_static/diagrams/files-to-tree.svg
:alt: Radar files of two scan patterns, mixed in time, become one tree with a branch for each pattern and a time axis
:width: 100%
```

Two scans of the *same sweep of the same pattern* do have the same shape. Put them one after another and you get a clean array with a time axis:

```
DBZH (vcp_time, azimuth, range)
```

Do this for each sweep of each pattern, and hang all the arrays from one tree:

```
/                                 the radar
├── VCP-212                       one group per pattern; facts about each volume
│   ├── sweep_0 … sweep_16        the sweeps of the pattern, in order
│   ├── supplemental/sweep_0 …    extra sweeps from SAILS and MRLE
│   └── mpda/sweep_1 …            extra Doppler sweeps
├── VCP-35
│   └── …
└── views
    ├── sweep_0                   every low surveillance scan, in time order
    └── sweep_1                   every low Doppler scan, in time order
```

This is a Radar DataTree. It keeps the structure that radar people know, and adds the one thing that files do not have: **time**.

## Four rules

**1. One step in time is one source file.**
Every node of a pattern has the same `vcp_time`, the start of the volume. Position 100 is the same volume in `sweep_0` and in `sweep_16`.

**2. A sweep never moves.**
`VCP-212/sweep_2` is the 0.9° surveillance sweep in every volume, with or without extra scans. An extra scan goes to its own place, so it does not push the others.

**3. Every place exists, and says what it holds.**
If a volume has no extra scans, their place is there and empty. The label `scan_kind` says whether there is a scan and, if not, why. You never have to guess from NaN.

**4. Facts come before data.**
What you need to choose (time, angle, type of scan, problems) is in small arrays. You can search 15 years without reading one radar image.

## Two clocks

| | Is the start of | Is the time axis of |
|---|---|---|
| `vcp_time` | the volume | the patterns, `VCP-…` |
| `scan_time` | one scan | the views |

They differ because a volume takes minutes. An extra low scan can start four minutes after its volume. When minutes matter, use `scan_time`, which is in every sweep. {ref}`A figure shows the difference <why-scan-time>`.

## Numbers are places, not angles

`sweep_2` is at 0.9° in `VCP-212`, and at 0.5° in `VCP-112`. To compare patterns, use the angle in `sweep_fixed_angle`:

```python
[
    node.path
    for node in radar.subtree
    if node.attrs.get("family") == "sweep"
    and node.attrs["cut_role"] == "surveillance"
    and abs(float(node["sweep_fixed_angle"][0]) - 0.9) < 0.04
]
```

## What is inherited

The position of the radar is stored once, in the pattern, and the sweeps below inherit it. xarray only brings it along if you ask:

```python
radar["VCP-212/sweep_0"].to_dataset(inherit="all_coords")
```

Without it, `georeference()` does not know where the radar is.

## Relation to the standards

The names and the structure of a volume come from WMO FM 301, the radar profile of the [WMO Manual on Codes](https://ams.confex.com/ams/40RADAR/webprogram/Paper426023.html), and from CfRadial 2.1, and the attributes follow the [CF conventions](https://cfconventions.org/). The time axis across volumes, the extra groups and the labels are additions, so the dataset is **not** an FM 301 or CfRadial file, and does not claim to be. [What is FM-301?](https://atmoscale.ai/insights/fm-301-weather-radar-standard.html) introduces the standard.

## Go deeper

- The lowest sweep as one time series: {doc}`virtual-references`
- The storage below the tree: {doc}`storage`
- Every group, with its shape: {doc}`/reference/tree`
- What the numbers mean, with the equations: {doc}`measurements`
- The research behind it: {doc}`/paper/index`
