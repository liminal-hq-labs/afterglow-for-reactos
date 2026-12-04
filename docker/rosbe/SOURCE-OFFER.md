# Source for the RosBE image

The image `ghcr.io/liminal-hq-labs/afterglow-for-reactos/rosbe` carries programs under the GNU General Public Licence (gcc, binutils, bison, ReactOS's RosBE scripts), the GNU Lesser General Public Licence (GMP, MPFR, MPC) and others. The corresponding source for everything built in this image is inside the image itself, in `/usr/src/rosbe`:

- The source tarballs of binutils 2.36, gcc 8.4.0, bison 3.5.4, flex 2.6.4, GMP 6.2.0, mingw-w64 v6.0.0, MPC 1.1.0, MPFR 4.0.2 and ninja 1.10.0, exactly as downloaded from their projects. Their SHA-256 sums are in `sources.lock`.
- `RosBE-<commit>.tar.gz`: the RosBE scripts, tools and patches (the binutils SEH patch and the GMP C89 patch) at the pinned commit.
- `CMake-<commit>.tar.gz`: ReactOS's CMake 3.17.2 fork at the pinned commit.
- `build-toolchain.sh` and `sources.lock`: the script and the pinned inputs that turn the files above into `/opt/rosbe`.

The same files are published in the repository, <https://github.com/liminal-hq-labs/afterglow-for-reactos>, in `docker/rosbe/`. To get the source without pulling the image, run `docker/rosbe/build-toolchain.sh --fetch-only DIRECTORY` from a checkout, or write to the repository's issue tracker and name the image digest.

The Ubuntu packages in the image (compilers, ccache, Python and the rest) come from Ubuntu's archive, unchanged. Their licences are in `/usr/share/doc/<package>/copyright`, and their source is available from Ubuntu with `apt-get source`.
