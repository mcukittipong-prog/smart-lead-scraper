# 🚀 Smart Lead & Business Info Scraper (v2.0)

An automated desktop application built with **Python, Playwright, and Tkinter** to extract B2B business leads from Google Maps, enrich contact details by scanning company websites for email addresses, and export clean, CRM-ready datasets to Excel (`.xlsx`) and CSV (`.csv`).

![App Screenshot](screenshot.png)
*(Note: Replace `screenshot.png` with a screenshot of the running application)*

---

## ✨ Key Features

- **Automated Google Maps Extraction:** Dynamically searches and scrolls through Google Maps listings based on any target keyword and location (e.g., *"Software Companies in Bangkok"*, *"Real Estate Agencies in London"*).
- **Smart Email Enrichment:** Automatically visits extracted business websites in the background to scan and capture valid contact email addresses.
- **Built-in Data Cleaning:** Strips hidden font icons, extra whitespace, and tracking URL parameters to ensure clean, structured data.
- **Interactive Desktop GUI:** Features real-time KPI summary cards (`Total Leads`, `Phones Found`, `Emails Found`), a live preview table, and an execution log console.
- **Multi-Format Export:** One-click export to formatted Excel spreadsheets (`.xlsx` with auto-adjusted column widths) or `.csv` files ready for CRM import (HubSpot, Salesforce, etc.).
- **Headless Mode Support:** Option to run browser automation silently in the background.

---

## 🛠️ Tech Stack

- **Language:** Python 3.9+
- **Browser Automation:** Playwright (`sync_api`)
- **Data Processing & Export:** Pandas, OpenPyXL, Regex (`re`)
- **Desktop GUI:** Tkinter (`ttk`) & Multi-threading (`threading`)

---

## 📦 Installation & Usage

1. **Clone the repository:**
   ```bash
   git clone [https://github.com/mcukittipong-prog/smart-lead-scraper.git](https://github.com/yourusername/smart-lead-scraper.git)
   cd smart-lead-scraper
