# NOVA Hardware Inventory

**Date:** 2026-12-30  
**Source:** `Get-ComputerInfo` / `Get-CimInstance` on each machine

## Machines

| Machine | OS | CPU | RAM | GPU | Storage | Role |
|---------|----|-----|-----|-----|---------|------|
| Main PC (this machine) | Windows 11 Home 10.0.26300 | Intel Core i7-14650HX (16c/24t) | 32 GB (2×16 GB Samsung DDR5-5600) | Intel UHD Graphics + NVIDIA GeForce RTX 5070 Laptop GPU (4 GB) | 1 TB Samsung NVMe | Build/development machine for NOVA; not runtime host when finished |
| Laptop 1 | Ubuntu 26.04.1 LTS | Intel Core i7-11800H | 16 GB DDR4-3200 | NVIDIA RTX 3050 Laptop, 4 GB VRAM | 512 GB SSD | Minecraft server priority; lightweight NOVA node only |
| Laptop 2 | Windows | AMD Ryzen 5 3500U + Radeon Vega Mobile | 8 GB | Radeon Vega | 256 GB SK hynix SSD | Light worker after upgrade |
| Laptop 3 | Windows TBD (HP Pavilion Notebook 8096 v89.25) | Intel Core i7-5500U (2c/4t) | 12 GB DDR3 | TBD (integrated) | ~931 GB (~17 GB used) | Role pending — likely too weak for central host |

## Main PC detail (inventoried 2026-12-30)

```
OsName: Microsoft Windows 11 Home 10.0.26300
WindowsProductName: Windows 10 Home
Processor: Intel(R) Core(TM) i7-14650HX
Cores: 16 | Logical processors: 24 | Max clock: 2200 MHz
Memory: 32 GB total (2× 17179869184 bytes, 5600 MT/s, Samsung)
Disk: SAMSUNG MZVL81T0HELB-00BH1, 1024203640320 bytes (~1 TB), fixed
GPU 1: Intel(R) UHD Graphics, 2 GB, RaptorLake-S Mobile
GPU 2: NVIDIA GeForce RTX 5070 Laptop GPU, 4 GB
```

## Notes

- **Main PC (i7-14650HX, 32 GB RAM, RTX 5070)** is the **build/development machine** for NOVA — not the runtime host when finished.
- **Laptop 3 (i7-5500U, 12 GB DDR3, ~931 GB)** is an older dual-core machine from ~2015. It is likely **too weak** to host central NOVA services (PostgreSQL, model runtime, API, dashboard).
- **Laptop 1** must keep Minecraft workloads first; NOVA node there stays lightweight.
- **Laptop 2 (Ryzen 5 3500U, 8 GB)** is also limited (8 GB RAM).

**Central host is currently undecided.** None of the inventoried machines are clearly ideal for running central NOVA services 24/7. Options:
1. Repurpose the main PC as host (contradicts "build-only" role).
2. Use Laptop 2 or Laptop 3 with heavy resource caps (likely painful given 8–12 GB RAM and older CPUs).
3. Procure dedicated homelab hardware (see Phase 10 roadmap).

Benchmark all candidates before deciding (ISSUE-002).

## Next steps (Phase 0)

- [ ] ISSUE-001 Inventory complete (this file)
- [ ] ISSUE-002 Benchmark all candidates and confirm central host
- [ ] ISSUE-003 Confirm protected main branch
- [ ] ISSUE-004 Set up Python + frontend + CI + secret scanning
- [ ] ISSUE-005 Write core ADRs
