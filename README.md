# Pinterest Keyword Generator

A Python desktop application that extracts Pinterest pin keywords and visual annotations using Playwright automation.

## Features

* Extract Pinterest pin keywords
* Generate keyword suggestions automatically
* Tkinter desktop UI
* Copy results to clipboard
* Download keywords as `.txt`
* Fallback keyword generation from pin title and description
* Automated browser interaction using Playwright

---

## Technologies Used

* Python
* Tkinter
* Playwright
* Requests

---

## Project Structure

```bash
.
├── app.py
├── pinterest_click_dropdown_keywords.py
├── KeyWords Pintarest Gan.txt
├── README.md
└── __pycache__/
```

---

## Installation

### 1. Clone Repository

```bash
git clone https://github.com/CodeVirtux/pinterest-key-generator.git
cd pinterest-key-generator
```

---

### 2. Install Dependencies

```bash
pip install playwright requests
```

---

### 3. Install Playwright Browser

```bash
playwright install
```

---

## Run Application

```bash
python app.py
```

---

## How It Works

1. Enter a Pinterest Pin ID
2. The app opens Pinterest automatically
3. Extracts visual annotations and related keywords
4. Displays generated keywords
5. Allows copy or download

---

## Example Pin ID

```txt
56365432833953883
```

---

## Screenshots

Add screenshots here later.

---

## Author

Developed by CodeVirtux

GitHub:
https://github.com/CodeVirtux

---

## License

This project is for educational and research purposes.
