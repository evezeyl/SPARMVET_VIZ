SPARMVET-VIZ runs on your own computer. Nothing is installed and you need no administrator rights. The app is reached in your web browser, at an address that only your computer can open (`http://127.0.0.1:8000`). Your data never leaves your computer.

You can start it in three ways. Use way A unless you have a reason not to; way C is for people who already work with containers.

**What is in the download, and why it is large.** The full zip (way A) and the container image contain **everything the app needs, so that you install nothing else and no program can be missing**: the app and its own **Python** with all its libraries (about 75 packages: tables, plots, the web interface, and the two that BLUEPRINT's Claude helper needs), **Quarto** with its **Pandoc** (it writes the report of an export), **LaTeX** (TinyTeX, for the PDF report), a small **headless browser** (Chromium, which draws the lineage diagram in the PDF and Word reports; it is never shown and never uses the Chrome or Edge of your computer) with, on Linux, a free **font** (DejaVu Sans, so that the text of the diagram shows on a computer that has no font; it is read by the browser only and nothing is installed on your system), the **documentation**, the example data and recipes, and the licence files of all of them. That is why the download is large (about 0.6 GB) and why it unpacks into some 23,000 files. The small zip of way B holds only the app and downloads the same parts at the first start. The full list, with versions and licences, is in the register of dependencies (`docs/deployment/dependencies.qmd` in the documentation) and in the folder `THIRD_PARTY_LICENSES/`.

**Which way needs the internet.** Way A (the full zip) holds everything the app needs, Python, the libraries, the report maker (Quarto), LaTeX for the PDF report and a small headless browser that draws the lineage diagram of the PDF and Word reports (it never opens a window and never uses the Chrome or Edge of your computer), and **works with no internet**, also the first time. Way B (uv) is small because it downloads those parts: it needs the **internet when you install uv and again at the first start** (Python, the libraries, Quarto, LaTeX and the headless browser: several hundred MB, checked against fixed hashes), and no internet from the second start on. **Without internet, choose way A.** Way C needs the internet only to get the image once.

## Way A: the zip with everything in it (no internet needed)

1. **Download** the zip for your system (`sparmvet-demo-...-windows.zip` or `...-linux.zip`) from the link you were given. It is a large file (about 620 MB for Linux, 545 MB for Windows).
2. **Unzip it into a short folder**, for example `C:\sparmvet`, or a folder directly in Documents or Downloads (not deep inside OneDrive or a project folder). On Windows, right-click the zip and choose **Extract All**. Windows stops at 260 characters for a full file name, the longest file in the release has 130 characters, the longest file the app writes while it runs has 116 characters below the folder `my_data`, and Explorer adds a folder named like the zip (36 characters): so the folder you choose should have at most **84 characters** (`C:\Users\first.last\Documents` is fine; a OneDrive folder of a company is often too deep). If your folder is deep, keep your data in a short place instead (see "To keep the files somewhere else" below): the folder you choose may then have 86 characters. If the folder is too deep the app says so in its window when you start it, and tells you where to move it; nothing is lost. Windows can be set to accept longer names, but that setting needs administrator rights, so choose a short folder instead. A very deep folder makes Windows refuse some files with the message "Path too long". **Unpacking takes a few minutes on Windows** (the release has about 23,000 small files; the progress bar can look stuck): a good time to grab a coffee. Do not start the app from inside the zip. On Linux: `unzip sparmvet-demo-*-linux.zip`.
3. **Start it**: double-click `start.bat` (Windows), or run `./start.sh` in a terminal (Linux). A black window opens. It says that the app is starting and **may take up to two minutes the first time** (later starts are faster); while you wait it writes "still starting" every few seconds. When the app answers, your browser opens on it by itself. If it does not, type `http://127.0.0.1:8000` into it. The address is also written in the black window; if port 8000 is busy, the app takes the next free one and says so.

**Windows may warn you** because the program is not signed. When you double-click `start.bat` the usual window is **"Open File - Security Warning"** ("The publisher could not be verified. Are you sure you want to run this software?", publisher: Unknown): click **Run**. On some computers Windows shows instead (or also) a blue page, "Windows protected your PC" (SmartScreen): click **More info**, then **Run anyway**. To avoid the warning, right-click the zip before unzipping, choose **Properties**, tick **Unblock**, and press OK. If your company blocks programs that are not signed, the app cannot start on that computer: ask your IT department, or use a computer where you may run your own programs.

## Way B: with uv (a small download; internet needed at the install and at the first start)

[uv](https://docs.astral.sh/uv/) is a tool that fetches the right Python and the libraries by itself. It installs in your own user folder and needs no administrator rights.

1. **Install uv** (once). Windows: open PowerShell and run `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`. Linux: `curl -LsSf https://astral.sh/uv/install.sh | sh`. Close the window afterwards.
2. **Download and unzip** the small zip `sparmvet-demo-...-source.zip` (about 9 MB) into a short folder, as in way A.
3. **Start it**: double-click `start-uv.bat` (Windows) or run `./start-uv.sh` (Linux). The first start downloads Python, the libraries, Quarto, LaTeX and the headless browser (about 0.5 GB) and takes a few minutes; it needs the internet; the next starts do not need the internet. Behind a company proxy the download can fail: set the `HTTPS_PROXY` variable as your IT department says, or use way A. Each file is fetched with `curl` first, then PowerShell (Windows), then Python, with short waits, each from the original site of the file. If one of those sites is down or blocked (company proxy, firewall), the app says which file failed and stops: try again later, or use the full zip for your system (way A), which needs no download; you can also put the file by hand in the folder the message names. If the first start cannot download Quarto, LaTeX or the browser, the app still starts and says so in the window; the report of an export (HTML, PDF) is then not rendered.

## Way C: with a container (needs Docker or Podman)

A container runs the same app, with its own Python and libraries, in a sealed box. **Docker Desktop on Windows needs administrator rights to install**, so on a company PC this way usually is not possible without your IT department; on Linux, Podman or Docker Engine is installed by your system's package manager. If you do not already use containers, use way A.

**More about containers** is in the page "Run SPARMVET-VIZ in a container" of the documentation (the link "Full Documentation" in the app, built into `docs/_site/` by Quarto): Podman or Docker without administrator rights, macOS and Windows, Apptainer for computer clusters, and where the published images are.

1. **Get the image** (once). Use the address you were given: `docker pull ADDRESS` (`podman pull ADDRESS`). If you were given a file `sparmvet-demo-...-image.tar` instead: `docker load -i sparmvet-demo-...-image.tar`. Below, `IMAGE` is the name you now have, for example `sparmvet-demo:0.1.0`.
2. **Make two folders** where you want to keep your files, for example `mkdir my_data recipes` (Windows PowerShell: the same).
3. **Start it**, in the folder that holds them. Linux and macOS (Docker):

```
docker run --rm -it --name sparmvet --user "$(id -u):$(id -g)" -p 127.0.0.1:8000:8000 -v "$PWD/my_data:/sparmvet/my_data" -v "$PWD/recipes:/sparmvet/recipes" IMAGE
```

Windows (PowerShell, Docker Desktop):

```
docker run --rm -it --name sparmvet -p 127.0.0.1:8000:8000 -v "${PWD}/my_data:/sparmvet/my_data" -v "${PWD}/recipes:/sparmvet/recipes" IMAGE
```

Podman on Linux: use `podman run`, replace `--user "$(id -u):$(id -g)"` by `--userns=keep-id:uid=10001,gid=10001`. **On Fedora and RHEL (SELinux) write `:Z` after each mounted folder**, for example `-v "$PWD/my_data:/sparmvet/my_data:Z"`.

After up to two minutes the window says the app is ready: open `http://127.0.0.1:8000` in your browser. The window also tells which folders hold your files and whether they are kept outside the container.

- **Why `127.0.0.1:8000:8000`.** Inside the container the app listens on every address (a published port cannot reach anything else). The part `127.0.0.1:` of `-p` is what keeps it private: only your own computer can open the page. If you write `-p 8000:8000` instead, other computers on your network can open the app too; do that only if you mean it. To use another port on your computer, change the first `8000`, for example `-p 127.0.0.1:9000:8000`, and open `http://127.0.0.1:9000`.
- **Your files.** `my_data` (on your computer) holds your sessions, uploaded data, audit logs and exports; `recipes` holds your recipes. Demo recipe files that are missing in the `recipes` folder are added at the start (also when an older image filled it); a file that exists is never changed. **Without the two `-v` parts the app still runs on the demo recipes, but everything you do is lost when the container is removed** (`--rm` removes it when it stops); the window says so.
- **Other folders or settings.** Mount your own copy of `sparmvet_settings.yaml` (the file in the zip is a model; the folders inside a container are `/sparmvet/my_data` and `/sparmvet/recipes`) with `-v "$PWD/sparmvet_settings.yaml:/sparmvet/settings/sparmvet_settings.yaml:ro"` (on Fedora or RHEL: `:ro,Z`), or mount it anywhere and name it with `-e SPARMVET_DEPLOYMENT=/path/inside/the/container.yaml`. Mount every other folder the settings name, as above.
- **Folders, address and port by variables.** Instead of a settings file you can give `-e NAME=value`: `SPARMVET_USER_DATA` (the folder for everything the app stores), `SPARMVET_RECIPES_DIR` (the recipes; must be writable), `SPARMVET_GALLERY_DIR` (the Gallery examples, may be read-only), `SPARMVET_HOST` and `SPARMVET_PORT`. A variable wins over the settings file, and the start text says where each value came from. Every export is also written in `SPARMVET-VIZ_APP/exports` of the data folder, so on a server the files are in one place. Examples and the rules: [Run SPARMVET-VIZ in a container](container.qmd), section 7.
- **Stop.** Press Ctrl+C in the window, or run `docker stop sparmvet` in another one. Start it again with the same command: the sessions in `my_data` are still there.
- **If it says it cannot write in a folder**, the container runs as another user than the owner of the folder: use the `--user` (Docker) or `--userns` (Podman) part and, on Fedora or RHEL, the `:Z` part of the command.

## Playing with the examples

The app folder has an `examples` folder with a short README (`examples/README.txt`). It shows how to change the look with a CSS file, how to start with another settings file, how to add your own recipe and its data, and which two files the cgMLST recipe needs. The release holds three recipes: two with example data, and `cgmlst_hamming`, which ships **without data** (upload your own two files in the Data Import panel). Nothing in `examples` is used unless you ask for it. For example, to try the green look and all three recipes: `./start.sh --settings examples/sparmvet_settings.example.yaml` (Windows: `start.bat --settings examples\sparmvet_settings.example.yaml`).

**In a container** the examples are inside the image, in `/sparmvet/app/examples` (the three recipes are in the image too). The image starts with the built-in settings, which already offer all three recipes. To try the green look, write a settings file of your own (see "Other folders or settings" above; the folders inside the container are `/sparmvet/my_data/` and `/sparmvet/recipes/`) with the lines `branding:` and `  theme_css: "examples/custom.css"` and `listed_data_analysis_recipes` as in `examples/sparmvet_settings.example.yaml`, and mount it as the settings file. Data of your own recipe must be inside `/sparmvet/app` (mount your folder there, for example `-v "$PWD/my_files:/sparmvet/app/example_data/mine"`, and list `./example_data/mine/...` in its `.data.yaml`), or be uploaded in Data Import.

## Where your files are (ways A and B)

Everything the app keeps is inside the folder you unzipped, so you can see it and back it up:

- `my_data` holds your sessions, the data you upload, the audit logs and the exports you made.
- `recipes` holds the data analysis recipes the app offers. The black window shows both full paths when the app starts. **Only the recipes named in the list `listed_data_analysis_recipes` of `sparmvet_settings.yaml` are offered** (file name without `.yaml`, one per line): a recipe file that you put in `recipes` is not offered until you add its name to that list and start the app again (a name that is not in the folder stops the app and says so).
- Exports you download with the browser go where your browser puts downloads; a copy of each export is also written in `my_data/SPARMVET-VIZ_APP/exports`, and the app says where.

**The folders of the zip, seen from outside** (listed from a real built zip, ways A and B; the folders of the Python, Quarto, LaTeX and browser parts are left out):

<!-- tree:zip -->
```
sparmvet/
  start.bat                      # start on Windows (start.sh on Linux)
  sparmvet_settings.yaml         # the settings you may edit: folders, the list of offered recipes
  README.txt                     # this guide
  recipes/                       # YOUR recipes: the app offers the ones named in the settings
    1_test_data_ST22_dummy.yaml
    1_test_data_ST22_dummy.data.yaml
    1_test_data_ST22_dummy/      # the files that recipe includes (same name as the recipe)
    figshare_integration.yaml
    figshare_integration.data.yaml
    figshare_integration/
    cgmlst_hamming.yaml
  example_data/                  # the demo data; the .data.yaml file of a recipe says which files
  my_data/                       # YOUR data (user_data): you may back it up
    SPARMVET-VIZ_APP/            # made by the app at the first start
      sessions/                  # one folder per session: its register, its audit saves, its own copies of its template and data
      exports/                   # a copy of every export you made
      logs/                      # console.log, id_logs/, audit_logs/
      tables/                    # the stored tables (can be deleted: the app builds them again)
      audit_tables/
  assets/
    gallery_data/                # the Gallery examples (belongs to the app)
  app/                           # the app itself (do not edit)
```

- **You may write in** `recipes/`, `my_data/` and `sparmvet_settings.yaml`, and you should back up `my_data/` and your own recipes. **Do not edit by hand** `app/`, `assets/`, `example_data/` (the demo data), the Python, Quarto, LaTeX and browser folders, and the folders inside `my_data/SPARMVET-VIZ_APP/` (the app keeps them consistent; a session's own copies of its template and data are what makes it reproducible).
- **The demo data** comes from `example_data/`: the recipe's file `<recipe>.data.yaml` lists the files of each of its tables. When you open the demo recipe the app asks once whether to use them; it copies them into your session, so the session keeps its own copy. The Gallery examples are in `assets/gallery_data/`; they are drawn from invented data and the app never changes them.
- **Sessions** (`my_data/SPARMVET-VIZ_APP/sessions/`): a session keeps its own copy of its recipe and of its data files; an export is also copied to `exports/`; the logs are in `logs/` (the log of what the app prints, `console.log`; the id logs and the audit logs of each session).

**To add a recipe we develop later** (the example: the shipped recipe `figshare_integration`):

1. Copy into the `recipes` folder the recipe file `figshare_integration.yaml`, **the folder with the same name** that holds the files it includes (`figshare_integration/`), and, if it has one, its example-data file `figshare_integration.data.yaml` (it lists the data files of the recipe: put those files where the list says, or upload them in Data Import). A recipe without data (like `cgmlst_hamming.yaml`) has none: you upload its data in Data Import.

   An exported audit recipe (`<id>_audit.yaml`) has no example-data file: to open it, write `<id>_audit.data.yaml` yourself, a copy of the original's with `recipe_id` changed to the audit id:

   ```yaml
   recipe_id: figshare_integration_audit   # was: figshare_integration
   # the table lines below stay as in the original's file
   ```
2. Open `sparmvet_settings.yaml` and add its name (the file name without `.yaml`) to the list `listed_data_analysis_recipes`, one per line. A name that is not in the folder stops the app and says so.
3. Keep the ids short: the recipe id (the file name), its table ids and its plot ids make the names of the files the app stores, and Windows refuses a path longer than 260 characters. A recipe whose longest stored name does not fit is refused, with the name and by how many characters; the limit and the reason are in `current_limits.md`, section "Length of names and folders (the Windows path limit)".
4. Stop the app and start it again. Choose the recipe in the list on the left of HOME.

If the recipe has a problem, it is not offered as usual: it appears beneath the list of recipes with the reason and the contact written in the recipe (a problem of its structure, an id too long), or it is offered and HOME says which data file is missing or refused (a problem of its data). Nothing is changed in your files.

**To keep the files somewhere else** (on Windows with a deep folder, for example in OneDrive, this is the advice: write `user_data: "C:/Users/<your name>/sparmvet_data/"`, a short place), open `sparmvet_settings.yaml` (in the same folder) with a text editor such as Notepad, change the line `user_data:` to the full path of the folder you want (write the path with forward slashes and in quotes, for example `"D:/my SPARMVET files/"`; a space in the name is fine; `"~/sparmvet_files/"` means a folder in your home folder), save, and start the app again. The app creates that folder if it is not there yet, and says in the black window if it cannot write in it. Instead of editing the file you may set the environment variable `SPARMVET_USER_DATA` (and `SPARMVET_RECIPES_DIR` for the recipes) before you start the app: a variable wins over the file, and the black window says where each folder came from. Move the old `my_data` folder into the new place first if you want to keep your earlier work.

The recipes need one more step, and only if you want them elsewhere: create the new recipes folder yourself, **copy everything that is in the old `recipes` folder into it** (the app refuses to start with an empty recipes folder), then change the line `data_analysis_recipes:` to its path. The file has examples.

## Stopping and starting again

Close the black window (or press Ctrl+C in it). The app stops. Start it again the same way; your sessions are still there.

## Updating without losing your files

1. Unzip the new version into a **new** folder (not over the old one). Every version unpacks into a folder named `sparmvet` (the zip's file name carries the version, the folder inside does not, to keep the paths short): **never unpack two versions into the same folder**, they would mix; unpack the new one somewhere else, or rename the old `sparmvet` folder first (for example to `sparmvet_old`).
2. Copy the folder `my_data` from the old folder into the new one. If you added recipes of your own, copy them from the old `recipes` folder too, and copy `sparmvet_settings.yaml` if you changed it.
3. Start the new version. A session made with another version of the app, of Python libraries or of the plotting library can be refused with a plain message that says why; the sessions made with the same version open as before.

## If it does not start

- The black window shows the reason in plain words; read its last lines.
- "Cannot write in ...": the folder is protected; choose another folder in `sparmvet_settings.yaml`.
- A slow first start is normal (up to two minutes on Windows): the app builds everything it needs. The black window says "still starting" while it works.
- "Path too long" while unpacking: unpack into a shorter folder (see way A, step 2).
- "This folder is too deep for Windows" when you start the app: the window says where to move the folder (for example `C:\sparmvet`), or to set `user_data` in `sparmvet_settings.yaml` to a short folder such as `C:/Users/<your name>/sparmvet_data/`. Nothing is lost: move the folder `my_data` along. How deep a folder may be, and why, is in `current_limits.md`, section "Length of names and folders (the Windows path limit)".
- The black window shows only the start text and errors. What the app does while it runs (a line for each table and plot, and the `[WARN]` notes about your data) is written to `my_data/SPARMVET-VIZ_APP/logs/console.log`; start with `--verbose-console` to see it in the window.
- The recipes folder is empty or wrong: the window says so and what to do (copy your recipes from the old copy into the folder it names).
- A PDF or Word report cannot be made on Linux: the zip brings the system libraries that its report browser needs; a Linux older than Ubuntu 22.04 (glibc 2.35) may still lack some, and the window names them.
- The documentation is part of the app: use the "Full Documentation" link in the app, or open the built documentation (`docs/_site/`, made by Quarto) in your browser.

## Licences

SPARMVET-VIZ is free software under the Apache License 2.0 (`LICENSE`, `NOTICE`: copyright 2026 Norwegian Veterinary Institute). The licences of the programs and libraries inside this release are in the folder `THIRD_PARTY_LICENSES/` (start with `README.md`), and where the example data comes from and under which licence is in `DATA_SOURCES.md`. The example data of the figshare recipe is credited in the Info panel of that recipe.
