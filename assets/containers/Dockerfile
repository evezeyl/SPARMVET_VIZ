# SPARMVET-VIZ demo image: HOME and GALLERY, the demo configuration and recipes, the documentation (offline). Issue #90, part of #93.
#
# This file is not built from the root of the repository. Its build context is the folder that
#   ./.venv/bin/python assets/scripts/build_portable_release.py --flavour container --image sparmvet-demo:<tag>
# lays out from the one list of what ships (release/profile.toml, flavour "container") together with requirements.txt, the locked
# libraries of uv.lock with the hash of every wheel. So the image holds exactly what the zip of the portable release holds, and no
# second list of files exists. Built from the root of the repository this file stops at the first COPY (there is no requirements.txt there).
# Steps and the commands to run the image: docs/deployment/portable_release.qmd (users), docs/deployment/release_howto.qmd (makers).
#
# Folders inside the container (each can be a mount):
#   /sparmvet/app        the app (do not mount)
#   /sparmvet/my_data    sessions, saves, uploaded data, logs and exports: mount it, or they are lost when the container is removed
#   /sparmvet/recipes    the recipes; an empty folder is filled with the demo recipes at the start
#   /sparmvet/settings   optional: put sparmvet_settings.yaml here (or set SPARMVET_DEPLOYMENT) to replace the built-in settings
#
# The label image.licenses names the licence of OUR software only (Apache-2.0, copyright 2026 Norwegian Veterinary Institute: /sparmvet/app/LICENSE and NOTICE).
# The third-party parts keep their own licences: /sparmvet/app/THIRD_PARTY_LICENSES/README.md (the Python packages, Quarto and its programs, the vendored JavaScript),
# /sparmvet/app/DATA_SOURCES.md (the example data), and for the Debian base /usr/share/doc/<package>/copyright and the Python licence /usr/local/lib/python3.14/LICENSE.txt.
# The label image.source tells ghcr.io which repository the package belongs to (the package is linked to it).
# The base image is pinned by its digest (the index of python:3.14-slim, Python 3.14, Debian). To move to a newer one:
#   skopeo inspect --raw docker://docker.io/library/python:3.14-slim | sha256sum      (then write the new digest below and rebuild)
FROM python:3.14-slim@sha256:f57c4c23b985d95deea5bc5249e2f9c8a512b4cc9d5d3fd31900cbd2f5f0a604

ARG APP_VERSION=unknown
ARG GIT_COMMIT=unknown
LABEL org.opencontainers.image.title="SPARMVET-VIZ demo" \
      org.opencontainers.image.description="SPARMVET-VIZ demo: HOME and GALLERY, the demo recipes, the documentation" \
      org.opencontainers.image.version="${APP_VERSION}" \
      org.opencontainers.image.revision="${GIT_COMMIT}" \
      org.opencontainers.image.licenses="Apache-2.0" \
      org.opencontainers.image.vendor="Norwegian Veterinary Institute" \
      org.opencontainers.image.documentation="https://github.com/evezeyl/SPARMVET_VIZ/tree/main/docs/deployment" \
      org.opencontainers.image.source="https://github.com/evezeyl/SPARMVET_VIZ" \
      io.github.evezeyl.sparmvet.third-party-licenses="/sparmvet/app/THIRD_PARTY_LICENSES/README.md"

ENV PYTHONUNBUFFERED=1 \
    PYTHONUTF8=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONNOUSERSITE=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1 \
    HOME=/tmp/sparmvet-home \
    XDG_CACHE_HOME=/tmp/sparmvet-home/.cache \
    XDG_CONFIG_HOME=/tmp/sparmvet-home/.config \
    XDG_DATA_HOME=/tmp/sparmvet-home/.local/share \
    MPLCONFIGDIR=/tmp/sparmvet-home/matplotlib

# Any user id (D-1099: OpenShift, Galaxy, `--user`, `--userns keep-id`): the home folder, the cache, config and data folders of the programs (Quarto, Deno, the headless browser, the plot library) are all
# below /tmp/sparmvet-home, which allows everyone below; the start makes the folders that are missing (release/container_start.py, ensure_runtime_folders), also on a tmpfs /tmp of a read-only image.
# The system libraries of the headless browser that draws the diagram of the PDF and Word reports (D-1106: chromium/, Google's chrome-headless-shell; it links these Debian
# libraries and reads fonts through fontconfig, so a font is needed for the text of the diagram: the DejaVu font that chromium/fonts brings, see release/chromium.toml [fonts]; fonts-liberation, SIL OFL licence, stays as the image's own font). They are Debian packages from the base image's own
# repository, installed at build time (needs the internet then, like pip); nothing is installed when the container runs. The licence of each is /usr/share/doc/<package>/copyright.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libnss3 libnspr4 libatk1.0-0t64 libatk-bridge2.0-0t64 libatspi2.0-0t64 libdbus-1-3 libexpat1 libgbm1 libglib2.0-0t64 \
       libx11-6 libxcb1 libxcomposite1 libxdamage1 libxext6 libxfixes3 libxrandr2 libxkbcommon0 libasound2t64 fonts-liberation \
    && rm -rf /var/lib/apt/lists/*

# The locked libraries first (this layer is reused until the lock changes). Every wheel is checked against its hash; only wheels, nothing is compiled.
COPY requirements.txt /tmp/requirements.txt
RUN pip install --require-hashes --only-binary=:all: -r /tmp/requirements.txt \
    && rm /tmp/requirements.txt \
    && python -m compileall -q -j 0 --invalidation-mode checked-hash /usr/local/lib/python3.14/site-packages

# The app: everything the build context holds (the context is the release profile's list, never the repository).
COPY . /sparmvet/app
RUN python -m compileall -q -j 0 --invalidation-mode checked-hash /sparmvet/app/app /sparmvet/app/libs \
    && rm /sparmvet/app/Dockerfile \
    && mkdir -p /sparmvet/my_data /sparmvet/recipes /sparmvet/settings /tmp/sparmvet-home \
    && chmod 0777 /sparmvet/my_data /sparmvet/recipes /tmp/sparmvet-home \
    && groupadd --gid 10001 sparmvet \
    && useradd --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin sparmvet

# Not root (uid 10001). A mounted folder must be writable by the user the container runs as: run it as your own user
# (rootless podman: --userns=keep-id:uid=10001,gid=10001; docker on Linux: --user "$(id -u):$(id -g)"; Fedora and RHEL also need :Z after each
# mounted folder). The start text says so when the folder is not writable. Without any mount, any user works: the folders /sparmvet/my_data and /sparmvet/recipes allow everyone.
# The name and tag the image is known by, written in the record of every export (image_ref). Given by the build script (--image, --image-ref); empty in a build made by hand,
# and the export then says that it could not record it. Last, so that a new tag does not rebuild the layers above.
ARG IMAGE_REF=
ENV SPARMVET_IMAGE_REF="${IMAGE_REF}"
USER 10001:10001
WORKDIR /sparmvet/app
EXPOSE 8000
# Isolation (D-1081): the app runs only with the Python and the libraries inside the image. -I = no user site-packages (Apptainer binds the home of the
# computer, and its ~/.local would otherwise come first), no PYTHONPATH and no PYTHONHOME from the host, nothing from the current folder; -X utf8, -B and -u
# are the three settings -I would otherwise ignore from the variables above. PYTHONNOUSERSITE above covers the programs the app starts.
ENTRYPOINT ["python", "-I", "-X", "utf8", "-B", "-u", "/sparmvet/app/container_start.py"]
