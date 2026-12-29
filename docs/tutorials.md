# Tutorials

Four complete notebooks, from the first plot to a published figure. Each one runs on its own, also in Google Colab.

```{note}
These notebooks read the **V1** datasets, because they reproduce published results made with them. What you learn applies to V2, but the addresses and some names are different: see {doc}`concepts/v1-to-v2`. To start with V2, use the {doc}`quickstart`.
```

````{grid} 1 1 2 2
:gutter: 3

```{grid-item-card} 1. NEXRAD KLOT demo
:link: 1.NEXRAD-KLOT-Demo
:link-type: doc
:img-top: /_static/figures/tutorial-1.png
:img-alt: Reflectivity of one radar scan

Open the dataset and plot one scan.

**Beginner · 1 minute**
```

```{grid-item-card} 2. Low sweeps
:link: 2.KLOT-LowSweeps
:link-type: doc
:img-top: /_static/figures/tutorial-2.png
:img-alt: Four polarimetric variables of one scan

Read the lowest sweeps as one series, and plot the four polarimetric moments.

**Beginner · 1 minute**
```

```{grid-item-card} 3. QVP comparison
:link: 3.QVP-Workflow-Comparison
:link-type: doc
:img-top: /_static/figures/paper-qvp.png
:img-alt: Four profiles of a storm, height against time

Reproduce a published figure from files and from the dataset, and compare the time.

**Intermediate · 6 minutes · from the paper**
```

```{grid-item-card} 4. Rainfall at scale
:link: 4.QPE-Scaling-Benchmark
:link-type: doc
:img-top: /_static/figures/paper-rainfall.png
:img-alt: Map of rainfall in one day

Turn reflectivity into rainfall for one day, with templates for months.

**Intermediate · 1 minute · from the paper**
```

````

Notebooks 3 and 4 are the two case studies of {doc}`the paper </paper/index>`, which explains their methods, results and limits.

```{toctree}
:hidden:
:maxdepth: 1

1.NEXRAD-KLOT-Demo
2.KLOT-LowSweeps
```
