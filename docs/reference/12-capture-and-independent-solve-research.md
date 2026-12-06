# Capture settings and an independent solve: research, 28 Nov 2026

> **Updated 4 Dec 2026:** §C's independent solve, with the lens held at the EXIF values, can't test the room's shape: holding that lens on the re-solve's own points reproduces its whole 1.7° disagreement, and with the lens refined both mappers agree with the re-solve to about 0.12° (measured; [report 17 §3](17-cameras-and-shell-research.md)). §A: on the builder's photos the exposure lock did not hold (exposure × ISO spans 10×, white balance automatic; measured; [report 19 §2](19-painting-removal-fills-light-research.md)). §A's "a smooth correction if seams remain" is confirmed: it is needed (a gain per channel leaves 9.9% mismatch, the smooth terms 2.8%; measured, 19 §2).

**What this follows.** On 28 Nov a review of the whole measured-room pipeline ([design §14](../design/2026-11-27-measured-room.md#14-the-review-of-28-nov)) raised three questions that needed outside evidence. One research agent took each:
- A: does locking exposure make phone photos consistent?
- B: which lens and which orientation suit small rooms?
- C: can pycolmap give a second camera solve that doesn't use MapAnything?

**How to read it.**
- Sources were read on 28 Nov 2026 unless another date is given.
- *Unverified* marks what the agent could not check. *My reading* marks the agent's own inference.
- The proposals for the shot list are proposals. On 28 Nov the builder chose to review the step-1 shot list themselves before it changes.

## Verdict

- **A.** The lock fixes shutter time and ISO, not white balance (on an iPhone) and not the phone's per-shot local tone mapping. Keep the lock, because it is one gesture and removes the big swings. Add a few cheap settings, and correct colour in the pipeline with a correction that can vary smoothly across each photo, not one gain per photo.
- **B.** MapAnything needs one image shape per pass. The upright 3:4 shape (392 × 518) is trained as much as the sideways 4:3 one, so all-upright photos need no code change and cover floor to ceiling, and whole doors, in one frame at 1×. Keep the 1× lens: the ultra-wide is warped by the phone to look straight, and the model was trained only on undistorted pinhole images.
- **C.** Yes, cheaply. `pycolmap==4.2.1` (on PyPI since 29 Sep 2026) has COLMAP's global solver (GLOMAP, merged in COLMAP 4.0.0) as `pycolmap.global_mapping`, and the incremental one as `pycolmap.incremental_mapping`. Both run from a database of our own keypoints and verified matches, and both can hold the focal length fixed. The agent ran both on a synthetic 60-image database on this laptop: about 33 s and 54 s.

## A. Does locking exposure make photos consistent?

### Findings

**What the lock fixes, and what still changes**
- **iPhone.** Touch and hold until AE/AF Lock shows; it locks focus and exposure ([Apple](https://support.apple.com/en-us/guide/iphone/iph3dc593597/14.0/ios/14.0)).
  - A developer measured brightness changing with the scene under the lock, in the stock Camera app too. Apple's engineer replied that this is "local tone mapping, which is still active even when your exposure is locked" ([Apple forums 780406](https://developer.apple.com/forums/thread/780406)).
  - By default the camera "may apply different tone maps to different pixels". Only third-party apps can switch to global tone mapping, which "disables all forms of still image fusion" ([AVFoundation](https://developer.apple.com/documentation/avfoundation/avcapturedevice/isglobaltonemappingenabled)).
  - With the default quality setting, the capture can "temporarily override… exposure duration and ISO if the scene is dark enough to require multi-image fusion" ([AVFoundation](https://developer.apple.com/documentation/avfoundation/avcapturedevice/setexposuremodecustom(duration:iso:completionhandler:))).
  - Smart HDR 4 adjusts "colour, contrast, and lighting for each subject" ([Apple newsroom](https://www.apple.com/uk/newsroom/2021/09/apple-introduces-iphone-13-and-iphone-13-mini/)). Photographic Styles "intelligently adjust specific colors in different parts of your photos" ([Apple](https://support.apple.com/en-is/guide/iphone/iph629d2cd37/ios)).
- **Pixel.** Tap, then Lock, locks focus and exposure ([Google](https://support.google.com/pixelcamera/answer/14106982)). HDR+ uses local tone curves per tile, chosen by "overall brightness, local texture, and amount of noise"; its Shadows control changes "the tone mapping, not the exposure" ([Google Research](https://research.google/blog/live-hdr-and-dual-exposure-controls-on-pixel-4-and-4a/)). Bracketing picks exposures from each scene's range ([Google Research](https://research.google/blog/hdr-with-bracketing-on-pixel-phones/)).
- **Samsung.** Touch and hold locks focus and exposure ([A24 manual](https://www.manualslib.com/manual/3399186/Samsung-A24.html?page=44)). Scene optimiser adjusts "exposure, contrast, white balance… based on what is detected" ([Samsung](https://www.samsung.com/us/support/answer/ANS10001353)).
- **Android in general:** exposure lock and white-balance lock are separate controls ([AOSP](https://source.android.com/devices/camera/camera3_3Amodes.html)).

**What can be turned off**
- **iPhone Smart HDR:** a setting only on iPhone 11, SE (2nd generation) and 12; none from the 13 on ([Apple](https://support.apple.com/guide/iphone/adjust-hdr-camera-settings-iph2cafe2ebc/ios)).
- **iPhone white balance:** "Lock White Balance" exists only for video (Settings › Camera › Record Video) ([Apple](https://support.apple.com/kn-in/guide/iphone/change-video-recording-settings-iphc1827d32f/17.0/ios/17.0)). There is no white-balance lock for photos.
- **Pixel:** turning Ultra HDR off removes only the HDR display layer; HDR+ stays on ([9to5Google](https://9to5google.com/2024/03/27/ultra-hdr-how-to-turn-off/)).
- **Samsung:** Scene optimiser can be switched off; Pro mode sets ISO, exposure and white balance by hand. An Auto HDR switch exists only in the Camera Assistant add-on ([Samsung community](https://community.samsung.com/in/conversations/CamCyclopedia/Camera-Assistant/r2_22441545)).

**What the files carry**
- **Apple's gain map** is an 8-bit, one-channel brightness map at a quarter of the resolution, applied as `hdr = sdr·(1+(headroom−1)·gainmap)` ([Apple](https://developer.apple.com/documentation/appkit/applying-apple-hdr-effect-to-your-photos)). ExifTool lists MakerNote fields such as HDRHeadroom, HDRGain, AEStable, AETarget, AEAverage and ColorTemperature, without their meaning ([ExifTool](https://exiftool.org/TagNames/Apple.html)).
- **Android's Ultra HDR gain map** is a per-pixel ratio to a "target HDR rendition", stored in log form and capped ([Android](https://developer.android.com/media/platform/hdr-image-format)).
- **A gain map is not an inverse of the tone mapping** (*my reading* of both specs). It only brightens, covers brightness and not colour, is low resolution, is capped at a few stops, and aims at a display version the maker chose.
- **ProRAW** (Pro models only, about 25 MB a photo at 12 MP and 75 MB at 48 MP, [Apple](https://support.apple.com/en-gb/119916)) stores the local tone map separately, and a decoder can leave it out ([WWDC21](https://developer.apple.com/videos/play/wwdc2021/10160/)). It still contains fusion, and Apple doesn't promise that pixel values scale with exposure ([Apple forums 825883](https://developer.apple.com/forums/thread/825883)).
- **EXIF ExposureTime and ISO** give only a global exposure estimate.

**What photogrammetry vendors do**
- **Metashape's manual:** lowest ISO; RAW converted losslessly is preferred; "Calibrate colors" evens brightness and white balance when the light changed ([Agisoft](https://www.agisoft.com/pdf/metashape_2_0_en.pdf)).
- **RealityScan mobile** locks exposure, focus and white balance in its own camera ([Epic](https://dev.epicgames.com/documentation/realityscan-mobile/camera-controls)).
- **Pix4D** wants settings "automatic and remain consistent" ([Pix4D](https://support.pix4d.com/hc/best-practices-for-image-acquisition-and-photogrammetry)), and in April 2025 had no plan to add exposure or white-balance lock to PIX4Dcatch ([Pix4D community](https://community.pix4d.com/t/pix4catch-manual-exposure-white-balance/33145)).
- **Open Camera** (Android, free, GPL) has exposure lock, white-balance lock and DNG ([Open Camera](https://opencamera.org.uk/help.html)). **Halide** (iPhone, paid) has a mode with "zero computational photography" ([9to5Mac](https://9to5mac.com/2024/08/14/halide-embraces-photo-purists-with-new-anti-ai-processing-mode/)).
- **Overall:** the vendors that control capture lock exposure and white balance in their own app. None relies on the stock app's lock.

**What software can correct**
- **One correction per photo:** OpenCV's GainCompensator (one gain) and ChannelsCompensator (one gain per colour) ([OpenCV](https://raw.githubusercontent.com/opencv/opencv/4.x/modules/stitching/include/opencv2/stitching/detail/exposure_compensate.hpp)); Urban Radiance Fields (one affine colour transform per image, [arXiv 2111.14643](https://arxiv.org/pdf/2111.14643)); Metashape's Calibrate colors.
- **Varying across the photo:** OpenCV's BlocksGainCompensator (a gain per 32 × 32 block, smoothed); a per-image bilateral grid of local affine colour transforms (Wang et al., SIGGRAPH 2024, [arXiv 2406.00448](https://arxiv.org/html/2406.00448v2)), built for local tone mapping. Its code, bilarf's `lib_bilagrid.py`, is Apache 2.0 ([GitHub](https://github.com/yuehaowang/bilarf)). Using it on mesh textures is *my reading*; the paper doesn't cover meshes.
- **mvs-texturing's seam levelling** targets "color discontinuities due to exposure and illumination differences". Its default build is BSD-3; its research build turns on a patented graph cut, so it is never built with `-DRESEARCH=ON`.

### Proposals

For the shot list (on 28 Nov the builder chose to review these before the list changes):
- "Point at a plain wall, not a window or a lamp, to lock. iPhone: press and hold until AE/AF LOCK shows. Pixel: tap, then tap Lock. Samsung: press and hold. Don't touch the screen again; if you do, lock again on the same wall."
- "iPhone: set Photographic Style to Standard. Samsung: turn Scene optimiser off."
- "Keep the lights the same until you finish. Try not to let a bright window or lamp fill most of a frame."
- Don't ask for a white-balance lock: the iPhone's camera can't do it for photos. Keep third-party apps and RAW out of the default steps.

For the pipeline:
1. Read every photo into linear values in one colour space. Ignore gain maps for texturing.
2. Flag a photo whose exposure time × ISO is far from the rest: the lock was lost. *(Written into the step-1 plan, Task 3.)*
3. At stage 5: one gain per colour channel per photo, solved over surface points seen in two or more photos, with the average gain fixed at 1 (numpy, BSD).
4. If seams remain, a smooth per-photo correction (a low-resolution bilateral grid), held smooth so it doesn't absorb real shading.
5. Measure the seams after each step. One extra set of the builder's room taken without the lock would show how much the lock matters; that is not known.

### Unverified
- Whether the stock iPhone Camera's lock holds shutter and ISO in a dim room (the documented override applies to third-party apps).
- Whether Pixel's and Samsung's locks also hold white balance, or stop bracketing.
- How mvs-texturing's seam levelling works in detail.
- What Apple's AE and ColorTemperature MakerNote values mean; that iPhone photos are saved in Display P3.
- That a gain map is not an inverse of the tone mapping (*my reading*; neither spec says it).

## B. Which lens, and which way up?

### Findings

**MapAnything and the image's shape** (read at commit `3d10cf7a`, 7 Aug 2026)
- **One shape per pass is a hard rule.** In `mapanything/models/mapanything/model.py`, `_encode_n_views` joins all images with `torch.cat` and "Assumes all the input views have the same image shape". `forward()` takes the shape from the first view. `memory_efficient_inference` only splits the dense head into batches.
- **The loader picks the shape from the average.** In `mapanything/utils/image.py`, `load_images` and `preprocess_inputs` average the images' aspect ratios, and `find_closest_aspect_ratio` picks one entry of `RESOLUTION_MAPPINGS[518]`: for example (518, 392) for 4:3 and (392, 518) for 3:4. `crop_resize_if_necessary` (`utils/cropping.py`) then crops every image to it, centred on the principal point, adjusting given intrinsics. Modes: `fixed_mapping`, `longest_side`, `square`, `fixed_size`. Patch size 14.
  - An upright photo in a sideways set keeps only 57% of its height.
  - **A 50/50 mix averages about 1.04 and picks 518 × 518**, so every photo loses a quarter of its long side.
- **Trained shapes.** Training samples one aspect ratio per batch from a list that includes the upright shapes (`configs/dataset/resolution_options/default.yaml`, `518_many_ar`). There is no rotation in the augmentation (`base_dataset.py`), and the data scripts turn sideways images upright on purpose (`rotate_to_portrait: True` in `configs/conversion/ase.yaml`).
- The maintainer: performance "degrades when the inputs deviate from" the trained shapes ([#8](https://github.com/facebookresearch/map-anything/issues/8)), "degrades significantly on resolutions it is not trained on" ([#38](https://github.com/facebookresearch/map-anything/issues/38)); the model "does not handle lens distortion" and was trained "only on pinhole data" ([#68](https://github.com/facebookresearch/map-anything/issues/68), [#22](https://github.com/facebookresearch/map-anything/issues/22)).
- **Ways to mix shapes, if ever needed:** rotate upright photos 90° and their intrinsics (one pass, but sideways content the model never saw; for VGGT one user found it worse than a square crop, [vggt#32](https://github.com/facebookresearch/vggt/issues/32)); pad (the loader can't, and padded borders were never trained); a separate pass per shape, joined through pycolmap's bundle adjustment and a second pass given those poses (the most code, but sound); or crop all square (throws away the upright photos' extra height).

**The ultra-wide against 1×**
- Field of view, 4:3, long side × short side (35 mm equivalents, diagonal convention): 26 mm is 67.3° × 53.1°; 24 mm (Pro models) 71.6° × 56.8°; 13 mm (0.5×) 106° × 90°. The ultra-wide covers about 2.4 times the solid angle, so about 40% as many photos for the same overlap, with half the detail at the centre for the same pixel count.
- Phone specs: [iPhone 17](https://www.apple.com/iphone-17/specs/) main 26 mm; [iPhone 18 Pro](https://www.apple.com/iphone-18-pro/specs/) main 24 mm; both a 13 mm ultra-wide with "Lens correction". Pixel 10 Pro: ultra-wide 123°, main 82° ([Google Fi](https://fi.google.com/about/phones/pixel-10-pro-specs)).
- **The phone warps ultra-wide photos to look straight.** Apple's geometric distortion correction "lessens the fisheye effect … at the cost of losing a small amount of the horizontal field of view" and upscales the result; it is on by default ([AVFoundation](https://developer.apple.com/documentation/avfoundation/avcapturedevice/isgeometricdistortioncorrectionsupported)). Content-aware correction "is content specific and varies from photo to photo" ([AVFoundation](https://developer.apple.com/documentation/avfoundation/avcapturephotooutput/iscontentawaredistortioncorrectionenabled)). Calibration data "is currently only supported when GDC is off" ([Apple forums 741815](https://developer.apple.com/forums/thread/741815)).
- **EXIF:** an iPhone 16 Pro records its ultra-wide as 14 mm against Apple's stated 13 mm, and its main as 24 mm ([TidBITS](https://tidbits.com/2025/09/25/tracking-my-iphone-camera-usage-with-a-deep-dive-into-exif-data/)). The step-1 plan's "different lens" flag (more than 5% from the set's usual focal length) catches either.
- **Guides disagree.** Against: Metashape ("Avoid ultra-wide angle and fisheye lenses", 20–80 mm) and [PlayCanvas](https://developer.playcanvas.com/user-manual/gaussian-splatting/creating/taking-photos/) (35–85 mm). For: [Polycam](https://poly.cam/photogrammetry) ("make sure you're using your wide-angle lens (0.5x)") and [Pix4D](https://support.pix4d.com/hc/en-us/articles/202557419) (fisheye indoors). [Fisheye3R](https://arxiv.org/html/2603.28896v1) reports that MapAnything, VGGT and π³ "generally fail on fisheye images"; it tests true fisheye, not the phone's corrected ultra-wide.

**Which way up covers a wall** (camera 1.5 m up, 2 m from the wall: 61° needed for a 2.4 m ceiling, 68° for 2.7 m)
- **1× upright (67° tall):** floor to ceiling for 2.4 m from 1.8 m away, for 2.7 m from 2.05 m; a whole 2.03 m door from 1.45 m.
- **1× sideways (53° tall):** one row only from about 2.4 m (2.4 m ceiling) or 2.7 m (2.7 m ceiling); otherwise two rows.
- **0.5× sideways (90°):** from 1.35 m.

| At 2 m, 70% overlap | Width per photo | 4 m wall | 3 m wall | Walls of a 3 × 4 m room |
| --- | --- | --- | --- | --- |
| 1× upright | 2.0 m | 5 | 3 | 16 (10–12 from 2.5 m back) |
| 1× sideways, 2 rows | 2.66 m | 6 | 4 | 20 |
| 0.5× sideways | 5.3 m | 2–3 | 2–3 | 8–12 |

Polycam asks for 70% overlap ([Polycam](https://learn.poly.cam/hc/en-us/articles/43933482446996)); PlayCanvas 70–80%.

**Photos of the floor**
- [Polycam](https://poly.cam/photogrammetry): back against a wall, aim at the ceiling, then down at the floor, step sideways; its [walkthrough](https://poly.cam/blog/high-resolution-interior-photogrammetry-full-walkthrough-polycam-tutorial) aims "slightly down at the ground" and shoots corners forward and at 45°.
- [Pix4D's indoor test](https://pix4d.com/indoor-mapping-game-plan/): back to the wall, shooting across the room, gave the most matches and a 0.27 px reprojection error; standing in the centre and turning was "unsatisfactory".
- PlayCanvas: "Capture ceiling and floor connections" and vary the height. Polycam: plain surfaces need something textured in the same frame.

### Proposals

For the shot list (for the builder to review):
- Every photo at 1×, upright. Keep the 0.5× out; test it later against the held-back photos.
- **Walls (16):** back to the opposite wall, aimed slightly down so the floor line is just inside the bottom and the ceiling line inside the top; step sideways 0.6–0.8 m between photos.
- **Floor (8, new):** from each corner, about 40° down toward the opposite corner (4); one at each door's threshold and one on each side of the bed (4). Never straight down at bare floor; keep a skirting board or a furniture leg in the frame.
- **Doors (6):** whole, threshold included, from at least 1.5 m. **Corners:** 8 (2 per corner, about 20° apart). **Ceiling (4):** each with the top of a wall. **Bed (4), the rest (about 14).** About 60 in all.
- Not from the middle of the room turning on the spot.

For the code, whichever orientation is chosen:
- Refuse a set with mixed shapes before MapAnything sees it. *(Written into the step-1 plan, Task 4.)*
- If the photos are upright, pass the upright shape explicitly (`fixed_size`, 392 × 518 as width × height; check the order in the source on build day) rather than letting the average choose, and give the intrinsics for the upright image.
- Write down the focal-length convention (diagonal: f_px = f35 × diagonal ÷ 43.27; the width convention differs by about 4%) and let bundle adjustment refine it.

### Unverified
- How much MapAnything degrades on photos rotated 90°, or padded.
- How well the corrected ultra-wide fits a pinhole or `SIMPLE_RADIAL` model, and whether its EXIF 35 mm value matches its corrected field of view.
- Whether the Lens Correction setting changes the rear ultra-wide.
- Apple's 35 mm convention (diagonal or width); the field-of-view range in MapAnything's training data.
- That non-experts naturally hold phones upright; whether COLMAP applies EXIF orientation (moot for the plan, whose prepared photos carry no EXIF).
- The ultra-wide photo counts, which are arithmetic only.

## C. A second, independent camera solve

Source: COLMAP at tag `4.2.1` (commit `bd1fcf6`, [GitHub](https://github.com/colmap/colmap/tree/4.2.1)), and a scratch install of the wheel on this laptop.

### Findings

**The release.** PyPI lists 15 wheels for 4.2.1, all uploaded 29 Sep 2026: CPython 3.10–3.14 on `win_amd64`, `manylinux_2_28_x86_64` and `macosx_14_0_arm64` ([PyPI](https://pypi.org/pypi/pycolmap/4.2.1/json)). The Windows wheel for 3.14 installed and imported. 4.2.1 fixes a global-mapper bundle-adjustment regression from 4.2.0 (`CHANGELOG.rst`), and a `4.3.0.dev0` pre-release exists, so the pin stays at 4.2.1.

**Global structure from motion.** CHANGELOG 4.0.0 (14 Mar 2026): "Integrated GLOMAP global SfM pipeline into COLMAP". In `src/pycolmap/pipeline/sfm.cc`:
- `global_mapping(database_path, image_path, output_path, options=GlobalPipelineOptions())` returns `dict[int, Reconstruction]`.
- `GlobalPipelineOptions` (`src/pycolmap/sfm/global_mapper.cc`) includes `min_num_matches`, `image_names`, `num_threads`, `random_seed`, `decompose_relative_pose`, `multiple_models` (True by default since 4.2.0, so it can return several models), `min_model_size` and `mapper`.
- `GlobalMapperOptions` (the `mapper` field) includes `rotation_averaging`, `global_positioning`, `bundle_adjustment`, `retriangulation`, `ba_num_iterations`, the `skip_*` stage switches and `max_angular_reproj_error_deg`.

**Incremental structure from motion.** `incremental_mapping(database_path, image_path, output_path, options=IncrementalPipelineOptions(), input_path="", …)`. Its intrinsics switches are `ba_refine_focal_length` (True by default), `ba_refine_principal_point` (False), `ba_refine_extra_params` (True) and `constant_cameras`.

**Our own database, fixed intrinsics, rigs**
- Both mappers read the cameras, images, keypoints and two-view geometries from the database; no COLMAP feature extraction is needed. The upstream tests (`src/pycolmap/pipeline/sfm_test.py`) run them on a `synthesize_dataset` database with an empty images folder. `image_path` must be an existing folder; it is used only for point colours.
- **Fixing the intrinsics:** for the global mapper, `options.mapper.bundle_adjustment.refine_focal_length`, `.refine_principal_point` and `.refine_extra_params` set to False; for the incremental one, the `ba_refine_*` switches.
- **The camera must carry `has_prior_focal_length = True` before `verify_matches`.** That sends verification down the calibrated (essential-matrix) path (`two_view_geometry.cc`, around line 679). The global mapper "depends on good focal length priors" (`doc/cli.rst`) and warns when fewer than half the cameras have one. The upstream test, whose camera has no prior, runs `calibrate_view_graph`, which edits the database in place.
- **No pose priors in the database**, or the solve is no longer independent: the global mapper reads them, and the incremental mapper uses them when `use_prior_position` is set.
- **Rigs:** COLMAP makes a separate rig per camera, so one shared camera means one rig with one frame per image. `synthesize_dataset(num_rigs=1, num_cameras_per_rig=1, num_frames_per_rig=60)` writes exactly that.

**Runtime and weaknesses**
- No published CPU benchmark at about 60 images was found. The GLOMAP paper ([arXiv 2407.20219](https://arxiv.org/abs/2407.20219)) on ETH3D: "office" (26 images, indoor) 1.3 s against 19.1 s for incremental COLMAP; the paper's hardware is not stated in the text read.
- **The agent's own run** (this laptop, 6 cores, the CPU wheel): 60 synthetic images of 1600 × 1200, 3,000 tracked plus 1,000 untracked keypoints each, 531 of 1,770 pairs matched, 20% wrong matches, 0.5 px noise.

  | Step | Time |
  | --- | --- |
  | `verify_matches` | 7.2 s |
  | `global_mapping`, intrinsics refined | 36.5 s |
  | `global_mapping`, intrinsics fixed | 32.6 s |
  | `incremental_mapping`, intrinsics fixed | 53.8 s |

  All 60 images registered, with centre errors of 0.0004 on a camera spread of about 10 units and a median rotation error of 0.005°. The scene is easy, so these figures are a rough guide to time only, and say nothing about accuracy in a room.
- **Known weaknesses.** The paper: "The major cause is a failure of rotation averaging, e.g., due to symmetric structures", plus wrong or missing two-view geometries. COLMAP's FAQ: the global mapper "may be less robust to outliers in the matching"; the incremental mapper is "the most robust". Neither source discusses plain walls.

**Comparing two pose sets** (`src/pycolmap/estimators/alignment.cc`)
- `align_reconstructions_via_proj_centers(src, tgt, max_proj_center_error)` returns a `Sim3d` or `None`; there are also `…via_reprojections` and `…via_points`.
- `compare_reconstructions(reconstruction1, reconstruction2, alignment_error="reprojection"|"proj_center", min_inlier_observations=0.3, max_reproj_error=8.0, max_proj_center_error=0.1)` returns the Sim3d and per-image rotation and centre errors. The centre threshold is in the second reconstruction's units.
- Plain Umeyama: `estimate_sim3d` and `estimate_sim3d_robust` (`similarity_transform.cc`).
- The usual measures: absolute trajectory error (the RMS of the aligned centre errors), per-image rotation error, and the relative rotation and translation-direction errors between pairs, which need no scale.

### What the step-1 plan does with it

An `independent_solve` in Task 7: the global mapper on a copy of the re-solve's database, with the intrinsics fixed and no pose priors, compared with the re-solve after a turn, a shift and a scale, using the plan's own `align_cameras` and `pose_errors`. Reported in experiment 1, not judged, because the global mapper is the less robust to wrong but consistent matches. The plan's database also gains the focal-length prior, which the calibrated verification needs anyway.

### Unverified
- Runtime on Modal's CPUs and on real room photos.
- How either mapper copes with plain walls, repeated cabinets or tiles, and the corner photos taken from one spot (pairs with almost no baseline). *My reading:* the global mapper is more exposed to wrong but consistent pairs.
- That the `pycolmap-cuda12` wheel contains SiftGPU (inferred from the build files).
- Which SuiteSparse modules the wheels bundle; some are LGPL or GPL. Check before shipping.
- The GLOMAP paper's hardware, and whether its timings include feature work.

## Licences

- MapAnything code and the `map-anything-apache` weights: Apache 2.0. LightGlue: Apache 2.0. OpenCV: Apache 2.0. bilarf: Apache 2.0. numpy: BSD. All allow commercial use.
- COLMAP and pycolmap: BSD-3-Clause, "independent of its dependencies" (`COPYING.txt`). GLOMAP: BSD-3-Clause, archived and "fully migrated to COLMAP". The CPU wheels are built with `-DLSD_ENABLED=OFF` (LSD is AGPL) and without OpenGL or CUDA, so without SiftGPU (non-commercial). Bundled SuiteSparse modules: unverified, above.
- mvs-texturing: BSD-3 in its default build only; its patent note is still to be checked before stage 5.
- Open Camera is GPL and Halide is a paid app: neither would be part of the product.
- Fisheye3R states no licence for its code; no code from it is recommended.
