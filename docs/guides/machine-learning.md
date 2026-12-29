---
file_format: mystnb
kernelspec:
  name: python3
  display_name: Python 3
---

# Train a model

A model learns from thousands of small samples in random order. The dataset can send them fast, with nothing saved on your disk, if you read it in the right way: **read blocks of consecutive scans, and cut the samples from memory.**

Here the task is a *nowcast*: the model sees four low scans and predicts the one that comes three scans later. The same sampler works for any task that uses scans in a row.

```{image} /_static/diagrams/read-ahead.svg
:alt: Blocks of consecutive scans are read once, windows of seven scans are cut from them in memory, and windows of several blocks are mixed in a batch
:width: 100%
```

## Open the lowest sweep

The {doc}`view </concepts/virtual-references>` `views/sweep_0` has every low scan in order of time, which is what a sampler needs. Two options matter here:

- `mask_and_scale=False` keeps the values as they are stored, one byte each. They need 8 times less memory than decoded values, and the GPU can convert them.
- `range` up to 230 km gives 912 gates. With 720 azimuths, both divide by 16, as a U-Net with up to four levels needs.

```{code-cell} python
import warnings

import icechunk
import numpy as np
import pandas as pd
import xarray as xr

# A harmless warning about empty gates.
warnings.filterwarnings("ignore", message=".*multiple fill values")

storage = icechunk.s3_storage(
    bucket="nexrad-arco",
    prefix="v2/materialized/KLOT",
    region="us-east-1",
    anonymous=True,
)
# The views point to other data of the dataset: allow icechunk to follow them.
access = icechunk.containers_credentials(
    {
        "s3://nexrad-arco/v2/materialized/KLOT/": icechunk.s3_anonymous_credentials()
    }
)
session = icechunk.Repository.open(
    storage, authorize_virtual_chunk_access=access
).readonly_session("main")

view = xr.open_dataset(
    session.store,
    engine="rustytree",
    group="views/sweep_0",
    chunks=None,
    mask_and_scale=False,
)
codes = view["DBZH"].sel(range=slice(0, 230_000))
codes.sizes, codes.dtype
```

## Choose the storms

Keep whole storms apart for validation. Neighbouring scans are almost the same image, so if you split at random, the model is tested on what it has already seen.

```{code-cell} python
train = [("2020-08-10T12:00", "2020-08-11T12:00"), ("2021-06-20T12:00", "2021-06-21T12:00")]
validation = [("2023-07-12T12:00", "2023-07-13T12:00")]
```

## The sampler

The first function lists the blocks. It starts a new one where the radar stopped for more than 12 minutes, so no window jumps over a gap:

```{code-cell} python
from itertools import pairwise

WINDOW = 7  # 4 scans in, and the target 3 scans later
BLOCK = 32  # scans in one read


def find_blocks(times, storms, max_gap="12min"):
    """First and last position of each block. Each window is in one block only."""
    blocks = []
    for start, end in storms:
        first, last = times.slice_locs(start, end)
        steps = np.diff(times[first:last])
        gaps = first + 1 + np.flatnonzero(steps > pd.Timedelta(max_gap))
        for a, b in pairwise([first, *gaps, last]):
            for i in range(a, b - WINDOW + 1, BLOCK - WINDOW + 1):
                blocks.append((i, min(i + BLOCK, b)))
    return blocks
```

The second one reads four blocks at the same time, mixes their windows and gives batches. While you use them, it reads the next four:

```{code-cell} python
from concurrent.futures import ThreadPoolExecutor


def batches(codes, blocks, batch=8, together=4, seed=0):
    """Give (scans, minutes) in random order. Use another seed in each epoch."""
    rng = np.random.default_rng(seed)
    times = codes.indexes["scan_time"]
    order = rng.permutation(blocks)
    groups = [order[i : i + together] for i in range(0, len(order), together)]

    def read(block):
        return codes.isel(scan_time=slice(*block)).values, times[slice(*block)]

    with ThreadPoolExecutor(together) as pool:
        waiting = [pool.submit(read, block) for block in groups[0]]
        for following in [*groups[1:], []]:
            held = [job.result() for job in waiting]
            waiting = [pool.submit(read, block) for block in following]
            windows = [
                (scans[i : i + WINDOW], (when[i : i + WINDOW] - when[i + 3]).total_seconds() / 60)
                for scans, when in held
                for i in range(len(scans) - WINDOW + 1)
            ]
            rng.shuffle(windows)
            for i in range(0, len(windows), batch):
                scans, minutes = zip(*windows[i : i + batch], strict=True)
                yield np.stack(scans), np.stack(minutes).astype("float32")
```

Ask for one batch:

```{code-cell} python
blocks = find_blocks(view.indexes["scan_time"], train)
scans, minutes = next(batches(codes, blocks))
print(scans.shape, scans.dtype)
```

These are 8 windows of 7 scans. Here are two of them, with the time of each scan counted from the last one that the model sees:

```{code-cell} python
---
tags: [hide-input]
mystnb:
  code_prompt_show: "Show the plotting code"
  code_prompt_hide: "Hide the plotting code"
---

import cmweather  # noqa: F401  adds the radar colormaps
import matplotlib.pyplot as plt

shown = [0, 1, 2, 3, 6]
busiest = np.argsort((scans > 1).mean(axis=(1, 2, 3)))[::-1][:2]
theta, r = np.deg2rad(codes.azimuth.values), codes.range.values
sample = xr.Dataset(
    {"dbz": (("window", "scan", "azimuth", "range"), np.where(scans > 1, scans * 0.5 - 33.0, np.nan))},
    coords={
        "x": (("azimuth", "range"), np.sin(theta)[:, None] * r),
        "y": (("azimuth", "range"), np.cos(theta)[:, None] * r),
    },
)
fig, axes = plt.subplots(2, 5, figsize=(10, 4.4), layout="constrained")
for row, w in zip(axes, busiest, strict=True):
    for ax, s in zip(row, shown, strict=True):
        image = sample["dbz"].isel(window=w, scan=s).plot(
            x="x", y="y", ax=ax, cmap="ChaseSpectral", vmin=-10, vmax=70, add_colorbar=False, rasterized=True
        )
        ax.set(aspect="equal", xlabel="", ylabel="", xticks=[], yticks=[])
        target = s == 6
        ax.set_title("now" if s == 3 else f"{minutes[w, s]:+.0f} min", color="#7C5CBF" if target else "#0A7FB0", fontsize=11)
        for spine in ax.spines.values():
            spine.set(color="#7C5CBF" if target else "#0A7FB0", linewidth=2)
fig.colorbar(image, ax=axes, shrink=0.8, label="Reflectivity [dBZ]")
fig.suptitle("Blue: what the model sees. Purple: what it must predict")
plt.show()
```

## Why it is fast

Neighbouring windows share six of their seven scans. If you read each window alone, you ask for the same scan up to seven times. With blocks you ask for it about once:

```{code-cell} python
windows = sum(last - first - WINDOW + 1 for first, last in blocks)
pd.DataFrame(
    {
        "scans to read": [windows * WINDOW, sum(last - first for first, last in blocks)],
        "scans per sample": [WINDOW, sum(last - first for first, last in blocks) / windows],
    },
    index=["one window at a time", "blocks of 32"],
).round(1)
```

Two more things help. The scans of a block are requested together, so there is less waiting. And the next blocks arrive while the model works on the ones before.

```{tip}
Do you wait for data? Raise `together`, which reads more blocks at once and also mixes more moments in a batch. Does it use too much memory? Lower it. One block of 32 scans is 21 MB, and the sampler holds about twice `together` blocks.
```

## Train with PyTorch

The sampler already gives complete batches, so a plain loop is enough. PyTorch is not in the installation of these docs: get it from [pytorch.org](https://pytorch.org/get-started/locally/).

```python
import torch
from torch import nn

device = "cuda" if torch.cuda.is_available() else "cpu"
model = PolarUNet().to(device)  # below
optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3)

for epoch in range(10):
    for scans, minutes in batches(codes, blocks, seed=epoch):
        scans = torch.from_numpy(scans).to(device)
        minutes = torch.from_numpy(minutes).to(device)
        folded = scans == 1  # range folded: there was echo, but not a value
        x = scans.float().masked_fill(folded, 0) / 255  # 0 is -33 dBZ, or no echo

        prediction = model(x[:, :4], minutes[:, 6])
        error = (prediction - x[:, 6]) ** 2
        loss = error[~folded[:, 6]].mean()

        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
```

To go back to dBZ: `prediction * 255 * 0.5 - 33`.

This model is small, to show how the parts fit together. It is not a good forecast.

:::{dropdown} A small U-Net for radar images
Two details are for radar. The image is a circle, so the edge at 360° continues at 0°: `wrap` joins them. And the time to the target changes from one sample to the next, so the model receives it as one more image.

```python
class Block(nn.Module):
    def __init__(self, inputs, outputs):
        super().__init__()
        self.a = nn.Conv2d(inputs, outputs, 3)
        self.b = nn.Conv2d(outputs, outputs, 3)

    @staticmethod
    def wrap(x):
        x = nn.functional.pad(x, (0, 0, 1, 1), mode="circular")  # azimuth
        return nn.functional.pad(x, (1, 1, 0, 0))  # range

    def forward(self, x):
        x = torch.relu(self.a(self.wrap(x)))
        return torch.relu(self.b(self.wrap(x)))


class PolarUNet(nn.Module):
    def __init__(self, width=16):
        super().__init__()
        self.down1 = Block(5, width)
        self.down2 = Block(width, 2 * width)
        self.bottom = Block(2 * width, 4 * width)
        self.up2 = Block(6 * width, 2 * width)
        self.up1 = Block(3 * width, width)
        self.last = nn.Conv2d(width, 1, 1)
        nn.init.zeros_(self.last.weight)  # the first forecast is "nothing moves"
        nn.init.zeros_(self.last.bias)

    def forward(self, x, minutes):
        lead = (minutes / 30)[:, None, None, None].expand(-1, 1, *x.shape[2:])
        a = self.down1(torch.cat([x, lead], 1))
        b = self.down2(nn.functional.max_pool2d(a, 2))
        c = self.bottom(nn.functional.max_pool2d(b, 2))
        bigger = nn.functional.interpolate
        b = self.up2(torch.cat([bigger(c, scale_factor=2), b], 1))
        a = self.up1(torch.cat([bigger(b, scale_factor=2), a], 1))
        # Start from the last scan, and learn only what changes.
        return x[:, -1] + self.last(a)[:, 0]
```
:::

## Before you trust the result

- **Three scans later is not a fixed time.** The radar changes its pace, and SAILS adds low scans. Look at the times in the figure. This is why the sampler gives `minutes`. If you need a fixed lead time, choose the target by `minutes` instead.
- **Compare with doing nothing.** The simplest forecast says that nothing moves: `x[:, 3]`. A useful model is better than that, on storms that it did not see.
- **Most gates are empty.** A model that always predicts "no rain" has a small mean error. Also measure where there is echo, for example above 35 dBZ.
- **The order is not completely random.** A batch mixes the windows of `together` blocks, not of all of them. If training is not stable, raise `together`, or use smaller blocks.
- **Say which version you used.** Write down `session.snapshot_id`, and others can train on exactly the same data: {doc}`stream-and-share`.

## If the data fits in memory

For a few storms you do not need a sampler. Read them once, and cut the windows with [xbatcher](https://xbatcher.readthedocs.io/en/stable/), which works on xarray objects:

```python
import xbatcher

storm = codes.sel(scan_time=slice(*train[0])).load()
windows = xbatcher.BatchGenerator(
    storm,
    input_dims={"scan_time": 7, "azimuth": 720, "range": 912},
    input_overlap={"scan_time": 6},
)
windows[0].sizes
```

A day of low scans is about 300 MB in this form. xbatcher does not look for gaps, so give it periods without them. Use the sampler when the storms no longer fit, or when you do not want to wait for all of them before the first step.

## Go deeper

- Why the view exists, and why it uses `scan_time`: {doc}`/concepts/virtual-references`
- What codes 0 and 1 mean: {doc}`missing-data`
- Why one scan is the smallest read: {doc}`/concepts/storage`
