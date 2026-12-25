<p align="center"><img src="app/static/studio/codeorigin.svg" width="88" alt="CodeOrigin logo"></p>
<h1 align="center">CodeOrigin</h1>
<p align="center">
  <a href="https://codeorigin-ai-code-detector.onrender.com/">
    <img src="https://img.shields.io/badge/Live_Demo-Visit_Website-CB3529?style=for-the-badge&logo=render&logoColor=white" alt="Live Demo">
  </a>
</p>

CodeOrigin estimates whether source code looks human-written or AI-generated. Paste a snippet, upload a ZIP or enter a public GitHub repository to review file scores, flagged lines and the reasoning behind each result.

## What you can do

- Detect languages automatically and review code in a syntax-highlighted editor.
- Run the trained classifier on your own machine or combine its score with Google Gemini.
- Jump to flagged lines, inspect function-level style estimates and review complexity indicators.
- Compare two samples for shared token sequences and coding habits.
- Export a PDF report, review browser history and save corrections for later evaluation.
- Run the local classifier from VS Code using the extension source in [vscode](vscode).

## Run locally

Use Python 3.11 or newer. Install Git to analyze public repositories.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run_local.py
```

Open [CodeOrigin on localhost](http://127.0.0.1:8019/). On Windows, activate the virtual environment with `.venv\Scripts\activate` before installing the dependencies.

For optional Gemini review, copy `.env.example` to `.env`, set `GEMINI_API_KEY` and restart the server. Keep the key out of Git. See [hosting instructions](HOSTING.md) before enabling public access.

## Privacy and interpretation

Local only skips Gemini. On a hosted instance, the hosting server still receives the source. Gemini review sends code excerpts to Google. Remove credentials and confidential material before submitting. The browser can retain history and user-saved corrections.

An AI-like score measures style. It cannot establish authorship or misconduct. A 50% result can indicate insufficient evidence. Function estimates and similarity matches need human review.

## Tests and evaluation

```sh
python -m unittest test_language test_judge
python check_studio.py
python check_security.py
```

The security check creates a temporary 100 MiB archive. See [evaluation notes](benchmark/all25/README.md) for the 25-language benchmark, sample provenance and limitations. The raw training and evaluation samples are excluded. Replaying calibration requires the original samples.json. The trained weights are included, so running the app requires no retraining.

The frontend bundles highlight.js and jsPDF with their [highlight.js](app/static/studio/LICENSE) and [jsPDF](app/static/studio/jspdf-license.txt) licenses.
