# Form Selenium Automation

Script ini dipakai untuk:
- inspect struktur Google Form (`inspect_form.py`)
- kirim data jawaban otomatis per halaman (`submit.py`)

## Requirements
- Python 3.10+
- Google Chrome terpasang
- Package Python:
  - `selenium`
  - `webdriver-manager`
  - `requests`

Contoh install:

```bash
pip install selenium webdriver-manager requests
```

## Cara Pakai
1. Generate/refresh struktur form:

```bash
python inspect_form.py
```

Output: `form_structure.json`

2. Kirim data otomatis:

```bash
python submit.py
```

## Catatan Git
File `.gitignore` sudah diatur agar file berikut tidak masuk GitHub:
- `*.json`
- `*.html`
- `__pycache__/`
