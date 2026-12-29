# Available datasets

All of them are public, and none needs an account.

## V2

| Radar | Period | Address | Region |
|---|---|---|---|
| **KLOT**, Chicago, Illinois | 28 October 2011 to 28 December 2026 | `s3://nexrad-arco/v2/materialized/KLOT` | AWS `us-east-1` |

It begins in the first months in which the radar had dual polarization. It is not live yet.

```python
storage = icechunk.s3_storage(
    bucket="nexrad-arco",
    prefix="v2/materialized/KLOT",
    region="us-east-1",
    anonymous=True,
)
```

## V1

| Radar | Period | Address | Where |
|---|---|---|---|
| **KLOT**, Chicago, Illinois | 2015 to now, live | `s3://nexrad-arco/KLOT` | AWS `us-east-1` |
| **KLOT**, lowest sweeps only | as above | `s3://nexrad-arco/KLOT-lowsweeps` | AWS `us-east-1` |
| **KVNX**, Vance AFB, Oklahoma | April to September 2011 | `s3://nexrad-arco/KVNX` | Open Storage Network |

KVNX is the radar of the {doc}`paper </paper/index>`. It has the V1 layout, and it is not in V2 yet.

The Open Storage Network has a bucket with the same name, but it is another place. It needs its own address:

```python
storage = icechunk.s3_storage(
    bucket="nexrad-arco",
    prefix="KVNX",
    region="us-east-1",
    endpoint_url="https://umn1.osn.mghpcc.org",
    force_path_style=True,
    anonymous=True,
)
```

{doc}`/concepts/v1-to-v2` compares the two versions.

## Source and terms

The data comes from [NOAA NEXRAD Level II](https://registry.opendata.aws/noaa-nexrad/), which is open to the public. NOAA asks for attribution, and does not endorse this dataset. The dataset is on the [AWS Open Data Registry](https://registry.opendata.aws/nexrad-arco/).

Do you need another NEXRAD radar? [Open an issue](https://github.com/AtmoScale/radar-datatree/issues). To convert data from your own radars, see [how AtmoScale does it](https://atmoscale.ai/radar-archive-modernization.html).
