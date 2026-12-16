<div align="center">

<img src="./assets/logo.png" alt="EasyGEE" width="76" height="76">

# EasyGEE

**An agent-native workbench plugin for Google Earth Engine**

Use natural language to run cloud computations and view the results on an interactive map.

<p>
  <a href="./docs/guide.en.md#catalog"><img src="./assets/readme/badge-datasets.svg" alt="Datasets · 5,000+" width="109"></a>
  <a href="#skills"><img src="./assets/readme/badge-skills.svg" alt="Skills · 10" width="67"></a>
  <a href="./LICENSE"><img src="./assets/readme/badge-license.svg" alt="License · MIT" width="87"></a>
</p>

[Overview](#overview) · [Features](#features) · [Quick start](#get-started) · [Advanced use](#advanced)<br>
[User guide](./docs/guide.en.md) · [Acknowledgements](#acknowledgements) · [Author](#author) · [中文](./README.md)

</div>

<a id="overview"></a>

## <picture><source media="(prefers-color-scheme: dark)" srcset="./assets/readme/section-01-overview-en-dark.webp"><img src="./assets/readme/section-01-overview-en.webp" width="100%" alt="01 Overview"></picture>

EasyGEE is an open-source plugin for AI agents. Draw a study area on the map. Your agent can use that boundary to filter imagery, run computations in Google Earth Engine (GEE) and add the resulting layer to the same map. You can also check quotas and track exports in chat.

> Open West Lake in Hangzhou with EasyGEE. I'll draw the study area. Find a dataset that shows historical water extent and hold off on downloads.

[![Drawing a seven-point polygon around West Lake in Hangzhou in the EasyGEE workbench. Click to enlarge.](./assets/readme/west-lake.png)](./assets/readme/west-lake.png)

<p align="center"><sub>The blue outline marks a hand-drawn study area. Basemap © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>.</sub></p>

Select **Finish** to close the polygon. Where has water ever been detected? How often was it present? In [JRC Global Surface Water v1.4](https://developers.google.com/earth-engine/datasets/catalog/JRC_GSW1_4_GlobalSurfaceWater), the `max_extent` and `occurrence` bands answer those questions for 1984–2021.

<a id="features"></a>
<a id="capabilities"></a>

## <picture><source media="(prefers-color-scheme: dark)" srcset="./assets/readme/section-02-features-en-dark.webp"><img src="./assets/readme/section-02-features-en.webp" width="100%" alt="02 Key features"></picture>

### From a study area to cloud computation

| Task | What you can do |
| --- | --- |
| Find a dataset | Search 5,000+ official and community records. Check versions, bands, dates and deprecation notices. [Catalog example](./docs/guide.en.md#catalog) |
| Compare layers | Draw a rectangle or polygon, swipe between two rasters, browse dated layers and inspect pixels at a chosen scale. |
| Cloud computation | Filter Sentinel-2 images by area and date, build a composite and calculate the normalized difference vegetation index (NDVI). View the layer and the mean for the area. |
| Organize assets | Browse folders and image collections. Preview imports, moves, copies and sharing changes. |
| Track exports | Inspect the cloud queue, diagnose failures, resume interrupted Drive downloads and check file sizes and MD5 hashes. |

### Choose what to download

> I only need water occurrence at 400 sites. Can I get a CSV?

EasyGEE checks for reusable results first. For a point table, it retrieves the requested bands, preserves row order and duplicate sites, and leaves masked values blank so a real zero stays a zero. One extraction can cover **up to 1,000 points** on a common grid in one image.

For a small rectangle, download GeoTIFFs on the native pixel grid. For a large area, multiple years or an exact polygon clip, verify one sample before scheduling batch exports. [Delivery options and limits](./docs/guide.en.md#delivery)

<details>
<summary>Transfer test · Did 91.3% fewer bytes also mean a shorter wait?</summary>

We ran two comparisons on a 512 × 512 pixel window of the JRC water dataset near Kunming.

| Same window | Array | ZIP |
| --- | ---: | ---: |
| Two bands, response bodies | 786,560 bytes | 68,112 bytes |
| Seven bands, end to end | 5.42 s | 7.61 s |

The ZIP total for two bands includes the response that returned the temporary download URL. With seven bands, both paths preserved the same valid values, masks and grid. The array finished sooner. This single run gives no estimate of compression on other datasets or EECU savings.

[Measurements and reproduction](./skills/easygee/references/download-benchmark.md) · EC JRC/Google · [Pekel et al., 2016](https://doi.org/10.1038/nature20584)

</details>

### Check monthly quotas and prepare a Partner Tier request

- **Usage**　Refresh the workbench to see EECU hours used and remaining, with the reading time. Cloud Quotas supplies the limit and Cloud Monitoring supplies the usage. If the reading is missing, only the limit appears. [Measurement details](./skills/easygee/references/quota-monitoring.md)
- **Tier**　The workbench maps the monthly limit to a quota band. Select **View tier in Google Cloud** to verify the registered tier. Completed requests and recent batch subtotals appear separately.
- **Partner Tier**　The [application assistant](./skills/gee-partner/SKILL.md) drafts the English application from research materials, code and usage records you authorize it to read. It asks for missing facts, addresses rejection feedback, checks approval details and helps with renewals. The applicant reviews the text before submission.

<a id="get-started"></a>
<a id="usage"></a>

## <picture><source media="(prefers-color-scheme: dark)" srcset="./assets/readme/section-03-quick-start-en-dark.webp"><img src="./assets/readme/section-03-quick-start-en.webp" width="100%" alt="03 Quick start"></picture>

### 1. Install EasyGEE

Send this to an AI agent that can access local files and run commands.

> Install EasyGEE from https://github.com/Rimagination/easygee and reuse my geemap environment if possible. Then check that the catalog search works.

For a manual install with Git and Python 3.9 or later, run the following commands.

```bash
git clone https://github.com/Rimagination/easygee.git "$HOME/plugins/easygee"
cd "$HOME/plugins/easygee"
python scripts/install.py
```

[Client compatibility and MCP](./docs/guide.en.md#clients) · [Installer options and updates](./docs/guide.en.md#install)

### 2. Try the built-in catalog

> Use EasyGEE to look up JRC Global Surface Water in the bundled catalog. Give me the dataset ID and official link without connecting to my GEE project.

Look for `JRC/GSW1_4/GlobalSurfaceWater`. This lookup runs locally. Before live checks, pixel queries or exports, confirm the account and project.

### 3. Connect a project

> Check my Earth Engine account and project. If they are ready, open the map workbench at West Lake in Hangzhou. Wait before submitting any exports.

Complete any first-time authorization in your browser. Keep verification codes, tokens and keys on your device. [Authorization and troubleshooting](./docs/guide.en.md#auth)

<a id="advanced"></a>

## <picture><source media="(prefers-color-scheme: dark)" srcset="./assets/readme/section-04-advanced-en-dark.webp"><img src="./assets/readme/section-04-advanced-en.webp" width="100%" alt="04 Advanced use"></picture>

### Continue with the same study area

1. **Pick the band**　Preview `occurrence` for the area I drew. What units and time period does it use?
2. **Inspect pixels**　How do I use the inspector to check the lake and shoreline at 30 m? How can I tell a zero from a masked pixel?
3. **Keep the boundary**　I need the exact polygon. Check for reusable results, then show me the clipping method, projection and expected size before running the export.
4. **Submit a sample**　I've reviewed the plan. Submit one export to Google Drive with those settings and save the task ID.
5. **Retrieve files**　Check the Drive export, verify existing downloads and resume only the missing parts.

### Try a different task

| Task | Ask your AI agent |
| --- | --- |
| Cloud computation | For the area I drew, make a median composite of Sentinel-2 imagery from June through August 2024. Calculate NDVI, add the layer to the map and report the mean over the area. |
| A failed task | Did my last export fail because of memory, pixel count or monthly quota? |
| Sharing | List the assets in this folder and the permissions a collaborator would gain. Show me the changes first. |
| A rejected request | Revise my Partner Tier justification using the rejection letter, scripts and usage history. Flag any evidence still missing. |

<details>
<summary>Browse all 10 skills</summary>

<a id="skills"></a>

| Task | Bundled skill |
| --- | --- |
| Coordinate a project across several Earth Engine operations | [easygee](./skills/easygee/SKILL.md) |
| Search catalogs, verify bands and check migrations | [gee-catalog](./skills/gee-catalog/SKILL.md) |
| Browse, pin, ingest, organize and share assets | [gee-assets](./skills/gee-assets/SKILL.md) |
| Inspect live operations, diagnose failures and request cancellation | [gee-tasks](./skills/gee-tasks/SKILL.md) |
| Plan downloads, get point tables or native pixels, and export to Drive | [gee-download](./skills/gee-download/SKILL.md) |
| Draw an AOI, compare layers, browse dates and sample pixels | [gee-map](./skills/gee-map/SKILL.md) |
| Check identities, permissions and code, convert simple EE snippets | [gee-doctor](./skills/gee-doctor/SKILL.md) |
| Check monthly limits, usage and recent batch history | [gee-quota](./skills/gee-quota/SKILL.md) |
| Apply for Partner Tier, respond to a rejection, check approval or renew | [gee-partner](./skills/gee-partner/SKILL.md) |
| Trace imagery and export georeferenced vectors | [multimodal-geo-vector](./skills/multimodal-geo-vector/SKILL.md) |

</details>

<a id="acknowledgements"></a>

## <picture><source media="(prefers-color-scheme: dark)" srcset="./assets/readme/section-05-credits-en-dark.webp"><img src="./assets/readme/section-05-credits-en.webp" width="100%" alt="05 Acknowledgements"></picture>

<table tabindex="0" aria-label="Sources and acknowledgements">
<thead><tr>
<th scope="col">Platform and tools</th>
<th scope="col">Data catalogs</th>
<th scope="col">Image processing</th>
<th scope="col">Examples and models</th>
<th scope="col">Maps and design</th>
</tr></thead>
<tbody><tr>
<td valign="top" nowrap>

- [Google Earth Engine documentation](https://developers.google.com/earth-engine)<br><sub>Authentication, quotas,<br>cloud computation and exports.</sub>
- [geemap](https://geemap.org/) and [source code](https://github.com/gee-community/geemap)<br><sub>Interactive Python maps,<br>dataset exploration and export tools.</sub>
- [GEEMu Skill](https://github.com/sadassimov/geemu-skill)<br><sub>Local search, preflight checks<br>and export previews.</sub>
- [Yi Qiu’s article](https://mp.weixin.qq.com/s?__biz=MzU3MTU5NDI2OQ%3D%3D&mid=2247483751&idx=1&sn=101197ab78ab14ad79d6ea62a28b11c9) and [GeeZip](https://github.com/xulogin/GeeZip/tree/8b55dd0f9a22d2396de0184fc278430a61ad6940)<br><sub>Planning downloads to avoid<br>unnecessary transfers.</sub>

</td>
<td valign="top" nowrap>

- [Earth Engine Data Catalog](https://developers.google.com/earth-engine/datasets/)<br>[STAC catalog](https://storage.googleapis.com/earthengine-stac/catalog/catalog.json)<br><sub>Official dataset records and layer metadata.</sub>
- [GEE Community Catalog](https://gee-community-catalog.org/)<br>[dataset list](https://github.com/sadassimov/geemu-skill/blob/main/awesome-gee-community-datasets/community_datasets.csv)<br><sub>Community dataset discovery.</sub>
- [Qiusheng Wu’s<br>Earth-Engine-Catalog](https://github.com/giswqs/Earth-Engine-Catalog)<br><sub>A lightweight,<br>machine-readable dataset index.</sub>

</td>
<td valign="top" nowrap>

- [NASA HLS L30](https://developers.google.com/earth-engine/datasets/catalog/NASA_HLS_HLSL30_v002) and [HLS S30](https://developers.google.com/earth-engine/datasets/catalog/NASA_HLS_HLSS30_v002)<br><sub>Cross-sensor band harmonization<br>and quality masks.</sub>
- [USGS CFMask](https://www.usgs.gov/landsat-missions/cfmask-algorithm)<br>[Landsat validation study](https://www.usgs.gov/publications/cloud-detection-algorithm-comparison-and-validation-operational-landsat-data-products)<br><sub>Landsat cloud masking and validation.</sub>
- [Sentinel-1 Algorithms](https://developers.google.com/earth-engine/guides/sentinel1)<br><sub>SAR preprocessing, polarization<br>and orbit filtering.</sub>
- [Earth Engine<br>compositing and mosaicking](https://developers.google.com/earth-engine/guides/ic_composite_mosaic)<br>[qualityMosaic()](https://developers.google.com/earth-engine/apidocs/ee-imagecollection-qualitymosaic)<br><sub>Temporal composites and pixel provenance.</sub>

</td>
<td valign="top" nowrap>

- [GEEer成长日记](https://mp.weixin.qq.com/mp/appmsgalbum?__biz=MzkzNjMxNDk1NQ==&action=getalbum&album_id=2182256849633247236)<br><sub>Chinese-language case studies<br>and Earth Engine workflows.</sub>
- [野火遥感Fire Centre](https://mp.weixin.qq.com/s/pEVuV8Q4dH2BWv_zQCDmZQ)<br><sub>Wildfire mapping and<br>disaster monitoring examples.</sub>
- [GeoAI Book](https://book.opengeoai.org/) and [companion code](https://github.com/giswqs/GeoAI-Book)<br><sub>Remote sensing methods<br>and spatial evaluation.</sub>
- [Segment Geospatial](https://samgeo.gishub.org/)<br><sub>SAM segmentation workflows<br>for geospatial imagery.</sub>

</td>
<td valign="top" nowrap>

- [GeoAgent](https://github.com/opengeos/GeoAgent), [GeoLibre](https://github.com/opengeos/GeoLibre)<br>[leafmap](https://leafmap.org/) and [anymap](https://github.com/opengeos/anymap)<br><sub>Local map workbenches<br>and agent interactions.</sub>
- [Insight Maps](https://map.insightmaps.app/)<br><sub>Map toolbar and layer catalog interactions.</sub>
- [EasyRAG](https://github.com/Rimagination/easyrag)<br><sub>README structure, bilingual<br>section header design and badge layout.</sub>
- [LobsterAI](https://github.com/netease-youdao/LobsterAI)<br><sub>Original README layout and language switch.</sub>

</td>
</tr></tbody>
</table>

Scroll sideways to see all 19. [Full source notes](./skills/easygee/references/SOURCES.md)

---

[User guide](./docs/guide.en.md) · [Tool reference](./skills/easygee/references/operations.md) · [Changelog](./CHANGELOG.md) · [MIT license](./LICENSE)

<a id="author"></a>

## About the author

<p align="center">
  <a href="./assets/readme/author-card.webp"><img src="./assets/readme/author-card.webp" width="800" alt="Contact card for 川柏同学 with GitHub handle Rimagination and a WeChat QR code. Click to view full size."></a>
</p>

<a id="star-history"></a>

## Star History

<details open>
<summary>View EasyGEE’s GitHub stars over time</summary>

<p align="center">
  <a href="https://www.star-history.com/?repos=Rimagination%2Feasygee&amp;type=date&amp;legend=top-left">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=Rimagination%2Feasygee&amp;type=date&amp;legend=top-left&amp;theme=dark">
      <img src="https://api.star-history.com/svg?repos=Rimagination%2Feasygee&amp;type=date&amp;legend=top-left&amp;theme=light" alt="EasyGEE · GitHub Star History" width="720">
    </picture>
  </a>
</p>

</details>

[Open the interactive Star History chart](https://www.star-history.com/?repos=Rimagination%2Feasygee&type=date&legend=top-left)
