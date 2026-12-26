"""Create a new schedule, then append selected test IDs at 5 events/s."""
import csv
import sys
import time

with open(sys.argv[1], "x", encoding="utf-8", newline="") as stream:
    writer = csv.writer(stream)
    writer.writerow(["index", "sample", "fixture"])
    stream.flush()
    input("Choose this CSV in the inspector at 10x, then press Enter here.")
    for i in range(30):
        writer.writerow([i, i % 2, ("lab-p3-braking-factors", "lab-p5-other-country")[i % 2]])
        stream.flush()
        time.sleep(0.2)
    writer.writerow(["END"])
