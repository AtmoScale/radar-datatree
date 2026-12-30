# From V1 to V2

V2 is a new dataset, built again from the source files. V1 is still there, and code that reads it keeps working.

## Which one should I use?

| | V1 | V2 |
|---|---|---|
| Address | `s3://nexrad-arco/KLOT` | `s3://nexrad-arco/v2/materialized/KLOT` |
| Starts | January 2015 | October 2011 |
| Ends | live, minutes behind the radar | 28 December 2026; not live yet |
| Extra sweeps (SAILS, MRLE, MPDA) | mixed with the regular ones | in their own place, labelled |
| Says what is missing, and why | no | yes |

**Use V2** for anything about the past. **Use V1** if you need data from today.

To know which one you have open:

```python
radar.attrs.get("radar_datatree_version", "1")
```

## What to change in your code

| In V1 | In V2 |
|---|---|
| `prefix="KLOT"` | `prefix="v2/materialized/KLOT"` |
| the dataset `KLOT-lowsweeps` | the views `views/sweep_0` and `views/sweep_1`, in the same dataset |
| `.sel(vcp_time=…)` on low sweeps | `.sel(scan_time=…)` on a view |
| a volume with SAILS can take several time steps | one time step; the extra scans are in `supplemental/` |
| moments are `float32` | they read as `float64`; add `.astype("float32")` |
| `sweep_number` counts from 1 | it counts from 0 |
| attribute `waveform_type` | attribute `waveform` |
| `sails_cut`, `mrle_cut`, `mpda_cut` attributes | the variable `scan_kind`, one value per scan |
| `avset_enabled` attribute | the variable `avset_terminated`, one value per volume |
| `channel_config`, `super_resolution` attributes | variables, one value per scan |

You also need newer packages: `icechunk` 2.5 and `rustytree-xarray` 0.10. They read V1 too.

## Why the facts moved

In V1, facts such as "this sweep is a SAILS repeat" are attributes of a group, and an attribute has one value for the whole dataset. In V2 each volume and each scan has its own, so you can search them. {doc}`/guides/find-scans` shows how.

## The tutorials

The [tutorial notebooks](/tutorials.md) use V1, because they reproduce published results made with it. Two of them belong to {doc}`the paper </paper/index>`.
