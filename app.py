from __future__ import annotations

import json
import os
import sys
import webbrowser
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


CONFIG_PATH = Path(__file__).with_name("config.json")
APP_NAME = "Terminal Browser"
APP_VERSION = "0.0.0"


class ConfigError(Exception):
    pass


def read_config_version(path: Path) -> str:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return APP_VERSION

    version = data.get("version")
    if isinstance(version, str) and version.strip():
        return version.strip()
    return APP_VERSION


ListingNode = dict[str, Any]


def clear_screen() -> None:
    os.system("cls" if os.name == "nt" else "clear")


def render_banner() -> None:
    title = f" {APP_NAME} v{APP_VERSION} "
    border = "+" + "-" * len(title) + "+"
    print("\n" + border)
    print(f"|{title}|  Open your bookmarks and files by number")
    print(border + "\n")

def help_text() -> str:
    return (
        "\nAvailable commands:\n"
        "  number - open the selected listing\n"
        "  r      - reload config.json\n"
        "  c      - clear any messages\n"
        "  s      - search listings\n"
        "  h      - show this help\n"
        "  q      - quit"
    )


def load_config(path: Path) -> list[ListingNode]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ConfigError(
            f"Config file not found: {path}\n"
            "Copy config.sample.json to config.json to get started."
        )
    except json.JSONDecodeError as error:
        raise ConfigError(f"Config file is not valid JSON: {error}")

    version = data.get("version")
    if isinstance(version, str) and version.strip():
        global APP_VERSION
        APP_VERSION = version.strip()

    listings = data.get("listings")
    if not isinstance(listings, list):
        raise ConfigError("Config file must contain a 'listings' array.")

    normalized_listings = [normalize_listing(item, index) for index, item in enumerate(listings, start=1)]
    return sort_listings(normalized_listings)


APP_VERSION = read_config_version(CONFIG_PATH)


def normalize_listing(item: Any, index: int) -> ListingNode:
    if not isinstance(item, dict):
        raise ConfigError(f"Listing {index} must be an object.")

    name = item.get("name")
    target = item.get("target", item.get("url"))
    description = item.get("description", "")
    tag = item.get("tag")
    item_type = item.get("type")
    children = item.get("children")

    if not isinstance(name, str) or not name.strip():
        raise ConfigError(f"Listing {index} is missing a valid 'name'.")
    if description is not None and not isinstance(description, str):
        raise ConfigError(f"Listing {index} has an invalid 'description'.")
    if tag is not None and not isinstance(tag, str):
        raise ConfigError(f"Listing {index} has an invalid 'tag'.")

    normalized_item: ListingNode = {
        "name": name.strip(),
        "description": description.strip() if isinstance(description, str) else "",
    }

    if isinstance(tag, str) and tag.strip():
        normalized_item["tag"] = tag.strip()

    if isinstance(target, str) and target.strip():
        normalized_item["target"] = target.strip()
        normalized_item["type"] = item_type.strip().lower() if isinstance(item_type, str) else infer_item_type(target)
    elif item_type is not None or target is not None:
        raise ConfigError(f"Listing {index} must have a valid 'target' when it is selectable.")

    if children is not None:
        if not isinstance(children, list):
            raise ConfigError(f"Listing {index} has an invalid 'children' value.")
        normalized_item["children"] = [normalize_listing(child, child_index) for child_index, child in enumerate(children, start=1)]

    return normalized_item


def sort_listings(listings: list[ListingNode]) -> list[ListingNode]:
    sorted_listings = sorted(listings, key=lambda listing: listing["name"].casefold())

    for listing in sorted_listings:
        children = listing.get("children")
        if isinstance(children, list):
            listing["children"] = sort_listings(children)

    return sorted_listings


def filter_listings(listings: list[ListingNode], search_term: str) -> list[ListingNode]:
    query = search_term.casefold().strip()
    if not query:
        return listings

    filtered_listings: list[ListingNode] = []
    for listing in listings:
        children = listing.get("children")
        matching_children: list[ListingNode] = []
        if isinstance(children, list):
            matching_children = filter_listings(children, search_term)

        haystack = (
            f"{listing.get('name', '')} {listing.get('description', '')} {listing.get('tag', '')}"
        ).casefold()
        if query in haystack or matching_children:
            copied_listing = dict(listing)
            if matching_children:
                copied_listing["children"] = matching_children
            else:
                copied_listing.pop("children", None)
            filtered_listings.append(copied_listing)

    return filtered_listings


def infer_item_type(target: str) -> str:
    parsed = urlparse(target)
    if parsed.scheme in {"http", "https"}:
        return "url"
    return "file"


def open_listing(listing: ListingNode) -> str:
    item_type = listing["type"]
    target = listing["target"]

    if item_type == "url":
        opened = webbrowser.open(target, new=2)
        if not opened:
            return f"Could not open URL: {target}"
        return f"\nOpened URL: {target}"

    path = Path(target)
    if not path.exists():
        return f"File not found: {path}"

    try:
        os.startfile(str(path))
    except OSError as error:
        return f"Could not open file: {error}"

    return f"\nOpened file: {path}"


def render(listings: list[ListingNode], message: str = "", search_term: str = "") -> list[ListingNode]:
    clear_screen()
    render_banner()
    print("Enter a number to open the object. \nh or ? for help")
    if search_term:
        print(f"Search: {search_term}")
    print()

    visible_listings = filter_listings(listings, search_term)
    flat_listings: list[ListingNode] = []

    def walk(nodes: list[ListingNode], depth: int = 0) -> None:
        indent = "  " * depth
        for node in nodes:
            children = node.get("children", [])
            if "target" not in node:
                print(f"{indent}{node['name']}")
                if children:
                    walk(children, depth + 1)
                continue

            flat_listings.append(node)
            index = len(flat_listings)
            description = node.get("description", "")
            if len(description) > 45:
                description = description[:42] + "..."

            print(f"{indent}  {index}. {node['name']} [{node['type']}]: {description}")
            if children:
                walk(children, depth + 1)

    walk(visible_listings)

    if message:
        print(message)
        print()

    return flat_listings


def main() -> int:
    try:
        listings = load_config(CONFIG_PATH)
    except ConfigError as error:
        print(error)
        return 1

    message = ""
    search_term = ""
    while True:
        flat_listings = render(listings, message, search_term)
        message = ""
        choice = input("\nSelection: ").strip().lower()

        if choice == "q":
            return 0

        if choice == "c":
            message = ""
            continue

        if choice == "s":
            search_term = input("Search term (blank to clear): ").strip()
            if search_term:
                message = f"\nFiltered by: {search_term}"
            else:
                message = ""
            continue

        if choice in {"h", "?"}:
            message = help_text()
            continue

        if choice == "r":
            try:
                listings = load_config(CONFIG_PATH)
            except ConfigError as error:
                message = str(error)
            else:
                message = "\nReloaded config.json."
            continue

        try:
            selected_index = int(choice)
        except ValueError:
            message = "Enter a valid number, r to reload, s to search, c to clear messages, h for help, or q to quit."
            continue

        if selected_index < 1 or selected_index > len(flat_listings):
            message = f"Choose a number between 1 and {len(flat_listings)}."
            continue

        opened = selected_index - 1
        result = open_listing(flat_listings[opened])
        message = result


if __name__ == "__main__":
    raise SystemExit(main())
