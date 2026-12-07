# Lane P: the next tasks (lane A may reorder this file; the top unchecked item is next)

Details are in `lane-P.md` and `reviews/external-1.md` H1. Work through them in order without stopping between items.

- [x] Session start in this folder: one "session start" commit (proves git works).
- [x] A5a: the slim Modal image, mounting the stored room features and weights (never re-extract).
- [x] A5b: `place_memory` (the H1 recipe; inlier floor about 120), `modal deploy`. Tests pass locally (mocked) and for real on Modal.
- [x] **From A (7 Dec, A4), first:** merge `shell-and-things`. Use `roompack.frame.resolve_to_package(c2w, package_id)` (exists now; the real id is `builder-room-2026-11-29`). Return `picture_b64`: the placed picture undistorted and cropped with the solved lens, `roompack.memory.undistort_crop(pic, f_px, k1, max_side=2048)`, with the placement's `vfov_deg`/`aspect` taken from its info (CONTRACT, "The picture"). `no_room_cache` is in CONTRACT. Then write READY TO MERGE.
- [x] Acceptance on the 5 held-back photos (self-consistency) and the other-room photo; logs in `~/MemoryRoom/sprint/eval/`. Write READY TO MERGE.
- [x] **From A (7 Dec, 08:11):** run the job on the 3 EXIF-stripped copies in `~/MemoryRoom/sprint/try-these/` (sha256: held-010718 `2e60bc85…`, held-010825 `44272db6…`, held-010630-not-placeable `a7f70744…`). Results that carry `picture_b64` hold a photo of the room, so they go to `~/MemoryRoom/sprint/results/<package_id>/<sha256>.json` (outside git) until Tuesday's review. The committed `demo/results/` keeps only picture-free results. Lane A copies the reviewed ones in on Tuesday.
- [x] The demo results in `demo/results/` from real runs (the try-these photos; the builder's new photos once they are in).
- [x] With B: the first real run started from Django (`AI_BACKEND=modal`).
- [ ] A7: `docs/evaluation.md` from real runs (with the builder's new photos).
