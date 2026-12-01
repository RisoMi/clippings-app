"""统计 APK 体积构成：按 lib/<abi> / assets / dex / res 分组，并列出最大的文件。"""

import collections
import os
import sys
import zipfile

path = sys.argv[1] if len(sys.argv) > 1 else "build/app/outputs/flutter-apk/app-release.apk"
path = os.path.abspath(path)
z = zipfile.ZipFile(path)

groups = collections.defaultdict(lambda: [0, 0])  # compressed, uncompressed
for info in z.infolist():
    name = info.filename
    if name.startswith("lib/"):
        key = "/".join(name.split("/")[:2])
    elif "/" in name:
        key = name.split("/")[0]
    else:
        key = "(root)"
    groups[key][0] += info.compress_size
    groups[key][1] += info.file_size

total_c = sum(v[0] for v in groups.values())
total_u = sum(v[1] for v in groups.values())

mb = 1024 * 1024
print(f"APK: {path}")
print(f"文件大小 {os.path.getsize(path) / mb:.1f} MB｜条目压缩后 {total_c / mb:.1f} MB｜解压后 {total_u / mb:.1f} MB")
print()
print(f"{'分组':<34}{'压缩后':>10}{'解压后':>10}")
for key, (c, u) in sorted(groups.items(), key=lambda kv: -kv[1][0]):
    print(f"{key:<34}{c / mb:>9.1f}M{u / mb:>9.1f}M")

print()
print("最大的 15 个文件：")
for info in sorted(z.infolist(), key=lambda i: -i.compress_size)[:15]:
    print(f"{info.filename:<56}{info.compress_size / mb:>8.1f}M{info.file_size / mb:>8.1f}M")

abis = sorted({n.split("/")[1] for n in z.namelist() if n.startswith("lib/") and n.count("/") >= 2})
print()
print("包含架构:", ", ".join(abis) if abis else "(无 native so)")
