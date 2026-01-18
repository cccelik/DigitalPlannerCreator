# Planner Generator

I was genuinely annoyed by paid digital planners that gatekeep basic features, and by free planners that are low quality or missing the pages I actually need. I wanted a planner I could control: the year, the colors, and which page types are included. This project is the result.

## What this does

- Generates a hyperlinked PDF planner for any year
- Lets you choose accent colors
- Lets you include/exclude page types (Year, Months, Weeks, Days, Diary, Notes)
- Provides live previews for one sample page of each selected type

## Requirements

- Python 3.10+
- Poppler (required by `pdf2image` for previews)
  - macOS: `brew install poppler`

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run the web app (local)

```bash
python app.py
```

Open: `http://127.0.0.1:5000`

## Use the web UI

1) Choose a year.
2) Pick an accent color (light accent auto-fills, but you can edit it).
3) Select the page types you want.
4) Live preview updates automatically.
5) Click **Download PDF** to generate your planner.

## Notes

- The preview shows one sample page per selected type (not the full planner).
- The full PDF generation may take a moment depending on the number of pages.

## Troubleshooting

- If previews fail, confirm Poppler is installed and `pdf2image` can find it.
- If you see a 500 error, check the terminal output for the traceback.
