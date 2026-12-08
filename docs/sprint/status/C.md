# Lane C status (the 3D viewer)

Append-only. Newest entry at the bottom. Shape: see README §4. Only lane C writes here.


## 2026-12-07 07:41 -06:00 · Session start · DONE
- What: Session start on sprint/c-viewer. Integration branch was current.
- Commit: this status entry. Tests: git write check.
- How to see it: git log -1 -- docs/sprint/status/C.md
- Calls I made: none.
- REQUEST to A: none.
- Next: C1.

 
## 2026-12-07 07:45 -06:00 · C1 · DONE
- What: Package and split manifest/base URL loading, overview, walk and zoom, level label and shared import map. READY TO MERGE.
- Commit: a0ba01b. Tests: node --test "static/roomviewer/tests/*.test.mjs" → 3 passed. Headless Chrome verified both URL forms, the rendered canvas, Walk, zoom input and the M shortcut.
- How to see it: http://127.0.0.1:8801/static/roomviewer/dev.html?pkg=/demo/sample-package/
- Calls I made: Lane A’s sample packages landed before browser verification and were used directly. Walk zoom changes field of view and overview zoom changes orbit distance.
- REQUEST to A: none.
- REQUEST to B: Use static/roomviewer/importmap.json verbatim before loading roomviewer.js.
- Next: C2.

## 2026-12-07 07:50 -06:00 · C2 · DONE
- What: Placed and approximate markers, photo step-in with room edges and a locked pose, hold to see the room, opacity, Esc, clip navigation, and the unplaced list.
- Commit: 1171aff. Tests: node --test "static/roomviewer/tests/*.test.mjs" → 9 passed including T1–T6. Chrome verified the photo loaded, resize, keyboard hold, Esc, unplaced list and clip navigation. Inspected the step-in screenshot.
- How to see it: http://127.0.0.1:8801/static/roomviewer/dev.html?pkg=/demo/sample-package/ → select a photo marker.
- Calls I made: Projected DOM markers expose thumbnail cards. Bottom and vertical wall edges render on a canvas above the photo. Reduced motion uses an immediate pose change and a photo fade.
- REQUEST to A: none.
- Next: C3.

## 2026-12-07 07:54 -06:00 · C3 · DONE
- What: Version switching preserves aligned viewpoints. Split comparison follows the frame rule. Guessed surfaces carry a legend, and stand-in boxes are dashed and labelled.
- Commit: 9698c10. Tests: node --test "static/roomviewer/tests/*.test.mjs" → 10 passed. Chrome verified both labels, aligned and unrelated versions, stacked compare on mobile, and preserved walk mode on an aligned switch.
- How to see it: http://127.0.0.1:8801/static/roomviewer/dev.html?pkg=/demo/sample-package/ → Compare or Switch version.
- Calls I made: Comparison shares one WebGL renderer, with stacked panes on narrow screens. The picker accepts an explicit catalog or the owner-checked versions API.
- REQUEST to A: C5 in PLAN names tests/e2e/ and requirements-dev.txt with Playwright. AGENTS.md limits this lane to static/roomviewer/ and status and requires a request for new dependencies. Please authorize those C5 paths and the Playwright dev dependency or take the final placement there.
- REQUEST to B: Pass versionsUrl from the Django api_versions route to mountRoomViewer. It reads ready versions from the API. onVersionChange({roomJsonUrl, packageBaseUrl, room}) can sync surrounding version-specific controls when the viewer switches.
- Next: C4.

## 2026-12-07 07:58 -06:00 · C4 · DONE
- What: Skippable fly-in, two-second photo preview, return to overview, truthful caption, capture camera dots, idle rendering and WebGL fallback. READY TO MERGE.
- Commit: 20ed309. Tests: node --test "static/roomviewer/tests/*.test.mjs" → 11 passed. Chrome verified full intro, two-second dwell, reduced motion, keyboard skip, no idle draws, WebGL fallback and an actual photo from the real package.
- How to see it: http://127.0.0.1:8801/static/roomviewer/dev.html?pkg=/demo/sample-package/. Documentation screenshots in ~/MemoryRoom/sprint/viewer/ (outside git).
- Calls I made: The synthetic room has a made-up caption. Intro previews preserve focus and do not trigger the app callback for user-opened memories. The real room and photo screenshots stay outside git. Chrome used SwiftShader for browser verification.
- REQUEST to A: none.
- Next: C5.

## 2026-12-07 08:02 -06:00 · C5 · BLOCKED
- What: Drafted the Playwright grader journey. On isolated Django with the real room package the login, GLB render, existing photo and edge overlay passed. The full run stopped at fixture selection with no try-these file matching a stored placed result for builder-room-2026-11-29. B4 and B's versionsUrl wiring are on sprint/b-app.
- Commit: this status entry. Tests: Playwright existing room journey passed in installed Chrome; full upload replay could not run. Django 88 passed and viewer 11 passed.
- How to see it: %TEMP%/memory-room-c5-browser.py (draft); screenshots in ~/MemoryRoom/sprint/e2e/. The viewer remains available on port 8801.
- Calls I made: Tested against an isolated SQLite and media directory, with Playwright 1.65.3 installed outside the repository. The upload test selects a real successful replay by matching the uploaded file's SHA-256. No replay result was created.
- REQUEST to A: Confirm C5 ownership of tests/e2e/ and requirements-dev.txt and the Playwright dev dependency. Merge B4 and supply at least one demo/try-these photo whose SHA-256 matches a stored real result with status placed for builder-room-2026-11-29.
- Next: Put the draft in tests/e2e/, add Playwright to requirements-dev.txt and run the full logged-in upload and step-in end to end when the dependencies land.

## 2026-12-07 08:03 -06:00 · C2 follow-up · DONE
- What: Clarified the step-in caption after A4 measured a ceiling-edge difference in one held-back photo. The caption distinguishes the pose alignment from approximate reconstructed edges.
- Commit: 25f9730. Tests: node --test "static/roomviewer/tests/*.test.mjs" → 11 passed. Chrome opened a placed photo in both the sample and real packages and verified the updated caption.
- How to see it: ~/MemoryRoom/sprint/viewer/step-in.png and real-step-in.png (outside git).
- Calls I made: Kept the pose alignment wording and labelled the reconstructed edges in the same panel.
- REQUEST to A: C5 ownership and the matching real placed replay fixture are still pending as recorded above.
- Next: C5 remains blocked.

## 2026-12-07 08:31 -06:00 · Borrowed shape note · DONE
- What: The note about the 18 Nov version borrowing the 29 Nov shape appears directly under its level label, including in comparison.
- Commit: bf07ed3. Tests: Viewer 11 passed. Chrome verified the note in the real 18 Nov package and its absence from the 29 Nov package.
- How to see it: http://127.0.0.1:8801/static/roomviewer/dev.html?pkg=/packages/builder-room-2026-11-18/
- Calls I made: Display the package note verbatim when it marks the shape as assumed unchanged.
- REQUEST to A: none.
- Next: Overlapping markers, then C5.

## 2026-12-07 08:32 -06:00 · Overlapping markers · DONE
- What: The Memories toolbar list makes every placed photo and frame clickable independently of its projected marker. Unplaced memories and videos have their own section.
- Commit: 088c361. Tests: Viewer 11 passed. Chrome verified all 23 step-in memories in the real 29 Nov package were in the list, clicked a row, and restored the list and focus on Escape.
- How to see it: http://127.0.0.1:8801/static/roomviewer/dev.html?pkg=/packages/builder-room-2026-11-29/ → Memories.
- Calls I made: Kept the spatial markers and used one scrollable panel for accessible open actions and unplaced memories.
- REQUEST to A: none.
- Next: C5 browser test.

## 2026-12-07 08:38 -06:00 · C5 · DONE
- What: The Chrome browser test logs in, opens the real room, steps into an existing photo from Memories, submits held-010718 through the demo tile, verifies the real result replay notice, and steps into the newly placed photo. READY TO MERGE.
- Commit: 1323c57. Tests: python tests/e2e/run.py -v 2 → 2 passed with private sprint fixtures; 1 passed and 1 explained skip when the try-these directory was absent. Django 175 passed. Viewer 11 passed.
- How to see it: tests/e2e/README.md for the command and fixture settings. Screenshots in ~/MemoryRoom/sprint/e2e/.
- Calls I made: The browser runner uses a temporary file-backed SQLite database, temporary media and installed Chrome. The test runs the demo job inline and uses the recorded real result. It leaves the app database and media alone.
- REQUEST to A: C5 and the viewer follow-ups are ready to merge. Update NEXT-C; browser command and environment are in tests/e2e/README.md.
- Next: Queue complete through C5.

## 2026-12-07 11:01-06:00 · Viewer maintenance · BLOCKED
- What: The sample dev page rendered in installed Chrome and the existing real-room login and upload journeys passed. The ultra review findings are pending. The painted-package check awaits the builder's decision.
- Commit: this status entry. Tests: Viewer 11 passed. Django 182 passed. Chrome baseline 2 passed.
- How to see it: http://127.0.0.1:8801/static/roomviewer/dev.html?pkg=/demo/sample-package/.
- Calls I made: Used the current grey package for browser verification while painting is pending.
- REQUEST to A: Queue any viewer findings from the ultra review.
- Next: Check the painted package if approved and work through review findings as they arrive.

## 2026-12-07 11:01-06:00 · Other-room Chrome replay · DONE
- What: Added the fourth try-these tile check. It verifies the Not placed heading and the other-room explanation when the tile's stored replay is present. READY TO MERGE. Full refusal replay awaits P's matching result.
- Commit: 94e3e85. Tests: python tests/e2e/run.py -v 2 produced 2 passes and 1 explained skip with sprint fixtures, then 1 pass and 2 explained skips with no tile or result folders. Django 182 passed. Viewer 11 passed.
- How to see it: tests/e2e/README.md. A successful refusal run saves 06-other-room-refused.png in ~/MemoryRoom/sprint/e2e/.
- Calls I made: Used a separate test so a missing SHA-256-matched result skips only the other-room assertion. Used the wording in lane A's recorded refusal.
- REQUEST to A: Merge 94e3e85. Run the refusal check again when P's matching result is in DEMO_RESULTS_DIR.
- Next: Verify the refusal replay against the released tile after P stores the result.

## 2026-12-07 15:36-06:00 · C7 wider browser coverage · DONE
- What: Added two Chrome journeys for the six owner-only URLs, an uncached upload via the form, logout, version switching, comparison counts, and JSON download. READY TO MERGE.
- Commit: d2baa71. Tests: both new Chrome journeys passed in 23.3 seconds; viewer 11 passed.
- How to see it: tests/e2e/README.md; python tests/e2e/run.py -v 2.
- Calls I made: Read the rendered camera in the browser test without adding production state. Used a separate browser context for the second user and a synthetic sample photo for the uncached upload.
- REQUEST to A: Merge C7 and tick its queue item.
- Next: C8 clip playback.

## 2026-12-07 15:41-06:00 · C8 clip playback · DONE
- What: Frames marked placed now play in index and timestamp order with interpolated camera pose and lens. The overlay cross-fades stills or plays a video URL on the media clock. READY TO MERGE.
- Commit: d7006b8. Tests: Viewer 14 passed. Chrome verified real 18 Nov stills and 12 of 23 frames, plus playback, pause/resume, final pose and cleanup with a generated seekable WebM URL. The C7 full suite passed in 54.1 seconds.
- How to see it: http://127.0.0.1:8801/static/roomviewer/dev.html?pkg=/packages/builder-room-2026-11-18/; open Memories, step into a frame and use Play clip. Screenshot in ~/MemoryRoom/sprint/viewer/nov18-clip-crossfade.png.
- Calls I made: Play starts at the first placed frame and ends at the last. Pinned and unplaced frames are excluded. Still playback supports packages without video and backs up unsupported media. Existing manual frame controls still include pinned frames.
- REQUEST to A: Merge C8 and tick its queue item. After B11 lands, check the app-served video URL with a real uploaded clip.
- Next: C9 touch, help, and image memory.

## 2026-12-07 15:47-06:00 · C9 lighter viewer · DONE
- What: Markers and lists use thumbnails. Full images are fetched on step-in and released on exit. Added overview touch orbit, pinch and pan, touch marker opening, and a keyboard help button. READY TO MERGE.
- Commit: de4a17f. Viewer 14 passed. Chrome suite 5 passed in 68 seconds. Chrome also verified the mobile gestures and the real 18 Nov crossfade.
- How to see it: http://127.0.0.1:8801/static/roomviewer/dev.html?pkg=/packages/builder-room-2026-11-29/
- Calls I made: Measured 20 distinct step-ins in the real 29 Nov room with installed headless Chrome and SwiftShader. After garbage collection, Chrome private bytes summed across its processes went from 556683264 (530.89 MiB) to 701325312 (668.84 MiB). Viewer JS heap went from 5061288 (4.83 MiB) to 6241092 (5.95 MiB). After every exit, the viewer had zero active full-size image URLs. Chrome still retained memory in this run. Used revocable object URLs for same-origin images because the overlay uses HTML images. Kept desktop pan behavior and enabled touch pan.
- REQUEST to A: Merge C9 and tick its queue item. Route the cross-review findings once they are queued.
- Next: Check the current integration queue for review findings. Painting awaits the builder decision.

## 2026-12-07 16:03-06:00 · Integrated viewer maintenance · BLOCKED
- What: C7-C9 are merged at db758ce and the combined integration remains green. The viewer cross-review items have yet to be routed into NEXT-C.
- Commit: c28dd8e. Viewer 14 passed, Django 208 passed and Chrome 5 passed in 64 seconds on the real sprint fixtures.
- How to see it: http://127.0.0.1:8801/static/roomviewer/dev.html?pkg=/demo/sample-package/. Browser commands are in tests/e2e/README.md.
- Calls I made: Kept the grey room for the current checks. The app-upload clip check still needs B11 and its replay fixtures.
- REQUEST to A: C7-C9 are already merged. The lead can tick them and route the cross-review items.
- Next: Work the next review item when it is queued.

## 2026-12-07 16:38-06:00 · Viewer cross-review X1-X3, X8-X10 · DONE
- What: The bundled Sample room journey runs without real fixtures. The viewer contains mislabeled photo proportions, validates packages before loading their meshes, and closes Memories when comparison opens. Chrome now checks console warnings and errors. READY TO MERGE.
- Commit: 2ae44f4. Viewer 16 passed. Chrome 7 passed with sprint fixtures in 80.3 seconds, including injected bad metadata and console diagnostics.
- How to see it: python tests/e2e/run.py -v 2. See tests/e2e/README.md for optional fixtures.
- Calls I made: C7 already covers X9 in test_form_without_replay_and_private_urls, where a signed-in second user gets 404 for the owner's existing version and five related resources. Invalid memory poses remain in the Unplaced list. The browser allow-list is limited to a Chrome SwiftShader capture diagnostic.
- REQUEST to A: Merge the cross-review fixes and tick their queue item.
- Next: D1 step 1, floor patches and room projection.

## 2026-12-07 16:45-06:00 · D1 step 1 core projection · DONE
- What: Warm floor patches replace round markers. Walk mode projects a photo from its capture camera onto the first visible room or furniture surface. The date pill and projected photo open step-in. READY TO MERGE.
- Commit: 72020dd. Viewer 20 passed. Two targeted Chrome journeys passed. A real room check found five traces, verified 20 approaches, and measured that 76.5% of the central wall crop changed by over 24/255 against the grey baseline.
- How to see it: Open http://127.0.0.1:8801/static/roomviewer/dev.html?pkg=/packages/builder-room-2026-11-29/. Projection and grey screenshots are in ~/MemoryRoom/sprint/viewer/.
- Calls I made: Clip spots use their middle frame until step 6. The projection changes photo by fading through zero on one depth target. Across 20 approaches Chrome private memory was 521494528 to 590381056 bytes and JS heap was 5643236 to 6540544 bytes. The first dev-only smoke had a missing favicon, fixed by pointing the dev page at the existing asset.
- REQUEST to A: The core is ready for an early look. Defaults live in traceConfig.
- Next: D1 steps 2 and 3, patch glide and upload landing.

## 2026-12-07 16:54-06:00 · D1 memories as you move · DONE
- What: Completed the six queued steps: floor traces, wall and things projection, date pill and step-in, click glide, the B13 upload URL, pause-to-settle, wall outlines and gaze-selected clip frames. READY TO MERGE.
- Commit: 72020dd, df58610, dba1b9c, e792cdf, a0dc845 and de8073c, plus the final integration assertion. Viewer 21 passed. Chrome 8 passed in 85.6 seconds with real fixtures. The browser covered the actual B13 job link, pose within 2 cm and 1 degree after settling, outlines and a pinned clip frame.
- How to see it: http://127.0.0.1:8801/static/roomviewer/dev.html?pkg=/packages/builder-room-2026-11-29/. Screenshots d1-wall-projection.png and d1-grey-baseline.png are in ~/MemoryRoom/sprint/viewer/.
- Calls I made: The final 20-approach run measured Chrome private memory 549093376 to 591810560 bytes (523.66 to 564.39 MiB) and JS heap 6141864 to 6850320 bytes. 76.5 percent of central wall pixels changed by more than 24/255. Photo changes fade through zero on one depth target. Kept the existing opening fly-in as the spec's optional last item.
- REQUEST to A: Merge completed D1 and tick it.
- Next: D2 individual-object matching, labels and hover outlines.

## 2026-12-07 16:59-06:00 · D2 individual room objects · DONE
- What: Matched each furniture entry to its named glTF node. Hover outlines one object and shows its name, with Object as fallback. The Furniture note appears under the level, traces and walk still work, and Hold shows the base furniture. READY TO MERGE.
- Commit: 96e0d5f. Viewer 23 passed. Chrome passed two targeted tests for the made-up object fixture and real-room projection. Chrome also opened the current grey review copy with 11 named objects and five traces, directly hovered eight visible object centres, walked and held today's room.
- How to see it: http://127.0.0.1:8801/static/roomviewer/dev.html?pkg=/packages/builder-room-2026-11-29/ with ROOM_PACKAGES_SOURCE=~/MemoryRoom/sprint/things. Screenshots in ~/MemoryRoom/sprint/viewer/d2-individual-object.png and d2-hold-today.png.
- Calls I made: Only the named thing under the pointer is outlined. Furniture remains geometry in the base render and does not block walking or floor patch targeting. Disabled canvas multisampling after Chrome reported a framebuffer feedback warning during the projector transitions. The fixture checks now pass with strict console capture.
- REQUEST to A: Merge D2 and tick it. The viewer check used the latest grey review copy available at run time.
- Next: D3 fresh-clone runner.

## 2026-12-07 17:07-06:00 · D3 timed fresh-clone check · DONE
- What: Added the fresh-clone runner, with timed steps, the first failure printed, and cleanup of the server and checkout. The runner is READY TO MERGE. A fully green run against integration awaits the X10 viewer merge.
- Commit: 7f34cc2. Python 3.12.12 on shell-and-things 5291a3a. Clone 6.84 s, venv 13.02 s, install 46.41 s, migrate 2.44 s, load_demo 2.71 s, Django suite 14.00 s (238 passed), server 2.58 s, Chrome 0.52 s, login 0.78 s, Sample room 9.21 s until failure. First failed step is README step 3. Memories remains open during Compare on that revision. The runner removed its clone and released port 8803. The lane branch passed 23 Node tests and 9 Chrome tests in 81 s. With sprint files absent, 3 Chrome tests passed and the real-room class produced an explained skip.
- How to see it: python tests/e2e/fresh_clone.py from the browser test environment. Timed run log is %TEMP%/memory-room-fresh-check-5732f6df-9614-41f5-b640-681fa413eb1e.log.
- Calls I made: The smoke command checks README steps 1 through 3 using local integration and port 8803. It uses the already installed Python 3.12.12 launcher registration. The bundled tests cover step 3 on the lane branch.
- REQUEST to B: After the X10 merge, rerun the fresh-clone script. Update README step 3 for floor traces and the Memories list. The round markers became floor traces in D1.
- Next: Rerun D3 once the lead confirms the integration merge. The painting decision and further viewer review findings are pending.

## 2026-12-07 17:07-06:00 · C8 app video integration · DONE
- What: The real 18 Nov H.264 demo upload replayed 5 of 10 placement results and opened through B13. Installed Chrome played and paused the owner-served video in the room, and closing released the media URL.
- Commit: 3de4abb. Real app video browser check passed in 20.2 s, plus 23 Node tests and the full 9-case Chrome suite.
- How to see it: The real-video screenshot is ~/MemoryRoom/sprint/e2e/08-app-video-replay.png.
- Calls I made: Uploaded clip captions show the known number placed. The app manifest currently omits refused sampled frames, so the original static 18 Nov package still shows 12 of 23 while the app's video details page shows the authoritative 5 of 10.
- REQUEST to B: Include refused sampled frames as unplaced in room.json or expose an authoritative sampled-frame total, so the viewer can show the same denominator as the video details page.
- Next: Use the total in the viewer if the API handoff is queued.

## 2026-12-07 17:35-06:00 · E1 recorded demo footage · DONE
- What: Recorded all ten requested demo moments in ten 1920×1080 H.264 clips at 30 fps, 7.00–12.03 s each. SHOTS.md indexes the clips outside git. READY TO MERGE.
- Commit: 0272887. The footage recorder and its README note. Verified each MP4's dimensions, frame rate and duration. Viewer 23 passed. Shot 07 replayed on 8002 as demo job 7, placed. Shot 08 replayed as demo job 8, not_this_room.
- How to see it: ~/MemoryRoom/sprint/video-clips/SHOTS.md. Reproduce with tests/e2e/record_footage.py and the FFmpeg path documented in tests/e2e/README.md.
- Calls I made: Used Chrome's compositor through Playwright and an FFmpeg binary in a scratch environment. The shared Django app was restarted before the final capture of shots 07 and 08. Shots 01–09 are from 8002 and shot 10 from the coloured review on 8805. The footage has no audio and stays outside git.
- REQUEST to A: E1 is ready to merge and the footage is ready for the builder's edit. The stale-app handoff is resolved.
- Next: E2 phone and slow-laptop checks.

## 2026-12-07 17:35-06:00 · D3 post-merge fresh clone · DONE
- What: The current integration clone now passes the previous Compare failure. The temporary clone and server were cleaned up.
- Commit: 945f3f0. Python 3.12.12. Clone 6.83 s, environment 24.52 s, install 73.58 s, migrate 3.11 s, seed 2.56 s, Django 15.57 s (239 passed), server 1.88 s, Chrome 0.42 s, demo login 2.26 s and Sample room 4.67 s. No failed step.
- How to see it: python tests/e2e/fresh_clone.py. Log in %TEMP%/memory-room-post-merge-fresh-e45186f0-7cc0-40cc-85a1-b132481df27a.log.
- Calls I made: Retested after integration included the X10 fix.
- REQUEST to A: Tick D3. Lane B can use these timings for the README check.
- Next: No fresh-clone blocker.

## 2026-12-07 17:45-06:00 · E2 phone and slower laptop · DONE
- What: Verified the real room with furniture at 390×844 using touch, including patch tap, animated glide, pinch zoom, the date pill and the step-in controls. Reduced the render buffer during sustained slow walks and verified that full resolution returns when motion stops. READY TO MERGE.
- Commit: 9f286a2. Chrome phone check passed with the real review package. Full Chrome suite 10 passed in 96.9 s. Viewer 23 and Django 239 passed. Final 60 s software walks at 1280×720 on the same path. Without objects: 984 frames, median 66.6 ms, p95 83.4 ms, Chrome private memory 490.40 to 470.31 MiB, JS heap 6.17 to 6.68 MiB. With 17 objects: 806 frames, median 66.7 ms, p95 133.3 ms, Chrome private memory 514.04 to 480.98 MiB, JS heap 6.47 to 7.16 MiB.
- How to see it: Run the phone test with ROOM_PACKAGES_SOURCE=~/MemoryRoom/sprint/things and python tests/e2e/run.py -k test_phone_touch. The 60 s route used the dev page on 8801.
- Calls I made: The comparison used the same grey shell and route, and the no-object pass omitted only the furniture in the browser's manifest response. Earlier full-resolution baselines were p95 133.4 ms without objects and 199.9 ms with 20 objects. The shared review copy changed from 20 to 17 objects before the repeated run, so the furniture figures cover different snapshots. The 0.65 framebuffer scale leaves the CSS controls and lens unchanged.
- REQUEST to A: Merge E1 0272887 and E2 9f286a2 plus the C8 follow-up b28eb7a. No remaining E1 or E2 work.
- Next: Awaiting the next queued viewer item or painting decision.

## 2026-12-07 17:45-06:00 · C8 clip totals follow-up · DONE
- What: Uses B's unplaced frame rows to match the video detail page. Chrome replayed the uploaded H.264 clip and verified 5 of 10 frames placed, playback and pause.
- Commit: b28eb7a. The real clip check passed in 25.0 s. Viewer 23 passed.
- How to see it: Demo video tile with the existing sprint video and stored results.
- Calls I made: The timeline skips unplaced frames and counts them in the caption denominator.
- REQUEST to A: The clip-count handoff from B is complete and ready to merge.
- Next: none.

## 2026-12-07 18:40-06:00 · E0 capture clock · DONE
- What: Preserves the source clock in the date pill and uses its UTC offset to determine the capture calendar day.
- Commit: ebded85. Viewer 24 passed, including positive and negative offsets, offset-free times and relative days.
- How to see it: Open a nearby memory whose taken_at includes its time zone offset.
- Calls I made: The viewer keeps the literal capture time and uses the browser day for offset-free values.
- REQUEST to A: Merge ebded85. B: preserve the original offset for matching imported timestamps in the room API.
- Next: Verify 01:05 in the live room after the source timestamp is preserved.

## 2026-12-07 18:42-06:00 · E3 close-up viewer · READY TO MERGE
- What: Shows the request reason and Add close-ups link, loads owner-served built GLBs in package coordinates, retires matching aggregate meshes and plays the thing arrival and one-second reveal.
- Commit: 34fd13d. Viewer 26 passed. Chrome 4 passed for the Sample room and individual-object fixture.
- How to see it: Open the Sample room and follow its bed close-up link. The browser test saves a made-up GLB to the isolated test database and opens the sample version with ?thing=bed.
- Calls I made: The reveal uses the old aggregate bounds when available, then the returned placement box or actual GLB bounds.
- REQUEST to A: Merge 34fd13d. Let C know when Q has the approved real desk result for the footage.
- Next: E1b full-frame footage. The real desk shot awaits Q.

## 2026-12-07 18:50-06:00 · E1b full-frame footage · READY TO MERGE
- What: Presentation mode covers the whole 1920 by 1080 viewport. Re-recorded 02, 03, 04, 05, 06, 07 and 09 on the local demo with the current grey boxes. Published all seven under the sprint video-clips folder and updated SHOTS.md.
- Commit: 0df7fd2. Viewer 26 passed. Chrome presentation and 390 by 844 live-boxes phone tests passed. Each published clip is H.264 at 1920 by 1080 and 30 fps; durations are 7.00 to 12.00 s.
- How to see it: Open ~/MemoryRoom/sprint/video-clips/SHOTS.md. For the viewer, use ?present=1. Shots 01 and 08 retain their page framing and shot 10 is the existing colour review.
- Calls I made: Used a transient Django server because the lead manages port 8002. For shot 04 the recording server supplied the original 01:05-06:00 timestamp after checking that it belonged to the same imported memory and instant. The live API fix is B19. The desk shot is selectable with --shots 11 once the room has the approved built desk result.
- REQUEST to A: Merge 0df7fd2. Please notify C when B19 and Q's real desk replay are available.
- Next: Verify and re-record 04 against B19's unmodified API, and record 11 when the real desk result lands.

## 2026-12-07 22:56-06:00 · F1 cross-review · READY TO MERGE
- What: Reviewed Django permissions, settings, job and upload behavior, demo replay, migrations and the room-package pipeline. Logged eight ranked findings with owner and regression case.
- Commit: 6480d09. 94 targeted Django tests passed, with three additional benign, isolated input checks.
- How to see it: Read docs/sprint/reviews/cross-C.md.
- Calls I made: Reviewed integration 09f5043. Kept all findings and suggested changes in the review file.
- REQUEST to A: Merge the review and route findings to A, B and Q.
- Next: F2 fresh clone.

## 2026-12-07 22:58-06:00 · F2 fresh clone · DONE
- What: Ran tests/e2e/fresh_clone.py from the current integration commit 09f5043 with Python 3.12.12. No README setup step failed. Django passed 294 tests. Chrome signed in, stepped into a sample memory and compared room versions.
- Commit: No code change needed. Clone 5.99 s, virtual environment 14.25 s, install 43.48 s, migrate 2.51 s, load_demo 2.16 s, Django suite 16.70 s, server startup 1.36 s, Chrome startup 0.40 s, sign-in 2.21 s, Sample room journey 4.08 s.
- How to see it: Run tests/e2e/fresh_clone.py from the browser test environment.
- Calls I made: Used only repository sample data. Real-room steps depend on external fixtures and are separate from this fresh-clone check.
- REQUEST to A: None. B: setup steps 1 to 3 were green.
- Next: F3 now. Repeat F2 Tuesday after the morning merge and just before the noon push.

## 2026-12-07 23:00-06:00 · F3 real desk browser journey · READY TO MERGE
- What: Added the real desk tile journey. Chrome opened the stand-in's Add close-ups link, replayed 45 of 46 close-ups, followed See it in the room, loaded the owner-served GLB, and verified the stand-in and open request were replaced.
- Commit: b477fd1. Real Chrome test passed in 44.02 s, including 25.07 s in the demo job. Viewer 26 passed. A separate run with the replay directory absent skipped with the specific missing-fixture message.
- How to see it: With the real sprint fixture paths set, run python tests/e2e/run.py -k test_real_desk_closeups_replay_and_reveal.
- Calls I made: Used the existing real 19:32 stored replay, an isolated SQLite database and temporary media. The developer's app on 8002 was untouched.
- REQUEST to A: Merge b477fd1. Please notify C when the lead has selected the final desk for F4.
- Next: F4 is blocked on that selection while Q compares the clean stereo run. F5 follows F4. F2 still needs the two Tuesday reruns.

## 2026-12-07 23:08-06:00 · G1 review fixes · READY TO MERGE
- What: Implemented seven fixes covering staged package replacement, GLB persistence and validation, ordered replay hashes, EXIF offsets, manifest diagnostics and stale placement forms.
- Commit: 228f8d7. Seven regression cases failed first. Django 300, AI 468, viewer 26 and browser 13 passed. Object writer tests also passed after the rollback cleanup refinement.
- How to see it: Run the Django, AI and viewer suites and tests/e2e/run.py with the sprint fixtures.
- Calls I made: The legacy desk replay has no ordered frame hashes in its JSON or recorded metadata. Left the file intact under the approved compatibility rule. New Django Modal job results carry frame_sha256s.
- REQUEST to A: Merge 228f8d7. Q owns the offline writer and should preserve job.frame_sha256s on future stored replays.
- Next: F4 and F5 await the lead's final desk selection. Tuesday fresh-clone reruns remain due.

## 2026-12-08 02:51-06:00 · F4 textured desk reveal · READY TO MERGE
- What: Recorded shot 11 and updated SHOTS.md. Recorded shot 04 against the merged capture-time API.
- Commit: 25cce5a. Viewer 26 passed. Shot 11 verified at 1920x1080 H.264, 30 fps, 12.00 s. Shot 04 showed the 1:05 am pill.
- How to see it: See video-clips/11-built-desk-reveal.mp4 in the private sprint folder.
- Calls I made: Used the final JPEG-textured stereo replay in a disposable database. Cut out the waiting time between submitting the real tile and opening the result.
- REQUEST to A: Merge 25cce5a. G1 and F4 are complete on C.
- Next: F5 visual pass.

## 2026-12-08 02:58-06:00 · F5 video appearance · READY TO MERGE
- What: Softened the furniture highlights. Built captions have a dedicated row below the 3D image. The desk stand-in link is visible in both overview and walk.
- Commit: b134856. All 26 viewer and 13 browser tests passed (171.69 s for the browser suite). The real replay test checks both link modes and the caption bounds.
- How to see it: Private sprint/e2e/F5-before-{overview,walk,built}.png and F5-after-{overview,walk,built}.png. Shot 11 uses the revised appearance.
- Calls I made: Kept separate version captions in comparison mode, where memory patches are disabled. The full-frame shot includes the caption.
- REQUEST to A: Merge b134856; mark F5 and the original grey-room F4 complete.
- Next: F6 needs A10 and A12 for final-package verification.

## 2026-12-08 02:58-06:00 · F6 lighting on current packages · READY TO MERGE; final package check BLOCKED
- What: Verified the real textured stereo desk and the older painted-shell preview. The official A10 shell and A12 bed and dresser have not landed.
- Commit: b134856. Viewer 26 and Chrome 13 passed. Compared matched before/after screenshots for the textured desk and the preview shell.
- How to see it: Private sprint/e2e/F5-{before,after}-built.png and F6-{before,after}-painted-preview.png.
- Calls I made: Chose neutral hemisphere lighting and a softer directional light. The photo textures retain their colours and objects retain depth cues.
- REQUEST to A: Notify C when A10 and A12 are installed. Final F6 verification and the polished-room F4 recordings depend on them.
- Next: Check each package on delivery, then refresh every shot after A12. F2 morning and pre-push repeats are still due.

## 2026-12-08 09:04-06:00 · G2 version deletion · READY TO MERGE
- What: Deleting a version preserves packages referenced by surviving memory pictures, thumbnails or originals. A queued or running job redirects deletion back to the version with a plain message.
- Commit: 2c6399d. Both regressions failed before the fix. Django 302, viewer 26 and real-fixture Chrome 13 passed.
- How to see it: Run manage.py test places.tests.test_version_delete. Both active states, all three file fields, a similarly named package and a finished job are covered.
- Calls I made: Place deletion excludes memories being deleted with the place. Version deletion checks all surviving memories across places. The active-job check and deletion share a transaction.
- REQUEST to A: Merge 2c6399d; G2 is ready.
- Next: F6 check of A10 on the live package. A12 still awaits the bed and dresser.

## 2026-12-08 09:06-06:00 · F6 live A10 check and desk recording rehearsal · A10 VERIFIED; A12 BLOCKED
- What: Checked the installed sharper painted shell and the actual stored textured desk through the authenticated app. The bed and dresser remain stand-ins. Scoped the recorder to the desk among three close-up links.
- Commit: 95ef969. Viewer 26, real-fixture Chrome 13 and a separate 12.00 s full-frame desk recording passed.
- How to see it: Private sprint/e2e/F6-A10-{before,after}-{overview,desk}.png. Images compare the previous and current lights on the same installed A10 package.
- Calls I made: Used disposable databases. Kept the A10 rehearsal separate from the published shot list while awaiting the other two objects. Grey occluded regions stayed visible in the painted shell.
- REQUEST to A: Merge 95ef969 with G2 and notify C on A12 delivery.
- Next: Complete F6 on the installed bed and dresser, then re-record all F4 shots. Fresh-clone checks follow the integration milestones.
