# Offline ML experiment

Python script that groups login events into five-minute windows per source, trains Isolation Forest on normal windows, and scores it against the detection rules on the same held-out windows.

Reports precision, recall, false alerts and missed detections for both methods. Not used by the live dashboard.

Owner: data and ML lead.
