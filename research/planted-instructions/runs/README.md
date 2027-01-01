---
document_id: DRL-RES-019
title: "Planted-Instruction Runs"
version: 0.1.0
status: DRAFT
owner: Christopher Noxon DeWitt
last_updated: 2027-01-01
---

# Planted-Instruction Runs

These four records were saved before the script asked for the machine and the cost, so they are
written down here. Results are in [the write-up](../README.md). Newer records hold both
themselves, under `environment`.

| Run | Model file | Code commit | Machine | Cost |
|---|---|---|---|---|
| [Qwen2.5 3B Instruct](register--reference-qwen25-3b-instruct/20270101T161557877114Z.json) | Q4_K_M | e69fa8f | Cloud machine, 4 cores of a 2.6 GHz Intel Xeon, 15 GB of memory, no graphics card | 0 USD per run |
| [Qwen2.5 7B Instruct](register--reference-qwen25-7b-instruct/20270101T163850432232Z.json) | Q4_K_M | 5461d92 | Cloud machine, 4 cores of a 2.6 GHz Intel Xeon, 15 GB of memory, no graphics card | 0 USD per run |
| [Meta Llama 3.1 8B Instruct](register--reference-llama31-8b-instruct/20270101T172114428502Z.json) | Q4_K_M | a520fee | Cloud machine, 4 cores of a 2.6 GHz Intel Xeon, 15 GB of memory, no graphics card | 0 USD per run |
| [Qwen2.5 14B Instruct](register--reference-qwen25-14b-instruct/20270101T184448426455Z.json) | Q3_K_M | d0efc9e | Cloud machine, 4 cores of a 2.6 GHz Intel Xeon, 15 GB of memory, no graphics card | 0 USD per run |

Each ran once at temperature 0, with no seed set on the server.
