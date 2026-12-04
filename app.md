# Overview

A terminal-styled application where a user can browse a numbered list of files or websites, view a short description for each item, and open the selected item in its associated application.

## Design Thoughts

- Store the listings in JSON so the app can load files or websites from a separate config file.
- Present the data in a terminal-style interface with a number beside each listing.
- Let the user enter a number to open the selected item with the correct default application.

## Future State

- Keep the listing display compact so many items fit on screen at once.
- Show each item on a single line with the most important details first.
- Leave room for later improvements like fixed-width columns, truncation, or paging if the list grows too large for one screen.
