# About

## Parent platform

`radar-datatree` is the open-source on-ramp to **[AtmoScale](https://atmoscale.ai)** — the institutional platform for turning radar, satellite, and model data into cloud-native, decision-ready products. Use this repository to learn the data model, reproduce published results, or analyze events on your own. Talk to AtmoScale when you need it operationalized for your institution.

### What's here vs. what's on the platform

| | This repository | AtmoScale platform |
|---|---|---|
| **Data** | Public archives on `s3://nexrad-arco` (anonymous reads) | Curated archives, custom radar networks, multi-modal fusion |
| **Code** | Tutorials, reproducible notebooks, the helper module | Managed pipelines, dashboards, alerting |
| **Use case** | Research, reproducibility, learning the data model | Operations, institutional deployments, SLA-backed delivery |
| **Support** | GitHub Issues (community) | Direct support from the AtmoScale team |

```{button-link} https://atmoscale.ai
:color: primary

Visit AtmoScale →
```

### Learn more on atmoscale.ai

- [Radar DataTree](https://atmoscale.ai/radar-datatree.html): the data model explained without code.
- [NEXRAD ARCO](https://atmoscale.ai/data.html): the open dataset that these tutorials read.
- [What is NEXRAD?](https://atmoscale.ai/what-is-nexrad.html): the radar network behind the data, with a live viewer.
- [Radar archive modernization](https://atmoscale.ai/radar-archive-modernization.html): the same approach for an institution's own archive.

## Technology Stack

```{dropdown} Built on proven open-source technologies
:color: info
:icon: tools

| Component | Purpose |
|-----------|---------|
| **WMO FM-301 / CfRadial 2.1** | Standardized radar data model ensuring interoperability |
| **xarray.DataTree** | Hierarchical data structures for multi-dimensional arrays |
| **Zarr v3** | Cloud-optimized storage with chunked compression |
| **Icechunk** | ACID-compliant transactional storage with version control |
| **xradar** | Radar-specific I/O, QC, and processing utilities |
| **rustytree-xarray** | Rust-backed DataTree backend (recommended engine) |

The stack ensures compatibility with existing tools while enabling cloud-native workflows.
```

## Links

::::{grid} 2 2 4 4
:gutter: 2

:::{grid-item}
```{button-link} https://github.com/AtmoScale/radar-datatree
:color: primary
:outline:

GitHub Repository
```
:::

:::{grid-item}
```{button-link} https://doi.org/10.48550/arXiv.2510.24943
:color: secondary
:outline:

arXiv Preprint
```
:::

:::{grid-item}
```{button-link} https://registry.opendata.aws/nexrad-arco/
:color: warning
:outline:

AWS Open Data
```
:::

:::{grid-item}
```{button-link} https://xarray.dev
:color: info
:outline:

xarray Docs
```
:::

::::

## Citation

**Journal article (submitted):**

> Ladino-Rincón, A., et al. (2026). *Radar DataTree: A Cloud-Native AI-Ready Data Model for Accessible, Time-Aware Weather Radar Datasets.* Submitted to *IEEE Transactions on Big Data*.

**Earlier preprint:**

> Ladino-Rincón, A., & Nesbitt, S. W. (2025). *Radar DataTree: A FAIR and Cloud-Native Framework for Scalable Weather Radar Archives.* arXiv:2510.24943. [doi:10.48550/arXiv.2510.24943](https://doi.org/10.48550/arXiv.2510.24943)
