# Terminal Browser

A small Windows terminal app for opening the websites and files you use most. Keep them in a JSON file, see them as a numbered list, type a number, and the item opens in your default browser or app.

No external dependencies: just Python's standard library.

## Requirements

- Windows
- Python 3.12 or newer

## Setup

Create a virtual environment from the project root.

PowerShell:

```powershell
py -3.12 -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Command Prompt:

```bat
py -3.12 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
```

Git Bash:

```bash
python -m venv .venv
source .venv/Scripts/activate
python -m pip install -r requirements.txt
```

Then create your own config from the sample (PowerShell or Command Prompt; in Git Bash use `cp`):

```powershell
copy config.sample.json config.json
```

`config.json` is gitignored, so your personal links never get committed.

## Run

With the virtual environment active:

```
python app.py
```

Or launch it with one command, which uses the virtual environment when it exists:

```powershell
.\run.ps1
```

```bat
run.bat
```

## Commands

- Enter a number to open that item.
- `s` searches listings by name, description, and tag. Leave the term blank to clear the search.
- `r` reloads `config.json` after you edit it.
- `c` clears messages.
- `h` or `?` shows help.
- `q` quits.

URLs open in your default browser. Files open with the default app for their type. Missing files and invalid selections show an error, and the app keeps running.

## Config format

`config.json` holds a `listings` array. Each listing supports:

- `name`: display name (required)
- `type`: `url` or `file`. If you leave it out, it's inferred from the target.
- `target`: the URL or file path to open
- `description`: short text shown next to the item
- `tag`: optional label that search also matches
- `children`: optional nested listings

A listing with no `target` is a group heading. Only its children are numbered and selectable. Listings are sorted by name.

See [config.sample.json](config.sample.json) for a working example.

## Config helper

To add entries without editing the JSON by hand:

```
python config_helper.py
```

It can add a child entry under an existing top-level listing, or add a new top-level listing. It prompts for the name, target, and description, defaults the type to `url`, sets a child's tag to its parent's name, refuses duplicate targets, and saves a timestamped backup (`config.json.bak-*`, also gitignored) before every change.

## License

[MIT](LICENSE)
