# wwft-market-it

The Italy market pack (`it`) for [wwft](https://github.com/nofeed/wwft): Italian role-family words,
places (regions, provincial capitals and every comune with its province and coordinates), agency
names and phrases, and pay and contract conventions.

```sh
wwft market add it
```

Its sources and the sources it excludes, with the reason and date of each check, are in
[src/wwft_market_it/README.md](src/wwft_market_it/README.md).

`src/wwft_market_it/build_municipalities.py` regenerates `municipalities.json.gz` from ISTAT open data
(© ISTAT, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)); see NOTICE.

## Development

wwft is not on PyPI yet, so the pack installs against wwft main:

```sh
uv venv && uv pip install "wwft @ git+https://github.com/nofeed/wwft@main" -e . --group dev
uv run --no-sync ruff check src tests
uv run --no-sync ruff format --check src tests
uv run --no-sync mypy src
uv run --no-sync pytest
```
