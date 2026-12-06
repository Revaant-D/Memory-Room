# Memory Room

> **The current work is a new project, "shell and things"** (from 3 Dec 2026, on branch `shell-and-things`): photograph a room once to build its walls, floor, ceiling and big furniture, then capture your things up close over time and place them in it. The design is [`docs/design/2026-12-03-shell-and-things.md`](docs/design/2026-12-03-shell-and-things.md). Its tools are explained in the technology guide (source in `docs/design/tech-guide-src/`). The rest of this README describes the first-draft app as submitted (16–18 Nov), which is kept on `master` as history and rebuilt around the new project later.

> **Changes needed (28 Nov):** the test counts below are from 18 Nov. The AI tests are now 289 (`ai/stage1/` added on branch `measured-room`); say so, and point to `ai/stage1/`, when the current work (branch `shell-and-things`, which carries `ai/stage1/`) is merged.

Film a room once on your phone. It becomes a 3D room you can turn and zoom around, and the photos you took in that room show up where they were taken.

A Django web app for INFO 490, Project 2, by Revaant Daga. **This is the first draft (18 Nov 2026).** The write-up for the draft (product scope, AI plan and evidence, progress and roadmap) is [`FIRST_DRAFT.md`](FIRST_DRAFT.md).

## What works today

**Works, in the app:**

- Sign up, log in, log out.
- Places: create, rename, delete. Each user sees only their own; another user's address gives "page not found".
- Room videos: upload an MP4 or MOV (up to 500 MB) to a place; delete it.
- Photos: add up to 50 at once (JPEG, PNG or WebP, up to 20 MB each). The date is read from inside each photo. Add a caption, change the date, delete. Only the owner can open a photo file.
- The 3D room: once a scan's room is built and imported (see [AI](#ai)), the place's page is that room, as coloured dots you can turn and zoom. Photos are pink dots where they were taken; tap one and the camera flies there. A photo without a spot is shown dashed: tap it, then tap the floor where you stood, and it is saved there. Only the owner can open a room or its photos.
- The front page can show one room, thinned and with no photos (`manage.py landing_room <scan number>`; `--remove` takes it down).
- The admin site at `/admin/` shows every table.

**Works, outside the app:** a Google Colab notebook (`ai/build_room_colab.ipynb`) that turns a room video into a 3D room with the MapAnything model, and a command that brings the result into the app. See [AI](#ai) below.

## What you need

- Python 3.13 or newer (tested on 3.13 and 3.14)
- git

Nothing else: the database is SQLite (a file), and uploads are stored on disk in `media/`.

## Set up

**Windows (PowerShell):**

```powershell
git clone https://github.com/Revaant-D/Memory-Room.git
cd Memory-Room
py -3.14 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe manage.py migrate
```

**macOS or Linux:**

```bash
git clone https://github.com/Revaant-D/Memory-Room.git
cd Memory-Room
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python manage.py migrate
```

With Python 3.13, write `py -3.13` or `python3.13` in place of the 3.14 commands above. The commands call the environment's Python by its path, so nothing needs activating. On macOS and Linux, use `.venv/bin/python` wherever this file says `.venv\Scripts\python.exe`.

Optional, to use the admin site: `.venv\Scripts\python.exe manage.py createsuperuser`.

## Run it

```powershell
.venv\Scripts\python.exe manage.py runserver
```

Then open http://127.0.0.1:8000/ and:

1. Sign up.
2. Create a place (for example "First flat").
3. On the place's page, add a room video (any short MP4 or MOV), then add several photos at once.
4. Open a photo to give it a caption or change its date.

### See the 3D room without a GPU

A real room is built from the video by the AI in Colab (see [AI](#ai)). To see the 3D room page without that, attach the made-up demo room that ships with the app to the video you uploaded in step 3. In a new database, the first video uploaded is scan number 1:

```powershell
.venv\Scripts\python.exe manage.py import_room 1 --demo
```

Open the place's page again: it is now a 3D room you can turn and zoom, labelled "MADE-UP ROOM" because the stand-in model made it, not the AI. Your photos are in a row below it, dashed because they have no spot yet. Tap one, then tap the floor where it was taken: it is saved there as a pink dot, and stays after a reload.

## Run the tests

```powershell
.venv\Scripts\python.exe manage.py test
```

395 tests in all, all passing on 18 Nov 2026: 281 Django tests (this command), 109 AI tests and 5 tests of the room page's geometry (both below). The Django tests use a temporary database and a temporary upload folder, so they never touch your own data.

The room page's geometry (turning the room to line up its walls, and telling floor from outside) has its own tests, run with Node 18 or newer:

```powershell
node --test "static/viewer/tests/*.test.mjs"
```

The AI code has its own tests, which need numpy and OpenCV and run outside this environment. `ai/README.md` says how.

## Settings

All optional. Nothing needs setting to run on your own computer.

| Environment variable | What it does | If it is not set |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | The key Django signs logins and forms with | A random key is made on first run and saved in `.secret_key`, which git ignores |
| `DJANGO_DEBUG` | `1` shows detailed error pages; anything else turns them off | On (`1`). A deployed site must set `0` |
| `DJANGO_ALLOWED_HOSTS` | The host names the site answers to, separated by commas | Only this computer (`localhost`, `127.0.0.1`) while debug is on |

## AI

The 3D room is built by **MapAnything** (Meta and Carnegie Mellon, Apache-2.0 weights `facebook/map-anything-apache`) in a Google Colab notebook on a free GPU, outside the app, for this draft. The model choice, its input and output, and how it will connect to Django are in `FIRST_DRAFT.md` §2.

From a room video to the 3D page:

1. Film the room ([`docs/filming-guide.md`](docs/filming-guide.md)) and upload the video to a place in the app. It becomes a scan; its number is the "Id" column in the admin site's Scans list.
2. Run the notebook in Colab ([`ai/README.md`](ai/README.md)). It writes a room folder and a zip to Google Drive.
3. Download the zip (keep it outside the project folder: it shows the inside of the room), then:

   ```powershell
   .venv\Scripts\python.exe manage.py import_room <scan number> <path to the room zip or folder>
   ```

   The command checks the room and refuses anything it cannot trust, with the reason: a failed run, a damaged points file, the wrong weights, or a made-up room (from the code's stand-in model) unless `--made-up` is given, in which case every page labels it "MADE-UP ROOM". It also refuses to replace a room whose photos have been placed, unless `--drop-pins` is given (a rebuilt room has its own frame, so the old spots would be wrong).
4. Open the place's page: it is now the room.

To try the page without a GPU, use `--demo` instead of a path (see [See the 3D room without a GPU](#see-the-3d-room-without-a-gpu)). It imports `rooms/demo_room/`, a made-up room the AI code's stand-in model wrote (`python -m roompipe demo --spacing 0.03 --align-walls`).

## Where things are

```
Memory-Room/
├─ README.md            this file
├─ FIRST_DRAFT.md       the first-draft write-up
├─ manage.py            Django's command-line entry point
├─ requirements.txt     the exact library versions
├─ config/              settings and the top of the address map
├─ accounts/            the user, sign-up, login, logout
├─ rooms/               places, room videos (scans), photos (memories), pins
│  ├─ models.py         the four tables and their rules
│  ├─ access.py         the owner checks every page goes through
│  ├─ validators.py     the checks on uploaded videos and photos
│  ├─ roomfolder.py     reads and checks a room built in Colab
│  ├─ management/commands/import_room.py   attaches a built room to a scan
│  ├─ demo_room/        a made-up room for trying the 3D page (`import_room <scan> --demo`)
│  ├─ views.py, urls.py, forms.py, templates/rooms/
│  └─ tests/
├─ templates/           pages shared by the whole site (the frame, errors)
├─ static/css/site.css  the one stylesheet
├─ static/viewer/       the 3D viewer (room3d.js, roomgeom.js), and three.js 0.170.0 (MIT) in vendor/
├─ static/site/         one script per page: landing, places, room, backdrop
├─ ai/                  the Colab notebook and the AI code it loads (not imported by Django)
├─ prebuilt/            code built ahead of time; what the app uses has been copied out of it
└─ docs/                design, plans, system map, product record, filming guide, research
```

**Documents:**

- `docs/README.md`: the map of every document, what's current, and where new things go. Start here.
- `docs/system-map.md`: what each built piece does, how a request flows through it, and why each decision was made.
- `docs/features.md`: the product record: what is built, the AI features, what is planned, decisions, open questions.
- `docs/design/2026-11-16-first-draft.md`: the first-draft design; §6 is the data model.
- `docs/plans/`: build plans in progress. Finished ones move to `docs/archive/`.
- `docs/reference/`: the class brief (condensed) and the research behind the idea and the planned redesign.

Made when the app runs, never in git: `.venv/`, `db.sqlite3`, `.secret_key`, `media/`.

## License

The code in this repository is under the MIT License (`LICENSE`). The MapAnything model weights the AI uses (`facebook/map-anything-apache`) are Meta's, under the Apache 2.0 licence; they are downloaded at run time and are not in this repository.
