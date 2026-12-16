# Changelog

## 0.6.0 - 2026-12-16

### Monthly quota and workbench

- Show the project's monthly limit from Cloud Quotas, the latest dated
  usage from Cloud Monitoring and the remaining EECU-hours. When no
  reading is available, show the limit alone. Keep completed requests and
  recent batch activity separate from the quota counter.
- Improve keyboard navigation, focus and touch controls in the map
  workbench. Link directly to the project's tier settings in Google Cloud.
- Add [Chinese](./docs/guide.md) and [English](./docs/guide.en.md) usage guides
  with a West Lake example, download measurements and links to the
  original sources.

### Download planning

- Choose the smallest useful output, reuse verified results and distinguish raw sample size, actual transfers and EECU. Estimate compute only from comparable measurements.
- Request a CSV of up to 1,000 sites or retrieve native pixels using lossless ZIP or array transport. Verify per-band values and validity masks. Resume by asset revision and tile checksum. Large jobs retain the Drive workflow.
- Credit the GeeZip design inspiration in both READMEs and record the independent implementation in the source notes.

### Earth Engine project workflows

- Package seven focused skills for catalogs, assets, tasks, downloads, maps, diagnostics and quotas. Keep Partner Tier support and optional vector handoff.
- Add six MCP tools and a JSON command adapter. Preview asset changes, project switches, cancellations and export submissions before applying them.
- Track image exports with project-scoped records and resumable request IDs. Verify Drive bytes and MD5, and optionally combine aligned shards with rasterio.
- Show assets, live tasks and local jobs in the existing layer drawer. Add temporary raster swipe, timeline, explicit pixel sampling and a partial monthly batch readout.
- Distinguish local defaults, authenticated requests, observed batch usage and verified files. No new background cloud polling.

### Map Console

- Keep separate floating buttons and add contextual drawing controls,
  a compact inspector, accessible drawers and project JSON actions.
- Avoid stray measurement lines during inspection. Resume a paused polygon,
  undo vertices and confirm clearing an AOI or a set of measurements.
- Preserve catalog position on favorite changes, retry failed previews and
  open existing layers without changing other recipes' visibility.
- Prompt for a page-only CARTO key before switching away from a usable map.

### Reliability

- The Codex installer stages tracked files for linked skill directories.
  Reuse an existing interpreter with `--skip-env --python PATH` without
  modifying its packages. Preserve POSIX virtual environment symlinks.
- Keep standard-library tools usable when a saved interpreter has moved.
  Quota lookup with `--no-live` skips remote project discovery.
- Distinguish catalog matches from verified assets, and failed live checks
  from missing records. The map lists all quota rows, with monthly EECUs first.
- Run Python 3.9 CI on Ubuntu 24.04 for interpreter availability.

### Added

- `gee-partner` is a standalone skill in EasyGEE for noncommercial Earth
  Engine Partner Tier applications, revisions, verification and renewals.
  It builds English answers from research evidence and quota records.
- Local `easygee_route_request` routing and `cached` catalog mode for
  offline searches across existing catalog snapshots and bundled records.
- CLI, MCP and Map Console support for live monthly limits in EECU-hours.
- `scripts/install.py`: one cross-platform installer that creates a shared
  Python environment, records it as `pythonPath` in settings.json, and
  registers EasyGEE with Codex, Claude Code, Qoder, or any `--skills-dir`;
  `--print-mcp-config` for other MCP clients, `--uninstall`/`--purge`,
  `--dry-run`. Re-running it uses the hosts' native install/update commands;
  Claude Code cache updates require a new plugin version.
- `.claude-plugin/marketplace.json` so Claude Code can install from a local
  checkout; Claude's manifest declares the MCP server with
  `${CLAUDE_PLUGIN_ROOT}`.
- MCP `resources/list` and `resources/read` expose the skill and reference
  documents to MCP clients without skill support.
- `requirements.txt` and `requirements-vector.txt`.

### Changed

- The MCP server launches with `python` directly (no PowerShell launcher) and
  needs only the standard library; Earth Engine scripts run with
  `EASYGEE_PYTHON` or `pythonPath`, so hosts that filter environment
  variables still find the right interpreter.
- Workspace, cache, and gcloud locations resolve from `EASYGEE_WORKSPACE`,
  `EASYGEE_CACHE_DIR`, `EASYGEE_GCLOUD_ROOT` or settings.json, with defaults
  under the EasyGEE user directory instead of fixed `D:` paths. An existing
  gcloud install at the previous Windows default (`D:\Dev\tools\google-cloud-sdk`)
  is still found.
- `skills/easygee/SKILL.md` is now a short router (33 KB → 7 KB); detailed
  guidance moved verbatim into `references/`.
- GeoMaster and GEE Growth Diary moved to `extras/` and are read on demand by
  the easygee skill instead of being registered as separate skills.
- The nested GeoAI entry is `geoai-with-python/README.md`, so the plugin
  registers only the top-level EasyGEE, Partner Tier and multimodal vector skills.
- Both plugin manifests use version `0.5.2` so existing installations
  receive the updated bundle through native host updates.
- Map Console HTML, CSS, and JavaScript moved from `create_map_console.py`
  into `skills/easygee/assets/map-console/`.

### Removed

- Duplicate logo files (about 3 MB), session hooks, the `/easygee` command
  (the skill is invocable directly), `scripts/run-easygee-mcp.ps1`, and the
  per-host `adapters/` notes (replaced by the installer).

### Fixed

- The MCP server no longer answers JSON-RPC notifications.
- Host upgrades preserve existing registrations. Codex marketplace writes
  are atomic and restore the original file if installation fails; failed
  uninstalls stop before purging the shared environment.
- The Windows installer stops after Git failures and refuses to pull a
  requested branch into a different checked-out branch.
- Map Console assets normalize platform newlines before template assembly,
  so Windows CRLF checkouts render successfully.

## 0.4.1 - 2026-09-17

### Added

- Chinese EasyGEE routing aliases: “打开地图”, “地图工作台”, “地图控制台”,
  and “Map Console” now open the persistent Map Console workbench.
- Regression coverage for Windows MCP stdio startup and redirected-AppData
  persistence writes.

### Changed

- Map Console layer ordering, measurement workflows, accessibility/i18n,
  and Sentinel-2 NDVI styling were refined.
- The cloud-mask comparison now uses controlled single-scene conditions,
  valid-source-pixel denominators, toggleable mask layers, consensus output,
  and clearer metric semantics.
- Windows MCP launching now pins the project working directory and emits
  UTF-8 diagnostics.

### Fixed

- Settings, profile, and secret writes now fall back safely when Windows
  redirected AppData rejects an atomic cross-device rename.
- Landsat/Sentinel comparison map attribution handling was corrected.

### Validation

- Added focused persistence and MCP launcher regression tests.

## 0.4.0 - 2026-08-30

### Added

- Configurable XYZ, TMS, ArcGIS, WMS, WMTS, raster PMTiles, and COG basemaps,
  including built-in Tianditu vector, imagery, and terrain presets.
- GeoLibre-inspired high-performance data paths: HTTP Range-backed raster
  PMTiles, lazy MapLibre WebGL COG rendering, in-session caches, and compact
  first-render/readiness diagnostics.
- A GIS-style basemap-to-layer workflow with overlay stacking, opacity and
  visibility controls, source details, default basemaps, and zoom-to-layer.
- Durable per-user Map Console profiles for favorites, custom basemaps, map
  view, recent reproducible layers, and per-project layer state.

### Security

- Tianditu keys stay session-only by default; optional device persistence uses
  Windows DPAPI and excludes plaintext credentials from profiles and agent
  state.
- Custom source URLs reject embedded credentials and credential-shaped query
  parameters, while stale browser protocol state can no longer overwrite a
  newer persisted profile.

### Fixed

- Basemap selection and layer checkboxes now update the rendered map and saved
  state consistently, including SRTM visibility and primary-basemap controls.
- Terrain basemaps reuse the last available native zoom where providers lack
  higher-resolution tiles instead of filling the view with unavailable tiles.

### Validation

- Added focused coverage for PMTiles/COG adapters, custom basemap sanitation,
  secure Tianditu credential persistence, byte-range serving, stale-protocol
  handling, profile restoration, basemap overlays, and zoom-to-layer.

## 0.3.2 - 2026-08-18

### Added

- A generic `multimodal-geo-vector` skill for turning local or GEE imagery
  annotations into CRS-aware GeoPackage/GeoJSON artifacts.
- AOI-local recent-scene selection, polygon-hole preservation, and automatic
  raster/vector QA overlays.
- Routing regression coverage for short photovoltaic, vehicle, tree-crown,
  field-parcel, and vessel prompts.

### Changed

- Short multimodal prompts now treat center coordinates as spatial seeds and
  GeoPackage as a local GIS deliverable without asking redundant questions.
- GEE visual-boundary workflows prefer one traceable clear acquisition over a
  median composite and report valid-pixel coverage.

## 0.3.1 - 2026-08-01

### Changed

- Updated Chinese and English README acknowledgements with the official HLS,
  USGS CFMask, Sentinel-1, and Earth Engine compositing sources used by the
  remote-sensing method layer.
- Collapsed the project-layout tree inside an expandable README section and
  documented the new remote-sensing references and scripts.

## 0.3.0 - 2026-08-01

### Added

- Compact remote-sensing method references for Landsat cloud masking, HLS
  cross-sensor harmonization, temporal compositing, and Sentinel-1 SAR.
- Visual and numeric teaching cases comparing Sentinel-2 cloud masks and
  Landsat/Sentinel-2 observations.
- Task-planner and dataset-catalog routes for HLS, SAR geometry, and temporal
  composite semantics.
- Eleven offline evaluation prompts covering the expanded Earth Engine and
  geemap workflows.

### Changed

- Sentinel-2 minimal examples now apply Cloud Score+ pixel-level masking after
  scene-level filtering.
- Landsat Collection 2 defaults now mask fill, cloud/shadow/snow, and saturated
  pixels with `QA_PIXEL` and `QA_RADSAT`.
- Local reference search now prioritizes curated EasyGEE method cards over
  secondary teaching material.

### Validation

- EasyGEE coverage audit: 363/363 checks passed.
- Evaluation prompts: 11/11 passed.
- Project tests: 5 passed.

## 0.2.0 - 2026-07-19

### Added

- A standard-library, bilingual catalog engine for more than 5,000 official
  Earth Engine and community catalog records.
- Exact-id, name, theme, and task retrieval with inspectable match reasons,
  provenance-aware ranking, deprecation handling, and metadata filters.
- Role-based task recommendations for flood risk, vegetation monitoring, soil
  moisture, and land-cover workflows.
- Dataset comparison, catalog verification, optional live Earth Engine asset
  checks, and catalog coverage statistics.
- MCP tools for search, recommendation, comparison, and verification.
- Offline unit tests for DEM, Chinese soil-moisture search, flood-risk bundles,
  filters/comparison, and no-match behavior.

### Changed

- Removed unrelated generic dataset fallbacks when a query has no evidence.
- Updated the curated Copernicus DEM record to the current 2024_1 product.
- Enabled `community` and `all` catalog modes in the Map Console CLI.
