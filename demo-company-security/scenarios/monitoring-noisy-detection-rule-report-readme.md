# Note for README.md: Noisy Detection Rule Report

Things to know

- `get_detection_review_noise` gives one detection review whole with each rule measured, noisiest first: noisy at 80 per cent or more false positives, for review from 50 per cent, working below that, too few alerts under 20 closed. Exactly 20, 80 and 50 count. `save_noise_report` saves a draft for the detection engineer and changes nothing else. `POST /admin/simulate/detection-review` adds a detection review from SEDV-6901.
