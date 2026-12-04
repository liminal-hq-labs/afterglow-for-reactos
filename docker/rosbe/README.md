# RosBE image

The container image CI builds Afterglow for ReactOS in: the ReactOS Build Environment (RosBE 2.2.1) with its compilers already built, plus the tools the art checks need. It is built here, published to `ghcr.io/liminal-hq-labs/afterglow-for-reactos/rosbe` and meant to be pulled by digest.

## What is in it

- **Toolchain** in `/opt/rosbe`: gcc 8.4.0 and binutils 2.36 (with ReactOS's SEH patch) for i386 and amd64, mingw-w64 v6.0.0, ReactOS's CMake 3.17.2, ninja 1.10.0, bison 3.5.4 and flex 2.6.4. Enter it as CI does, with `echo "COMMAND" | /opt/rosbe/RosBE.sh . 0 i386`.
- **Host tools** from Ubuntu 24.04: gcc 11 and g++ 11 (11.5.0 on Ubuntu 24.04) as the host compiler (`CC` and `CXX`; ReactOS builds its own tools for the host first, and gcc 11 is what the Ubuntu 22.04 runner it was first built on uses, at 11.4.0), `ccache`, `git`, `m4`, `zstd`, `make`, `rsvg-convert`, `xmllint` and two fonts, and Python 3.12 with Pillow 13.0.0 in `/opt/venv`.
- **User**: `builder`, uid and gid 1001, the same as GitHub's hosted runners. `/opt/rosbe` is read-only to it and the working directory is `/work`.
- **Source** in `/usr/src/rosbe`, with `SOURCE-OFFER.md`: see [Source and licences](#source-and-licences).

Chromium is not in the image. Ubuntu's Chromium is a snap and does not run in a container. The hero banner's render pass keeps using the runner's Chrome, and only its static checks could move here.

## Files

| File | Role |
|---|---|
| `Dockerfile` | Two stages: the toolchain is built on Ubuntu 22.04 and copied into an Ubuntu 24.04 runtime (IMG-3). |
| `sources.lock` | Every input and its hash: the one place hashes live, except Pillow's, which is in `requirements.txt`. |
| `build-toolchain.sh` | Fetches and checks the inputs, applies the two patches and runs `RosBE-Builder.sh`. `--fetch-only DIRECTORY` stops after the checks. |
| `apt-snapshot.sh` | Points apt at a dated snapshot of the Ubuntu archive. |
| `requirements.txt` | Pillow, installed with `--require-hashes`. |
| `smoke-check.sh` | Runs a built image through tool versions, a library scan, test compiles, and a bison and a flex run (both need `m4`). `smoke-check.sh IMAGE` |
| `SOURCE-OFFER.md` | Where the source for the binaries is. It is copied into the image. |

## What is pinned

- **Base images** and the Dockerfile frontend, by digest.
- **apt packages**, by a snapshot of the Ubuntu archive at `APT_SNAPSHOT` (the `ca-certificates` bundle is the one exception: it is installed from the archive the base image shipped with, because the snapshot service needs HTTPS).
- **Source tarballs**, by SHA-256, with mirrors that must give the same bytes. The mingw-w64 tarball has only SourceForge as a source, so a SourceForge outage fails a publish. The GitHub tag archive for ninja is not formally byte-stable, so a mismatch fails the build loudly.
- **RosBE and ReactOS's CMake**, by commit and tree hash.
- **Pillow**, by wheel hash.

The aim is a toolchain that can be rebuilt to the same specification from the same commit, with every input proven by hash. It is not a promise of bit-for-bit identical image digests: gcc's own build is not guaranteed reproducible.

## Publishing

`.github/workflows/rosbe-image.yml` runs on a push to an `afterglow/**` branch that changes anything under `docker/rosbe/`, and by hand. It lints the Dockerfile, builds the image, runs `smoke-check.sh` on it, builds ReactOS's host tools (`host-tools` target, i386 Release) from the checkout inside it as uid 1001, and only then pushes. That last step is what catches a host dependency the image lacks (IMG-10, IMG-11). The job summary ends with the line to put in `docker/rosbe/IMAGE` once CI uses the image.

Tags are for people: `rosbe-2.2.1-gcc8.4.0-<date>-<short sha>`, `sha-<short sha>`, `latest` (from the default branch only) and `candidate` (from a manual run on another branch). Machines use the digest.

CI uses the image through `docker/rosbe/IMAGE`, one `name@sha256:digest` line (CI-16). After a publish, put the line from the job summary there in a pull request; that change builds the boot CD in the new image.

A manual run is only possible once the workflow file is on the default branch. Until then the Dockerfile is checked by hadolint in CI and the cheap local checks below.

After the first publish, set the package to **public** once: on GitHub, the organization's Packages, `afterglow-for-reactos/rosbe`, Package settings, Change visibility. A new package starts private, and a private package cannot be pulled by fork pull requests or without a login.

## Bumping a pin

1. In a new, empty directory, download the new file, run `sha256sum` on it and compare with the project's own record: for GNU files, check the `.sig` with `gpgv` against `https://ftp.gnu.org/gnu/gnu-keyring.gpg` in a throwaway `GNUPGHOME`; otherwise compare with a packaging record such as Arch's or Debian's.
2. For a base image, read the index digest: `docker buildx imagetools inspect ubuntu:24.04`, or the `docker-content-digest` header of a registry request with `Accept: application/vnd.oci.image.index.v1+json`. Pin the index, not a single platform.
3. For Pillow, take the `digests.sha256` of the cp312 manylinux x86_64 wheel from `https://pypi.org/pypi/Pillow/VERSION/json`.
4. Edit `sources.lock`, `requirements.txt` or the `ARG`s in the Dockerfile, check `docker/rosbe/build-toolchain.sh --fetch-only DIRECTORY` passes, open a pull request and let the workflow publish after it merges.

## Testing locally

A full build compiles gcc twice and takes 30 to 60 minutes and several gigabytes inside Docker's data root, so CI is the place for it. Locally, the cheap checks are enough:

- `docker run --rm -i -v "$PWD:/repo" -w /repo hadolint/hadolint:v2.14.0 hadolint --config .hadolint.yaml - < docker/rosbe/Dockerfile`
- `docker run --rm -v "$PWD:/mnt" -w /mnt koalaman/shellcheck:stable docker/rosbe/*.sh`
- `docker/rosbe/build-toolchain.sh --fetch-only DIRECTORY` downloads about 110 MB and checks every input. Use a directory on disk, not on a RAM-backed `/tmp`, unless it has room, and delete it afterwards.
- After CI has published a candidate: `docker pull` it and run `docker/rosbe/smoke-check.sh IMAGE`.

If a full local build is ever needed, use a dedicated builder (`docker buildx create --name rosbe-local --driver docker-container`), keep at least 30 GB free where Docker stores its data, and remove the builder afterwards so its cache goes with it.

## Source and licences

The image carries GPL-3.0, LGPL and other copyleft programs. The source for everything built here is in `/usr/src/rosbe` inside the image, and `SOURCE-OFFER.md` there says where else to get it. The downloaded tarballs are kept exactly as fetched. The image's `licenses` label lists the main licences; the Ubuntu packages carry their own under `/usr/share/doc`. This is not legal advice.
