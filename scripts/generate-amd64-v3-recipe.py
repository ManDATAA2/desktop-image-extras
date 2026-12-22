"""Append the v3 stage to the main VIB recipe after building its packages."""
from pathlib import Path

recipe = Path("recipe.yml").read_text()
if not Path("v3-context/debs").is_dir() or not list(Path("v3-context/debs").glob("*.deb")):
    raise SystemExit("No rebuilt packages found")
if "  - id: amd64-v3" in recipe or "- id: amd64-v3" in recipe:
    raise SystemExit("The v3 stage already exists")
stage = """
- id: amd64-v3
  base: initrd
  singlelayer: false
  adds:
    - srcdst:
        v3-context/debs: /var/tmp/v3-debs
  modules:
    - name: amd64-v3-modules
      type: includes
      includes:
        - modules/amd64-v3-install.yml
"""
Path("recipe.amd64-v3.yml").write_text(recipe.rstrip() + "\n" + stage)
