# Variables

Every variable of a V2 dataset. The codes are in {doc}`codes`.

## Moments

In every sweep, according to its role.

| Name | What it is | Unit |
|---|---|---|
| `DBZH` | reflectivity | dBZ |
| `VRADH` | radial velocity, positive away from the radar | m s⁻¹ |
| `WRADH` | spectrum width | m s⁻¹ |
| `ZDR` | differential reflectivity | dB |
| `PHIDP` | differential phase | degrees |
| `RHOHV` | correlation coefficient | 1 |
| `CCORH` | power removed by the clutter filter | dB |

## One value per scan

In every sweep, along `vcp_time` (and `sequence_number`).

| Name | What it is |
|---|---|
| `scan_kind` | whether there is a scan, and why not: {ref}`scan-kind` |
| `scan_time` | start of the scan |
| `cut_role` | what the scan is for: {ref}`cut-role` |
| `sweep_fixed_angle` | planned angle, in degrees |
| `sweep_number` | order in which the radar did it, from 0. After an extra scan it is not the `k` of `sweep_k` |
| `super_resolution` | what it has in high resolution: {ref}`super-resolution` |
| `channel_config` | phase of the pulses: 0 constant, 1 random, 2 SZ-2, −1 not given |

## One value per ray

In every sweep, along `azimuth` as well.

| Name | What it is | Unit |
|---|---|---|
| `time` | time of the ray | |
| `ray_azimuth_angle` | measured azimuth | degrees |
| `ray_elevation_angle` | measured elevation | degrees |
| `nyquist_velocity` | highest speed it can measure | m s⁻¹ |
| `unambiguous_range` | distance without range folding | m |

The coordinates `azimuth` and `elevation` have the planned angles, not the measured ones.

## One value per volume

In each `VCP-…` group.

### To choose volumes

| Name | What it is |
|---|---|
| `vcp_time` | start of the volume |
| `volume_status` | problems and notes: {ref}`volume-status` |
| `n_sails_inserts` | times that SAILS repeated the lowest angle |
| `n_mrle_elevations` | angles that MRLE repeated |
| `n_supplemental` | extra sweeps in total. One SAILS repeat is two sweeps or more |
| `mpda_vcp` | 1 if it has a second Doppler sweep |
| `avset_terminated` | the radar ended it early, on purpose: 0 unknown, 1 no, 2 yes |
| `top_elevation` | highest angle scanned, in degrees |
| `base_tilt_elevation` | angle of the sweep below the lowest one, or NaN |

### Position of the radar

The position in the source files can change a little over the years, so it is stored in two ways.

| Name | What it is |
|---|---|
| `latitude`, `longitude`, `altitude`, `altitude_agl` | one value: the position in the newest volume. `georeference()` uses it |
| `site_latitude`, `site_longitude`, `site_altitude`, `site_altitude_agl` | one per volume: what its own file says |

`altitude` is above sea level and `altitude_agl` above the ground, both in metres.

### From the header of the source file

To check or trace a volume. In the integers, −1 means that the file does not say.

| Name | What it is |
|---|---|
| `time_coverage_start`, `time_coverage_end` | first and last ray |
| `source_file_time`, `source_file_pattern` | time in the name of the file, and which of `file_name_patterns` it follows |
| `vcp_time_source` | where `vcp_time` comes from: 1 first ray, 2 volume header, 3 file name, 0 unknown |
| `volume_number` | number of the volume |
| `actual_elevation_cuts` | sweeps in the file, extra ones too |
| `vcp_truncated` | 1 if the file says that the pattern was cut short |
| `frequency` | frequency of the transmitter, in Hz |
| `reflectivity_calibration`, `system_zdr`, `system_phidp` | calibration. The radar has already applied the first two: do not apply them again |
| `ebc_enabled` | clutter suppression by elevation was on |
| `doppler_velocity_resolution` | step of the velocity: 2 is 0.5 m/s, 4 is 1 m/s |
| `operational_mode` | 4 operational, 8 maintenance |
| `super_res_status` | super resolution: 2 enabled, 4 disabled |
| `rda_build_number` | version of the radar's software |

### The same for all volumes

`scan_id` (number of the pattern), `radar_beam_width_h` (degrees), `sweep_mode`, `prt_mode`, `follow_mode`, `instrument_type` and `platform_type`.

## Only in the views

Along `scan_time`.

| Name | What it is |
|---|---|
| `vcp`, `vcp_time`, `sequence_number` | the pattern, volume and extra scan it comes from |
| `family` | 1 `sweep_k`, 2 `supplemental`, 3 `mpda` |
| `view_status` | 0 complete. 1: the view does not have it yet, so read it in its pattern |

## Find the source file of a volume

```python
volume = (
    radar["VCP-212"].to_dataset().sel(vcp_time="2020-08-10T20:20", method="nearest")
)
pattern = radar.attrs["file_name_patterns"][int(volume["source_file_pattern"])]
print(volume["source_file_time"].dt.strftime(pattern).item())
```
