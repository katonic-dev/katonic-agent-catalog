# Note for README.md: Cloud Posture Finding Triage

Things to know

- `get_posture_scan_findings` gives one scan whole with each finding ranked: exposed with sensitive data, exposed, sensitive data or routine, with its owner and fix. A path counts as exposed only where it starts at the internet. `save_posture_triage_list` saves a draft for the vulnerability management lead and changes nothing else. `POST /admin/simulate/posture-scan` adds a scan from SECS-9391.
