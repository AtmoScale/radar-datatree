---
file_format: mystnb
kernelspec:
  name: python3
  display_name: Python 3
---

# Stream the data, share the code

You do not download a film every time you want to watch it: you stream it. Do the same here. **Keep the data in one place, connect to it, and read what you need.**

```{image} /_static/diagrams/stream-one-dataset.svg
:alt: Three people with three different copies, compared with three people who read one dataset with a named version
:width: 100%
```

Please do not save your own copy of the data. A copy:

- **breaks reproducibility.** Nobody can tell which data you used, or whether it was changed;
- **gets old.** Corrections to the dataset never reach it;
- **costs storage**, again for each person who makes one.

When everyone reads the same dataset, a few lines of code are all you need to share.

## Share a result that others can repeat

Three things define a result: the **version** of the dataset, the **selection** and the **code**. Here are all three in one short script:

```{code-cell} python
import warnings

import icechunk
import xarray as xr

# Two harmless warnings, about empty gates and about plots of round data.
warnings.filterwarnings("ignore", message=".*(multiple fill values|cell centers)")

storage = icechunk.s3_storage(
    bucket="nexrad-arco",
    prefix="v2/materialized/KLOT",
    region="us-east-1",
    anonymous=True,
)
repo = icechunk.Repository.open(storage)

# 1. The version
session = repo.readonly_session(tag="bulk")
radar = xr.open_datatree(
    session.store, engine="rustytree", chunks=None, lazy_indexes=True
)

# 2. The selection
storm = radar["VCP-212/sweep_0/DBZH"].sel(
    vcp_time=slice("2020-08-10T20:00", "2020-08-10T20:30")
)

# 3. The code
strong = (storm.load() > 50).sum(("azimuth", "range"))
strong.to_series().rename("gates above 50 dBZ").to_frame()
```

Anyone who runs it, anywhere, reads the same bytes and gets the same table. There is no file to send.

## Choose the version

The dataset keeps versions, as Git does for code. New data makes a new version, and does not touch the earlier ones.

```{code-cell} python
print("named versions:", sorted(repo.list_tags()))
print("latest version:", repo.lookup_branch("main"))
```

| You want | Open with |
|---|---|
| the newest data | `repo.readonly_session("main")` |
| a named version, for a paper or a report | `repo.readonly_session(tag="bulk")` |
| the exact version that you have open now | note `session.snapshot_id`, then `repo.readonly_session(snapshot_id="…")` |

```{important}
For a paper or a report, use a **named version** and write its name down. Versions without a name can be removed after some time.
```

## What to keep

Keep what *you* made: the code, the figures, and small results such as the table above. Leave the radar data where it is.

If reading feels slow, the answer is almost never a copy. {doc}`performance` shows how to read less, and how to run your code next to the data.

## Cite the data

The `license`, `acknowledgement` and `references` attributes of the dataset say how. Add the version that you used. The {doc}`/about` page has the citation of Radar DataTree.

```{code-cell} python
print(radar.attrs["license"])
```
