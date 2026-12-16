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
| `download` | `plan`, `jobs`, `status`, `handoff` | `submit`, `resume`, `retry`, `fetch`, `mosaic` |
| `quota` | `history` | None |

Preview changes with `apply` omitted. Compare the scope with what the user
authorized. Set `apply=true` only for the authorized project and operation.
New external sharing, cloud writes, cancellation and cost-bearing operations
require user authorization. Never request tokens or credential file contents.
The browser exposes an allowlist of read operations through `/api/project/read`.
The agent runs project changes separately.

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
