# Native raster and point retrieval, one public test window

On 16 December 2026 we compared delivery paths on the same Earth Engine image.
The test used the Earth Engine Python SDK 1.7.33. The figures describe a single
run with a water product. They do not predict performance on continuous
reflectance bands, over other networks or in other regions.

## Measurements

| Output | Pixel or table response body in bytes | End-to-end seconds |
| --- | ---: | ---: |
| All seven bands and packed validity, array | 2,097,344 | 5.42 |
| All seven bands and packed validity, ZIP | 273,271 | 7.61 |
| Two bands and packed validity, array | 786,560 | 4.03 |
| Same two bands and packed validity, ZIP | 67,988 | — |
| Two values at 400 sites, gzip JSON response | 1,905 | 6.21 |

The ZIP rows count the archive body. For the two-band request, obtaining the
temporary download address added a 124-byte response. Those two bodies together
were 68,112 bytes, 91.3% below the two-band array body. The seven-band address
response length was unavailable. We excluded request bodies, HTTP headers,
authentication and metadata traffic. The table response was measured on a
repeat query because the first HTTP counter could not read chunked gzip bytes.
The first table run supplied the end-to-end time. The decoded table response
was 66,101 bytes and the final CSV was 18,480 bytes.

Times include metadata lookup, output writing and verification after SDK
initialization. We did not time the full two-band ZIP workflow. No EECU
comparison was available. Fewer transferred bytes did not guarantee a shorter
wait. We did not train a model or benchmark GeeZip.

## Reproduction

- Use [JRC Global Surface Water v1.4](https://developers.google.com/earth-engine/datasets/catalog/JRC_GSW1_4_GlobalSurfaceWater),
  asset `JRC/GSW1_4/GlobalSurfaceWater`, revision `2025-06-05T20:36:52.798175Z`.
- Use the native 512 × 512 window near Kunming. WGS84 bounds in west, south,
  east, north order are `[102.62111260654703,24.871116282246724,102.75909383418778,25.009097509887482]`.
- Use `easygee_download` with action `direct`. Supply the image ID, bounds and
  all seven bands in catalog order or just `["occurrence","max_extent"]`.
  Test `transport=array` and `transport=zip` in separate empty export roots.
  Normal repeated requests reuse verified results. Validate the preview before
  applying. These operations consume project resources.
- For `points` use a 20 × 20 regular sample of the same window. On each axis,
  index the pixels from zero at the upper left. For each index `i` in 0–19,
  take the center of pixel `floor((i + 0.5) × 512 / 20)`. Use the source affine
  transform to convert centers to longitude and latitude. Check the CSV against
  the two-band raster in row-major order.
- Count binary response bodies before HTTP decoding. Measure a whole run
  separately from SDK request latency. Do not save authorization headers,
  temporary URLs or project identifiers in the comparison record.

The seven-band comparison matched all **928,703 valid scalar values**, all
validity flags and the native grid. The two-band comparison matched 111,942
valid occurrence values and 262,144 valid maximum-extent values, with identical
validity flags. All 800 point fields matched their reference pixels, including
227 masked occurrence fields. Validity means mask greater than zero. Fractional
opacity and the binary layout of source files are outside this comparison.

## Data credit

Source: EC JRC/Google, Copernicus Programme.
Pekel, J.-F., Cottam, A., Gorelick, N. & Belward, A. S. (2016).
[High-resolution mapping of global surface water and its long-term changes](https://doi.org/10.1038/nature20584).
*Nature*, 540, 418–422.
