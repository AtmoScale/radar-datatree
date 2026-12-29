# Installation

You need **Python 3.12 or later** and an internet connection. You do not need an AWS account.

`````{tab-set}

````{tab-item} pip
```bash
pip install "icechunk>=2.5,<2.6" "rustytree-xarray>=0.9" "xarray>=2026.12" "zarr>=3.2.1" "xradar>=0.12" matplotlib cmweather
```
````

````{tab-item} uv
```bash
uv init my-radar-project && cd my-radar-project
uv add "icechunk>=2.5,<2.6" "rustytree-xarray>=0.9" "xarray>=2026.12" "zarr>=3.2.1" "xradar>=0.12" matplotlib cmweather
```
````

````{tab-item} Google Colab
Run this in the first cell of a new notebook:

```python
%pip install -q "icechunk>=2.5,<2.6" "rustytree-xarray>=0.9" "xarray>=2026.12" "zarr>=3.2.1" "xradar>=0.12" cmweather
```
````

`````

Now go to the {doc}`quickstart`. If its first step prints the radar's name, everything works.

## To run the tutorial notebooks

The [tutorials](tutorials.md) use a few more packages. Clone the repository to get the versions they are tested with:

`````{tab-set}

````{tab-item} uv (recommended)
```bash
git clone https://github.com/AtmoScale/radar-datatree.git
cd radar-datatree
uv sync
uv run jupyter lab notebooks/
```
````

````{tab-item} Conda
```bash
git clone https://github.com/AtmoScale/radar-datatree.git
cd radar-datatree
conda env create -f environment.yml
conda activate radar-datatree
jupyter lab notebooks/
```
````

`````

## What each package does

| Package | Why you need it |
|---|---|
| `xarray` | the `DataTree` you work with |
| `icechunk` | connects to the dataset |
| `rustytree-xarray` | opens the tree fast (`engine="rustytree"`) |
| `zarr` | the storage format |
| `xradar` | turns angles and distances into map positions |
| `matplotlib`, `cmweather` | plots, and color maps made for radar |

## If something fails

`wrong msgpack marker` or `array had incorrect length`
: `icechunk` and `rustytree-xarray` do not match. Install both again with the versions above.

`unrecognized engine 'rustytree'`
: `rustytree-xarray` is not in the Python that is running. In a notebook, check that the kernel is the environment where you installed it.

The connection hangs or is refused
: Your network may block Amazon S3. The data is at `nexrad-arco.s3.amazonaws.com`, port 443.
