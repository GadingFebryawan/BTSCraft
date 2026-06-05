from playwright.sync_api import sync_playwright
import os
import requests

playwright = None
browser = None
context = None
page = None
active_war_pages = []  # List untuk menyimpan tab-tab khusus war

# Daftar browser yang didukung
DEFAULT_PATHS = {
    "Google Chrome": "/usr/bin/google-chrome",
    "Firefox": "/usr/bin/firefox",
    "Chromium (Bundled)": None
}

def get_available_browsers():
    available = []
    for name, path in DEFAULT_PATHS.items():
        if path is None or os.path.exists(path):
            available.append(name)
    return available

def connect_to_active_browser(target_urls, port=9222):
    """Mencoba menyambung ke browser yang sudah terbuka via CDP dan menyiapkan tab-tab target"""
    global playwright, browser, context, page, active_war_pages
    
    if playwright is None:
        print("Initializing Playwright engine...")
        try:
            from playwright.sync_api import sync_playwright
            playwright = sync_playwright().start()
        except Exception as e:
            raise Exception(f"Gagal inisialisasi Playwright: {e}")
    
    if playwright is None:
        raise Exception("Playwright engine failed to start (NoneType).")
    
    if not isinstance(target_urls, list):
        target_urls = [target_urls]
        
    active_war_pages = [] # Reset daftar tab war
    
    cdp_url = f"http://127.0.0.1:{port}"
    found = False
    
    # Cek ketersediaan server
    for host in ["127.0.0.1", "localhost"]:
        try:
            # Firefox sering tidak punya /json/version, tapi punya /json
            url_check = f"http://{host}:{port}/json"
            print(f"Mengecek browser di {url_check}...")
            response = requests.get(url_check, timeout=3)
            if response.status_code == 200:
                print(f"Browser ditemukan di {host}!")
                cdp_url = f"http://{host}:{port}"
                found = True
                break
        except:
            continue
            
    if not found:
        print(f"Peringatan: Server tidak merespon di port {port}. Mencoba paksa...")

    try:
        print(f"Menghubungkan ke {cdp_url}...")
        # Gunakan Playwright untuk connect
        browser = playwright.chromium.connect_over_cdp(cdp_url)
        context = browser.contexts[0]
        page = context.pages[0] if context.pages else context.new_page()
        
        # SIAPKAN TAB-TAB TARGET
        for url in target_urls:
            if not url: continue
            
            # Cek apakah sudah ada tab dengan URL ini
            found_page = None
            for p in context.pages:
                if url in p.url:
                    found_page = p
                    break
            
            if found_page:
                print(f"Menggunakan tab yang sudah ada untuk: {url}")
                active_war_pages.append(found_page)
            else:
                print(f"Membuka tab baru untuk: {url}")
                new_p = context.new_page()
                new_p.goto(url, timeout=15000, wait_until="commit")
                active_war_pages.append(new_p)
        
        # Set 'page' global ke tab pertama sebagai fallback
        if active_war_pages:
            page = active_war_pages[0]
            
        print(f"Berhasil tersambung. {len(active_war_pages)} tab war siap dihalaman!")
        return True
    except Exception as e:
        err_msg = str(e)
        if "404" in err_msg and "version" in err_msg:
             # Khusus Firefox error 404 di /json/version
             raise Exception(f"Firefox terdeteksi tapi menolak koneksi CDP standar.\n\nSaran: Untuk fitur 'Sambung Browser Aktif', gunakan GOOGLE CHROME agar lebih stabil.")
        raise Exception(f"Gagal menyambung: {e}")

def start_browser(target_urls, browser_choice="Chromium (Bundled)"):
    global playwright, browser, context, page, active_war_pages
    
    if not isinstance(target_urls, list):
        target_urls = [target_urls]
        
    active_war_pages = []
    try:
        if context: context.close()
        if browser: browser.close()
    except: pass
    
    if playwright is None:
        playwright = sync_playwright().start()

    executable_path = DEFAULT_PATHS.get(browser_choice)
    user_data_dir = os.path.join(os.getcwd(), "browser_profiles", browser_choice.replace(" ", "_"))
    os.makedirs(user_data_dir, exist_ok=True)

    print(f"Membuka browser baru: {browser_choice}")
    
    if browser_choice == "Firefox":
        context = playwright.firefox.launch_persistent_context(
            user_data_dir,
            executable_path=executable_path,
            headless=False,
            args=["--no-remote"]
        )
    else:
        context = playwright.chromium.launch_persistent_context(
            user_data_dir,
            executable_path=executable_path,
            headless=False,
            ignore_default_args=["--no-sandbox", "--disable-setuid-sandbox"]
        )

    # Buka tab-tab target
    for url in target_urls:
        if not url: continue
        print(f"Membuka tab untuk: {url}")
        new_p = context.new_page()
        try:
            new_p.goto(url, timeout=15000, wait_until="commit")
        except:
            pass
        active_war_pages.append(new_p)
    
    if active_war_pages:
        page = active_war_pages[0]
        
    print(f"Browser {browser_choice} siap.")
    return True

def shutdown_browser():
    """Menutup browser dan membersihkan semua resource Playwright"""
    global playwright, browser, context, page, active_war_pages
    print("Shutting down browser engine...")
    try:
        if context: context.close()
        if browser: browser.close()
        if playwright: playwright.stop()
    except Exception as e:
        print(f"Error during shutdown: {e}")
    finally:
        playwright = None
        browser = None
        context = None
        page = None
        active_war_pages = []
        print("Browser engine cleaned up.")