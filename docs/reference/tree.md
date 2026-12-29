# The tree

Every group of a V2 dataset. For the reasons, see {doc}`/concepts/data-model`.

## Groups

| Path | Holds | Shape of a moment |
|---|---|---|
| `/` | the radar and the dataset, as attributes | |
| `/VCP-NNN` | one pattern: facts about each volume | |
| `/VCP-NNN/sweep_k` | the sweeps of the pattern, in order | `(vcp_time, azimuth, range)` |
| `/VCP-NNN/supplemental/sweep_k` | SAILS and MRLE repeats of `sweep_k` | `(vcp_time, sequence_number, azimuth, range)` |
| `/VCP-NNN/mpda/sweep_k` | the optional second Doppler sweep that goes with `sweep_k` | `(vcp_time, sequence_number, azimuth, range)` |
| `/VCP-NNN/base_tilt/…` | sweeps below the lowest angle of the pattern | as above |
| `/views/sweep_k` | all scans of `sweep_k`, of every pattern | `(scan_time, azimuth, range)` |

`supplemental`, `mpda` and `base_tilt` are only in the patterns that can have them.

## Dimensions

| Name | What it is |
|---|---|
| `vcp_time` | start of the volume, UTC. One step is one source file |
| `scan_time` | in the views, start of the scan |
| `azimuth` | direction in degrees from north, clockwise: center of each ray |
| `range` | distance to the center of each gate, in metres: from 2,125 m, every 250 m |
| `sequence_number` | in `supplemental`: 1, 2, 3 for each extra scan. In `mpda`: 0 for the regular pass, then the same |

A sweep has the same number of gates in every volume. A shorter scan ends in NaN.

## Attributes of the dataset

In `radar.attrs`:

| Attribute | What it is |
|---|---|
| `radar_datatree_version` | version of this layout, `2.0`. V1 does not have it |
| `instrument_name` | the radar, such as `KLOT` |
| `latitude`, `longitude`, `altitude` | position of the antenna. Altitude is in metres above sea level |
| `max_range` | distance to the last gate, in metres |
| `extent_spatial_bbox` | area covered: west, south, east, north |
| `extent_temporal_interval` | start of the first volume. The end is open: read the last `vcp_time` |
| `views` | the views it has |
| `storage_profile` | `materialized`: the dataset holds the data itself |
| `file_name_patterns` | names of the source files |
| `license`, `acknowledgement`, `references` | terms, and what to cite |

## Attributes of a sweep

| Attribute | What it is |
|---|---|
| `moments` | the moments it has |
| `reference_for` | the moments to take from it |
| `cut_role` | `surveillance`, `doppler`, `mpda`, `batch` or `staggered` |
| `waveform` | how the pulses are sent, with the name that the radar's manual uses |
| `family` | `sweep`, `supplemental`, `mpda` or `base_tilt` |
| `vcp`, `sweep` | number of the pattern and of the sweep |
| `pairs_with` | the sweep it goes with: a Doppler sweep with its surveillance sweep |
| `supplemental_node`, `mpda_node` | where its extra sweeps are. Only present if it can have them |

The paths in these attributes start at the pattern: `supplemental/sweep_1` is `/VCP-212/supplemental/sweep_1`.
