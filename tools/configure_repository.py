"""Set public GitHub links and the code owner before publishing to HACS."""

import argparse
import json
from pathlib import Path
import re

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("repository", help="OWNER/REPOSITORY or its https://github.com/ URL")
args = parser.parse_args()
repository = args.repository.removeprefix("https://github.com/").rstrip("/").removesuffix(".git")
if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+", repository):
    parser.error("Expected OWNER/REPOSITORY")
owner = repository.split("/")[0]
url = f"https://github.com/{repository}"
root = Path(__file__).resolve().parents[1]
manifest_path = root / "custom_components/illumination_ble/manifest.json"
manifest = json.loads(manifest_path.read_text())
manifest.update(documentation=url + "#readme", issue_tracker=url + "/issues", codeowners=[f"@{owner}"])
manifest = {"domain": manifest.pop("domain"), "name": manifest.pop("name"), **dict(sorted(manifest.items()))}
manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
readme_path = root / "README.md"
readme = readme_path.read_text()
block = ("<!-- repository-links:start -->\n"
         f"[GitHub]({url}) · [Report an issue]({url}/issues) · "
         f"[Add to HACS](https://my.home-assistant.io/redirect/hacs_repository/?owner={owner}&repository={repository.split('/')[1]}&category=integration)\n"
         "<!-- repository-links:end -->")
if "<!-- repository-links:start -->" in readme:
    readme = re.sub(r"<!-- repository-links:start -->.*?<!-- repository-links:end -->", block, readme, flags=re.DOTALL)
else:
    readme = readme.replace("\n\n", "\n\n" + block + "\n\n", 1)
readme_path.write_text(readme)
pyproject = root / "pyproject.toml"
content = pyproject.read_text()
urls = f'[project.urls]\nHomepage = "{url}"\nIssues = "{url}/issues"\nSource = "{url}"\n'
if "[project.urls]" in content:
    content = re.sub(r"\[project.urls\]\n[^\[]*", urls + "\n", content)
else:
    content = content.replace("[project.scripts]", urls + "\n[project.scripts]")
pyproject.write_text(content)
print(f"Repository links and code owner configured for {repository}")
