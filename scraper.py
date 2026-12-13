import time
import re
import urllib.parse
import urllib.request
import ssl
import pandas as pd
from playwright.sync_api import sync_playwright

def clean_text(text):
    """
    Removes hidden Google Maps icon characters (Private Use Area) and extra newlines.
    """
    if not text or text == "N/A":
        return "N/A"
    # ลบอักขระไอคอนฟอนต์พิเศษ (ช่วง Unicode E000 - F8FF)
    cleaned = re.sub(r'[\ue000-\uf8ff]', '', text)
    # แทนที่การขึ้นบรรทัดใหม่และช่องว่างซ้ำๆ ด้วยช่องว่างเดียว
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    return cleaned if cleaned else "N/A"

def extract_email_from_website(url):
    """
    Visits the business website to extract contact email addresses.
    """
    if not url or url == "N/A" or not url.startswith("http"):
        return "N/A"

    try:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE

        req = urllib.request.Request(
            url,
            headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
        )
        with urllib.request.urlopen(req, timeout=6, context=ctx) as response:
            html = response.read().decode('utf-8', errors='ignore')

        # ค้นหารูปแบบ Email จากโค้ดหน้าเว็บ
        emails = set(re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', html))
        
        # กรองไฟล์รูปภาพหรืออีเมลขยะออก
        valid_emails = [
            e for e in emails
            if not e.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.svg', '.webp', '.js', '.css'))
            and not any(x in e.lower() for x in ['sentry', 'example.com', 'wixpress', 'domain.com'])
        ]

        if valid_emails:
            return ", ".join(valid_emails[:2]) # เอาสูงสุด 2 อีเมลเพื่อความสะอาด
    except Exception:
        pass

    return "N/A"

def run_google_maps_scraper(keyword, max_results=20, headless=False, progress_callback=None):
    """
    Scrapes and cleans business lead data from Google Maps, including website email extraction.
    """
    def log(msg):
        if progress_callback:
            progress_callback(msg)
        else:
            print(msg)

    results = []
    seen_names = set()

    log(f"Starting search for: '{keyword}' (Target: {max_results} leads)...")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        context = browser.new_context(
            locale="en-US",
            viewport={"width": 1280, "height": 800},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        page = context.new_page()

        try:
            encoded_query = urllib.parse.quote(keyword)
            search_url = f"https://www.google.com/maps/search/{encoded_query}?hl=en"
            log("Opening Google Maps search results...")
            page.goto(search_url, timeout=60000)

            try:
                accept_btn = page.locator('button:has-text("Accept all"), button:has-text("ยอมรับทั้งหมด")').first
                if accept_btn.is_visible(timeout=3000):
                    accept_btn.click()
                    log("Accepted cookie consent prompt.")
            except Exception:
                pass

            feed_selector = 'div[role="feed"]'
            page.wait_for_selector(feed_selector, timeout=20000)
            time.sleep(2)

            log("Scrolling to load business listings...")
            last_count = 0
            scroll_attempts = 0

            while True:
                listings = page.locator('a[href*="/maps/place/"]').all()
                current_count = len(listings)
                log(f"Found {current_count} listings so far...")

                if current_count >= max_results:
                    break

                page.hover(feed_selector)
                page.mouse.wheel(0, 3000)
                time.sleep(2)

                if current_count == last_count:
                    scroll_attempts += 1
                    if scroll_attempts >= 3:
                        log("Reached the end of available listings in this area.")
                        break
                else:
                    scroll_attempts = 0
                    last_count = current_count

            listings = page.locator('a[href*="/maps/place/"]').all()
            target_listings = listings[:max_results]
            log(f"Extracting & cleaning details for {len(target_listings)} listings...")

            for idx, item in enumerate(target_listings, start=1):
                try:
                    raw_name = item.get_attribute("aria-label")
                    name = clean_text(raw_name)
                    if name == "N/A" or name in seen_names:
                        continue
                    seen_names.add(name)

                    item.click()
                    time.sleep(1.8)

                    # Rating
                    rating = "N/A"
                    rating_el = page.locator('div.F7nice span[aria-hidden="true"]').first
                    if rating_el.count() > 0:
                        rating = clean_text(rating_el.inner_text())

                    # Business Category
                    category = "N/A"
                    cat_el = page.locator('button[jsaction*="category"]').first
                    if cat_el.count() > 0:
                        category = clean_text(cat_el.inner_text())

                    # Address (Cleaned)
                    address = "N/A"
                    addr_el = page.locator('button[data-item-id="address"]').first
                    if addr_el.count() > 0:
                        address = clean_text(addr_el.inner_text())

                    # Phone Number (Cleaned)
                    phone = "N/A"
                    phone_el = page.locator('button[data-item-id^="phone:tel:"]').first
                    if phone_el.count() > 0:
                        phone = clean_text(phone_el.inner_text())

                    # Website
                    website = "N/A"
                    web_el = page.locator('a[data-item-id="authority"]').first
                    if web_el.count() > 0:
                        website = web_el.get_attribute("href")

                    # Email Extraction from Website
                    email = "N/A"
                    if website != "N/A":
                        log(f"   ↳ Scanning website for email: {website}")
                        email = extract_email_from_website(website)

                    # Clean Google Maps URL (ตัดพารามิเตอร์ยาวๆ ออก)
                    maps_url = page.url.split("?")[0]

                    results.append({
                        "No.": len(results) + 1,
                        "Business Name": name,
                        "Category": category,
                        "Rating": rating,
                        "Phone Number": phone,
                        "Email": email,
                        "Address": address,
                        "Website": website,
                        "Google Maps URL": maps_url
                    })

                    log(f"[{len(results)}/{len(target_listings)}] Done: {name} | Phone: {phone} | Email: {email}")

                except Exception:
                    log(f"Skipped item #{idx} (timeout or incomplete data).")
                    continue

        except Exception as e:
            log(f"Error occurred: {str(e)}")
        finally:
            browser.close()
            log("Browser session closed.")

    return results

def export_to_excel(data, filename="leads_output.xlsx"):
    """
    Exports scraped data to an Excel file with auto-adjusted column widths.
    """
    if not data:
        return False

    df = pd.DataFrame(data)
    with pd.ExcelWriter(filename, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Business_Leads')
        worksheet = writer.sheets['Business_Leads']

        for column in worksheet.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except Exception:
                    pass
            adjusted_width = min(max_length + 4, 55)
            worksheet.column_dimensions[column_letter].width = adjusted_width

    return True