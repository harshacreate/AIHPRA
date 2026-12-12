"""Build the dependency-free VS Code extension package."""

import json
import zipfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
manifest = """<PackageManifest Version="2.0.0" xmlns="http://schemas.microsoft.com/developer/vsx-schema/2011"><Metadata><Identity Language="en-US" Id="evidence-review" Version="PACKAGE_VERSION" Publisher="aihpra"/><DisplayName>AIHPRA Evidence Review</DisplayName><Description>Encrypted source review handoff</Description><Properties><Property Id="Microsoft.VisualStudio.Code.Engine" Value="^1.95.0"/></Properties></Metadata><Installation><InstallationTarget Id="Microsoft.VisualStudio.Code"/></Installation><Dependencies/><Assets><Asset Type="Microsoft.VisualStudio.Code.Manifest" Path="extension/package.json" Addressable="true"/></Assets></PackageManifest>"""
types = """<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="json" ContentType="application/json"/><Default Extension="cjs" ContentType="text/javascript"/><Default Extension="vsixmanifest" ContentType="text/xml"/></Types>"""
with zipfile.ZipFile(
    root / "site/evidence-review.vsix", "w", zipfile.ZIP_DEFLATED
) as z:
    version = json.loads((root / "editor/package.json").read_text())["version"]
    z.writestr("extension.vsixmanifest", manifest.replace("PACKAGE_VERSION", version))
    z.writestr("[Content_Types].xml", types)
    for f in ("package.json", "extension.cjs"):
        z.write(root / "editor" / f, "extension/" + f)
