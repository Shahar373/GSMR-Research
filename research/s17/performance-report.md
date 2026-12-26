# S17 performance report: Desktop Analyzer 0.5.0

All figures are measurements unless a sentence says "estimate". Percentiles use the nearest-rank method. Raw data: [reader.json](results/reader.json), [gui.json](results/gui.json), [replay-clock.json](results/replay-clock.json), [soak.json](results/soak.json).

| Environment | |
|---|---|
| Processor, memory | Intel Xeon 2.30 GHz, 4 logical processors, 15 GB (virtual machine) |
| System | Linux 6.18, Python 3.12.3 |
| Libraries | PySide6 6.12.1, NumPy 2.5.5, pyqtgraph 0.14.0 |
| Display | Qt offscreen, window 1040 x 720, scale 1 |

CPU is given as a share of one processor: 1.0 means one processor is fully used.

## Summary

| Question | Result |
|---|---|
| Is the reader fast enough? | Yes. 10,000 rows in about 0.08 to 0.10 s, about 0.75 s with decoding |
| Are events lost or repeated? | No, in any run with valid input |
| Does playback hold 1, 2, 5 and 10 per second? | Yes with a small table. No with a long one: 5.5 per second at 5,100 rows, 3.0 at 9,800 (S17-02) |
| Does memory grow? | By about 2.7 kB per row, 27 MB for 10,000 rows |

## Reader at 10,000 rows

Without a window. Range of 5 runs.

| | Reader only | Reader and decoder |
|---|---|---|
| Events per second | 97,500 to 122,500 | 12,900 to 13,450 |
| One poll, p50 | 7.7 to 9.8 µs | 12.8 to 13.1 µs |
| One poll, p95 | 8.5 to 12.2 µs | 16.0 to 17.6 µs |
| One poll, p99 | 19 to 40 µs | 32 to 34 µs |
| One poll, longest | 46 to 191 µs | 69 to 887 µs |
| Decoding, p50 / p95 / p99 | | about 51 / 130 / 222 µs |
| Memory growth | up to 0.2 MB | up to 0.1 MB |
| Lost / repeated / out of order | 0 / 0 / 0 | 0 / 0 / 0 |

A poll of a file without a new row takes 4.8 µs (p50) and 5.4 µs (p95). The reader opens the file at every poll. This is not a cost worth changing.

## LAB LIVE feed

10,000 events through the source and its queue, without a window. Age is the time from writing to delivery.

| | All at once | 1,000 per second |
|---|---|---|
| Events per second | 16,900 | 998 |
| Age p50 / p95 / p99 | 305 / 504 / 505 ms | 26 / 42 / 42 ms |
| CPU | 0.60 | 0.06 |
| Dropped / missing / rejected | 0 / 0 / 0 | 0 / 0 / 0 |

## GUI playback

### Cadence with a small table

The application's own timer, 8 s for each speed. The loop gap is the time between two ticks of a 5 ms timer; larger values mean the window was busy.

| Requested | Played per s | Interval p50 | p95 | p99 | Loop gap p95 | Loop gap p99 | CPU |
|---|---|---|---|---|---|---|---|
| 1 per s | 1.000 | 1000.6 ms | 1001.7 ms | 1001.7 ms | 5.5 ms | 5.6 ms | 0.05 |
| 2 per s | 2.000 | 499.9 ms | 500.9 ms | 500.9 ms | 5.5 ms | 7.3 ms | 0.06 |
| 5 per s | 5.000 | 199.8 ms | 203.0 ms | 204.1 ms | 5.5 ms | 14.0 ms | 0.09 |
| 10 per s | 10.000 | 100.0 ms | 102.1 ms | 106.6 ms | 9.5 ms | 16.0 ms | 0.15 |

At 1 and 2 per second there are only 6 and 14 intervals, so p95 and p99 equal the longest one.

### Cadence as the table grows

Requested: 10 per second.

| Rows in the table | Played per s | Interval p50 | p95 | p99 | Loop gap p95 | CPU |
|---|---|---|---|---|---|---|
| 100 | 10.0 | 99.9 ms | 102.4 ms | 103.5 ms | 14.2 ms | 0.19 |
| 5,100 | 5.5 | 164.3 ms | 252.5 ms | 261.9 ms | 253.0 ms | 0.99 |
| 9,800 | 3.0 | 301.4 ms | 463.8 ms | 540.4 ms | 463.1 ms | 1.00 |

### Cost of one repaint after a new row

20 samples at each size. "Uniform" is the same application with `setUniformRowHeights(True)` set by the benchmark.

| Rows | As delivered, p50 | As delivered, p95 | Uniform, p50 | Uniform, p95 |
|---|---|---|---|---|
| 0 | 4.6 ms | 5.2 ms | 6.5 ms | 8.6 ms |
| 1,000 | 41.0 ms | 51.5 ms | 6.5 ms | 8.9 ms |
| 2,000 | 101.0 ms | 106.9 ms | 6.9 ms | 8.0 ms |
| 4,000 | 114.4 ms | 163.8 ms | 4.7 ms | 5.8 ms |
| 6,000 | 182.6 ms | 212.3 ms | 5.0 ms | 6.4 ms |
| 8,000 | 277.7 ms | 359.2 ms | 5.7 ms | 8.0 ms |
| 9,975 | 378.0 ms | 458.2 ms | 5.2 ms | 5.9 ms |

Two complete runs were made. In the first, a repaint cost 285 ms (p50) at 9,975 rows, not 378 ms. The figures vary by about a third from run to run, but the growth with the number of rows was the same.

### Other figures

| | As delivered |
|---|---|
| Work for one row without painting, p50 / p95 / p99 | 2.6 / 4.1 / 5.4 ms |
| Rows per second without painting | 365 |
| Memory growth over 10,000 rows | 26.8 MB |
| Reset of 10,000 rows | 90 ms |
| Lost / repeated / out of order | 0 / 0 / 0 |

Memory growth of the uniform run is not comparable. It ran second in the same process and reused memory of the first run.

## Opening an experiment with a distant time stamp

| Last event | Longest stop | Errors |
|---|---|---|
| the same day | 0.10 s | 0 |
| 1 day | 0.22 s | 0 |
| 10 days | 1.28 s | 0 |
| 40 days | 5.33 s | 3 |
| `start_utc_us` 0 | request for 13.4 GiB | 5 |

See S17-03 in the [bug register](bug-register.md#s17-03-one-distant-time-stamp-makes-an-experiment-unusable).

## Long run

One run of 17 minutes in real time, with nothing else running on the machine. In one program: the main window with its simulation, the RF window with its SIMULATION source, and playback at 10 per second of a schedule that another thread was still writing in random pieces.

| Result | |
|---|---|
| Rows played in 17 minutes | **6,413 of 10,000** |
| Lost / repeated / out of order among them | 0 / 0 / 0 |
| Events of the main simulation / dropped | 7,784 / 0 |
| Unhandled errors, warnings | 0, 0 |

Each line covers the 30 s before it.

| Time | Rows | Played per s | Interval p50 | p95 | p99 | CPU | Memory | Memory of the RF process |
|---|---|---|---|---|---|---|---|---|
| 0.5 min | 299 | 9.9 | 100 ms | 115 ms | 123 ms | 0.76 | 188 MB | 86 MB |
| 1.5 min | 899 | 10.0 | 100 ms | 112 ms | 120 ms | 0.92 | 190 MB | 87 MB |
| 3 min | 1,779 | 9.3 | 107 ms | 134 ms | 149 ms | 1.01 | 194 MB | 87 MB |
| 6 min | 3,118 | 6.5 | 143 ms | 200 ms | 204 ms | 1.02 | 198 MB | 87 MB |
| 10.5 min | 4,589 | 5.1 | 185 ms | 259 ms | 277 ms | 1.02 | 205 MB | 87 MB |
| 16.5 min | 6,304 | 4.4 | 226 ms | 239 ms | 329 ms | 1.02 | 212 MB | 87 MB |

- The speed fell below 10 per second from about 1,700 rows, earlier than in the window alone, because the other windows need processor time too.
- Memory grew by 23 MB, in step with the rows of the table and the events of the main simulation. The RF process did not grow.
- The end of the schedule was not reached, so a complete integrated run of 10,000 rows was not observed. The prototype was not tested in a long run.

## Windows and memory

The ETCS window was opened and closed 31 times. Memory went from 147.7 MB to 160.3 MB over the first 10 times and was 160.4 MB at the end. No window was left behind.
