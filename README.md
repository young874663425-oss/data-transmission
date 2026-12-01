# Data Transmission — Discrete Bit Loading

This is the Track D project for Computational Methods and Algorithms.
It reproduces the greedy marginal-energy allocation step associated with
Campello's *Practical Bit Loading for DMT*. The goal is to maximize the number
of bits allocated across the tones of a discrete multitone (DMT) system,
subject to a total energy budget and a per-tone bit cap.

The baseline scans all eligible tones to find the cheapest next bit. The
modified version uses a min-heap to make the same selection. Both methods
use the same energy model, update rule, and tie-breaking rule. When two
increments have the same cost, the tone with the lower index is selected.
The scan version serves as the ablation with heap-based selection disabled.

## Project structure

| Path | Purpose |
| --- | --- |
| [`src/baseline.py`](src/baseline.py) | Scan-based allocation and checks against hand-worked examples and exhaustive search |
| [`src/modified.py`](src/modified.py) | Min-heap allocation, comparison checks, and optional heap phase timing |
| [`src/data.py`](src/data.py) | Seeded synthetic multipath channel generation |
| [`verify_allocations.py`](verify_allocations.py) | Allocation checks and representative per-tone figure |
| [`run_experiments.py`](run_experiments.py) | Quick example and full paired benchmark |
| [`analyze_results.py`](analyze_results.py) | Paired runtime summaries, bootstrap confidence intervals, and figures |
| [`results/`](results/) | Benchmark records, summary tables, and figures |

## Installation

The project was tested on Windows with Python 3.13.9. The benchmark machine
has a 12th Gen Intel Core i5-12500H processor. The main dependencies are
NumPy 2.5.5 and Matplotlib 3.11.2. The full set of pinned dependencies is
recorded in [`requirements.txt`](requirements.txt).

Open PowerShell and run:

```powershell
git clone https://github.com/young874663425-oss/data-transmission.git
cd data-transmission
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Run the commands below from the repository root. They call the virtual
environment's Python executable directly.

## Quick example and verification

```powershell
.\.venv\Scripts\python.exe .\run_experiments.py
.\.venv\Scripts\python.exe .\src\baseline.py
.\.venv\Scripts\python.exe .\src\modified.py
.\.venv\Scripts\python.exe .\verify_allocations.py
```

The quick example runs both methods on a 64-tone channel with seed 0.
Both methods allocate 107 bits using the true channel-quality vector and
111 bits using the estimated vector. Each pair should match tone by tone
and satisfy the energy budget for its supplied input.

The verification scripts check hand-worked cases, agreement with exhaustive
search on a small problem, and agreement between the scan and heap versions.
`verify_allocations.py` also checks output shape, integer bit counts,
per-tone caps, energy feasibility, and preservation of the input arrays.

## Reproduce the full benchmark and figures

```powershell
.\.venv\Scripts\python.exe .\run_experiments.py --final
.\.venv\Scripts\python.exe .\analyze_results.py
```

The benchmark writes the per-case records. The analysis script reads those
records and regenerates the summary tables and runtime figures. The
representative allocation figure is generated separately by
`verify_allocations.py`.

### Expected output and approximate runtime

The times below are estimates for planning a run. Package download time
depends on the network and cache. Benchmark timings vary with hardware and
system load.

| Command or script | Approximate time | Expected output |
| --- | --- | --- |
| `git clone` | Usually seconds, depending on the connection | Local `data-transmission` directory |
| `python -m venv .venv` | Several seconds | `.venv` directory |
| `pip install -r requirements.txt` | Seconds to a few minutes | Dependencies installed in `.venv` |
| `run_experiments.py` | A few seconds | `Saved 4 rows`, followed by `All allocations match and are within budget.` Writes [`smoke.csv`](results/smoke.csv). |
| `src/baseline.py` | Typically under a second | `All baseline checks passed.` |
| `src/modified.py` | Typically under a second | `Heap and scan allocations match.` |
| `verify_allocations.py` | A few seconds | `Allocation and input-mutation checks passed.` Writes [`allocation_example.png`](results/allocation_example.png). |
| `run_experiments.py --final` | About two minutes, estimated from the recorded per-case runtimes and repetition count | `Saved 320 rows`, followed by `All allocations match and are within budget.` Writes [`final.csv`](results/final.csv). |
| `analyze_results.py` | A few seconds | `Analyzed 160 pairs across 8 groups.` Writes [`summary.csv`](results/summary.csv), [`heap_phases.csv`](results/heap_phases.csv), [`runtime_normal.png`](results/runtime_normal.png), and [`runtime_stress.png`](results/runtime_stress.png). |

## Experimental design

The synthetic data generator draws eight complex multipath coefficients with
average powers that decay with delay. A fast Fourier transform (FFT) gives
the frequency response across the tones. The true channel-quality vector,
`g_true`, uses the simulated response and the known noise variance of 0.1.
The estimated vector, `g_hat`, uses 20 noisy unit-pilot observations and
independent noise-only samples for noise-variance estimation.

Seed 0 is used for development checks and the representative figure. The
formal test uses separate seeds and 20 independent channel realizations per
tone count. The three tone counts show how runtime changes as the number of
candidates increases.

| Condition | Tones | Seeds | Total energy budget |
| --- | ---: | --- | --- |
| Normal | 64 | 1000–1019 | `1 × tones` |
| Normal | 256 | 2000–2019 | `1 × tones` |
| Normal | 1024 | 3000–3019 | `1 × tones` |
| Low-budget stress test | 1024 | 3000–3019 | `0.001 × tones` |

The stress test reuses the same 1024-tone channels and changes the budget
to reduce the number of allocation steps. Both implementations use a gap
factor of 2 and a cap of 8 bits per tone. Each pair receives the same
channel-quality vector and settings. The benchmark uses fixed settings and
has no training or validation-based tuning step.

After a warm-up, each algorithm is timed seven times per case. The median
is recorded as that case's runtime. Total runtime includes allocator
initialization and bit allocation. Channel generation and file writing
take place outside the timed calls. Heap setup and allocation are also
measured separately.

The primary metric is the paired runtime saving, defined as scan time minus
heap time in milliseconds. A positive value favors the heap. The analysis
reports the mean paired saving and a 95% bootstrap confidence interval
based on 10,000 resamples of channel-level differences within each group.
It also records total bits, energy used, budget feasibility, and exact
per-tone agreement.

## Findings and limitations

The two methods produced identical per-tone allocations and met the
corresponding energy budget in all 160 paired comparisons. The heap was
faster in all 160 comparisons. Under the normal budget at 1024 tones, the mean
saving was 362.39 ms with `g_true` and 368.63 ms with `g_hat`.

At 1024 tones, heap setup took about 0.16 ms under both budgets. The lower
budget led to fewer bit allocations, so the median share of the measured
heap phase time spent on setup rose from about 9% to 91–94%. The heap still
saved time in that stress test, with a smaller absolute saving.

The measured speed gains depend on the tested Python implementations,
hardware, and workload. The channel data are synthetic. When the algorithm
uses `g_hat`, the energy feasibility check applies to the estimated channel
model. Transmission error rates were outside the experimental scope.

## Interface

Run the project through the PowerShell commands above. The scripts save
figures as PNG files for viewing in VS Code or an image viewer.

## References and assistance

- J. Campello, [Practical Bit Loading for DMT](https://doi.org/10.1109/ICC.1999.765384),
  IEEE International Conference on Communications, vol. 2, pp. 801–805, 1999.
- EEP55C36 Final-project Mathematical Guide, Track D, *Data Transmission:
  Discrete Bit Loading*. The guide informed the marginal-energy allocation
  procedure, the synthetic channel generator, and the priority-queue modification.


I used AI assistance to understand the assignment requirements and the
bit-loading algorithm, draft and explain parts of the code, and implement
the min-heap modification. I also used AI to refine the wording of the
report and README.
I ran the verification checks and benchmarks in my local project environment,
reviewed the generated data and figures, and committed the project files
in stages.