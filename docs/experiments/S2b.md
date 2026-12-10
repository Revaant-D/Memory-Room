> Copied from the experiment's results folder (`~/MemoryRoom/experiments/S2b/`, kept outside git because its pictures show the room) on 10 Dec 2026. Picture and log paths below refer to that folder.

# S2b description-guided fitting

**Final verdict: inconclusive.** The held-out silhouette check could not be calibrated. The baseline itself scored 0.4001 mean IoU against the required 0.8. Measured symmetric Chamfer was 1.22 mm for the raw desk and both gated outputs.

S2/rough-fit-comparison.jpg shows four matched views of the raw desk and the category and description proposals that passed geometry, before silhouette acceptance. This is a rough visual comparison. A working check needs independent, verified visible-desk masks, explicit masks for foreground occluders, poses checked on desk landmarks, and a reference reconstruction covering the leg frame and apron. Validate the reference on the frozen views before using the check to rank fits.

Use the 8B model's November desk majority, per the lead's instruction before scoring. Fit a plane only for a described flat top. Frame members require reported frame presence. Supports require reported leg presence, a known section and a supported profile. Fit square prisms or round cylinders, with linearly changing width for a tapered profile. Limit proposed legs to the reported count, in descending measured point support. Leave ambiguous or curved regions measured. The training points, mesh, noise rule, projection limits, silhouette gates and metrics are identical to S2. Compare with the S2 category-only result before accepting a replacement.

## Training-only reconstruction results

Measured on 330,177 desk points. Patch RMS was 0.65 mm. 3 of 9 part candidates passed geometry. 0 passed every acceptance check.

| Variant | Chamfer mm | Point → mesh P90 mm | Top RMS mm | IoU mean | IoU min | Inferred area |
|---|---:|---:|---:|---:|---:|---:|
| none | 1.22 | 3.00 | 4.57 | 0.359 | 0.034 | 51.51% |
| description | 1.22 | 3.00 | 4.57 | 0.359 | 0.034 | 51.51% |

The top had 65.95% inliers and 0.59 mm inlier RMS.

Against category-only fitting, the 8B description changed symmetric Chamfer by +0.000 mm and mean held-out IoU by +0.0000. Category-only accepted 0/11 candidates. See 8b/scores.json for per-part decisions and 8b/training-description-four-views.jpg for labels. This comparison reused the S2 stereo data and S1 votes. Additional cloud charges were zero.

## Calibration with projected desk boxes

Measured on all 26 frozen views, SAM 2.1 prompted by the training desk's projected bounding box gave baseline mean IoU 0.4001 (minimum 0.0909, maximum 0.5865). No view reached 0.8. See S2/projected/ious.json, overlays.jpg and wide-audit.jpg. In the wide audit the observed desk has a rectangular left leg frame and a broad front apron. The reconstruction omits most of both, and projects surfaces behind the laptop and across other foreground objects. The SAM mask captures the leg and apron and excludes foreground objects. These are differences in geometry and visibility as well as segmentation. The baseline calibration required by the lead failed. The silhouette result cannot distinguish the merits of the two fit priors. The original candidate acceptance counts are diagnostic only.
