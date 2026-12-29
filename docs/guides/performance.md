# Make it fast

Most slow code reads more than it needs. Four habits avoid it.

## 1. Open it the fast way

```python
radar = xr.open_datatree(
    session.store, engine="rustytree", chunks=None, lazy_indexes=True
)
```

- `engine="rustytree"` reads the description of the whole tree at once.
- `lazy_indexes=True` waits to read the time axes until you use them.
- `chunks=None` keeps Dask out. **Do not use `chunks={}`**: it loads up to 288 volumes at a time and can fill your memory.

Open the dataset once and keep the object. Opening takes about two seconds, and each read after that is quick.

If you need one group only, it opens faster alone: `xr.open_datatree(..., group="/VCP-212")`.

## 2. Select first, compute later

```python
# Good: chooses the scans, then reads them
sweep["DBZH"].sel(vcp_time=slice(start, end)).load()

# Slow: reads everything, then chooses
sweep["DBZH"].load().sel(vcp_time=slice(start, end))
```

`xr.concat`, `stack` and `expand_dims` also read the data. Select in each group first, and combine the small results.

## 3. Know what one read costs

The smallest piece you can read is **one moment of one scan**. This decides what is cheap:

| You read | Cost |
|---|---|
| one scan | one small request, well under a second |
| one point in one scan | the same as the whole scan |
| one point in 120 scans | 120 scans, a few seconds |
| one point in all scans of a year | tens of thousands of scans: plan for it |

So if you need several points, take them all from the same read.

If you need many samples in random order, for example to train a model, read blocks and cut the samples from them: {doc}`machine-learning`.

## 4. Use less memory

Values become `float64` when they are read, which is 8 times larger than what is stored for `DBZH`. Convert them, and do long periods in parts:

```python
total = 0
for month in pd.date_range("2020-01-01", "2020-12-01", freq="MS"):
    window = slice(month, month + pd.offsets.MonthBegin())
    part = sweep["DBZH"].sel(vcp_time=window).astype("float32")
    total = total + (part.load() > 40).sum("vcp_time")
```

## If you need Dask

For a cluster, ask for a small step in time, open only the group you need, and still select first:

```python
pattern = xr.open_datatree(
    session.store, engine="rustytree", group="/VCP-212", chunks={"vcp_time": 24}
)
```

## Where you run it matters

The data is in the AWS region `us-east-1`. For large jobs, run your code there.

## Another reader

`engine="zarr"`, from xarray itself, gives the same values, but it takes minutes to open the whole tree. Open one group instead. Parts of the dataset can have chunks of unequal length, which `zarr` calls experimental, so it may need this first:

```python
import zarr

zarr.config.set({"array.rectilinear_chunks": True})
sweep = xr.open_dataset(
    session.store,
    engine="zarr",
    group="VCP-212/sweep_0",
    consolidated=False,
    chunks=None,
)
```

## Go deeper

{doc}`/concepts/storage` explains chunks and shards, and why these costs are what they are.
