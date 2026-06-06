import browser_manager
import time

war_bot_running = False

def stop_war_bot():
    global war_bot_running
    war_bot_running = False
    print("Bot diminta berhenti...")

def start_war_bot(card_number, expiry_month, expiry_year, cvv, refresh_interval=5, action_delay=500):
    global war_bot_running
    war_bot_running = True
    
    wait_time = action_delay / 1000.0
    
    pages = browser_manager.active_war_pages
    if not pages:
        print("Error: Tidak ada tab war aktif.")
        return

    print(f"Memulai monitoring pada {len(pages)} tab dengan jeda {refresh_interval} detik...")
    
    # Tambahkan handler untuk dialog (alert) agar tidak crash
    # Dan inject stealth script untuk menyembunyikan tanda otomasi
    stealth_script = """
    Object.defineProperty(navigator, 'webdriver', {
        get: () => undefined
    });
    """
    for page in pages:
        try:
            page.js_error_count = 0 # Inisialisasi counter
            def make_handler(p):
                def handler(dialog):
                    print(f"[ALERT dari browser]: {dialog.message}")
                    dialog.dismiss()
                return handler
            page.on("dialog", make_handler(page))
            page.add_init_script(stealth_script)
        except: pass

    while war_bot_running:
        # 1. Scan semua tab untuk ketersediaan
        for page in pages:
            area_url = page.url # Simpan URL halaman ini sebelum klik apapun
            try:
                # Cari link (<a>) di dalam baris yang memiliki teks "Available" atau "seat(s) remaining"
                available_links = page.locator('tr:has-text("Available") a, tr:has-text("seat(s) remaining") a, a:has-text("Available"), a:has-text("seat(s) remaining")')
                
                if available_links.count() > 0:
                    for i in range(available_links.count()):
                        link = available_links.nth(i)
                        if link.is_visible():
                            print(f"!!! TIKET DITEMUKAN di {page.url} !!!")
                            page.bring_to_front()
                            
                            print("Mencoba klik link tiket...")
                            link.click(force=True)
                            
                            # --- OTOMASI SETELAH KLIK ---
                            print("Menunggu halaman form atau denah dimuat...")
                            try:
                                # Tunggu sampai selector harga muncul (Halaman Form) ATAU Denah muncul
                                page.wait_for_load_state("load", timeout=15000)
                                
                                # Cek apakah ini halaman Denah (Map)
                                if "/activity/game/" in page.url:
                                    print("Deteksi Halaman Denah. Mencoba pilih kursi otomatis...")
                                    # Cari elemen kursi yang tersedia (biasanya elemen yang clickable di denah)
                                    # Tixcraft sering pakai SVG rect/path atau area[title*='Available']
                                    seat_selector = 'rect.available, path.available, circle.available, area[title*="Available"], .seat-available'
                                    try:
                                        page.wait_for_selector(seat_selector, timeout=7000)
                                        seats = page.locator(seat_selector)
                                        if seats.count() > 0:
                                            print(f"Mengklik kursi pertama dari {seats.count()} yang tersedia...")
                                            seats.first.click(force=True)
                                            # Tunggu sebentar sampai beralih ke form qty
                                            page.wait_for_load_state("load", timeout=10000)
                                    except:
                                        print("Gagal menemukan kursi yang bisa diklik di denah.")
                                        page.goto(area_url)
                                        break

                                # Tunggu selector harga muncul (sekarang harusnya sudah di halaman form)
                                page.wait_for_selector('select[id*="TicketForm_ticketPrice"], select[name*="TicketForm[ticketPrice]"]', timeout=7000)
                                
                                time.sleep(wait_time) # Jeda manusia
                                print("Memilih jumlah tiket (1)...")
                                selector_qty = 'select[id*="TicketForm_ticketPrice"], select[name*="TicketForm[ticketPrice]"]'
                                page.select_option(selector_qty, value='1')
                            except Exception as e: 
                                print(f"Gagal memproses form/denah (Kemungkinan tiket hangus/antrean): {e}")
                                try:
                                    page.goto(area_url)
                                except: pass
                                break # Balik ke scan

                            try:
                                page.wait_for_selector('#TicketForm_agree', timeout=3000)
                                time.sleep(wait_time) # Jeda manusia
                                page.check('#TicketForm_agree')
                            except: pass

                            try:
                                # Fokus ke captcha agar user tinggal ketik
                                page.wait_for_selector('#TicketForm_verifyCode', timeout=3000)
                                time.sleep(wait_time) # Jeda manusia
                                page.focus('#TicketForm_verifyCode')
                                print(">>> SIAP! Masukkan CAPTCHA dan tekan Enter/Submit.")
                            except: pass
                                
                            # --- TUNGGU USER SUBMIT & PEMBAYARAN ---
                            try:
                                print("Menunggu booking dikonfirmasi...")
                                GRACE_PERIOD = 25  # detik bebas ganggu untuk input CAPTCHA
                                start_time = time.time()
                                while (time.time() - start_time) < 120:
                                    if not war_bot_running: return
                                    
                                    current_url = page.url
                                    elapsed = time.time() - start_time
                                    
                                    # 1. Jika sudah masuk halaman pembayaran/checkout
                                    if "/ticket/checkout/" in current_url or "/ticket/payment/" in current_url:
                                        print("Redirect ke Payment terdeteksi. Mengisi data kartu...")
                                        break
                                    
                                    # --- GRACE PERIOD: Jangan cek error dulu 25 detik pertama ---
                                    if elapsed < GRACE_PERIOD:
                                        time.sleep(1)
                                        continue
                                    
                                    # 2. Setelah grace period: cek error di halaman
                                    if page.locator(".alert-danger, .alert-warning, #msg-error").count() > 0:
                                        error_msg = page.locator(".alert-danger, .alert-warning, #msg-error").first.inner_text()
                                        
                                        if "JavaScript is deactivated" in error_msg:
                                            print("Deteksi Anti-Bot (JS Deactivated). Kembali ke halaman area, coba lagi...")
                                            page.js_error_count = 0
                                            try: page.goto(area_url)
                                            except: pass
                                            break
                                            
                                        print(f"Booking Gagal Terdeteksi: {error_msg}")
                                        try:
                                            page.goto(area_url)
                                        except: pass
                                        break

                                    # 3. Jika URL balik ke area (gagal total) — lanjut scan
                                    if "/ticket/area/" in current_url:
                                        print("Booking gagal (Kembali ke halaman area). Melanjutkan scan...")
                                        break

                                    time.sleep(1)
                                
                                # Jika keluar loop karena redirect (break)
                                if "/ticket/checkout/" in current_url or "/ticket/payment/" in current_url:
                                    page.wait_for_selector('#cardNumber', timeout=60000)
                                    time.sleep(wait_time) # Jeda manusia
                                    page.fill('#cardNumber', card_number)
                                    
                                    time.sleep(wait_time)
                                    page.select_option('#ExpirationMonth', value=expiry_month)
                                    
                                    time.sleep(wait_time)
                                    page.select_option('#ExpirationYear', value=expiry_year)
                                    
                                    time.sleep(wait_time)
                                    page.fill('#check_num', cvv)
                                    print("Data pembayaran terisi otomatis.")
                                    # Klik tombol final submit jika ada? User minta manual klik biasanya aman.
                                    # page.click('#btn_box') 
                            except Exception as e:
                                print(f"Proses checkout terinterupsi: {e}")
                                return

                            return # Selesai setelah menemukan satu dan memprosesnya
            except Exception as e:
                print(f"Error pada tab {page.url}: {e}")
        
        # 2. Jeda antar scan
        time.sleep(1) 
        
        # 3. Refresh semua tab secara BERTAHAP (Staggered)
        for i, page in enumerate(pages):
            try:
                # Hanya refresh jika masih di halaman area (bukan form login/checkout)
                if "/ticket/area/" in page.url:
                    print(f"Refreshing tab {i+1}...")
                    page.reload()
                    
                    # Jeda 3 detik SEBELUM refresh tab berikutnya (kecuali tab terakhir)
                    if i < len(pages) - 1:
                        time.sleep(5)
            except Exception as e:
                print(f"Gagal refresh tab {i+1}: {e}")
        
        print(f"Putaran scan selesai. Menunggu {refresh_interval} detik sebelum scan ulang...")
        time.sleep(refresh_interval)