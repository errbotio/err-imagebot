err-imagebot
============

*This repository provides three plugins for [errbot](https://errbot.io/) (`ImageBot`, `Cartoons`, and `Posters`)
to search and fetch images, cartoons, and posters.*


Installation
------------

### Using Errbot's `!repos install`

Execute `!repos install errbotio/err-imagebot`.

Dependencies can be installed using `pip install -r requirements.txt` on the command line
or automatically by the bot by setting `AUTOINSTALL_DEPS = True` in your `config.py`.

### Using `pip` (entry point package)

```bash
pip install git+https://github.com/errbotio/err-imagebot.git
```

Errbot will automatically discover all three plugins (`ImageBot`, `Cartoons`, and `Posters`) via the
`errbot.plugins` entry points.


Usage
-----

Execute `!help ImageBot`, `!help Cartoons`, or `!help Posters` to get an overview of available commands.

Note: `!showme` requires configuring a Google Custom Search `PROJECT_KEY` and `CX_ID` via
`!plugin config ImageBot`.

### Examples

#### ImageBot

```text
!showme a monkey
!stockphoto
!facepalm
!fp
!animals
```

#### Cartoons

```text
!dilbert
!xkcd
```

#### Posters

```text
!fixor
!wtf
```


Testing & Development
---------------------

Requires Python 3.12 or newer.

1. Create a virtual environment and install the plugins with development dependencies:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install ".[dev]"
   ```

2. Run the test suite:

   ```bash
   pytest -v
   ```

3. Run linting, import sorting, and formatting checks (or install the git pre-commit hook):

   ```bash
   ruff check .
   ruff format --check .
   ```

   To run checks automatically before every commit:

   ```bash
   pre-commit install
   pre-commit run --all-files
   ```
