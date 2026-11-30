# Ortho4XP fork – review and roadmap (2026-11-30)

Base: [shred86/Ortho4XP](https://github.com/shred86/Ortho4XP) master (150 commits ahead of
oscarpilote/Ortho4XP, which has been idle since March 2026). Dependencies there are already
modern (numpy 2.4, Pillow 12, shapely 2.1, pyproj 3.7) and all modules compile on Python 3.14.

## X-Plane context

- Latest stable: **X-Plane 12.4.4** (16 Nov 2026). No public 12.4.5 beta confirmed yet; 12.5 is
  reported (news sites, unconfirmed) as a flight-model update. No X-Plane 13 announced.
- XP12 DSFs must carry the Global Scenery rasters (elevation, bathymetry `sea_level`, eight
  season rasters, soundscape). Ortho4XP copies them from the Global Scenery DSF – still correct.
- Since 12.1, 3D water works under ortho meshes **if** the mesh is triangulated for it; XP11-style
  tiles only get 2D water. Worth revisiting `water_tech=XP12`.
- Known: Vulkan device loss with `water_tech=XP12` + `imprint_masks_to_dds=True` (upstream #260);
  12.4.4 also has an NVIDIA driver (≥ 610.60) device-loss bug.
- A new scenery tile engine was reportedly shown at FlightSimExpo 2026 (news sites, unconfirmed;
  said to stay DSF compatible); nothing official yet on ortho/water impact.

## Done – batch 1 (branch `fix/crash-and-data-loss-batch1`)

- A failed or interrupted DSF build now leaves the tile active with its previous DSF (it used to be
  moved to `.bak` up front, leaving no active DSF: the "could not rename DSF file" case).
- DSF build: missing SMED/NMED atoms and 7z failures no longer crash, 7z can't hang on an overwrite
  prompt, file handle closed on interrupt; a DSF built without Global Scenery rasters now warns.
- Worker threads survive task exceptions and report them as failures; shared counters locked; no
  shared mutable default argument.
- Download retries happen inside the worker (no re-queueing race with the "quit" sentinels);
  textures that fail all attempts are reported.
- Mesh post-processing skipped triangles with combined attributes 10/20/40/80/160 (checked the last
  digit instead of the value).
- `masks_custom_extent` crashed every mask (`custom_mask` → `custom_array`).
- USGS elevation URL built wrong for east longitudes (operator precedence).
- NaN nodata in float GeoTIFF DEMs is now treated as nodata.

## Next, ranked

### Security
1. Config files (`Ortho4XP.cfg`, tile `.cfg`) are applied with `exec`/`eval` – a shared tile config
   can run arbitrary code. Replace with `ast.literal_eval` + `setattr` (O4_Config_Utils, O4_GUI_Utils).
2. Provider `.lay` files `eval()` `fake_headers` / `in_GUI`; `Custom_URL` import path is CWD-relative.

### Data loss / wrong output
3. OSM: Overpass "runtime error" remarks are accepted as valid and **cached permanently**; failed
   `include_roads/sea/water` results are ignored → tiles without coastline/lakes (holes).
4. Airport download failure leaves `tile.dem = None` → Step 1 crash.
5. DEM failures silently become a zero-altitude raster (flat mesh); non-4326 DEMs (e.g. UTM
   EPSG:25833) are never reprojected because the EPSG code is parsed from the WKT by string split.
6. Large nodata areas in custom DEMs are set to 0 m (cliffs at data borders).
7. Coastline: tiles with only interior-sea rings come out inverted; `count == 1000` guard aborts
   skerry-dense coasts (Norwegian fjords).
8. Multipolygons with rings touching at a node are dropped entirely (missing lakes/rivers).
9. `zone_list` leaks between tiles and the per-tile zone filter mixes lat/lon → zones in wrong
   tile configs, builds aborting with "did not contain data".
10. Lifecycle tags (`disused:`, `abandoned:`) not filtered for airports.

### Robustness
11. Overpass: add `[timeout:][maxsize:]`, `out qt`, POST, server failover, safe Retry-After parsing.
12. Tk called from worker threads (progress bars, previews); exiting leaves build threads running.
13. HTTP pool (10) smaller than default 16 threads; no subprocess timeouts for nvcompress/gdal;
    `convert_texture` never reports failure; DSFTool return code read before `wait()`.
14. CLI ignores the tile config and exits 0 on crash; paths depend on the current directory.
15. Truncated WMTS capabilities file hangs startup; non-numeric `epsg_code` crashes startup.

### Features / X-Plane 12
16. Re-test `water_tech=XP12` on 12.4.4 and default `imprint_masks_to_dds` off with it.
17. Option to create symlinks for all built tiles (upstream #264), delete data for multiple tiles (#240).

### Engineering
18. No tests at all: start with a config loader + pure-geometry unit tests, a CI workflow
    (py_compile + pyflakes + pytest).
19. ~100 bare `except:`; move to `logging` and `threading.excepthook`.
20. Performance: vectorise per-triangle Python loops in Bathymetry, DSF and Mesh post-processing.
