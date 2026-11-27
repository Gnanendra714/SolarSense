# Dataset notes

`solarsense_historical_readings.csv` is the hardware dataset used in this project (741 readings from the supplied collection). The bundled anomaly models were trained using this dataset/prepared features.

The readings do not contain verified fault labels. Model flags are therefore statistical anomaly candidates, not confirmed failures. The training contamination setting (3%) is a configuration choice, not an observed fault rate.

Do not use simulated/legacy datasets or model-generated flags as ground-truth labels.
