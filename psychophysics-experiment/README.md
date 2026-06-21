# 🧠 Psychophysics Experiment — AI vs. Real Image Detection

A 4-state Tkinter state machine for running controlled psychophysics trials measuring human ability to distinguish AI-generated images from real photographs.

## Trial Loop (State Machine)

```
┌──────────────┐    500ms     ┌──────────────┐   Key Press   ┌──────────────┐   Button Click  ┌──────────────┐
│  State 1:    │ ──────────►  │  State 2:    │ ────────────► │  State 3:    │ ──────────────► │  State 4:    │
│  Fixation +  │              │  Stimulus    │               │  Reaction    │                 │  Confidence  │
│              │              │  (Image)     │               │  (RT logged) │                 │  (1-4 scale) │
└──────────────┘              └──────────────┘               └──────────────┘                 └──────┬───────┘
       ▲                                                                                            │
       └────────────────────────────── Loop until all trials complete ───────────────────────────────┘
```

## Quick Start

### Demo Mode (no images needed)
```bash
python experiment.py
```

### With Real Images
```bash
# 1. Place your images:
#    images/real/   ← real photographs (.jpg, .png)
#    images/ai/     ← AI-generated images (.jpg, .png)

# 2. Run:
python experiment.py --images ./images
```

## CLI Options

| Flag              | Default  | Description                                 |
|-------------------|----------|---------------------------------------------|
| `--images DIR`    | (demo)   | Path to image directory (real/ + ai/)       |
| `--trials N`      | 10       | Number of demo trials                       |
| `--participant ID`| P001     | Participant identifier                      |
| `--output DIR`    | ./data   | Where to save CSV results                   |
| `--fixation-ms N` | 500      | Fixation cross duration (ms)                |
| `--seed N`        | random   | Random seed for reproducible order          |

## Controls

| Key | Action                    |
|-----|---------------------------|
| `F` | Mark image as **Fake/AI** |
| `J` | Mark image as **Real**    |
| `1-4` | Confidence rating       |
| `Esc` | Quit experiment         |

## Output

Results are saved as timestamped CSV files in the `--output` directory:

```
data/results_20260620_143022.csv
```

| Column           | Description                                     |
|------------------|-------------------------------------------------|
| trial            | Trial number (1-indexed)                        |
| image_id         | Filename stem or demo ID                        |
| ground_truth     | Actual label: `real` or `ai`                    |
| response         | Participant's answer: `real` or `ai`            |
| accuracy         | 1 = correct, 0 = incorrect                      |
| reaction_time_ms | Milliseconds from stimulus onset to key press   |
| confidence       | Self-reported confidence (1=guess → 4=certain)  |

## Requirements

- **Python 3.10+**
- **tkinter** (usually bundled with Python; install via `sudo apt install python3-tk` on Ubuntu)
- **Pillow** (for image display): `pip install Pillow`

## Image Directory Structure

```
images/
├── real/
│   ├── photo_001.jpg
│   ├── photo_002.png
│   └── ...
└── ai/
    ├── generated_001.jpg
    ├── generated_002.png
    └── ...
```

## Design Notes

- **Dark theme** minimizes glare in lab conditions
- Uses `time.perf_counter()` for sub-millisecond RT precision
- Keyboard unbinding prevents double-presses between states
- Progress bar provides non-intrusive trial progress feedback
- Supports both mouse (confidence buttons) and keyboard (1-4) for speed
