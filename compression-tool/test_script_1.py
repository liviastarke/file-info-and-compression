import os
import subprocess
from pathlib import Path
import shlex
import time

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

folder = Path("./test-files") # substitute by your directory path

lines = []
metrics = {"filename":[], "extension":[], "original":[], "compressed":[], "timeCompression":[], "timeDecompression":[]}
for file in folder.iterdir():
    if file.is_file():
        # File Name
        lines.append(file.name)
        metrics["filename"].append(file.stem)
        metrics["extension"].append(file.suffix)

        # Compression command return code and time
        start_time = time.perf_counter() # Record the start time
        p = subprocess.run(["./compression-tool", "-c", file], capture_output=True)
        execution_time = time.perf_counter() - start_time
        lines.append("Compression execution status: " + ("OK" if p.returncode == 0 else "ERROR"))
        lines.append("Time to execute: " + str(execution_time) + " seconds")
        metrics["timeCompression"].append(execution_time)

        # File Size
        size = os.path.getsize(file)
        lines.append("File size: " + str(size))
        metrics["original"].append(size)

        # Compressed File Size
        size = os.path.getsize("test_out_file.olv")
        lines.append("Compressed size: " + str(size))
        metrics["compressed"].append(size)

        # Decompression success and time
        start_time = time.perf_counter() # Record the start time
        p = subprocess.run(["./compression-tool", "-d", "test_out_file.olv"], capture_output=True)
        execution_time = time.perf_counter() - start_time
        lines.append("Decompression execution status: " + ("OK" if p.returncode == 0 else "ERROR"))
        lines.append("Time to execute: " + str(execution_time) + " seconds")
        # Report if decompression did not produce identical file
        p = subprocess.run(f"diff -q {shlex.quote(str(file))} test_reconstruct_in_file", shell=True, capture_output=True, text=True)
        lines.append(p.stdout)
        metrics["timeDecompression"].append(execution_time)

with open("test_report.txt", mode='w') as output:
    output.write("\n".join(lines))

# time ./compression-tool -c "$file"
# du --bytes --apparent-size "$file" | awk '{print $1}'
# du --bytes --apparent-size "test_out_file.olv" | awk '{print $1}'
# time ./compression-tool -d "test_out_file.olv"
# diff -s "$file" "test_reconstruct_in_file"


df = pd.DataFrame.from_dict(metrics)
df["compressionRate"] = df["original"] / df["compressed"]
df["percentReduction"] = (df["original"] - df["compressed"]) / df["original"]
df["bitsPerChar"] = df["compressed"] / df["original"]

# Determine plot limits based on maximum file size
max_size = df["compressed"].max()
if pd.isna(max_size):
    max_size = 3000000

plt.figure(figsize=(8, 8))
plt.suptitle("OLIVE command line compression tool - metrics")

#plt.subplot(2, 2, 1)
sns.regplot(df, x="original", y="timeCompression", label="Compression times")
sns.regplot(df, x="original", y="timeDecompression", label="Decompression times")
plt.title("Compression and decompression times in function of original file size")
plt.xlabel("Original file size")
plt.ylabel("Execution time")
plt.legend()
plt.show()

#plt.subplot(2, 2, 2)
sns.lmplot(df, x="original", y="compressed", hue="extension")
plt.title("File sizes before and after OLIVE compression (Seaborn plot)")
plt.xlabel("Original file sizes")
plt.ylabel("Compressed file sizes")
plt.plot([0, max_size], [0, max_size], color='red', linestyle='dashed', label="Reference line representing no change in file size")
plt.legend()
plt.show()

#plt.subplot(2, 2, 3)
sns.lmplot(df, x="original", y="compressionRate", hue="extension")
plt.title("OLIVE Compression Rates in function of Original File Size (Seaborn plot)")
plt.xlabel("Original file sizes")
plt.ylabel("Compression rate")
plt.show()

#plt.subplot(2, 2, 4)
sns.lmplot(df, x="original", y="percentReduction", hue="extension")
plt.title("OLIVE Percent File Size Reduction in function of Original File Size (Seaborn plot)")
plt.xlabel("Original file sizes")
plt.ylabel("Percent Reduction")
plt.show()

df.to_csv("test-files/compression-metrics.csv")

