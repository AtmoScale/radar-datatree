# Tutorials

Four complete notebooks, from the first plot to a published figure. Each one runs on its own, also in Google Colab.

```{note}
These notebooks read the **V1** datasets, because they reproduce published results made with them. What you learn applies to V2, but the addresses and some names are different: see {doc}`concepts/v1-to-v2`. To start with V2, use the {doc}`quickstart`.
```

| Notebook | You will | Level | Time to run |
|---|---|---|---|
| {doc}`1. NEXRAD KLOT demo <1.NEXRAD-KLOT-Demo>` | open the dataset and plot one scan | Beginner | 1 min |
| {doc}`2. Low sweeps <2.KLOT-LowSweeps>` | read the lowest sweeps as one series, and plot the four polarimetric moments | Beginner | 1 min |
| {doc}`3. QVP comparison <3.QVP-Workflow-Comparison>` | reproduce a figure of Ryzhkov et al. (2016) from files and from the dataset, and compare the time | Intermediate | 6 min |
| {doc}`4. Rainfall at scale <4.QPE-Scaling-Benchmark>` | turn reflectivity into rainfall for one day, with templates for months | Intermediate | 1 min |

Notebooks 3 and 4 are the two case studies of the {ref}`paper <citation>`. For the results without code, read [the benchmarks](https://atmoscale.ai/insights/radar-datatree-benchmarks.html).

```{toctree}
:hidden:
:maxdepth: 1

1.NEXRAD-KLOT-Demo
2.KLOT-LowSweeps
3.QVP-Workflow-Comparison
4.QPE-Scaling-Benchmark
```
