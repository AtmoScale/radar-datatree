"""Time the same training batches from the original radar files and from the dataset.

Both sides give the same samples, in the same order, with the same values: 7 low scans in a
row, 8 samples in a batch, from the blocks of docs/guides/machine-learning.md. Only the source
changes. Nothing is written to disk, and no model is trained.

- Dataset: the sampler of the guide.
- Files: download each NEXRAD Level II file once per block, decode only the low sweeps that the
  block needs with xradar, in several processes, and cut the same windows. Which sweeps those
  are is found before the clock starts, and each source reads a little first without being timed.

    uv run python scripts/benchmark_batches.py
"""

import argparse
import csv
import re
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import boto3
import numpy as np
import pandas as pd
import xarray as xr
import xradar  # noqa: F401  adds the reader of the radar files
from botocore import UNSIGNED
from botocore.config import Config

ROOT = Path(__file__).resolve().parents[1]
BUCKET = "unidata-nexrad-level2"
SITE = "KLOT"
LOW = 0.7  # degrees: the sweeps of the lowest angle are below this

# Run the cells of the guide that open the dataset and define the sampler.
guide = (ROOT / "docs" / "guides" / "machine-learning.md").read_text()
g = {}


def client():
    return boto3.client(
        "s3", region_name="us-east-1", config=Config(signature_version=UNSIGNED)
    )


def download(key):
    return client().get_object(Bucket=BUCKET, Key=key)["Body"].read()


def list_files(day):
    pages = (
        client()
        .get_paginator("list_objects_v2")
        .paginate(Bucket=BUCKET, Prefix=f"{day:%Y/%m/%d}/{SITE}/")
    )
    keys = [
        item["Key"]
        for page in pages
        for item in page.get("Contents", [])
        if "MDM" not in item["Key"]
    ]
    stamps = [
        pd.to_datetime(re.search(r"(\d{8}_\d{6})", key)[1], format="%Y%m%d_%H%M%S")
        for key in keys
    ]
    return pd.Series(keys, index=stamps)


def index_file(key):
    """Start time of each low surveillance sweep of a file. Not timed."""
    tree = xr.open_datatree(download(key), engine="nexradlevel2")
    found = {}
    for name, node in tree.children.items():
        if name.startswith("sweep_") and "ZDR" in node and "VRADH" not in node:
            if float(node["sweep_fixed_angle"]) < LOW:
                found[int(name[6:])] = pd.Timestamp(node["time"].values.min())
    return found


def read_file(key, sweeps):
    """Download one file and decode the sweeps, as stored: one byte for each gate."""
    data = download(key)
    scans = []
    for number in sweeps:  # faster than opening the file as a tree
        sweep = xr.open_dataset(
            data, engine="nexradlevel2", group=f"sweep_{number}", mask_and_scale=False
        )
        scans.append(sweep["DBZH"].sortby("azimuth").values[:, :912])
    return scans


def file_batches(jobs, workers, window, batch=8, together=4, seed=0):
    """The sampler of the guide, with files as the source. jobs: the files of each block."""
    rng = np.random.default_rng(seed)
    order = rng.permutation(len(jobs))
    groups = [order[i : i + together] for i in range(0, len(order), together)]

    def ask(group):
        return [
            [workers.submit(read_file, key, sweeps) for key, sweeps in jobs[n]]
            for n in group
        ]

    waiting = ask(groups[0])
    for following in [*groups[1:], []]:
        held = [
            np.stack([scan for job in block for scan in job.result()])
            for block in waiting
        ]
        waiting = ask(following)
        windows = [
            scans[i : i + window]
            for scans in held
            for i in range(len(scans) - window + 1)
        ]
        rng.shuffle(windows)
        for i in range(0, len(windows), batch):
            yield np.stack(windows[i : i + batch])


def timed(batches):
    start = time.perf_counter()
    samples = sum(len(scans) for scans in batches)
    return samples, time.perf_counter() - start


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--blocks", type=int, default=8, help="blocks in each round")
    parser.add_argument("--processes", type=int, default=8)
    parser.add_argument("--out", default="benchmark_batches.csv")
    options = parser.parse_args()

    for cell in re.findall(r"```\{code-cell\} python\n(.*?)```", guide, re.S):
        if (
            not cell.startswith("---")
            and "next(" not in cell
            and "DataFrame" not in cell
        ):
            exec(cell, g)
    view, codes, window = g["view"], g["codes"], g["WINDOW"]
    times = view.indexes["scan_time"]
    blocks = [
        b for b in g["find_blocks"](times, g["train"]) if b[1] - b[0] == g["BLOCK"]
    ]
    rng = np.random.default_rng(2026)
    chosen = rng.choice(len(blocks), (options.rounds, options.blocks), replace=False)

    rows = []
    with (
        ProcessPoolExecutor(options.processes) as workers,
        ThreadPoolExecutor(8) as threads,
    ):
        for number, group in enumerate(chosen, start=1):
            mine = [blocks[i] for i in group]
            volumes = [
                pd.DatetimeIndex(view["vcp_time"][slice(*b)].values) for b in mine
            ]
            days = sorted({t.normalize() for v in volumes for t in v})
            files = pd.concat(threads.map(list_files, days)).sort_index()
            keys = {
                t: files.iloc[files.index.get_indexer([t], method="nearest")[0]]
                for v in volumes
                for t in v
            }
            index = dict(
                zip(keys.values(), workers.map(index_file, keys.values()), strict=True)
            )
            jobs = []
            for block, volume in zip(mine, volumes, strict=True):
                scans = pd.Series(times[slice(*block)]).groupby(volume, sort=False)
                job = []
                for start, wanted in scans:
                    known = index[keys[start]]
                    sweeps = [
                        min(known, key=lambda s, t=t: abs(known[s] - t)) for t in wanted
                    ]
                    assert all(
                        abs(known[s] - t) < pd.Timedelta("5s")
                        for s, t in zip(sweeps, wanted, strict=True)
                    )
                    job.append((keys[start], sweeps))
                jobs.append(job)

            # The two sources must hold the same values.
            same = np.stack(
                [scan for key, sweeps in jobs[0][:3] for scan in read_file(key, sweeps)]
            )
            assert np.array_equal(
                same, codes[slice(mine[0][0], mine[0][0] + len(same))].values
            )

            # One read that does not count, so that no source pays for its first connection.
            spare = [b for b in blocks if b not in mine][:4]
            timed(scans for scans, _ in g["batches"](codes, spare))
            list(
                workers.map(read_file, *zip(*jobs[0][: options.processes], strict=True))
            )

            order = ["dataset", "files"]
            for name in order if number % 2 else reversed(order):
                if name == "dataset":
                    source = (
                        scans for scans, _ in g["batches"](codes, mine, seed=number)
                    )
                else:
                    source = file_batches(jobs, workers, window, seed=number)
                samples, seconds = timed(source)
                row = {
                    "round": number,
                    "source": name,
                    "samples": samples,
                    "scans": options.blocks * g["BLOCK"],
                    "files": sum(map(len, jobs)) if name == "files" else 0,
                    "seconds": round(seconds, 3),
                    "samples_per_second": round(samples / seconds, 2),
                }
                rows.append(row)
                print(row, flush=True)
    with open(options.out, "w", newline="") as file:
        writer = csv.DictWriter(file, rows[0])
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
