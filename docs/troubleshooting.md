# Troubleshooting

Look for the last line of your error message here. If it is not on this page, or the answer does not help, [**open an issue on GitHub**](#open-an-issue). You do not need to be sure that it is a bug.

## Installation

`wrong msgpack marker` or `array had incorrect length`
: `icechunk` and `rustytree-xarray` do not match. Install both again with the versions in {doc}`installation`.

`unrecognized engine 'rustytree'`
: `rustytree-xarray` is not in the Python that is running. In a notebook, check that the kernel is the environment where you installed it.

`'Dataset' object has no attribute 'xradar'`
: Add `import xradar` at the top. You do not use the name, but it adds `.xradar` to xarray.

## Connection

`the repository doesn't exist`
: The `prefix` is wrong. Copy the address from {doc}`reference/datasets`.

`InvalidAccessKeyId`, or another message about credentials
: Your computer has AWS keys, and they are being used. The data is public, so pass `anonymous=True` to `icechunk.s3_storage`.

`PermanentRedirect`
: The region is wrong. Use `region="us-east-1"`.

The connection hangs or is refused
: Your network may block Amazon S3. Ask for access to `nexrad-arco.s3.amazonaws.com`, port 443.

## Selecting data

`you need to authorize the virtual chunk container`
: You are reading a view, and icechunk needs your permission to follow its references. Connect as in step 1 of the {doc}`quickstart`, with `authorize_virtual_chunk_access`.

`Reindexing only valid with uniquely valued Index objects`
: You used `method="nearest"` on a whole view, where a few times are repeated. Select a period first: `view.sel(scan_time=slice(start, end))`. {doc}`concepts/virtual-references` explains why.

`not all values found in index 'vcp_time'`
: No volume begins at exactly that time. Add `method="nearest"`, or select a period with `slice(start, end)`.

`No variable named 'VRADH'`
: That sweep did not measure it. The lowest angle has two sweeps, one for reflectivity and one for velocity: {doc}`guides/moments`.

`'Dataset' object has no attribute 'longitude'`
: The position of the radar is above the sweep in the tree. Open the sweep with `.to_dataset(inherit="all_coords")`.

The selection is empty, or the scan is from another day
: The radar was using another scan pattern at that time. {doc}`guides/find-scans` looks in all of them.

The map is white, or has holes
: Often this is correct, because the radar saw no echo. {doc}`guides/missing-data` says how to know.

It is very slow
: The code may be reading more than you need. See {doc}`guides/performance`.

## Open an issue

Questions are welcome too. An issue is public, so the answer also helps the next person.

```{button-link} https://github.com/AtmoScale/radar-datatree/issues/new?title=Problem%3A%20&body=%2A%2AWhat%20I%20wanted%20to%20do%2A%2A%0A%0A%0A%2A%2AThe%20code%2C%20as%20short%20as%20possible%2A%2A%0A%60%60%60python%0A%0A%60%60%60%0A%0A%2A%2AThe%20whole%20error%20message%2A%2A%0A%60%60%60%0A%0A%60%60%60%0A%0A%2A%2AVersions%2A%2A%20%28output%20of%20the%20code%20in%20%22Tell%20us%22%20on%20the%20troubleshooting%20page%29%0A
:color: primary

Open an issue on GitHub
```

**Tell us** what you wanted to do, the shortest code that fails, the whole error message, and the output of this:

```python
import sys
from importlib.metadata import version

print("python", sys.version.split()[0], sys.platform)
for name in ("xarray", "zarr", "icechunk", "rustytree-xarray", "xradar"):
    print(name, version(name))
```

Do not include passwords or keys. You need a free GitHub account.
