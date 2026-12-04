# Note for README.md: Cloud Rightsizing List

Things to know

- `get_rightsizing_scan_review` gives one rightsizing scan whole with each resource it found measured. A resource whose highest processor use was 5% or lower is idle and to shut down; one that is not idle, with processor and memory use both 40% or lower, is to resize to the size below its own; one that has run for fewer than 14 days is not measured; one already on the smallest size is a case the rules hold nothing for. The saving is counted for a month of 730 hours at the price list.
