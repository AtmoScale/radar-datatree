# Glossary

The radar and data terms used in these pages.

## Radar terms

```{glossary}
ARCO
  **Analysis-Ready, Cloud-Optimized.** Data already chunked, compressed, and
  indexed so it can be queried directly from object storage without
  preprocessing or downloads.

AVSET
  A function of the radar that ends a volume early when there is nothing to see
  at the higher angles. {ref}`More, with a figure <avset>`.

Batch
  A sweep that measures all the moments at once, used at middle angles.

DBZH
  Horizontal-polarization reflectivity factor, in decibels (dBZ). The primary
  radar variable — high values indicate intense precipitation, hail, or
  strong scatterers.

Doppler sweep
  A sweep made to measure velocity. At the lowest angles it follows a
  surveillance sweep at the same angle.

Gate
  One cell of a sweep: one azimuth and one range. In NEXRAD it is 250 m long.

KLOT
  NEXRAD radar near Chicago, IL. See {doc}`reference/datasets`.

KVNX
  NEXRAD radar site near Vance AFB, OK. Used in Notebook 3 to reproduce
  Ryzhkov et al. (2016).

Moment
  Each of the quantities that the radar measures in a gate, such as
  reflectivity or velocity.

MPDA
  A second Doppler sweep at the same angle with another pulse rate, which helps
  to measure faster winds.

MRLE
  Extra scans of the lowest two to four angles in the middle of a volume.

NEXRAD
  **Next Generation Weather Radar** — the U.S. national network of WSR-88D
  dual-polarization Doppler radars operated by NOAA/NWS.

Nyquist velocity
  The highest speed that a Doppler sweep can measure. Faster speeds appear with
  the wrong sign (aliasing).

PHIDP
  Differential propagation phase (Φ_DP), in degrees. Increases as the signal
  propagates through liquid precipitation; its range derivative (KDP) is
  used for rain-rate estimation.

Polarimetric
  A dual-polarization radar variable derived from comparing horizontal and
  vertical pulse returns. Includes ZDR, RHOHV, PHIDP, KDP. Used to classify
  hydrometeor type (rain, snow, hail) and improve QPE.

QPE
  **Quantitative Precipitation Estimation** — converting radar reflectivity
  into rainfall or snowfall rate using a Z–R or Z–S relationship.

QVP
  **Quasi-Vertical Profile** — an azimuthally averaged time-height
  cross-section of a polarimetric variable at fixed elevation, introduced by
  Ryzhkov et al. (2016).

RHOHV
  Co-polar correlation coefficient (ρ_HV), 0–1. High in pure liquid rain
  (≈ 0.98+); drops where hail, melting, or non-meteorological echoes are
  present.

Range folded
  An echo whose distance the radar could not tell.

SAILS
  Extra scans of the lowest angle in the middle of a volume, up to three.

Surveillance sweep
  A sweep made to see far. It gives the best reflectivity and polarimetric
  moments.

Sweep
  A single 360° conical scan at a fixed antenna elevation. A NEXRAD VCP
  cycles through several sweeps (7 to 20) at increasing elevations. Also called
  a cut.

VCP
  **Volume Coverage Pattern** — a pre-defined sequence of sweeps that NEXRAD
  cycles through (e.g., VCP-12 general use, VCP-212 severe weather, VCP-34
  clear-air mode). Each VCP has different elevation angles and scan timing.

Volume
  One complete scan of a pattern, from the lowest angle to the highest. It takes
  4 to 10 minutes, and is one source file.

ZDR
  Differential reflectivity (Z_DR), in dB — the ratio of horizontal to
  vertical reflectivity. Sensitive to drop shape: large in oblate raindrops,
  near zero in tumbling hail or dry snow.
```

## Infrastructure terms

```{glossary}
Chunk
  The smallest piece of an array that can be read. Here, one moment of one scan.

DataTree
  Hierarchical container in xarray (`xarray.DataTree`) that holds multiple
  datasets in a tree of nodes — the model used here to organize radar
  volumes by VCP and sweep.

Icechunk
  ACID-compliant transactional storage layer over Zarr v3. Provides
  versioning, branches, and consistent reads against object storage. The
  `nexrad-arco` bucket is an Icechunk repository.

rustytree
  Rust-backed xarray DataTree backend (`rustytree-xarray` on PyPI). A
  replacement for `engine="zarr"` that opens a tree much faster. Used as `engine="rustytree"` in `xr.open_datatree(...)`. With
  `lazy_indexes=True` it skips reading the coordinate labels at open and reads
  each one once, on first use.

Shard
  One stored object with many chunks inside. Here, 288 of them.

View
  A second order of data that is already in the dataset, made of references and
  not of copies. See {doc}`concepts/virtual-references`.

Virtual reference
  The address of a piece of data that is stored in another place. Reading it gives
  the original bytes.

Zarr v3
  Cloud-optimized chunked-array storage spec. Variables are split into
  independently compressed chunks; clients fetch only the chunks needed for
  a given query.
```
