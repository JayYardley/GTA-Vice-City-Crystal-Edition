# Stock Rev0 hardware performance baseline

User-reported observations, 2026-12-16 NZ time, before Crystal Edition
enhancements. Preserve as a comparison baseline for the optimisation phase
after the Crystal Config menu. Free RAM readings are reported in MB as
displayed; exact byte counts, frame times and repeatability are not yet
measured here.

| Scenario | Free RAM | FPS |
| --- | ---: | ---: |
| Standing idle indoors | 19 MB | 30 |
| Pause menu | 14 MB | 30-31 |
| Standing idle outdoors | 12 MB | 30 |
| Running around (lowest recorded) | 4 MB | 30 |
| Driving | 3 MB | 29-30 |

Rapid camera rotation gradually reduces free RAM to 3-4 MB. While idle,
some memory is reclaimed very slowly: approximately one minute from 4 MB
to 5 MB free. Allocations appear dynamic. This is an observation, not a
verified leak or identified subsystem. 30 FPS appears very robust, with
explosion FX the principal observed cause of dips.

The user estimates that native 720p alone will cost at least 7 MB; this
exceeds observed minimum free RAM and is not yet a measured allocation
delta. Do not enable HD gameplay by default until stock 64 MB stress
tests demonstrate sufficient headroom and safe allocation failures.
Instrument streaming residency, pools, render targets/depth and texture
resources, actual free bytes, high-water marks, allocation failures and
reclamation timing before choosing reductions. Repeat identical camera,
driving, interior/exterior and explosion workloads. Measure uncapped
frame milliseconds and CPU/GPU bottlenecks before claiming 60 FPS
feasibility. Stock capped 30 FPS does not prove a 16.67 ms frame budget.
Protect original assets, saves and gameplay; no new performance patch
or independently measured result in this change.
