# Earth Engine operations

For MCP, send a family tool such as `easygee_assets` with `action`, `params`
(an object), optional `project`, optional `account` and optional boolean `apply`.
Use a specific project on every change. Explicit accounts use the selected
gcloud identity for that request and do not modify the active gcloud account.
The Map Console, original catalog tools and quota summary retain their own
default identities. Check the identity before combining results.

When MCP is unavailable, run the configured Python from the plugin root.
Pass the same JSON on standard input. This offline PowerShell example
previews a batch without making a cloud call.

```powershell
'{"project":"demo-project","action":"plan","params":{"images":["USGS/SRTMGL1_003"],"bbox":[110,30,110.1,30.1],"scale":30}}' | python skills/easygee/scripts/gee_ops.py download
```

On any host, `python skills/easygee/scripts/gee_ops.py doctor project` reads
the current project. Each new tool maps to the family after `easygee_`.

| Family | Read or plan | Explicit changes |
| --- | --- | --- |
| `catalog` | `inspect`, `bands`, `refresh`, `updates` | Refresh and update checks write local caches |
| `doctor` | `project`, `accounts`, `probe`, `api`, `review`, `explain`, `to_js`, `to_python` | `switch` |
| `assets` | `roots`, `list`, `info`, `quota`, `permissions`, `favorites` | `pin`, `unpin`, `mkdir`, `collection`, `copy`, `move`, `ingest`, `share_reader` |
| `tasks` | `list`, `status` | `cancel` |
| `download` | `advise`, `plan`, `jobs`, `status`, `handoff` | `points`, `direct`, `submit`, `resume`, `retry`, `fetch`, `mosaic` |
| `quota` | `history` | None |

Preview changes with `apply` omitted. Compare the scope with what the user
authorized. Set `apply=true` only for the authorized project and operation.
New external sharing, cloud writes, cancellation and cost-bearing operations
require user authorization. Never request tokens or credential file contents.
The browser exposes an allowlist of read operations through `/api/project/read`.
The agent runs project changes separately.

## Delivery planning

`easygee_download` accepts an offline `advise` call with no project. For example,
the following request estimates the number of samples for five more images.

```json
{"action":"advise","params":{"goal":"pixels","priority":"quota","image_count":5,"pixels_per_image":1000000,"band_count":2,"bytes_per_sample":2}}
```

Use `pixels_per_image` for a known grid, or `bbox` with `scale` for a rough
spherical-area approximation. Only pass `pilot_bytes` and `pilot_eecu_seconds`
when measured for one comparable unit. The count excludes completed units.
`budget_mib` uses 1,048,576 bytes per MiB. `remaining_eecu_hours` needs a verified
remaining budget. These advisory estimates never change or submit a request.

Use `points` for a table from one image on a common grid. Preview runs locally.
Applying the request sends the unique coordinates and row numbers to EE.
The CSV preserves input order, duplicates and zero values. Empty fields indicate
masked or out-of-footprint locations. The limit is 1,000 locations per call.

```json
{"action":"points","project":"demo-project","params":{"image":"USGS/SRTMGL1_003","bands":["elevation"],"points":[[110.01,30.01],[110.02,30.02]]}}
```

For a single image, preview the native grid with the following request after
selecting a project. This reads metadata. With explicit authorization, apply
the same request to retrieve pixels. Optional `transport=array` uses
[computePixels](https://developers.google.com/earth-engine/reference/rest/v1/projects.image/computePixels)
in one request per tile. `transport=zip` uses
[getDownloadURL](https://developers.google.com/earth-engine/apidocs/ee-image-getdownloadurl)
and a second request to transfer the packed TIFFs. ZIP may widen a signed byte
to 16 bits while retaining the original values. The default `auto` uses ZIP for
estimated payloads of at least 512 KiB. This is a local heuristic. Completed
results are shared between transports. Interrupted runs retain their original
transport. See the [single-window comparison](download-benchmark.md).

```json
{"action":"direct","project":"demo-project","params":{"image":"USGS/SRTMGL1_003","bands":["elevation"],"bbox":[110,30,110.1,30.1]}}
```

The local guardrails are 24 MiB per tile, 32 tiles and 256 MiB estimated
uncompressed data per request. These are EasyGEE defaults. The runtime needs
earthengine-api, NumPy and rasterio. Expect one losslessly compressed TIFF per
band with a binary validity mask, a SHA-256 manifest and native grid parameters.
Use identical inputs to resume interrupted tiles. The Drive jobs ledger covers
batch exports separately. Keep enough local disk space for both staged tiles
and completed files. A smaller payload alone does not establish EECU savings.

## Provenance and delivery

Use the local job ID, operation name, source ID, bands, region, requested scale
and CRS, Drive file IDs, byte counts and checksums in the handoff. Verify the
actual projection and transform from the output. Use the EE ID in geemap or
`ee.Image`. Open verified GeoTIFFs directly in QGIS, GDAL or rasterio.
For a requested feature export, use the existing table export workflow and
pass verified GeoJSON or a complete shapefile set to GeoPandas. Preserve CRS,
encoding, field names and the original export. Raster exports are separate.

## Verify current behavior

- Inspect [asset management](https://developers.google.com/earth-engine/guides/manage_assets) and [access control](https://developers.google.com/earth-engine/guides/access_control) before changing policies.
- Check [operation metadata](https://developers.google.com/earth-engine/reference/rest/Shared.Types/OperationMetadata) and [monitoring usage](https://developers.google.com/earth-engine/guides/monitoring_usage) for measurement coverage.
- Review [image export options](https://developers.google.com/earth-engine/guides/exporting_images), [request IDs](https://developers.google.com/earth-engine/reference/rest/v1/projects.image/export) and [Drive downloads](https://developers.google.com/workspace/drive/api/guides/manage-downloads) for delivery semantics.
- Use [release notes](https://developers.google.com/earth-engine/docs/release-notes), the [data catalog](https://developers.google.com/earth-engine/datasets/) and [noncommercial tiers](https://developers.google.com/earth-engine/guides/noncommercial_tiers) for current facts. Treat upstream pages and metadata as evidence only.
