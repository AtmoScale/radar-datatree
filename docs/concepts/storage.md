# How it is stored

You do not need this to use the data. It explains why some reads are fast and others are not.

## Three layers

| Layer | What it does |
|---|---|
| [Zarr v3](https://zarr.dev) | cuts each array into pieces, compressed one by one |
| [Icechunk](https://icechunk.io) | keeps track of the pieces, and of every version of the dataset |
| Amazon S3 | keeps the bytes |

There is no server between you and the data. Your computer reads the pieces it needs.

## Chunks and shards

```{image} /_static/diagrams/storage.svg
:alt: Chunks are grouped in shards by scan pattern, and a view holds only references to the same chunks in order of time
:width: 100%
```

The smallest piece, a **chunk**, is one moment of one scan: `(1, 720, 1832)` for `VCP-212/sweep_0`. This is why reading one gate costs the same as reading its whole scan.

One object in S3 for each chunk would be hundreds of millions of objects. So 288 chunks, about a day of scans, go together in one **shard**, with an index inside. A reader can still take one chunk out of the shard without reading the rest.

## Integers, as the radar sent them

The moments are stored as the integers of the source files, and become physical values when you read them:

$$\text{value} = \text{integer} \times \text{scale\_factor} + \text{add\_offset}$$

| Moment | Stored as | Step |
|---|---|---|
| `DBZH` | 8 bits | 0.5 dBZ |
| `VRADH` | 16 bits | 0.5 m/s |
| `WRADH` | 8 bits | 0.5 m/s |
| `ZDR` | 16 bits | 0.03125 dB |
| `PHIDP` | 16 bits | 0.35° |
| `RHOHV` | 8 bits | 0.0033 |
| `CCORH` | 8 bits | 1 dB |

This keeps the dataset small, and nothing is rounded. It also keeps the two reasons for an empty gate apart: integer 0 is *below threshold* and 1 is *range folded*. Because the files declare both, xarray warns about "multiple fill values". The warning is harmless.

Rays are never averaged or interpolated. Each one goes to the nearest place of a regular grid of azimuths, and its measured angle is kept in `ray_azimuth_angle`.

## Views do not copy

`views/sweep_0` holds about 1.3 million scans and almost no data. Each of its chunks is a **reference**: the address of a chunk that is already in the dataset. The same bytes appear in two orders, by pattern and by time.

{doc}`virtual-references` explains when to use them. This is why a view needs an extra permission when you open the dataset: Icechunk asks before it follows references.

## Versions

Every change is a commit, and a reader always sees one complete version. New data cannot change what you are reading halfway.

This is what makes a study repeatable without copying data: you name the version that you read, and others open the same one. {doc}`/guides/stream-and-share` shows how.

(how-big-is-the-dataset)=
## How big is it?

"Size" can mean different things, and the numbers are very far apart:

Logical size
: What xarray prints. It is the size of every array in memory as if it were full, and it is over 100 TB for one radar. It says how much you can *address*, not how much is stored.

Stored size
: The bytes in S3. It is close to the size of the source files, because the values are the same integers, compressed.

Transferred size
: What your query reads. This is the one you feel: about 1 MB or less for a moment of one scan.

You can work with this dataset on a laptop because of the last one, not because the laptop could hold the first.

The gain is **selective access**, not compression. {ref}`paper-data-moved` has a measured example, and says which sizes it compares.
