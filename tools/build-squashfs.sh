#!/usr/bin/env bash
set -euo pipefail
target=${1:?Specify an absolute output directory}
mkdir -p "$target/bin" "$target/work" "$target/sources"
target=$(cd "$target" && pwd)
sources="$target/sources"
fetch() {
  local url=$1 file=$2 sha=$3
  if [[ ! -f "$file" ]]; then
    curl --fail --location --retry 2 "$url" -o "$file.partial"
    echo "$sha  $file.partial" | sha256sum -c -
    mv "$file.partial" "$file"
  fi
  echo "$sha  $file" | sha256sum -c -
}
fetch 'https://deb.debian.org/debian/pool/main/l/lzo2/lzo2_2.10.orig.tar.gz' "$sources/lzo.tar.gz" c0f892943208266f9b6543b3ae308fab6284c5c90e627931446fb49b4221a072
fetch 'https://codeload.github.com/plougher/squashfs-tools/tar.gz/refs/tags/4.7.5' "$sources/squashfs.tar.gz" 547b7b7f4d2e44bf91b6fc554664850c69563701deab9fd9cd7e21f694c88ea6
tar -xzf "$sources/lzo.tar.gz" -C "$target/work"
tar -xzf "$sources/squashfs.tar.gz" -C "$target/work"
(
  cd "$target/work/lzo-2.10"
  ./configure --prefix="$target/lzo" --disable-shared --enable-static
  make -j2
  make install
)
make -C "$target/work/squashfs-tools-4.7.5/squashfs-tools" -j2 GZIP_SUPPORT=0 XZ_SUPPORT=0 LZO_SUPPORT=1 LZ4_SUPPORT=0 ZSTD_SUPPORT=0 COMP_DEFAULT=lzo XATTR_SUPPORT=1 EXTRA_CFLAGS="-I$target/lzo/include" EXTRA_LDFLAGS="-L$target/lzo/lib" mksquashfs unsquashfs
install -m 0755 "$target/work/squashfs-tools-4.7.5/squashfs-tools/mksquashfs" "$target/bin/mksquashfs"
install -m 0755 "$target/work/squashfs-tools-4.7.5/squashfs-tools/unsquashfs" "$target/bin/unsquashfs"
