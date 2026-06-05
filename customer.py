import browser_manager
import time

war_bot_running = False

def stop_war_bot():
    global war_bot_running
    war_bot_running = False
    print("Bot diminta berhenti...")

def start_war_bot(card_number, expiry_month, expiry_year, cvv, refresh_interval=5):
    global war_bot_running
    war_bot_running = True
    
    pages = browser_manager.active_war_pages
    if not pages:
        print("Error: Tidak ada tab war aktif.")
        return

    print(f"Memulai monitoring pada {len(pages)} tab dengan jeda {refresh_interval} detik...")
    
    while war_bot_running:
        # 1. Scan semua tab untuk ketersediaan
        for page in pages:
            try:
                # Check for "seat(s) remaining" or "Available"
                available = page.get_by_text("seat(s) remaining").or_(page.get_by_text("Available"))
                
                if available.count() > 0:
                    # Cari yang visible
                    for i in range(available.count()):
                        el = available.nth(i)
                        if el.is_visible():
                            print(f"!!! TIKET DITEMUKAN di {page.url} !!!")
                            page.bring_to_front()
                            el.click()
                            
                            # --- OTOMASI SETELAH KLIK ---
                            print("Mencari selector harga...")
                            try:
                                page.wait_for_selector('select[id*="TicketForm_ticketPrice"]', timeout=5000)
                                page.select_option('select[id*="TicketForm_ticketPrice"]', value='1')
                            except: pass

                            try:
                                page.wait_for_selector('#TicketForm_agree', timeout=3000)
                                page.check('#TicketForm_agree')
                            except: pass

                            try:
                                page.wait_for_selector('#TicketForm_verifyCode', timeout=3000)
                                page.focus('#TicketForm_verifyCode')
                                print("Siap! Isi captcha dan klik Submit.")
                            except: pass
                                
                            # --- CHECKOUT & PEMBAYARAN ---
                            try:
                                page.wait_for_selector('#submitButton', timeout=120000, state="visible")
                                page.wait_for_load_state("load")
                                page.click('#submitButton', delay=500) 
                            except: return

                            try:
                                page.wait_for_selector('#cardNumber', timeout=60000)
                                page.fill('#cardNumber', card_number)
                                page.select_option('#ExpirationMonth', value=expiry_month)
                                page.select_option('#ExpirationYear', value=expiry_year)
                                page.fill('#check_num', cvv)
                                print("Data pembayaran terisi otomatis.")
                            except: pass

                            return # Selesai setelah menemukan satu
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
                        time.sleep(3)
            except Exception as e:
                print(f"Gagal refresh tab {i+1}: {e}")
        
        print(f"Putaran scan selesai. Menunggu {refresh_interval} detik sebelum scan ulang...")
        time.sleep(refresh_interval)