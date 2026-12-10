from __future__ import annotations

import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any


CONFIG_PATH = Path(__file__).with_name("config.json")


class ConfigHelperError(Exception):
    pass


def load_config(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ConfigHelperError(f"Config file not found: {path}") from error
    except json.JSONDecodeError as error:
        raise ConfigHelperError(f"Config file is not valid JSON: {error}") from error

    listings = data.get("listings")
    if not isinstance(listings, list):
        raise ConfigHelperError("Config file must contain a top-level 'listings' array.")
    return data


def write_config(path: Path, data: dict[str, Any], backup: bool = True) -> Path | None:
    backup_path: Path | None = None
    if backup:
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        backup_path = path.with_name(f"{path.name}.bak-{timestamp}")
        shutil.copy2(path, backup_path)

    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return backup_path


def prompt_non_empty(prompt_text: str) -> str:
    while True:
        value = input(prompt_text).strip()
        if value:
            return value
        print("Value cannot be blank.")


def prompt_with_default(prompt_text: str, default: str) -> str:
    value = input(f"{prompt_text} [{default}]: ").strip()
    return value if value else default


def iter_all_nodes(listings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    all_nodes: list[dict[str, Any]] = []

    def walk(nodes: list[dict[str, Any]]) -> None:
        for node in nodes:
            all_nodes.append(node)
            children = node.get("children")
            if isinstance(children, list):
                walk(children)

    walk(listings)
    return all_nodes


def target_exists(listings: list[dict[str, Any]], target: str) -> bool:
    normalized = target.strip()
    for node in iter_all_nodes(listings):
        existing_target = node.get("target")
        if isinstance(existing_target, str) and existing_target.strip() == normalized:
            return True
    return False


def select_parent(listings: list[dict[str, Any]]) -> dict[str, Any]:
    print("\nChoose a parent listing:")
    for index, listing in enumerate(listings, start=1):
        name = listing.get("name", "<unnamed>")
        print(f"  {index}. {name}")

    while True:
        choice = input("\nParent number: ").strip()
        try:
            selected_index = int(choice)
        except ValueError:
            print("Enter a valid number.")
            continue

        if 1 <= selected_index <= len(listings):
            return listings[selected_index - 1]
        print(f"Choose a number between 1 and {len(listings)}.")


def add_child(listings: list[dict[str, Any]]) -> bool:
    parent = select_parent(listings)
    parent_name = str(parent.get("name", "")).strip()
    if not parent_name:
        print("Selected parent has no valid name. No changes made.")
        return False

    name = prompt_non_empty("Child name: ")
    target = prompt_non_empty("Child target: ")
    description = prompt_non_empty("Child description: ")
    item_type = prompt_with_default("Child type", "url")

    if target_exists(listings, target):
        print("An item with that target already exists. No changes made.")
        return False

    child = {
        "name": name,
        "type": item_type,
        "target": target,
        "description": description,
        "tag": parent_name,
    }

    children = parent.get("children")
    if children is None:
        parent["children"] = []
        children = parent["children"]
    if not isinstance(children, list):
        print("Selected parent has an invalid 'children' value. No changes made.")
        return False

    children.append(child)
    print(f"Added child '{name}' under '{parent_name}'.")
    return True


def add_project(listings: list[dict[str, Any]]) -> bool:
    name = prompt_non_empty("Project name: ")
    target = prompt_non_empty("Project target: ")
    description = prompt_non_empty("Project description: ")
    item_type = prompt_with_default("Project type (url/file)", "url")

    if target_exists(listings, target):
        print("An item with that target already exists. No changes made.")
        return False

    project = {
        "name": name,
        "type": item_type,
        "target": target,
        "description": description,
        "children": [],
    }
    listings.append(project)
    print(f"Added project '{name}' to listings.")
    return True


def main() -> int:
    try:
        config = load_config(CONFIG_PATH)
    except ConfigHelperError as error:
        print(error)
        return 1

    listings = config["listings"]
    if not listings:
        print("No listings found in config.json.")
        return 1

    print("Config helper")
    print("  1. Add child to existing listing")
    print("  2. Add new project to listings")

    choice = input("\nChoose an action (1 or 2): ").strip()
    if choice == "1":
        changed = add_child(listings)
    elif choice == "2":
        changed = add_project(listings)
    else:
        print("Unknown action. No changes made.")
        return 1

    if not changed:
        return 1

    backup_path = write_config(CONFIG_PATH, config, backup=True)
    print(f"\nSaved changes to {CONFIG_PATH}.")
    if backup_path is not None:
        print(f"Backup created at {backup_path}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
