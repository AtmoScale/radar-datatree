# Codes

The dataset explains its own codes, so you do not have to remember them. Each variable has the meanings in its attributes, in one of two ways:

- `flag_values`: it holds **one** code.
- `flag_masks`: it holds a **sum** of flags, and several can be true.

These two functions read them:

```python
def words(variable):
    """The codes of a variable, as words."""
    meanings = variable.attrs["flag_meanings"].split()
    names = dict(zip(variable.attrs["flag_values"], meanings))
    return variable.to_pandas().map(names.get)


def has_flag(variable, *names):
    """True where any of the named flags is set."""
    meanings = variable.attrs["flag_meanings"].split()
    masks = dict(zip(meanings, variable.attrs["flag_masks"]))
    return (variable & sum(masks[name] for name in names)) > 0
```

(scan-kind)=
## `scan_kind`

One code. What a place in a sweep holds.

| Code | Name | A scan? | Meaning |
|---|---|---|---|
| 0 | `not_scanned` | no | this volume did not plan it |
| 1 | `regular` | yes | a sweep of the pattern |
| 2 | `sails` | yes | a SAILS repeat |
| 3 | `mrle` | yes | an MRLE repeat |
| 4 | `avset` | no | AVSET ended the volume before it |
| 5 | `missing` | no | planned, but lost or damaged in the source file |

(cut-role)=
## `cut_role`

One code. What the scan is for. An empty place has it too, so check `scan_kind` as well.

| Code | Name | Meaning |
|---|---|---|
| 1 | `surveillance` | long range: reflectivity and polarimetric moments |
| 2 | `doppler` | velocity |
| 3 | `mpda` | second Doppler sweep at the same angle |
| 4 | `batch` | everything in one sweep, at middle angles |
| 5 | `staggered` | pulses at uneven intervals |

(volume-status)=
## `volume_status`

A sum of flags. 0 means nothing to report. A volume that AVSET ended early is still 0.

| Value | Name | What happened | Is the data good? |
|---|---|---|---|
| 1 | `partial_start` | the file lost its start | what is left |
| 2 | `partial_end` | the file stops too soon | what is left |
| 4 | `incomplete_cut` | a sweep lost rays; its place is empty | the other sweeps |
| 8 | `restarted_cut` | the radar began a sweep again; the complete one is stored | yes |
| 16 | `no_metadata` | the file has no list of planned sweeps | usually |
| 32 | `no_volume_header` | the file has no header | usually |
| 64 | `bad_geometry` | a sweep has another grid; its place is empty | the other sweeps |
| 128 | `unplaced_cut` | a sweep is not in the pattern; it was left out | the other sweeps |
| 256 | `corrupt` | part of the file cannot be read | what is left |
| 512 | `unreadable` | nothing can be read | no, the volume is empty |
| 1024 | `elevation_off` | a sweep was over 0.15° from its planned angle | yes, at another angle |
| 2048 | `kind_inferred` | the file did not mark its SAILS scans; they were recognized by their angle | yes |
| 4096 | `unknown_vcp` | the pattern cannot be read | check it |
| 8192 | `duplicate` | two files of the same volume | yes |
| 16384 | `over_limit` | more extra scans than there are places for | no, the volume is empty |

`kind_inferred` is very common from 2014 to 2018, before the files marked those scans.

(super-resolution)=
## `super_resolution`

A sum of flags.

| Value | Name | Meaning |
|---|---|---|
| 1 | `half_degree_azimuth` | rays every 0.5° |
| 2 | `quarter_km_reflectivity` | reflectivity gates of 250 m |
| 4 | `doppler_to_300_km` | velocity out to 300 km |
| 8 | `dual_polarization_to_300_km` | polarimetric moments out to 300 km |
| 16 | `not_given` | the file does not say |

It is also 0 where there is no scan.

## Stored integers of a gate

Only if you open the dataset with `mask_and_scale=False`: see {doc}`/guides/missing-data`.

| Moment | 0 | 1 |
|---|---|---|
| all but `CCORH` | below threshold, or no ray | range folded |
| `CCORH` | filter not applied | point clutter filter applied |

In `CCORH`, 2 means that only the polarimetric moments were filtered, and 3 to 7 are reserved.
