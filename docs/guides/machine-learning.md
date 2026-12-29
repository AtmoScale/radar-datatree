---
file_format: mystnb
kernelspec:
  name: python3
  display_name: Python 3
---

# Get training batches fast

To train a model you need thousands of small samples in random order. With the original radar files, most of the time goes to getting them out. With the dataset they come **more than 100 times faster**, and nothing is saved on your disk:

```{code-cell} python
---
tags: [hide-input]
mystnb:
  code_prompt_show: "Show the plotting code"
  code_prompt_hide: "Hide the plotting code"
---

import matplotlib.pyplot as plt

# Medians of scripts/benchmark_batches.py, on 29 December 2026.
speed = {"Radar files": 1.1, "Radar DataTree V2": 189}
fig, ax = plt.subplots(figsize=(8, 1.9), layout="constrained")
bars = ax.barh(list(speed), list(speed.values()), color=["#D9661A", "#0A7FB0"], height=0.6)
ax.bar_label(bars, padding=5, fontsize=14, fontweight="bold")
ax.invert_yaxis()
ax.set_title("Training samples per second, the same samples from each source", loc="left", fontsize=11)
ax.set_xticks([])
ax.tick_params(labelsize=12, length=0)
ax.spines[:].set_visible(False)
plt.show()
```

One sample is seven low scans in a row, of 720 × 912 gates. A batch of eight takes about 7 seconds from the files, and about 0.04 seconds from the dataset. {ref}`How we measured it <batch-benchmark>`.

## Why the files are slow

A radar file holds one volume: all the sweeps, and all the moments. A sample needs a little of each file, but you have to download and unpack all of it. In the dataset, each scan of each moment has its own address:

```{image} /_static/diagrams/files-or-dataset.svg
:alt: To get seven low scans from radar files you download and unpack five whole files with all their sweeps. From the dataset you read only the seven scans
:width: 100%
```

The rest of this page builds the sampler, step by step, with real storms. The samples are for a *nowcast*: the model sees four low scans and predicts the one that comes three scans later. The same sampler works for any task that uses scans in a row. The idea is in one picture: **read blocks of consecutive scans, and cut the samples from memory.**

```{image} /_static/diagrams/read-ahead.svg
:alt: Blocks of consecutive scans are read once, windows of seven scans are cut from them in memory, and windows of several blocks are mixed in a batch
:width: 100%
```

## 1. Open the lowest sweep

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

## 2. Choose the storms

Neighbouring scans are almost the same image. If you split them at random, the model is tested on what it has already seen. So keep whole storms apart: ten days to train, and others to test.

```{code-cell} python
def day(date):
    """24 hours from noon UTC, so that one night is not cut in two."""
    start = pd.Timestamp(f"{date}T12:00")
    return start, start + pd.Timedelta("24h")


train = [
    day(date)
    for date in [
        "2019-05-27", "2019-09-27", "2020-05-23", "2021-06-20", "2021-08-10",
        "2021-10-11", "2022-07-23", "2023-07-28", "2024-07-14", "2024-07-15",
    ]
]  # fmt: skip
test = [day("2020-08-10"), day("2023-07-12")]
```

One of the test days is the derecho of 10 August 2020, a line of storms with destructive wind that crossed Iowa and Illinois. We use it to show each step. This is what the radar saw:

```{code-cell} python
---
tags: [hide-input]
mystnb:
  code_prompt_show: "Show the plotting code"
  code_prompt_hide: "Hide the plotting code"
---

import cmweather  # noqa: F401  adds the radar colormaps

SEEN, TARGET = "#0A7FB0", "#7C5CBF"
theta, r = np.deg2rad(codes["azimuth"].values), codes["range"].values


def to_dbz(scans):
    """Decode scans and add x and y, to draw them as maps."""
    return xr.DataArray(
        np.where(scans > 1, scans * 0.5 - 33.0, np.nan),
        dims=("azimuth", "range"),
        coords={
            "x": (("azimuth", "range"), np.sin(theta)[:, None] * r),
            "y": (("azimuth", "range"), np.cos(theta)[:, None] * r),
        },
    )


def draw(ax, scan, title="", color=None, step=1):
    image = to_dbz(scan)[::step, ::step].plot(
        x="x", y="y", ax=ax, cmap="ChaseSpectral", vmin=-10, vmax=70, add_colorbar=False, rasterized=True
    )
    ax.set(aspect="equal", xlabel="", ylabel="", xticks=[], yticks=[])
    ax.set_title(title, fontsize=10, color=color or "#0F2F4D")
    for spine in ax.spines.values():
        spine.set(color=color or "#CBD5E1", linewidth=2.5 if color else 1)
    return image


storm = codes.sel(scan_time=slice("2020-08-10T18:30", "2020-08-10T22:00"))
storm = storm.isel(scan_time=np.linspace(0, storm.sizes["scan_time"] - 1, 5).astype(int)).load()

fig, axes = plt.subplots(1, 5, figsize=(10, 2.5), layout="constrained")
for ax, scan in zip(axes, storm, strict=True):
    image = draw(ax, scan.values, pd.Timestamp(scan["scan_time"].values).strftime("%H:%M UTC"))
fig.colorbar(image, ax=axes, shrink=0.8, label="Reflectivity [dBZ]")
plt.show()
```

## 3. Read a block

A **block** is 32 scans in a row, one to two hours of a storm, in one read. This function lists the blocks. It starts a new one where the radar stopped for more than 12 minutes, so no window jumps over a gap:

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

Here is one block of the derecho. A **window** is one sample for the model: seven scans of the block, four that it sees (blue) and the last one, which it must predict (purple). Move the window one scan, and you have the next sample. Everything is in memory already.

```{code-cell} python
---
tags: [hide-input]
mystnb:
  code_prompt_show: "Show the plotting code"
  code_prompt_hide: "Hide the plotting code"
---

times = view.indexes["scan_time"]
first, last = next(b for b in find_blocks(times, test) if times[b[0]] > pd.Timestamp("2020-08-10T18:50"))
block, when = codes.isel(scan_time=slice(first, last)).values, times[first:last]

START = 9  # the window that is framed
colors = {START + i: SEEN for i in range(4)} | {START + 6: TARGET}
fig, axes = plt.subplots(4, 8, figsize=(10, 5.8), layout="constrained")
for i, ax in enumerate(axes.flat):
    draw(ax, block[i], f"{when[i]:%H:%M}", colors.get(i), step=3)
plt.show()
```

## 4. Mix the windows

If the model saw these windows in order, it would learn one storm, forget it, and learn the next. It needs them mixed. This function reads four blocks of different moments at the same time, mixes their windows and gives **batches** of eight. While you use them, it reads the next four:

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

That is 8 windows of 7 scans. This is the last scan that the model sees in each one. Four blocks are mixed here:

```{code-cell} python
---
tags: [hide-input]
mystnb:
  code_prompt_show: "Show the plotting code"
  code_prompt_hide: "Hide the plotting code"
---

fig, axes = plt.subplots(2, 4, figsize=(10, 5.2), layout="constrained")
for number, (ax, window) in enumerate(zip(axes.flat, scans, strict=True), start=1):
    draw(ax, window[3], f"sample {number}", step=2)
plt.show()
```

## 5. What the model sees

A radar scan is a circle, but a U-Net takes a rectangle. You do not have to make a map: the scan is already a table of azimuth and distance, and the model reads it like that. Here is one sample of the derecho, first as you see it and then as the model does:

```{code-cell} python
---
tags: [hide-input]
mystnb:
  code_prompt_show: "Show the plotting code"
  code_prompt_hide: "Hide the plotting code"
---

window, minutes_to = block[START : START + 7], (when[START : START + 7] - when[START + 3]).total_seconds() / 60
fig, axes = plt.subplots(2, 5, figsize=(10, 4.6), layout="constrained")
for column, i in enumerate([0, 1, 2, 3, 6]):
    color = TARGET if i == 6 else SEEN
    draw(axes[0, column], window[i], "now" if i == 3 else f"{minutes_to[i]:+.0f} min", color)
    ax = axes[1, column]
    to_dbz(window[i]).plot.imshow(ax=ax, cmap="ChaseSpectral", vmin=-10, vmax=70, add_colorbar=False)
    ax.set(xlabel="distance", ylabel="azimuth, 0° to 360°" if column == 0 else "", xticks=[], yticks=[])
    ax.spines[:].set(color=color, linewidth=2.5)
fig.suptitle("Blue: what the model sees. Purple: what it must predict", fontsize=11)
plt.show()
```

The top edge and the bottom edge of the rectangle are neighbours in the sky, both to the north. The model below joins them.

## 6. Give the batches to PyTorch

The sampler already gives complete batches, so a plain loop is enough. Here `PolarUNet` is a small example, below. Use your own model in its place. PyTorch is not in the installation of these docs: get it from [pytorch.org](https://pytorch.org/get-started/locally/).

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

:::{dropdown} The model: a small U-Net for radar images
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

## Why blocks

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

So the way you read matters too. This is the same dataset, read in three ways:

```{code-cell} python
---
tags: [hide-input]
mystnb:
  code_prompt_show: "Show the plotting code"
  code_prompt_hide: "Hide the plotting code"
---

# Measured on 29 December 2026. Median of five runs of each.
speed = {
    "One sample at a time": 13,
    "One sample at a time,\n4 reads at once": 47,
    "Blocks of 32 scans,\n4 reads at once": 339,
}
fig, ax = plt.subplots(figsize=(8, 2.6), layout="constrained")
bars = ax.barh(list(speed), list(speed.values()), color=["#94A3B8", "#94A3B8", SEEN], height=0.6)
ax.bar_label(bars, padding=5, fontsize=12, fontweight="bold")
ax.invert_yaxis()
ax.set_title("Samples per second, each one 7 scans of 720 × 912 gates", loc="left", fontsize=11)
ax.set_xticks([])
ax.spines[["top", "right", "bottom"]].set_visible(False)
plt.show()
```

**With the same number of reads at once, blocks are about 7 times faster.** These runs are longer than the ones above, about 800 samples each for the blocks, so the first wait counts less and the rate is higher.

Two more things help. The scans of a block are requested together, so there is less waiting. And the next blocks arrive while the model works on the ones before.

```{tip}
Do you wait for data? Raise `together`, which reads more blocks at once and also mixes more moments in a batch. Does it use too much memory? Lower it. One block of 32 scans is 21 MB, and the sampler holds about twice `together` blocks.
```

(batch-benchmark)=
## How we measured it

Both sources give the same samples, in the same order. In each round we compared the values of the first files with the dataset, and they are the same. Only the source changes:

| | Radar files | Radar DataTree V2 |
|---|---|---|
| Read from | NEXRAD Level II files, `s3://unidata-nexrad-level2` | `views/sweep_0` of this dataset |
| Method | blocks of 32 scans, read ahead | blocks of 32 scans, read ahead |
| At the same time | 8 processes, one file each | 4 blocks |
| To get a scan | download the file, decode only the low sweeps with [xradar](https://docs.openradarscience.org/projects/xradar/) | read the scan |
| Samples per second, median | 1.1 | 189 |
| Lowest and highest | 1.1 to 1.6 | 150 to 302 |

- **When and where:** 29 December 2026, a cloud machine with 4 processor cores, streaming from AWS. Your numbers depend on your connection and your processor.
- **How much:** three rounds, one source after the other. Each round has 8 blocks from the ten training days, which is 208 samples in batches of 8.
- **In favor of the files:** each file is opened once for all its low scans, and we found where those scans are before the clock started.
- **What it does not say:** this is the time to load the data. It is not the time to train, and it says nothing about how good a model is. A faster file reader than xradar would make the difference smaller.

Run it yourself: [`scripts/benchmark_batches.py`](https://github.com/AtmoScale/radar-datatree/blob/main/scripts/benchmark_batches.py).

## Before you trust a model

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
