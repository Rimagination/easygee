# EasyGEE user guide

[Back to the README](../README_en.md) · [中文](./guide.md)

[Clients](#clients) · [Installation and updates](#install) · [Accounts](#auth) · [Catalog and map](#catalog) · [Downloads and quotas](#delivery) · [References](#reference)

<a id="clients"></a>

## Choose a client

EasyGEE ships skill files and local MCP tools. The features you can use depend on whether your AI agent can read skills, run local processes or call tools. A browser-only chat client needs a separate connection to local tools.

| Client | How to connect |
| --- | --- |
| Codex and Claude Code | The installer uses each client's plugin commands. For Codex, keep the checkout under your home directory, for example `~/plugins/easygee`. |
| Qoder | When the installer detects `~/.qoder`, it links the skills into the client's skills directory. |
| Other agents that read `SKILL.md` | Pass the client's skills directory to `--skills-dir`. |
| Other local MCP clients | Run `python scripts/install.py --print-mcp-config` from the repository root and add the output to your client configuration. This command only prints the configuration. |

The MCP server starts with the Python standard library. Cloud calls also need a working Earth Engine Python environment. Tool approvals follow the client's settings.

<a id="install"></a>

## Install and update

Start with the [quick start](../README_en.md#get-started). Use Git and Python 3.9 or later. The default installer creates an isolated environment in the EasyGEE user directory, preferring uv when available. It installs [earthengine-api and geemap](../requirements.txt) and saves the interpreter path in `settings.json`. Multiple clients can share the same environment.

### Reuse an existing environment

If geemap is already working, run this command from the repository root. Replace the quoted path with the Python executable in that environment.

```bash
python scripts/install.py --skip-env --python "/path/to/python"
```

This checks imports and records the path. Using `--python` alone installs dependencies into that environment. To update only the interpreter setting, also pass `--hosts none`.

### Installer options

| Option | Effect |
| --- | --- |
| `--dry-run` | Preview the actions. |
| `--hosts codex,claude,qoder` | Select clients explicitly. The default `auto` detects installed clients. |
| `--hosts none --skills-dir "/path/to/skills"` | Skip client registration and link skills into the specified folder. |
| `--skip-env` | Skip dependency installation, useful for drafting a Partner Tier application. |
| `--with-vector` | Include [vectorization dependencies](../requirements-vector.txt). |
| `--uninstall` | Unregister the plugin. Supply any custom `--skills-dir` again to remove those links. |
| `--uninstall --purge` | Also delete the Python environment managed by EasyGEE. |

Rerun the installer after updating the checkout. On Windows, the following wrapper updates and registers a checkout on `main` in the default directory.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "$HOME\plugins\easygee\scripts\install-easygee.ps1"
```

<details>
<summary>Local settings and plugin updates</summary>

The configuration directory defaults to `%LOCALAPPDATA%\EasyGEE` on Windows and `~/.config/easygee` elsewhere. Set the workspace, cache and interpreter paths in `settings.json` or override them with `EASYGEE_WORKSPACE`, `EASYGEE_CACHE_DIR` and `EASYGEE_PYTHON`.

Codex refreshes the plugin through `plugin add`. For linked skill directories the installer copies Git-tracked files into `.codex/bundles/` and keeps the original links. If installation fails, it restores the previous marketplace file. Claude Code uses `plugin update` and caches by version. The installer reports a conflict when a marketplace of the same name points to another source.

</details>

<a id="auth"></a>

## Accounts and projects

- **First use**　Ask your AI agent to check the geemap environment, active account and Cloud project ID. Authorize in your own browser. Keep OAuth URLs, verification codes, tokens, credential files and keys out of chat.
- **Switch projects**　Confirm the account can access the target project. Reopen the map for that project and verify the ID before checking quotas, assets and tasks.
- **Before submitting**　Review the account, project, scope, destination and permissions. Map project files can contain study locations and local paths. Review them before sharing.

[Authorization troubleshooting](../skills/easygee/references/setup-auth.md) · [Account and code diagnostics](../skills/gee-doctor/SKILL.md)

<a id="catalog"></a>

## Catalog and map

Check the built-in catalog without connecting to Earth Engine. From the repository root, run the following command. The first result should be `JRC/GSW1_4/GlobalSurfaceWater`.

```bash
python skills/easygee/scripts/dataset_catalog_engine.py search "JRC Global Surface Water" --catalog-mode curated --limit 1
```

`curated` searches the built-in entries. `cached` can also use local catalog copies. The full catalog contains 5,000+ official and community records. Cached entries can go stale. Verify the dataset, version, bands and date range online before exporting.

[![The Add Layers panel shows current and deprecated datasets in a Sentinel-2 search.](../assets/readme/catalog.png)](../assets/readme/catalog.png)

<p align="center"><sub>Select a name for details, star a favorite or use the plus button to add a layer. Basemap © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>.</sub></p>

- **Compare imagery**　Swipe between the top two visible rasters. Use the timeline for layers with different start dates. Pixel values can come from composites. Check the processing steps, date, scale and mask.
- **Restore a view**　EasyGEE remembers the view, favorites, custom basemaps and recent layers by local user and project. It supports XYZ, TMS, ArcGIS, WMS, WMTS, raster PMTiles, COG and Tianditu presets.
- **Continue elsewhere**　Check the output files, coordinate system, resolution and provenance before continuing in QGIS, GDAL or geemap.

[Workbench reference](../skills/easygee/references/browser-preview.md) · [Map skill](../skills/gee-map/SKILL.md)

<a id="delivery"></a>

## Downloads and quotas

Check existing assets, cloud results and local files first. Reuse verified outputs when their area, dates, version, bands and grid match.

| Need | Recommended approach |
| --- | --- |
| A preview or estimate | Inspect coverage on the map or use `advise` locally to estimate uncompressed size. An EECU estimate requires measurements from a comparable task. |
| A point table | `points` checks counts and duplicates locally during preview. Execution sends unique coordinates to Earth Engine. Use a batch table export for more than 1,000 points or multiple dates. |
| Native pixels | `direct` expands a rectangle to the native pixel edges and writes one GeoTIFF per band, preserving valid values and binary validity masks. Use an export script for exact polygon clipping or reprojection. |
| Batch exports | Verify a sample, then submit. Keep the job ID to distinguish pending, failed and completed items. Check Drive downloads by byte count and MD5. |

Direct raster downloads and local mosaics require `rasterio`. Direct pixel reads consume interactive compute. A smaller transfer does not establish a proportional reduction in EECU use.

**How is the balance calculated?** The workbench subtracts the latest quota reading for the same Pacific-time month from the limit. Completed-request time and the recent UTC batch subtotal cover different activity and stay separate from the balance. If a reading is missing, check the project and Cloud Monitoring permissions.

[Downloads and recovery](../skills/gee-download/SKILL.md) · [Quota measurement](../skills/easygee/references/quota-monitoring.md) · [Partner Tier requests and renewals](../skills/gee-partner/SKILL.md)

<a id="reference"></a>

## References

- [Tool parameters and scope](../skills/easygee/references/operations.md) · [Task routing](../skills/easygee/SKILL.md) · [MCP server](../scripts/easygee_mcp_server.py)
- [GeoMaster](../extras/geomaster/) · [GEE Growth Diary](../extras/gee-growth-diary/) · [GeoAI Encyclopedia](../skills/easygee/references/geoai-encyclopedia.md)
- [Cloud masking](../skills/easygee/references/cloud-mask-comparison-case.md) · [Landsat and Sentinel comparison](../skills/easygee/references/landsat-sentinel-comparison-case.md) · [Sentinel-1 SAR](../skills/easygee/references/sentinel1-sar-methods.md)
- [Sources and credits](../skills/easygee/references/SOURCES.md) · [Changelog](../CHANGELOG.md) · [Back to the README](../README_en.md)
