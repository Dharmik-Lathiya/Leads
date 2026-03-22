"""
╔══════════════════════════════════════════════════════════════════════╗
║         LOCAL BUSINESS LEAD GENERATOR  v4.1  —  100% FREE           ║
║  ──────────────────────────────────────────────────────────────────  ║
║  ✅  Scrapes Google Maps FREE via Playwright  (no API key needed)    ║
║  ✅  Extracts: name, phone, address, rating, reviews, website        ║
║  ✅  Analyses every website  (mobile / speed / outdated)             ║
║  ✅  DYNAMIC message per category (gym, salon, restaurant …)         ║
║  ✅  Multiple reference sites per category, rotated randomly         ║
║  ✅  Sends WhatsApp FREE via WhatsApp Web  (no Twilio needed)        ║
║  ✅  Saves leads → JSON + CSV                                         ║
║                                                                      ║
║  v4.1 FIXES:                                                         ║
║  🔧  Phone extracted from detail panel AFTER clicking each card      ║
║  🔧  WhatsApp login detection improved with multiple selectors       ║
║  🔧  WA input box selector list expanded for latest WhatsApp Web     ║
║  🔧  Added WA page reload/retry on input-box-not-found               ║
╚══════════════════════════════════════════════════════════════════════╝

ONE-TIME SETUP
──────────────
    pip install playwright pandas requests python-dotenv
    playwright install chromium

RUN
───
    python lead_gen_whatsapp_fixed.py
"""

# ══════════════════════════════════════════════════════════════════════
#  IMPORTS
# ══════════════════════════════════════════════════════════════════════
import os, json, csv, time, re, sys, textwrap, pathlib, datetime
import random, webbrowser, urllib.parse
import requests
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout

load_dotenv()

# ══════════════════════════════════════════════════════════════════════
#  CONFIG
# ══════════════════════════════════════════════════════════════════════

SEARCH_CITY          = os.getenv("SEARCH_CITY",     "Mumbai")
SEARCH_CATEGORY      = os.getenv("SEARCH_CATEGORY", "restaurant")
MAX_RESULTS          = int(os.getenv("MAX_RESULTS",  "40"))

HEADLESS             = os.getenv("HEADLESS", "false").lower() == "true"
DETAIL_DELAY         = float(os.getenv("DETAIL_DELAY", "3.0"))   # bumped up slightly

# "web"  = open wa.me link in browser (manual send)
# "auto" = Playwright clicks Send automatically
# "none" = skip sending
WA_MODE              = os.getenv("WA_MODE", "auto")
WA_DELAY             = float(os.getenv("WA_DELAY", "8"))
SEND_TO_COUNTRY_CODE = os.getenv("SEND_TO_COUNTRY_CODE", "+91")

MY_NAME              = os.getenv("MY_NAME",      "Dharmik")
MY_PORTFOLIO         = os.getenv("MY_PORTFOLIO", "https://dharmik-lathiya.vercel.app/")

OUTPUT_DIR           = pathlib.Path(os.getenv("OUTPUT_DIR", "leads_output"))


# ══════════════════════════════════════════════════════════════════════
#  CATEGORY CONFIG  (unchanged from v4.0)
# ══════════════════════════════════════════════════════════════════════
CATEGORY_CONFIG = {

    "gym": {
        "label":        "Gym",
        "emoji":        "🏋️",
        "pain_no_web":  "your gym doesn't have a website yet — potential members can't find your timings, prices, or sign up online",
        "pain_bad_web": "your gym's website isn't fully optimised — a slow or non-mobile site means you're losing members every day",
        "value_prop":   "A professional gym website lets people view membership plans, book trial sessions, and sign up 24/7 — even while you're coaching.",
        "features": [
            "🏋️ Membership Plan Pages (Monthly / Quarterly / Annual)",
            "📅 Class Schedule & Online Slot Booking",
            "👨‍💼 Trainer Profiles with Certifications",
            "📸 Gym Tour Gallery & Video Section",
            "💬 WhatsApp Enquiry Button",
            "📍 Google Maps + Directions",
            "⭐ Member Testimonials & Transformation Stories",
            "📱 100% Mobile Friendly & Fast Loading",
        ],
        "admin_panel": [
            "✏️  Update class schedules without a developer",
            "👥  Manage member enquiries & leads",
            "📸  Upload new gym photos / videos instantly",
            "💰  Edit membership prices anytime",
            "📊  View website visitor analytics dashboard",
        ],
        "references": [
            {"name": "Cult.fit",           "url": "https://www.cult.fit",               "why": "beautiful class booking, membership plans, trainer profiles & app integration"},
            {"name": "Gold's Gym India",   "url": "https://www.goldsgym.in",             "why": "strong brand identity, location finder, membership enquiry form"},
            {"name": "Anytime Fitness",    "url": "https://www.anytimefitness.co.in",    "why": "24/7 branding, clean layout, easy join-now call-to-action"},
            {"name": "CrossFit",           "url": "https://www.crossfit.com",            "why": "community design, class schedules, transformation gallery"},
        ],
    },

    "salon": {
        "label":        "Salon",
        "emoji":        "💇",
        "pain_no_web":  "your salon doesn't have a website — customers can't see your services, prices, or book an appointment online",
        "pain_bad_web": "your salon's website looks outdated or doesn't load on mobile — you could be losing bookings every single day",
        "value_prop":   "A stunning salon website with online booking lets clients schedule anytime, see your portfolio, and trust your brand before walking in.",
        "features": [
            "💇 Service Menu with Prices",
            "📅 Online Appointment Booking System",
            "📸 Before & After Hair / Beauty Gallery",
            "👩‍🎨 Stylist Profiles & Specialisations",
            "⭐ Client Reviews & Ratings",
            "💬 WhatsApp Quick Booking Button",
            "🎁 Offers & Loyalty Programme Page",
            "📱 100% Mobile Friendly",
        ],
        "admin_panel": [
            "✏️  Update services & prices anytime",
            "📅  Manage appointment bookings",
            "📸  Add new portfolio photos",
            "🎁  Create & publish offers / discounts",
            "📊  Track enquiries and booking stats",
        ],
        "references": [
            {"name": "Toni & Guy India", "url": "https://www.toniandguy.in",    "why": "clean booking flow, service menu, stylist profiles, mobile-first"},
            {"name": "Lakme Salon",      "url": "https://www.lakmesalon.in",    "why": "strong brand, online booking, beauty services showcase"},
            {"name": "Enrich Salon",     "url": "https://www.enrichsalon.com",  "why": "easy appointment booking, offers page, outlet finder"},
            {"name": "BBLUNT",           "url": "https://www.bblunt.com",       "why": "editorial look, hair inspiration gallery, salon locator"},
        ],
    },

    "beauty_salon": {
        "label":        "Beauty Salon",
        "emoji":        "💅",
        "pain_no_web":  "your beauty salon doesn't have a website — clients can't browse services, see your work, or book online",
        "pain_bad_web": "your website isn't showcasing your work at its best — a modern redesign could bring in significantly more bookings",
        "value_prop":   "A beautiful, fast website showcases your artistry, builds trust, and lets clients book 24/7.",
        "features": [
            "💅 Full Services & Pricing Menu",
            "📅 Online Booking with Time Slots",
            "📸 Portfolio / Lookbook Gallery",
            "🎁 Gift Vouchers & Combo Packages",
            "⭐ Client Testimonials",
            "💬 WhatsApp Chat Button",
            "📍 Location Map & Business Hours",
            "📱 100% Mobile Friendly",
        ],
        "admin_panel": [
            "✏️  Add / edit services and prices",
            "📅  Manage daily appointments",
            "📸  Upload new portfolio photos",
            "🎁  Publish special offers",
            "📊  See enquiry and booking statistics",
        ],
        "references": [
            {"name": "Lakme Salon", "url": "https://www.lakmesalon.in", "why": "professional look, easy booking, wide service catalogue"},
            {"name": "YLG Salon",   "url": "https://ylgsalon.com",      "why": "clean design, online booking, attractive combo package pages"},
        ],
    },

    "restaurant": {
        "label":        "Restaurant",
        "emoji":        "🍽️",
        "pain_no_web":  "your restaurant doesn't have a website — people searching for a place to eat can't find your menu or book a table",
        "pain_bad_web": "your restaurant website could be improved — a faster, attractive site with online reservations fills more tables every night",
        "value_prop":   "A great restaurant website shows your menu, lets guests book tables, and makes a first impression before they walk in the door.",
        "features": [
            "🍽️ Digital Menu with Food Photos & Prices",
            "📅 Online Table Reservation System",
            "📸 Food & Ambience Photo Gallery",
            "⭐ Customer Reviews Integration",
            "🚀 Online Order / Delivery Link",
            "💬 WhatsApp Reservation Button",
            "📍 Google Maps + Parking Info",
            "📱 100% Mobile Friendly",
        ],
        "admin_panel": [
            "✏️  Update menu items & prices",
            "📅  Manage table reservations",
            "📸  Upload daily specials photos",
            "🎉  Publish events & special offers",
            "📊  Track reservation analytics",
        ],
        "references": [
            {"name": "Mamagoto India",     "url": "https://www.mamagoto.in",       "why": "vibrant design, online reservations, menu showcase"},
            {"name": "Social",             "url": "https://www.socialoffline.in",  "why": "strong brand personality, event listings, food menu"},
            {"name": "Smoke House Deli",   "url": "https://www.smokehousedeli.com","why": "elegant design, beautiful menu pages, reservation system"},
        ],
    },

    "spa": {
        "label":        "Spa",
        "emoji":        "🧖",
        "pain_no_web":  "your spa doesn't have a website — people looking for relaxation can't find your treatments or book online",
        "pain_bad_web": "your spa website doesn't reflect the premium experience you offer — a redesign could convert far more visitors",
        "value_prop":   "A calming, beautifully designed spa website communicates luxury, builds trust, and lets clients book treatments 24/7.",
        "features": [
            "🧖 Treatment Menu with Descriptions & Prices",
            "📅 Online Appointment Booking",
            "📸 Spa Interior & Ambience Gallery",
            "🎁 Gift Vouchers & Couple Packages",
            "⭐ Client Testimonials",
            "💬 WhatsApp Enquiry Button",
            "📍 Location & Directions",
            "📱 100% Mobile Friendly",
        ],
        "admin_panel": [
            "✏️  Update treatments and pricing",
            "📅  Manage appointment slots",
            "📸  Add new spa photos",
            "🎁  Create seasonal packages & vouchers",
            "📊  View booking analytics",
        ],
        "references": [
            {"name": "Four Seasons Spa Mumbai", "url": "https://www.fourseasons.com/mumbai/spa/", "why": "luxury aesthetic, treatment descriptions, easy booking"},
            {"name": "O2 Spa",                  "url": "https://www.o2spa.in",                   "why": "clean layout, package deals, outlet locator"},
        ],
    },

    "dentist": {
        "label":        "Dental Clinic",
        "emoji":        "🦷",
        "pain_no_web":  "your dental clinic doesn't have a website — patients can't find your services or book an appointment online",
        "pain_bad_web": "your clinic website isn't mobile-friendly — most patients search on phone, so you're losing appointments every day",
        "value_prop":   "A professional clinic website builds patient trust, explains treatments clearly, and enables 24/7 online appointment booking.",
        "features": [
            "🦷 Treatment & Services Pages",
            "📅 Online Appointment Booking",
            "👨‍⚕️ Doctor / Dentist Profiles",
            "📸 Clinic Photos & Equipment Showcase",
            "⭐ Patient Reviews & Trust Signals",
            "💬 WhatsApp Appointment Button",
            "📍 Location & Directions",
            "📱 100% Mobile Friendly",
        ],
        "admin_panel": [
            "✏️  Update treatment info & fees",
            "📅  Manage patient appointments",
            "👥  Add new doctor profiles",
            "📸  Upload clinic photos",
            "📊  Track new patient enquiries",
        ],
        "references": [
            {"name": "Sabka Dentist", "url": "https://www.sabkadentist.in", "why": "clinic locator, treatment pages, online booking, trust signals"},
            {"name": "Clove Dental",  "url": "https://www.clovedental.in",  "why": "professional design, doctor profiles, appointment booking"},
        ],
    },

    "cafe": {
        "label":        "Café",
        "emoji":        "☕",
        "pain_no_web":  "your café doesn't have a website — coffee lovers can't find your menu, location, or story online",
        "pain_bad_web": "your café website could better showcase your vibe — a modern redesign could bring in far more walk-ins",
        "value_prop":   "A charming café website tells your story, shows your menu, and helps customers find you on Google Maps instantly.",
        "features": [
            "☕ Digital Menu with Photos",
            "📸 Café Ambience Gallery",
            "📅 Event / Workshop Booking",
            "🛒 Online Pre-Order Option",
            "⭐ Customer Reviews",
            "💬 WhatsApp / Instagram Link",
            "📍 Google Maps Integration",
            "📱 100% Mobile Friendly",
        ],
        "admin_panel": [
            "✏️  Update menu & prices",
            "📸  Upload daily specials photos",
            "🎉  Publish events & workshops",
            "📊  Track website visitors",
        ],
        "references": [
            {"name": "Blue Tokai Coffee", "url": "https://bluetokaicoffee.com",          "why": "strong brand story, shop, café finder, beautiful photography"},
            {"name": "Third Wave Coffee", "url": "https://thirdwavecoffeeroasters.com",   "why": "clean design, menu pages, outlet locator, subscription coffee"},
        ],
    },

    "yoga_studio": {
        "label":        "Yoga Studio",
        "emoji":        "🧘",
        "pain_no_web":  "your yoga studio doesn't have a website — students can't find your class schedule or sign up online",
        "pain_bad_web": "your studio website needs a refresh — a calming modern design with online booking could grow your student base",
        "value_prop":   "A serene yoga website helps students find the right class, book online, and feel connected to your community.",
        "features": [
            "🧘 Class Schedule & Timetable",
            "📅 Online Class / Workshop Booking",
            "👨‍🏫 Instructor Profiles",
            "📸 Studio & Practice Gallery",
            "🎁 Membership & Package Plans",
            "⭐ Student Testimonials",
            "💬 WhatsApp Enquiry Button",
            "📱 100% Mobile Friendly",
        ],
        "admin_panel": [
            "✏️  Update class schedules",
            "📅  Manage student bookings",
            "👥  Add instructor profiles",
            "📸  Upload studio photos",
            "📊  Track new student enquiries",
        ],
        "references": [
            {"name": "Arhanta Yoga",       "url": "https://www.arhantayoga.org",       "why": "class schedule, online booking, course descriptions, testimonials"},
            {"name": "The Yoga Institute", "url": "https://www.theyogainstitute.org",  "why": "course listings, online registration, India's oldest yoga site"},
        ],
    },

    "default": {
        "label":        "Local Business",
        "emoji":        "🏪",
        "pain_no_web":  "your business doesn't have a website — potential customers searching online can't find you",
        "pain_bad_web": "your current website has some issues — fixing them could bring in significantly more customers",
        "value_prop":   "A professional website puts you on the map, builds trust, and generates leads 24/7 — even when you're closed.",
        "features": [
            "🏪 Business Services / Products Page",
            "📅 Online Booking / Enquiry Form",
            "📸 Photo Gallery",
            "⭐ Customer Reviews",
            "💬 WhatsApp Chat Button",
            "📍 Google Maps Integration",
            "📱 100% Mobile Friendly",
            "⚡ Fast Loading",
        ],
        "admin_panel": [
            "✏️  Update services & prices",
            "📅  Manage customer enquiries",
            "📸  Upload new photos",
            "📊  View visitor analytics",
        ],
        "references": [
            {"name": "Justdial Business", "url": "https://www.justdial.com", "why": "strong local SEO, customer reviews, contact info, map listing"},
        ],
    },
}

PLACES_TYPE_MAP = {
    "gym": "gym", "fitness_center": "gym",
    "hair_salon": "salon", "beauty_salon": "beauty_salon", "salon": "salon",
    "spa": "spa", "restaurant": "restaurant", "food": "restaurant",
    "cafe": "cafe", "dentist": "dentist", "doctor": "clinic",
    "hospital": "clinic", "yoga_studio": "yoga_studio",
}


def get_config(types: list) -> dict:
    for t in types:
        if t in PLACES_TYPE_MAP:
            return CATEGORY_CONFIG[PLACES_TYPE_MAP[t]]
    cat = SEARCH_CATEGORY.lower()
    for key in CATEGORY_CONFIG:
        if key in cat or cat in key:
            return CATEGORY_CONFIG[key]
    return CATEGORY_CONFIG["default"]


def get_reference(types: list) -> dict:
    return random.choice(get_config(types)["references"])


# ══════════════════════════════════════════════════════════════════════
#  GOOGLE MAPS SCRAPER
#  FIX: Phone is now extracted from the detail panel after clicking,
#       not from the card. This prevents stale/shared phone numbers
#       bleeding across listings.
# ══════════════════════════════════════════════════════════════════════

def _safe_text(el, selector: str, default="") -> str:
    try:
        child = el.query_selector(selector)
        return child.inner_text().strip() if child else default
    except Exception:
        return default


def _safe_attr(el, selector: str, attr: str, default="") -> str:
    try:
        child = el.query_selector(selector)
        return (child.get_attribute(attr) or default).strip() if child else default
    except Exception:
        return default


def scrape_google_maps(query: str, city: str, max_results: int) -> list:
    search_query = f"{query} in {city}"
    results      = []

    print(f"\n🌐  Launching browser — searching: '{search_query}' …")

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=HEADLESS,
            slow_mo=60,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--start-maximized",
            ],
        )
        ctx = browser.new_context(
            viewport={"width": 1366, "height": 768},
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            locale="en-US",
        )
        ctx.add_init_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
        )
        page = ctx.new_page()

        encoded    = urllib.parse.quote(search_query)
        direct_url = f"https://www.google.com/maps/search/{encoded}/"
        print(f"  🌍  Opening: {direct_url}")
        page.goto(direct_url, wait_until="domcontentloaded", timeout=30000)
        time.sleep(3)

        # Dismiss consent popup
        for consent_text in ["Accept all", "Reject all", "I agree", "Agree"]:
            try:
                page.click(f'button:has-text("{consent_text}")', timeout=2500)
                time.sleep(1)
                break
            except PWTimeout:
                pass

        # Wait for listing cards
        CARD_SELECTORS = ['div.Nv2PK', 'div[jsaction*="mouseover:pane"]', 'a.hfpxzc']
        card_sel = None
        for cs in CARD_SELECTORS:
            try:
                page.wait_for_selector(cs, timeout=12000)
                card_sel = cs
                print(f"  ✅  Listings loaded  (selector: {cs})")
                break
            except PWTimeout:
                continue

        if not card_sel:
            print("  ⚠️   Could not find listing cards — taking screenshot for debug")
            OUTPUT_DIR.mkdir(exist_ok=True)
            page.screenshot(path=str(OUTPUT_DIR / "debug_screenshot.png"))
            browser.close()
            return results

        # Scroll to load more
        print(f"  📜  Scrolling to load up to {max_results} results …")
        prev_count = 0
        for _ in range(25):
            cards_now = page.query_selector_all(card_sel)
            if len(cards_now) >= max_results:
                break
            if len(cards_now) == prev_count:
                try:
                    panel = page.query_selector('div[role="feed"]')
                    if panel:
                        panel.evaluate("el => el.scrollBy(0, 2500)")
                    else:
                        page.keyboard.press("End")
                except Exception:
                    page.mouse.wheel(0, 3000)
                time.sleep(2.2)
            else:
                prev_count = len(cards_now)
                print(f"     → {len(cards_now)} listings loaded …")
                try:
                    panel = page.query_selector('div[role="feed"]')
                    if panel:
                        panel.evaluate("el => el.scrollBy(0, 2500)")
                    else:
                        page.mouse.wheel(0, 3000)
                except Exception:
                    page.mouse.wheel(0, 3000)
                time.sleep(2.2)

        all_cards = page.query_selector_all(card_sel)[:max_results]
        total     = len(all_cards)
        print(f"\n  📋  Extracting details from {total} listings …\n")

        for idx, card in enumerate(all_cards, 1):
            try:
                # Name from card
                name = ""
                for name_sel in ['.qBF1Pd', '.NrDZNb', '[class*="fontHeadlineSmall"]', 'span.qBF1Pd']:
                    name = _safe_text(card, name_sel)
                    if name:
                        break

                # Rating from card (quick grab before clicking)
                rating  = _safe_text(card, '.MW4etd') or _safe_text(card, 'span.MW4etd')
                reviews = _safe_text(card, '.UY7F9')  or _safe_text(card, 'span.UY7F9')
                reviews = re.sub(r'[^\d]', '', reviews)

                print(f"  [{idx:02d}/{total}] {name or '—'}")

                # ── Click card to open detail panel ───────────────────
                try:
                    card.scroll_into_view_if_needed()
                    # It's more reliable to click the overlaid anchor tag than the div itself
                    link = card.query_selector('a.hfpxzc') or card.query_selector('a')
                    if link:
                        link.click()
                    else:
                        card.click()
                    time.sleep(DETAIL_DELAY)
                except Exception:
                    pass

                maps_url = page.url

                # ── FIX: Extract phone AFTER clicking, from detail panel ──
                # We wait briefly and then query the live page (not the card element)
                # This guarantees we read the freshly loaded detail pane.
                phone = ""
                # Define specific selectors to avoid picking up phone numbers from ads or other lists
                PHONE_SELECTORS = [
                    'button[data-item-id^="phone:tel"]',
                    'button[aria-label^="Phone"]',
                    'button[aria-label^="Call "]',
                    '[data-tooltip="Copy phone number"]',
                    'a[data-item-id^="phone:tel"]'
                ]
                
                # Fetch details only from the main detail panel if possible to avoid stale data
                # We can fallback to 'page' if we can't cleanly identify the panel.
                detail_pane = page.query_selector('div[role="main"][aria-label]') or page
                
                for ph_sel in PHONE_SELECTORS:
                    try:
                        # Find the element locally in the updated detail pane first
                        el = detail_pane.query_selector(ph_sel)
                        if not el:
                            continue
                            
                        raw_label = el.get_attribute("aria-label") or ""
                        raw_href  = el.get_attribute("href") or ""
                        raw_text  = el.inner_text() or ""

                        if raw_href.startswith("tel:"):
                            phone = raw_href.replace("tel:", "").strip()
                        elif raw_label:
                            phone = re.sub(r'^(Phone|Call)[:\s]*', '', raw_label, flags=re.I).strip()
                        elif raw_text:
                            phone = raw_text.strip()

                        if phone:
                            break
                    except Exception:
                        continue

                # ── Address ───────────────────────────────────────────
                address = ""
                for addr_sel in [
                    'button[data-item-id="address"]',
                    'button[aria-label^="Address"]',
                    '[data-tooltip="Copy address"]',
                ]:
                    try:
                        el = page.query_selector(addr_sel)
                        if el:
                            address = (el.get_attribute("aria-label") or el.inner_text() or "").strip()
                            address = re.sub(r'^Address:\s*', '', address)
                            break
                    except Exception:
                        continue

                # ── Website ───────────────────────────────────────────
                website = ""
                for web_sel in [
                    'a[data-item-id="authority"]',
                    'a[aria-label^="Website"]',
                    'a[href^="http"][data-item-id]',
                ]:
                    try:
                        el = page.query_selector(web_sel)
                        if el:
                            href = el.get_attribute("href") or ""
                            if href.startswith("http") and "google.com" not in href:
                                website = href
                                break
                    except Exception:
                        continue

                # ── Better rating from detail panel ───────────────────
                for r_sel in [
                    'div.F7nice span[aria-hidden="true"]',
                    'span.ceNzKf',
                    'div[jslog*="rating"] span',
                ]:
                    try:
                        el = page.query_selector(r_sel)
                        if el:
                            candidate = el.inner_text().strip()
                            if re.match(r'^\d[\d,.]*$', candidate):
                                rating = candidate
                                break
                    except Exception:
                        continue

                print(f"         📞  {phone or '(no phone found)'}")

                results.append({
                    "name":        name,
                    "address":     address,
                    "phone":       phone,
                    "rating":      rating,
                    "reviews":     reviews,
                    "website":     website,
                    "google_maps": maps_url,
                    "_raw_types":  [],
                })

            except Exception as ex:
                print(f"     ⚠️   Error on listing {idx}: {ex}")
                continue

        browser.close()

    print(f"\n  ✅  Scraping complete — {len(results)} leads extracted.\n")
    return results


# ══════════════════════════════════════════════════════════════════════
#  WEBSITE ANALYSER  (unchanged)
# ══════════════════════════════════════════════════════════════════════

def _fetch(url: str, timeout=10):
    headers = {"User-Agent": (
        "Mozilla/5.0 (Linux; Android 12; Pixel 6) "
        "AppleWebKit/537.36 Chrome/122 Mobile Safari/537.36"
    )}
    t0 = time.time()
    try:
        r = requests.get(url, headers=headers, timeout=timeout, allow_redirects=True)
        return r.text, round(time.time() - t0, 2)
    except Exception:
        return "", round(time.time() - t0, 2)


def analyze_website(url: str) -> dict:
    if not url:
        return {
            "status": "No Website", "mobile_friendly": False,
            "slow": False, "outdated": False, "load_time_s": 0,
            "issues": "No website found",
            "suggestions": "Build a full website with booking, gallery, WhatsApp button",
        }
    html, elapsed = _fetch(url)
    if not html:
        return {
            "status": "Unreachable", "mobile_friendly": False,
            "slow": False, "outdated": False, "load_time_s": elapsed,
            "issues": "Website could not be loaded",
            "suggestions": "Fix hosting / SSL; ensure site is publicly accessible",
        }
    mobile  = bool(re.search(r'<meta[^>]+name=["\']viewport["\']', html, re.I))
    slow    = elapsed > 3.5
    modern  = sum(1 for pat in [
        r'bootstrap', r'tailwind', r'react', r'vue', r'next\.js',
        r'webpack', r'font-display', r'css\s*grid',
    ] if re.search(pat, html, re.I))
    outdated = modern == 0 or len(html) < 5000

    issues, sugg = [], []
    if not mobile:  issues.append("Not mobile-friendly");  sugg.append("Add responsive viewport + mobile CSS")
    if slow:        issues.append(f"Slow ({elapsed}s)");   sugg.append("Compress images, enable caching")
    if outdated:    issues.append("Outdated design");        sugg.append("Redesign with modern stack")
    if not sugg:
        sugg = ["Add online booking widget", "Add customer testimonials section"]

    return {
        "status": "Yes", "mobile_friendly": mobile, "slow": slow,
        "outdated": outdated, "load_time_s": elapsed,
        "issues": "; ".join(issues) or "No major issues",
        "suggestions": "; ".join(sugg[:2]),
    }


def lead_quality(has_website: bool, rating: float, analysis: dict) -> str:
    if not has_website:
        return "High" if rating >= 4.0 else "Medium"
    if analysis["outdated"] or analysis["slow"] or not analysis["mobile_friendly"]:
        return "Medium"
    return "Low"


# ══════════════════════════════════════════════════════════════════════
#  WHATSAPP MESSAGE BUILDER
# ══════════════════════════════════════════════════════════════════════

def build_wa_message(lead: dict) -> str:
    types   = lead.get("_raw_types", [])
    cfg     = get_config(types)
    ref     = lead["reference_site"]
    name    = lead["name"]
    qual    = lead["lead_quality"]
    emoji   = cfg["emoji"]
    label   = cfg["label"]
    pain    = cfg["pain_no_web"] if qual == "High" else cfg["pain_bad_web"]
    value   = cfg["value_prop"]

    features_block = "\n".join(f"  {f}" for f in cfg["features"])
    admin_block    = "\n".join(f"  {a}" for a in cfg["admin_panel"])

    msg = textwrap.dedent(f"""
        Hi there! 👋 I'm *{MY_NAME}*, a web developer specialising in {label} websites.

        I was searching for {label}s in {SEARCH_CITY} and came across *{name}*. I noticed that {pain}.

        {value}

        ✨ *What your new {label} website will include:*
{features_block}

        🛠️ *Admin Panel (You have full control):*
{admin_block}

        🌐 *See what a great {label} website looks like:*
        👉 *{ref['name']}*: {ref['url']}
        💡 _Why it works:_ {ref['why']}

        🏆 *My Portfolio & Previous Work:*
        {MY_PORTFOLIO}

        🚀 *Affordable pricing | Fast delivery | Ongoing support*

        Interested in a *FREE consultation*? 
        Just reply *YES* and I'll get in touch today! 😊

        Best regards,
        *{MY_NAME}*
    """).strip()
    return msg


# ══════════════════════════════════════════════════════════════════════
#  PHONE NORMALISER
# ══════════════════════════════════════════════════════════════════════

def _normalise_phone(raw: str) -> str:
    """
    Normalise any Indian phone format to E.164 (+91XXXXXXXXXX).

    Handles:
      091678 60528  → +919167860528
      083560 82958  → +918356082958
      9876543210    → +919876543210
      +91 98765 43210 → +919876543210
      tel:+919876543210 → +919876543210
    """
    phone = re.sub(r"[\s\-\(\)\.]", "", raw or "")
    phone = phone.replace("tel:", "")
    if not phone:
        return ""
    if phone.startswith("+"):
        # Already has country code — strip spaces and return
        return re.sub(r'\s', '', phone)
    # 0 + 10-digit Indian mobile  e.g. 09167860528
    if re.match(r'^0[6-9]\d{9}$', phone):
        return "+91" + phone[1:]
    # Landlines or 11-digit numbers starting with 0  e.g. 02266787970
    if re.match(r'^0\d{10}$', phone):
        return "+91" + phone[1:]
    # Pure 10-digit Indian mobile
    if re.match(r'^[6-9]\d{9}$', phone):
        return "+91" + phone
    # 91 + 10-digit (no plus)
    if re.match(r'^91[6-9]\d{9}$', phone):
        return "+" + phone
    # Fallback
    return "+" + phone


# ══════════════════════════════════════════════════════════════════════
#  WHATSAPP SENDER
#  FIX 1: Login detection uses multiple selectors + longer timeout
#  FIX 2: Input box selector list expanded, with reload retry
# ══════════════════════════════════════════════════════════════════════

_WA_BROWSER   = None
_WA_PAGE      = None
WA_SESSION_DIR = OUTPUT_DIR / "wa_session"

# All known WhatsApp Web chat-list selectors (newest to oldest)
WA_CHAT_LIST_SELECTORS = [
    'div[data-testid="chat-list"]',
    '#pane-side',
    'div[aria-label="Chat list"]',
    'div[id="pane-side"]',
    'div[role="grid"]',                 # newer WA Web layout
]

# All known WhatsApp Web message input selectors
WA_INPUT_SELECTORS = [
    'div[data-testid="conversation-compose-box-input"]',
    'div[contenteditable="true"][data-tab="10"]',
    'div[contenteditable="true"][title="Type a message"]',
    'footer div[contenteditable="true"]',
    'div[aria-label="Type a message"]',          # ← new
    'div[aria-placeholder="Type a message"]',    # ← new
    'div[contenteditable="true"][spellcheck="true"]',  # ← new
    'div[role="textbox"]',                       # ← generic fallback
]

WA_SEND_SELECTORS = [
    'button[data-testid="compose-btn-send"]',
    'span[data-testid="send"]',
    'span[data-icon="send"]',
    'button[aria-label="Send"]',
    'button[aria-label="Send message"]',         # ← new
    'div[aria-label="Send"]',                    # ← new
]


def _wait_for_chat_list(page, timeout_ms=30000) -> bool:
    """Try all known chat-list selectors. Returns True if any matched."""
    deadline = time.time() + timeout_ms / 1000
    while time.time() < deadline:
        for sel in WA_CHAT_LIST_SELECTORS:
            try:
                page.wait_for_selector(sel, timeout=3000, state="visible")
                return True
            except PWTimeout:
                pass
    return False


def wa_setup():
    global _WA_BROWSER, _WA_PAGE

    WA_SESSION_DIR.mkdir(parents=True, exist_ok=True)

    print("\n" + "─" * 66)
    print("  📱  WHATSAPP SETUP")
    print("─" * 66)

    p       = sync_playwright().start()
    browser = p.chromium.launch_persistent_context(
        user_data_dir = str(WA_SESSION_DIR),
        headless      = False,
        slow_mo       = 50,
        args          = [
            "--start-maximized",
            "--disable-blink-features=AutomationControlled",
        ],
        viewport      = None,
    )

    page = browser.pages[0] if browser.pages else browser.new_page()

    print("  🌐  Opening WhatsApp Web …")
    page.goto("https://web.whatsapp.com", wait_until="domcontentloaded")
    time.sleep(4)

    already_in = _wait_for_chat_list(page, timeout_ms=10000)

    if already_in:
        print("  ✅  Already logged in — session restored.")
    else:
        print()
        print("  ┌─────────────────────────────────────────────────────┐")
        print("  │  📷  QR CODE SCAN REQUIRED  (first-time only)       │")
        print("  │                                                      │")
        print("  │  1. Open WhatsApp on your phone                     │")
        print("  │  2. Tap  ⋮ Menu  →  Linked Devices  →  Link Device  │")
        print("  │  3. Scan the QR code in the browser window          │")
        print("  │  4. Wait for chats to load, then press Enter ✅      │")
        print("  └─────────────────────────────────────────────────────┘")
        print()
        input("  ⏳  Press Enter AFTER your chats are visible in the browser …")

        # Give WhatsApp extra time to fully load after QR scan
        time.sleep(5)
        already_in = _wait_for_chat_list(page, timeout_ms=20000)

        if already_in:
            print("  ✅  Login confirmed! Session saved for future runs.")
        else:
            print("  ⚠️   Chat list not detected yet — will attempt to send anyway.")
            print("       If messages fail, re-run and scan the QR code again.")

    _WA_BROWSER = browser
    _WA_PAGE    = page
    print("─" * 66 + "\n")
    return p


def wa_teardown(p):
    global _WA_BROWSER, _WA_PAGE
    try:
        if _WA_BROWSER:
            _WA_BROWSER.close()
        p.stop()
    except Exception:
        pass
    _WA_BROWSER = None
    _WA_PAGE    = None


def _send_one_message(phone: str, message: str) -> str:
    """
    Send a single WhatsApp message via the persistent browser session.

    FIX: If the input box is not found on first try, reload the URL once
         and retry — this handles cases where WA Web throws an error page
         on the first navigation to a new chat.
    """
    global _WA_PAGE

    clean = phone.lstrip("+")
    url   = f"https://web.whatsapp.com/send?phone={clean}&text&app_absent=0"

    def _try_send() -> str:
        """One attempt: navigate, find input, type, send."""
        try:
            _WA_PAGE.goto(url, wait_until="domcontentloaded", timeout=25000)
        except Exception:
            pass  # page may timeout but still render

        time.sleep(3)  # let WA Web settle

        # Find the input box
        input_box = None
        for sel in WA_INPUT_SELECTORS:
            try:
                input_box = _WA_PAGE.wait_for_selector(sel, timeout=10000, state="visible")
                if input_box:
                    break
            except PWTimeout:
                continue

        if not input_box:
            return "FAILED"

        # Type message line by line
        try:
            input_box.click(timeout=3000)
        except Exception:
            # If the click is intercepted, it almost always means an "Invalid Number" popup appeared.
            return "INVALID_NUMBER"

        time.sleep(0.5)
        lines = message.split("\n")
        for i, line in enumerate(lines):
            input_box.type(line, delay=15)
            if i < len(lines) - 1:
                _WA_PAGE.keyboard.press("Shift+Enter")

        time.sleep(0.5)

        # Click Send
        for sel in WA_SEND_SELECTORS:
            try:
                btn = _WA_PAGE.wait_for_selector(sel, timeout=5000, state="visible")
                if btn:
                    btn.click(timeout=3000)
                    time.sleep(WA_DELAY)
                    return "SUCCESS"
            except Exception:
                continue

        # Fallback: press Enter
        _WA_PAGE.keyboard.press("Enter")
        time.sleep(WA_DELAY)
        return "SUCCESS"

    # First attempt
    res = _try_send()
    if res in ("SUCCESS", "INVALID_NUMBER"):
        return res

    # Retry once after a short wait (handles transient WA Web errors)
    print(f"       🔄  Retrying WhatsApp send for {phone} …")
    time.sleep(4)
    return _try_send()


def send_whatsapp(lead: dict) -> dict:
    global _WA_PAGE

    phone = _normalise_phone(lead.get("phone", ""))

    if not phone or phone in ("+", ""):
        return {"sent": False, "reason": "No phone number"}
    if SEND_TO_COUNTRY_CODE and not phone.startswith(SEND_TO_COUNTRY_CODE):
        return {"sent": False, "reason": f"Not a {SEND_TO_COUNTRY_CODE} number ({phone})"}
    if WA_MODE == "none":
        return {"sent": False, "reason": "WA_MODE=none"}
    if _WA_PAGE is None:
        return {"sent": False, "reason": "WhatsApp session not initialised"}

    message = build_wa_message(lead)

    try:
        ok = _send_one_message(phone, message)
        if ok == "SUCCESS":
            return {"sent": True, "phone": phone, "mode": "auto-session"}
        elif ok == "INVALID_NUMBER":
            return {"sent": False, "reason": "Number is invalid on WhatsApp (overlay blocked input)"}
        else:
            return {"sent": False, "reason": "Input box not found after retry (network/layout error)"}
    except Exception as e:
        return {"sent": False, "reason": str(e)}


# ══════════════════════════════════════════════════════════════════════
#  OUTPUT
# ══════════════════════════════════════════════════════════════════════

CSV_COLUMNS = [
    "name", "address", "phone", "rating", "reviews", "website",
    "website_status", "mobile_friendly", "slow", "outdated",
    "load_time_s", "issues", "suggestions",
    "reference_site_name", "reference_site_url",
    "lead_quality", "google_maps_link",
    "wa_sent", "wa_reason", "scraped_at",
]


def save_json(leads: list, path: pathlib.Path):
    OUTPUT_DIR.mkdir(exist_ok=True)
    clean = [{k: v for k, v in l.items() if not k.startswith("_")} for l in leads]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(clean, f, ensure_ascii=False, indent=2)
    print(f"  💾  JSON → {path}")


def save_csv(leads: list, path: pathlib.Path):
    OUTPUT_DIR.mkdir(exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        for lead in leads:
            flat = {**lead}
            flat["reference_site_name"] = lead.get("reference_site", {}).get("name", "")
            flat["reference_site_url"]  = lead.get("reference_site", {}).get("url",  "")
            flat["google_maps_link"]    = lead.get("google_maps", "")
            flat["wa_sent"]             = lead.get("whatsapp", {}).get("sent",   False)
            flat["wa_reason"]           = lead.get("whatsapp", {}).get("reason", "")
            writer.writerow(flat)
    print(f"  💾  CSV  → {path}")


# ══════════════════════════════════════════════════════════════════════
#  MAIN
# ══════════════════════════════════════════════════════════════════════

def run():
    OUTPUT_JSON = OUTPUT_DIR / f"leads_{SEARCH_CATEGORY}_{SEARCH_CITY}.json"
    OUTPUT_CSV  = OUTPUT_DIR / f"leads_{SEARCH_CATEGORY}_{SEARCH_CITY}.csv"

    print("\n" + "═" * 66)
    print("  LOCAL BUSINESS LEAD GENERATOR  v4.1  —  100% FREE")
    print(f"  City     : {SEARCH_CITY}")
    print(f"  Category : {SEARCH_CATEGORY}")
    print(f"  WA Mode  : {WA_MODE}")
    print("═" * 66)

    raw = scrape_google_maps(SEARCH_CATEGORY, SEARCH_CITY, MAX_RESULTS)
    if not raw:
        print("❌  No results scraped. Try with HEADLESS=false and check for captcha.")
        sys.exit(1)

    pw_instance = None
    if WA_MODE != "none":
        pw_instance = wa_setup()

    print("  🔬  Analysing websites …\n")
    leads, wa_sent, wa_failed = [], 0, 0

    for idx, place in enumerate(raw, 1):
        name    = place.get("name", "Unknown")
        phone   = place.get("phone", "")
        website = place.get("website", "")
        address = place.get("address", "")
        types   = place.get("_raw_types", [])

        try:
            rating = float(str(place.get("rating", "0")).replace(",", "."))
        except ValueError:
            rating = 0.0

        print(f"  [{idx:02d}/{len(raw)}] {name}  |  ⭐ {rating}  |  📞 {phone or '—'}")

        analysis = analyze_website(website)
        has_web  = bool(website)
        quality  = lead_quality(has_web, rating, analysis)
        ref      = get_reference(types)
        cfg      = get_config(types)

        lead = {
            "_raw_types":      types,
            "name":            name,
            "category":        cfg["label"],
            "phone":           phone,
            "address":         address,
            "rating":          rating,
            "reviews":         place.get("reviews", ""),
            "website":         website,
            "website_status":  analysis["status"],
            "mobile_friendly": analysis["mobile_friendly"],
            "slow":            analysis["slow"],
            "outdated":        analysis["outdated"],
            "load_time_s":     analysis["load_time_s"],
            "issues":          analysis["issues"],
            "suggestions":     analysis["suggestions"],
            "reference_site":  ref,
            "lead_quality":    quality,
            "google_maps":     place.get("google_maps", ""),
            "scraped_at":      datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z"),
        }

        wa_result = send_whatsapp(lead)
        lead["whatsapp"] = wa_result

        if wa_result["sent"]:
            wa_sent += 1
            print(f"       📲  WhatsApp → {wa_result['phone']}  [{wa_result['mode']}]")
        else:
            wa_failed += 1
            if WA_MODE != "none":
                print(f"       ⚠️   WA skip: {wa_result.get('reason', '')}")

        leads.append(lead)

    if pw_instance:
        wa_teardown(pw_instance)
        print("  🔒  WhatsApp browser closed.")

    print()
    save_json(leads, OUTPUT_JSON)
    save_csv(leads,  OUTPUT_CSV)

    high   = sum(1 for l in leads if l["lead_quality"] == "High")
    medium = sum(1 for l in leads if l["lead_quality"] == "Medium")
    low    = sum(1 for l in leads if l["lead_quality"] == "Low")

    print("\n" + "═" * 66)
    print("  ✅  ALL DONE!")
    print(f"  Total leads scraped   : {len(leads)}")
    print(f"  🟢 High  (no website) : {high}")
    print(f"  🟡 Medium (issues)    : {medium}")
    print(f"  ⚪ Low   (modern)     : {low}")
    if WA_MODE != "none":
        print(f"  📲 WhatsApp sent      : {wa_sent}")
        print(f"  ⚠️  WA skipped         : {wa_failed}")
    print(f"\n  📁 Output: {OUTPUT_DIR.resolve()}")
    print("═" * 66)

    sample = next((l for l in leads if l["lead_quality"] in ("High", "Medium")), None)
    if sample:
        print("\n📋  SAMPLE WHATSAPP MESSAGE:\n")
        print("─" * 66)
        print(build_wa_message(sample))
        print("─" * 66)


if __name__ == "__main__":
    run()