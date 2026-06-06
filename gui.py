import tkinter as tk
from tkinter import messagebox
import threading
import queue
from browser_manager import start_browser, get_available_browsers, connect_to_active_browser
from customer import start_war_bot

# Queue untuk mengirim perintah ke browser worker
browser_queue = queue.Queue()

def browser_worker():
    """Thread tunggal yang menangani SEMUA operasi Playwright"""
    while True:
        command, data, callback_success, callback_error = browser_queue.get()
        if command == "QUIT":
            break
        
        try:
            if command == "LAUNCH":
                print(f"Worker: Meluncurkan browser {data['choice']} ke {len(data['urls'])} tab...")
                start_browser(data['urls'], data['choice'])
                root.after(0, lambda: callback_success(data['choice']))
            
            elif command == "CONNECT":
                print(f"Worker: Menyambung ke browser aktif ({len(data['urls'])} tab target)...")
                connect_to_active_browser(data['urls'])
                root.after(0, callback_success)
            
            elif command == "EXECUTE":
                print(f"Worker: Menjalankan otomasi pencarian tiket...")
                start_war_bot(
                    data.get('card_number', ''),
                    data.get('expiry_month', ''),
                    data.get('expiry_year', ''),
                    data.get('cvv', ''),
                    data.get('refresh_interval', 5),
                    data.get('action_delay', 500)
                )
                root.after(0, callback_success)
            
            elif command == "STOP":
                from customer import stop_war_bot
                stop_war_bot()
                root.after(0, callback_success)

            elif command == "SHUTDOWN":
                from customer import stop_war_bot
                from browser_manager import shutdown_browser
                stop_war_bot()
                shutdown_browser()
                root.after(0, callback_success)
        
        except Exception as e:
            print(f"Worker Error: {e}")
            root.after(0, lambda ex=e: callback_error(ex))
        
        browser_queue.task_done()

# Jalankan worker thread
threading.Thread(target=browser_worker, daemon=True).start()

# --- Callbacks ---

def on_launch_success(choice):
    btn_submit.config(state=tk.NORMAL)
    status_label.config(text=f"Status: {choice} Siap!", fg="green")
    messagebox.showinfo("Success", f"{choice} berhasil dibuka!")

def on_connect_success():
    btn_submit.config(state=tk.NORMAL)
    status_label.config(text="Status: Tersambung ke Browser Aktif!", fg="green")
    messagebox.showinfo("Success", "Berhasil tersambung ke browser Anda!")

def on_error(e):
    if not root.winfo_exists(): return
    status_label.config(text="Status: Terjadi Kesalahan.", fg="red")
    messagebox.showerror("Error", str(e))

def on_reset_success():
    if not root.winfo_exists(): return
    btn_submit.config(state=tk.DISABLED, text="Proses Tiket")
    status_label.config(text="Status: Browser dimatikan.", fg="gray")
    messagebox.showinfo("Success", "Bot dan Browser berhasil di-reset!")

def on_stop_success():
    if not root.winfo_exists(): return
    btn_submit.config(state=tk.NORMAL, text="Proses Tiket")
    status_label.config(text="Status: Bot berhenti.", fg="orange")
    messagebox.showinfo("Stopped", "Otomasi bot dihentikan.")

def on_execute_success():
    if not root.winfo_exists(): return
    btn_submit.config(state=tk.NORMAL, text="Proses Tiket")
    status_label.config(text="Status: Selesai / Terhenti.", fg="green")
    messagebox.showinfo("Success", "Bot telah memproses tiket!")

# --- UI Actions ---

def get_ticket_urls():
    """Mengambil daftar URL dari Text box, satu per baris"""
    raw_text = entry_ticket_url.get("1.0", tk.END).strip()
    return [url.strip() for url in raw_text.split("\n") if url.strip()]

def launch_new():
    choice = selected_browser.get()
    urls = get_ticket_urls()
    if not urls:
        messagebox.showwarning("Warning", "Masukkan minimal satu URL tiket!")
        return
    status_label.config(text="Status: Membuka browser baru...", fg="orange")
    browser_queue.put(("LAUNCH", {"choice": choice, "urls": urls}, on_launch_success, on_error))

def connect_existing():
    urls = get_ticket_urls()
    if not urls:
        messagebox.showwarning("Warning", "Masukkan minimal satu URL tiket!")
        return
    status_label.config(text="Status: Menghubungkan ke browser aktif...", fg="blue")
    browser_queue.put(("CONNECT", {"urls": urls}, on_connect_success, on_error))

def submit():
    card = entry_card_number.get().strip()
    month = entry_expiry_month.get().strip()
    year = entry_expiry_year.get().strip()
    cvv = entry_cvv.get().strip()
    refresh_val = entry_refresh.get().strip()

    if not card or not month or not year or not cvv:
        messagebox.showwarning("Warning", "Semua field Payment (Card, Month, Year, CVV) harus diisi!")
        return

    try:
        refresh_interval = int(refresh_val)
    except:
        refresh_interval = 5

    try:
        action_delay = int(entry_action_delay.get().strip())
    except:
        action_delay = 500

    btn_submit.config(state=tk.DISABLED, text="Mencari Tiket...")
    data = {
        "card_number": card,
        "expiry_month": month,
        "expiry_year": year,
        "cvv": cvv,
        "refresh_interval": refresh_interval,
        "action_delay": action_delay
    }
    browser_queue.put(("EXECUTE", data, on_execute_success, on_error))

def stop_bot():
    from customer import stop_war_bot
    stop_war_bot()  # Langsung set flag, tidak perlu queue
    status_label.config(text="Status: Sinyal stop dikirim...", fg="orange")
    on_stop_success()

def reset_bot():
    if messagebox.askyesno("Confirm", "Ini akan menutup browser dan meriset bot. Lanjutkan?"):
        status_label.config(text="Status: Mematikan browser...", fg="red")
        browser_queue.put(("SHUTDOWN", {}, on_reset_success, on_error))

# --- GUI Layout ---

root = tk.Tk()
root.title("BOT TXCRFT - Active Browser Support")
root.geometry("480x700")

# --- Container Scrollable ---
main_canvas = tk.Canvas(root)
scrollbar = tk.Scrollbar(root, orient="vertical", command=main_canvas.yview)
scrollable_frame = tk.Frame(main_canvas)

scrollable_frame.bind(
    "<Configure>",
    lambda e: main_canvas.configure(scrollregion=main_canvas.bbox("all"))
)

main_canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
main_canvas.configure(yscrollcommand=scrollbar.set)

main_canvas.pack(side="left", fill="both", expand=True)
scrollbar.pack(side="right", fill="y")

# Gunakan 'scrollable_frame' sebagai parent untuk semua widget
# URL Configuration
frame_url = tk.LabelFrame(scrollable_frame, text="Target URL", padx=10, pady=10)
frame_url.pack(padx=20, pady=10, fill="x")

tk.Label(frame_url, text="Ticket Area URLs (Satu per baris):").pack(anchor="w")
entry_ticket_url = tk.Text(frame_url, width=50, height=4)
entry_ticket_url.insert("1.0", "https://tixcraft.com/ticket/area/26_btskns/22510\nhttps://tixcraft.com/ticket/area/26_btskns/22763")
entry_ticket_url.pack(fill="x", pady=2)

# Settings
frame_settings = tk.LabelFrame(scrollable_frame, text="Browser Control & Refresh", padx=10, pady=10)
frame_settings.pack(padx=20, pady=10, fill="x")

# Option 1: Connect to Active
btn_connect = tk.Button(frame_settings, text="Sambung ke Browser Aktif (Chrome/Firefox)", 
                        command=connect_existing, bg="#FF9800", fg="white", font=("Arial", 10, "bold"))
btn_connect.pack(fill="x", pady=5)
tk.Label(frame_settings, text="(Pastikan browser dibuka dengan flag remote-debugging)", fg="gray", font=("Arial", 8)).pack()

tk.Label(frame_settings, text="--- ATAU ---").pack(pady=5)

# Option 2: Launch New
selected_browser = tk.StringVar(root)
available = get_available_browsers()
selected_browser.set(available[0] if available else "Chromium (Bundled)")
tk.OptionMenu(frame_settings, selected_browser, *available).pack(fill="x", pady=2)
tk.Button(frame_settings, text="Buka Browser Baru (Bot Profile)", command=launch_new).pack(fill="x", pady=5)

tk.Label(frame_settings, text="Refresh Interval (Detik):").pack(anchor="w", pady=(10,0))
frame_sub_settings = tk.Frame(frame_settings)
frame_sub_settings.pack(anchor="w", fill="x")

entry_refresh = tk.Entry(frame_sub_settings, width=10)
entry_refresh.insert(0, "5")
entry_refresh.pack(side="left", pady=2)

tk.Label(frame_sub_settings, text=" | Action Delay (ms):").pack(side="left", padx=(5,0))
entry_action_delay = tk.Entry(frame_sub_settings, width=10)
entry_action_delay.insert(0, "500")
entry_action_delay.pack(side="left", pady=2)

status_label = tk.Label(frame_settings, text="Status: Menunggu instruksi", fg="gray", font=("Arial", 9, "italic"))
status_label.pack(anchor="w", pady=5)

# Payment Info
frame_payment = tk.LabelFrame(scrollable_frame, text="Payment Information (Mandatory)", padx=10, pady=10)
frame_payment.pack(padx=20, pady=10, fill="x")

for label, var_name in [
    ("Card Number", "entry_card_number"), 
    ("Exp Month (MM)", "entry_expiry_month"), 
    ("Exp Year (YYYY)", "entry_expiry_year"), 
    ("CVV", "entry_cvv")
]:
    tk.Label(frame_payment, text=label).pack(anchor="w")
    ent = tk.Entry(frame_payment, width=50)
    ent.pack(fill="x", pady=2)
    globals()[var_name] = ent

btn_submit = tk.Button(scrollable_frame, text="Proses Tiket", command=submit, state=tk.DISABLED, 
                       bg="#2196F3", fg="white", font=("Arial", 12, "bold"), height=2)
btn_submit.pack(padx=20, pady=(20,5), fill="x")

# Reset / Stop buttons
frame_controls = tk.Frame(scrollable_frame)
frame_controls.pack(padx=20, pady=10, fill="x")

tk.Button(frame_controls, text="🛑 Stop Bot", command=stop_bot, bg="#FF5722", fg="white", font=("Arial", 10, "bold"), width=15).pack(side="left", expand=True, padx=5)
tk.Button(frame_controls, text="🔄 Reset/Shutdown", command=reset_bot, bg="#9E9E9E", fg="white", font=("Arial", 10, "bold"), width=15).pack(side="right", expand=True, padx=5)


root.mainloop()