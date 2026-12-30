# Installation

You need **Python 3.12 or later** and an internet connection. You do not need an AWS account.

`````{tab-set}

````{tab-item} pip
```bash
pip install "icechunk>=2.5,<2.6" "rustytree-xarray>=0.10" "xarray>=2026.12" "zarr>=3.2.1" "xradar>=0.12" matplotlib cmweather
```
````

````{tab-item} uv
```bash
uv init my-radar-project && cd my-radar-project
uv add "icechunk>=2.5,<2.6" "rustytree-xarray>=0.10" "xarray>=2026.12" "zarr>=3.2.1" "xradar>=0.12" matplotlib cmweather
```
````

````{tab-item} Google Colab
Run this in the first cell of a new notebook:

```python
%pip install -q "icechunk>=2.5,<2.6" "rustytree-xarray>=0.10" "xarray>=2026.12" "zarr>=3.2.1" "xradar>=0.12" cmweather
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

{doc}`troubleshooting` has the common errors and what to do. If yours is not there, [open an issue on GitHub](troubleshooting.md#open-an-issue).
