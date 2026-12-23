# Maintaining ppt-image-deck

The repository root is the installable skill. Keep `SKILL.md` and the public examples in `README.md` consistent with the command line. The standard-library image client lives in `scripts/`. The initializer copies it into each new workspace next to the helpers from `templates/scripts/`. Keep workspace dependencies in `templates/pyproject.toml`.

Test from a fresh temporary workspace. Run `python3 -m unittest discover -s tests` offline, scaffold a sample with `init_deck.py`, then check `scripts/render_pages.py --dry-run` from the sample. For changes to native slides, compare previews using a real Office renderer and verify that changing a page invalidates its review. Never include credentials, personal material, rendered decks or machine-specific paths in the skill.
