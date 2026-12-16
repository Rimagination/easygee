<div align="center">
  <img src="./assets/logo.png" alt="EasyGEE" width="96" />
  <h1>EasyGEE</h1>

  <a href="./LICENSE"><img alt="License" src="https://img.shields.io/badge/license-MIT-0F766E?style=flat-square" /></a>
  <a href="./.codex-plugin/plugin.json"><img alt="Plugin" src="https://img.shields.io/badge/plugin-Codex%20%7C%20Claude-2563EB?style=flat-square" /></a>
  <a href="./.mcp.json"><img alt="MCP" src="https://img.shields.io/badge/MCP-stdio-111827?style=flat-square" /></a>

  [中文](./README.md) · **English**

  Manage Google Earth Engine projects from dataset discovery to verified downloads.

  [Capabilities](#capabilities) · [Layout](#layout) · [Usage](#usage) · [Security](#security) · [Acknowledgements](#acknowledgements)
</div>

## Capabilities

| Task | Bundled skill |
| --- | --- |
| Coordinate a project across several Earth Engine operations | [easygee](./skills/easygee/SKILL.md) |
| Search catalogs, verify bands and check migrations | [gee-catalog](./skills/gee-catalog/SKILL.md) |
| Browse, pin, ingest, organize and share assets | [gee-assets](./skills/gee-assets/SKILL.md) |
| Inspect live operations, diagnose failures and request cancellation | [gee-tasks](./skills/gee-tasks/SKILL.md) |
| Budget a request, fetch native pixels or batch exports to Drive | [gee-download](./skills/gee-download/SKILL.md) |
| Draw an AOI, compare layers, browse dates and sample pixels | [gee-map](./skills/gee-map/SKILL.md) |
| Check identities, permissions and code, convert simple EE snippets | [gee-doctor](./skills/gee-doctor/SKILL.md) |
| Check quota and partial batch history | [gee-quota](./skills/gee-quota/SKILL.md) |
| Apply for Partner Tier, respond to a rejection, check approval or renew | [gee-partner](./skills/gee-partner/SKILL.md) |
| Trace imagery and export georeferenced vectors | [multimodal-geo-vector](./skills/multimodal-geo-vector/SKILL.md) |

Describe the Earth Engine operation and EasyGEE selects the relevant skill. Check quotas, approvals and the cloud queue without opening a map. Use your preferred tools for general analysis and research writing.

### Everyday workflows

- **Projects and assets** Check the active project and identity. Use the Layers drawer to browse folders, image collections and known shared paths. Preview asset changes before applying them.
- **Tasks and delivery** Reuse matching results first. Download small areas on the native grid or batch larger exports to Drive, resume transfers and verify size and MD5.
- **Maps and usage** Swipe the top two visible rasters, browse dates and explicitly sample a point. A subtotal from recent visible batch jobs cannot establish remaining project quota.

### Choose what to download

> I need band values for 400 sites and have little project quota left. What should I export?

EasyGEE checks for reusable results first. For this request, it suggests a table with the required fields and a separate check of project usage. For a coverage check, start with a map. Request a raster when you need the actual pixels.

| Priority | How EasyGEE handles it |
| --- | --- |
| Limited bandwidth | `advise` estimates raw volume offline. Selecting two of six equal-width bands on one grid gives one third as many samples. Actual transfer also depends on masks and encoding. |
| Limited EECU | Keep transfer and computation separate. Only extrapolate EECU-hours from a comparable measured task. Leave missing usage unknown. |
| Native pixels over a small area | `direct` reads metadata first. After approval it requests selected bands, checks samples and per-band validity masks block by block, and returns a GeoTIFF per band. |
| Multiple years or large regions | Check one representative result before scaling up. Reuse completed exports and resume interrupted transfers. |

`points` returns a CSV for up to 1,000 locations, preserving duplicates, blanks and actual zeros. Direct downloads and local mosaics need `rasterio`. Direct downloads snap bounding rectangles outwards to native grid edges.

**Bandwidth and latency can favor different choices.** For a 512 × 512 pixel window of [JRC Global Surface Water](https://developers.google.com/earth-engine/datasets/catalog/JRC_GSW1_4_GlobalSurfaceWater) near Kunming, two bands via ZIP used 68,112 response bytes including the address response, 91.3% less than the same bands via array. In a separate seven-band check, all valid values and validity masks matched. ZIP took 7.61 seconds and array took 5.42 seconds. This single observation cannot establish general compression or EECU savings. [Measurements and data credit](./skills/easygee/references/download-benchmark.md) · [Pekel et al., 2016](https://doi.org/10.1038/nature20584)

[Tool arguments, scope and handoff](./skills/easygee/references/operations.md)

<details>
<summary>Additional capabilities and reference material</summary>


- Search 5,000+ official and community GEE records by dataset id, name, theme, or bilingual task, with provenance, deprecation, and match evidence in the ranking.
- Turn an outcome into role-based data bundles—for example flood event, historical baseline, terrain, rainfall, and population/building exposure—and compare or verify candidates before coding.
- Standardize Earth Engine / geemap authorization without exposing OAuth tokens, verification codes, credential files, or service account keys.
- Refresh the monthly EECU limit, quota band and timestamped usage in the Map Console. Expand the sources to inspect completed requests separately or check the registered tier in Google Cloud. A missing quota reading leaves only the limit visible. [Measurement details](./skills/easygee/references/quota-monitoring.md)
- Use [gee-partner](./skills/gee-partner/SKILL.md) to draft, revise, or renew Partner Tier applications from research outputs, code, and usage records. It asks for missing facts and requires approval before submission.
- Generate a persistent EasyGEE Map Console for AOI drawing, layer overlays, configurable basemaps, and visual QA; restore map views, favorites, custom sources, and recent layers per local user and project.
- Connect XYZ, TMS, ArcGIS, WMS, WMTS, raster PMTiles, and COG sources, including Tianditu vector, imagery, and terrain presets; promote basemaps to normal layers for ordering, visibility, and opacity controls.
- Accelerate PMTiles and COG access with HTTP Range requests, session caches, and a lazy MapLibre WebGL engine while keeping imagery bytes and tile logs out of agent context.
- Bundle GeoMaster as a skill for CRS, local GIS, remote sensing, ML, STAC/COG, scientific-domain methods, and troubleshooting.
- Bundle the GeoAI Encyclopedia as EasyGEE's task-method layer for image recognition, object detection, semantic/instance segmentation, change detection, pixel regression, SAM, satellite embeddings, vision-language models, and QGIS GeoAI. The router loads only the relevant chapter and keeps GEE/export orchestration separate from local model execution.
- Bundle GEE Growth Diary as a distilled method skill from 153 GEEer成长日记 articles covering dataset choice, indices, time series, classification, water extraction, charts, and exports.
- Bundle remote-sensing method cards and visual teaching cases for Landsat cloud masking, Sentinel-2 cloud masking, HLS cross-sensor harmonization, temporal compositing, Sentinel-1 SAR, and Landsat/Sentinel-2 comparison.

</details>

## Layout

<details>
<summary>Expand the project layout</summary>

```text
easygee/
├── .codex-plugin/       # Codex plugin metadata
├── .claude-plugin/      # Claude Code plugin and marketplace metadata
├── .mcp.json            # MCP server declaration (Codex and other MCP clients)
├── assets/              # EasyGEE logo
├── commands/            # Claude Code shortcut commands
├── scripts/             # MCP server and installer (install.py)
├── skills/
│   ├── easygee/         # GEE / geemap / map-console and remote-sensing workflows
│   │   ├── references/  # method references read on demand
│   │   ├── assets/      # Map Console front-end templates
│   │   └── scripts/     # catalog search, task routing, cases, and offline evaluation
│   ├── gee-assets/ · gee-catalog/ · gee-doctor/ · gee-download/
│   ├── gee-map/ · gee-quota/ · gee-tasks/
│   ├── gee-partner/     # Partner Tier applications, revisions, and renewals
│   └── multimodal-geo-vector/ # imagery annotations to CRS-aware vectors
├── extras/
│   ├── geomaster/       # Local GIS and remote-sensing knowledge (read on demand by easygee)
│   └── gee-growth-diary/ # Distilled GEEer成长日记 playbook (read on demand by easygee)
└── requirements*.txt    # Python dependencies
```

</details>

## Usage

### 1. Quick Install

One-sentence agent install:

```text
Install this plugin for me: [Rimagination/easygee](https://github.com/Rimagination/easygee)
```

The agent should clone the repository to `~/plugins/easygee` and run `python scripts/install.py`.

Manual install (requires Python 3.9+ and git):

```bash
git clone https://github.com/Rimagination/easygee.git ~/plugins/easygee
python ~/plugins/easygee/scripts/install.py
```

After cloning, Windows users can update the checkout and rerun installation with:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "$HOME\plugins\easygee\scripts\install-easygee.ps1"
```

The installer does two things:

1. Creates a Python environment in the EasyGEE user directory (with uv when available), installs `requirements.txt`, and records the interpreter in `settings.json`. All agents share this environment.
2. Registers EasyGEE with every detected agent: Codex and Claude Code through their plugin CLIs, Qoder through links in its skills folder.

Common options:

| Option | Effect |
| --- | --- |
| `--hosts codex,claude,qoder` | Agents to register; default `auto` uses what is detected |
| `--skills-dir <dir>` | Link the skills into any agent folder that reads `SKILL.md` |
| `--python <path>` | Install dependencies into an existing Python environment |
| `--skip-env --python <path>` | Validate and record an existing interpreter without modifying packages |
| `--with-vector` | Also install the multimodal vectorization dependencies |
| `--print-mcp-config` | Print an MCP config snippet for other MCP clients |
| `--uninstall` / `--purge` | Unregister; `--purge` also deletes the Python environment |
| `--dry-run` | Show the actions without running them |

EasyGEE user directory: `%LOCALAPPDATA%\EasyGEE` on Windows, `~/.config/easygee` elsewhere. Workspace, cache, and interpreter paths can be changed in `settings.json` or overridden with `EASYGEE_WORKSPACE`, `EASYGEE_CACHE_DIR`, and `EASYGEE_PYTHON`.

After updating the checkout, rerun the installer to update registration. Codex refreshes through `plugin add`; Claude Code uses `plugin update` and caches by version, so releases must increment both `plugin.json` versions together. Existing registrations stay in place during upgrades; a failed Codex install restores the original marketplace file. A Claude marketplace with the same name and another source produces a conflict message.

MCP tool approvals follow each agent host's settings. Authorize GEE requests, quota use, and local map generation according to the tool being called.

To repair a moved geemap interpreter, run `python scripts/install.py --hosts none --skip-env --python <path>`. An explicit `EASYGEE_PYTHON` takes precedence. For application writing alone, run `python scripts/install.py --hosts codex --skip-env` to skip geospatial dependencies.

For linked skill directories, the Codex installer creates a self-contained copy of Git-tracked files under `.codex/bundles/` in the checkout. The links stay intact. Rerun the installer after editing the source.

### 2. Quick Use

Just tell the agent what you want in plain language. These examples cover common daily workflows:

```text
Authorize geemap for example-ee-project-123456.

Open the EasyGEE map around Beijing Chaoyang Park so I can draw an AOI.

I want summer 2024 NDVI for Beijing Chaoyang Park. Pick a suitable GEE dataset and explain why.

Search 5,000+ records for DEMs, keep current official products, and compare the top three.

I need a mountain flood-risk assessment but have not chosen data. Recommend a bundle by hazard, terrain, rainfall, and exposure roles.

Compare COPERNICUS/DEM/GLO30_2024_1 with USGS/SRTMGL1_003 and verify the final id before writing code.

Add Sentinel-2 true color and NDVI layers to the map so I can inspect clouds and vegetation in the browser.

Show my Earth Engine project quota, usage tier, and remaining capacity.

Revise my GEE Partner application using my research files and rejection letter. Draft the impact and technical answers and ask only for missing facts.

Export NDVI for the current AOI to Google Drive and check whether the export parameters make sense.

I have a local GeoJSON. Decide whether this should run in GEE or local GIS, then generate a runnable script.
```

### 3. Offline lookup and verification

- `easygee_route_request` returns a plan locally without running analysis or opening a browser.
- Set `catalog_mode=cached` for stored snapshots plus bundled records, or `curated` for just the bundled subset. Try `python skills/easygee/scripts/dataset_catalog_engine.py search DEM --catalog-mode cached`. Snapshots can be stale. Live asset checks require a separate `live` option.
- Check the project's approval notice for tier and expiry. Compare the approved limit with `monthly_eecu_limit_hours` from `easygee_quota_summary`. This value is null if there is no unambiguous live monthly limit.

## Security

EasyGEE treats the browser and credentials as private user space. Agents may prepare auth plans, launch local tools, and summarize safe checks, but must not ask the user to paste OAuth URLs, verification codes, tokens, credential files, service account keys, or short-lived access tokens into chat, logs, docs, or commits.

GeoMaster is bundled as a skill snapshot rather than a nested git checkout. This keeps the plugin self-contained, lightweight, offline-friendly, and free from dependency folders, repository state, or unknown remote sync behavior.

## Acknowledgements

**Inspiration for download planning** — [Yi Qiu's article on GeeZip](https://mp.weixin.qq.com/s?__biz=MzU3MTU5NDI2OQ%3D%3D&mid=2247483751&idx=1&sn=101197ab78ab14ad79d6ea62a28b11c9) (一秋, 八月一秋, 15 September 2026) and the [GeeZip project](https://github.com/xulogin/GeeZip/tree/8b55dd0f9a22d2396de0184fc278430a61ad6940) inspired us to identify avoidable transfers before downloading. EasyGEE applies that idea when selecting an output, choosing bands and estimating resource needs. We implemented native-grid downloads independently, without incorporating GeeZip code, models or weights.

Other sources and implementation references follow.

- [Google Earth Engine documentation](https://developers.google.com/earth-engine) for authentication, initialization, quotas, exports, the client/server model, and remote-sensing workflow guidance.
- [Earth Engine Data Catalog](https://developers.google.com/earth-engine/datasets/) and the [Earth Engine STAC Catalog](https://storage.googleapis.com/earthengine-stac/catalog/catalog.json) as the main sources for dataset discovery and dataset detail cards.
- [GEE Community Catalog](https://gee-community-catalog.org/) and [community_datasets.csv](https://github.com/sadassimov/geemu-skill/blob/main/awesome-gee-community-datasets/community_datasets.csv) for community dataset coverage beyond the official catalog.
- The WeChat public account [GEEer成长日记](https://mp.weixin.qq.com/mp/appmsgalbum?__biz=MzkzNjMxNDk1NQ==&action=getalbum&album_id=2182256849633247236) for Chinese GEE practice cases and task inspiration that helped EasyGEE better cover Chinese-language remote-sensing workflows.
- The WeChat public account [野火遥感Fire Centre](https://mp.weixin.qq.com/s/pEVuV8Q4dH2BWv_zQCDmZQ) for Chinese wildfire remote-sensing, disaster monitoring, and applied case-study references.
- [GEEMu Skill](https://github.com/sadassimov/geemu-skill) for inspiration around lightweight local knowledge search, data-layer records, boundary/compute gates, and export dry-run patterns.
- [geemap](https://geemap.org/) / [gee-community/geemap](https://github.com/gee-community/geemap) for Python-based GEE maps, notebooks, export helpers, and dataset exploration patterns.
- [Qiusheng Wu's Earth-Engine-Catalog](https://github.com/giswqs/Earth-Engine-Catalog) for a lightweight machine-readable Earth Engine catalog index.
- [OpenGeoAgent / GeoAgent](https://github.com/opengeos/GeoAgent), [GeoLibre](https://github.com/opengeos/GeoLibre), [leafmap](https://leafmap.org/), and [anymap](https://github.com/opengeos/anymap) for map-first, agentic, and local-first GIS workbench ideas.
- [Insight Maps](https://map.insightmaps.app/) for compact map tools, layer catalog interactions, and polished Web GIS UI references.
- [netease-youdao/LobsterAI](https://github.com/netease-youdao/LobsterAI) for README hero structure, badges, and language-switch layout inspiration.
- [NASA HLS L30](https://developers.google.com/earth-engine/datasets/catalog/NASA_HLS_HLSL30_v002) and [HLS S30](https://developers.google.com/earth-engine/datasets/catalog/NASA_HLS_HLSS30_v002) for official HLS 30 m NBAR, harmonization processing, common bands, and Fmask semantics.
- [USGS CFMask](https://www.usgs.gov/landsat-missions/cfmask-algorithm) and the [Landsat cloud-algorithm validation study](https://www.usgs.gov/publications/cloud-detection-algorithm-comparison-and-validation-operational-landsat-data-products) for Landsat QA_PIXEL, CFMask boundaries, and validation evidence.
- [Sentinel-1 Algorithms](https://developers.google.com/earth-engine/guides/sentinel1) for official SAR GRD preprocessing, polarization/orbit filtering, dB backscatter, and terrain limitations.
- [Earth Engine Compositing and Mosaicking](https://developers.google.com/earth-engine/guides/ic_composite_mosaic) and the [`qualityMosaic()` API](https://developers.google.com/earth-engine/apidocs/ee-imagecollection-qualitymosaic) for temporal composite, mosaic, quality-pixel, and source-pixel semantics.

See [skills/easygee/references/SOURCES.md](./skills/easygee/references/SOURCES.md) for the fuller source and attribution record.
