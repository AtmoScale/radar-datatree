# Radar DataTree

:::::{div} rdt-hero
::::{grid} 1 1 2 2
:gutter: 4

:::{grid-item}
:class: rdt-hero-text

{.rdt-eyebrow}
Open source, by AtmoScale

{.rdt-hero-lead}
Years of weather radar data in one dataset.

No files to find, download or decode. Choose a time, and read only the scan you need, straight from the cloud.

```{button-ref} quickstart
:ref-type: doc
:color: primary

Plot your first scan
```
```{button-ref} radar-basics
:ref-type: doc
:color: primary
:outline:

New to radar data?
```
:::

:::{grid-item}
```{image} /_static/derecho-2020-08-10.png
:alt: Radar reflectivity of the August 2020 Midwest derecho as its leading edge approaches Chicago
```

{.rdt-caption}
The derecho of 10 August 2020 approaching Chicago. The [quickstart](quickstart.md) makes this image.
:::
::::
:::::

## Where do you want to start?

````{grid} 1 1 2 2
:gutter: 3

```{grid-item-card} I am new here
:link: quickstart
:link-type: doc

Install the packages, open the dataset and plot a storm. It takes about five minutes, and you do not need to know radar.
```

```{grid-item-card} I have a question to answer
:link: guides/index
:link-type: doc

Short recipes: find scans, choose the right sweep, follow a storm in time, share a result that others can repeat.
```

```{grid-item-card} I do machine learning
:link: guides/machine-learning
:link-type: doc

Get batches of radar scans more than 100 times faster than from the radar files, with nothing saved on your disk.
```

```{grid-item-card} I want to know how it works
:link: concepts/data-model
:link-type: doc

Why the data is a tree, how it is stored, and a full reference of every variable and code.
```
````

## Do you only need the lowest sweep?

Many studies of rain and wind near the ground do. You do not have to look for it in each scan pattern: **every low scan since 2011 is ready, in order of time, in one place.** It uses *virtual references*, so there is no second copy of the data. [Connect](quickstart.md) first, then:

```python
low = radar["views/sweep_0"].to_dataset(inherit="all_coords")
low["DBZH"].sel(scan_time=slice("2020-08-10T18:00", "2020-08-10T22:30"))
```

```{image} /_static/figures/lowest-sweep.png
:alt: Three radar maps of a storm that comes toward the radar from the west
:width: 100%
:target: concepts/virtual-references.html
```

{.rdt-caption}
Three of the 120 low scans of that afternoon: the derecho of August 2020 comes toward the radar, the black dot. The time is `scan_time`, the start of each scan: [why not `vcp_time`?](#why-scan-time)

```{button-ref} concepts/virtual-references
:ref-type: doc
:color: primary

Virtual references
```
```{button-ref} guides/low-level-series
:ref-type: doc
:color: primary
:outline:

Follow a place in time
```

## See what it does

````{grid} 1 1 3 3
:gutter: 3

```{grid-item-card} The paper
:link: paper/index
:link-type: doc
:img-top: /_static/figures/paper-qvp.png
:img-alt: Four profiles of a storm, height against time

A storm in profile in 6.5 seconds instead of 5 minutes, and six months of rainfall. Methods, results and limits.
```

```{grid-item-card} Six moments of one storm
:link: guides/moments
:link-type: doc
:img-top: /_static/figures/six-moments.png
:img-alt: Six moments of one storm: reflectivity, polarimetric variables, velocity and spectrum width

What a radar measures, and which sweep to use for each measurement.
```

```{grid-item-card} What the numbers mean
:link: concepts/measurements
:link-type: doc
:img-top: /_static/figures/aliasing.png
:img-alt: Velocity along one ray, with and without aliasing

The equations and the limits behind the data, checked with real scans.
```
````

## What is it?

```{image} /_static/diagrams/files-to-tree.svg
:alt: Radar files of two scan patterns, mixed in time, become one tree with a branch for each pattern and a time axis
:width: 100%
```

Weather radars save one file for each radar scan, every few minutes, for years. The files are public, but to examine a storm you first have to find them, download them and decode them one by one.

**Radar DataTree** does that work once. It arranges all the scans of a radar in one tree, ordered by time, that you open with [xarray](https://docs.xarray.dev/). You stream it, as you stream a film: everyone reads the same dataset, and nobody needs a copy. It is open source, and reading the data needs no account.

| | |
|---|---|
| **Data today** | NEXRAD radar KLOT (Chicago), from October 2011. See [available datasets](reference/datasets.md) |
| **You need** | Python 3.12 or later, and basic knowledge of xarray |
| **Coming from V1?** | Read [what changed](concepts/v1-to-v2.md) |

## The technology

Radar DataTree is built by [AtmoScale](https://atmoscale.ai), a company that turns weather radar data into open datasets in the cloud. Three parts work together:

```{image} /_static/diagrams/technology.svg
:alt: Radar files from NOAA go into Radar DataTree, the data model. NEXRAD ARCO is the open dataset, stored with Zarr and Icechunk. The package rustytree opens it in Python with xarray. The last three are made by AtmoScale
:width: 100%
```

- **[Radar DataTree](concepts/data-model.md)**, the data model. It adds time to the radar standard of the World Meteorological Organization, FM 301.
- **[NEXRAD ARCO](reference/datasets.md)**, the open dataset. It is on AWS, and anyone can read it without an account.
- **[rustytree](https://github.com/AtmoScale/rustytree)**, the package that opens the tree. It is written in Rust, and works with xarray.

They stand on open projects: [Zarr](https://zarr.dev), [Icechunk](https://icechunk.io), [xarray](https://docs.xarray.dev/) and [xradar](https://docs.openradarscience.org/projects/xradar/).

Not a programmer, or only curious? AtmoScale has [Radar DataTree in plain language](https://atmoscale.ai/radar-datatree.html) and a [live radar viewer](https://atmoscale.ai/live/) that runs in your browser.

:::{div} rdt-band
**Do you have radar data of your own?**
AtmoScale can turn it into a dataset like this one, and train your team to use it.

```{button-link} https://atmoscale.ai/contact.html
:color: primary

Talk to AtmoScale
```
:::

```{toctree}
:hidden:

Docs home <self>
```

```{toctree}
:hidden:
:caption: Get started

installation
quickstart
radar-basics
troubleshooting
```

```{toctree}
:hidden:
:caption: Guides

guides/index
guides/find-scans
guides/moments
guides/low-level-series
guides/extra-cuts
guides/missing-data
guides/stream-and-share
guides/performance
```

```{toctree}
:hidden:
:caption: Machine learning

guides/machine-learning
```

```{toctree}
:hidden:
:caption: How it works

concepts/data-model
concepts/measurements
concepts/virtual-references
concepts/storage
concepts/v1-to-v2
```

```{toctree}
:hidden:
:caption: The paper

paper/index
Case study 1: a storm in profile <3.QVP-Workflow-Comparison>
Case study 2: rainfall <4.QPE-Scaling-Benchmark>
```

```{toctree}
:hidden:
:caption: Reference

reference/datasets
reference/tree
reference/variables
reference/codes
reference/vcps
glossary
```

```{toctree}
:hidden:
:caption: More

tutorials
about
```
