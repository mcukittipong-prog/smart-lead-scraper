import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
import pandas as pd
from scraper import run_google_maps_scraper, export_to_excel

class LeadScraperApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Smart Lead & Business Info Scraper v2.0 - Portfolio Edition")
        self.root.geometry("980x700")
        self.root.configure(bg="#F8FAFC")

        self.scraped_data = []
        self.is_running = False

        self.setup_styles()
        self.setup_ui()

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Treeview",
            background="#FFFFFF",
            foreground="#1E293B",
            rowheight=26,
            fieldbackground="#FFFFFF",
            font=("Segoe UI", 9)
        )
        style.configure(
            "Treeview.Heading",
            background="#E2E8F0",
            foreground="#0F172A",
            font=("Segoe UI", 9, "bold")
        )
        style.map("Treeview", background=[("selected", "#DBEAFE")], foreground=[("selected", "#1E3A8A")])

    def setup_ui(self):
        # --- Header Banner ---
        header_frame = tk.Frame(self.root, bg="#0F172A", pady=14)
        header_frame.pack(fill="x")

        title_lbl = tk.Label(
            header_frame,
            text="Smart Lead & Business Info Scraper v2.0",
            font=("Segoe UI", 17, "bold"),
            fg="#FFFFFF",
            bg="#0F172A"
        )
        title_lbl.pack()

        sub_lbl = tk.Label(
            header_frame,
            text="Automated B2B Lead Generation, Contact Enrichment & CRM Export Tool",
            font=("Segoe UI", 10),
            fg="#94A3B8",
            bg="#0F172A"
        )
        sub_lbl.pack()

        # --- Main Container ---
        main_container = tk.Frame(self.root, bg="#F8FAFC")
        main_container.pack(fill="both", expand=True, padx=20, pady=12)

        # --- Top Row: Search Config + Live KPI Cards ---
        top_frame = tk.Frame(main_container, bg="#F8FAFC")
        top_frame.pack(fill="x", pady=(0, 10))

        # Left: Search Configuration
        input_frame = tk.LabelFrame(
            top_frame,
            text=" Search Parameters ",
            font=("Segoe UI", 10, "bold"),
            bg="#FFFFFF",
            fg="#1E293B",
            padx=15,
            pady=10
        )
        input_frame.pack(side="left", fill="both", expand=True, padx=(0, 10))

        tk.Label(input_frame, text="Target Query:", font=("Segoe UI", 9, "bold"), bg="#FFFFFF").grid(row=0, column=0, sticky="w", pady=4)
        self.keyword_var = tk.StringVar(value="Software Companies in Bangkok")
        self.keyword_entry = tk.Entry(input_frame, textvariable=self.keyword_var, font=("Segoe UI", 10), width=36, relief="solid", bd=1)
        self.keyword_entry.grid(row=0, column=1, columnspan=2, padx=8, pady=4, sticky="w")

        tk.Label(input_frame, text="Max Leads:", font=("Segoe UI", 9, "bold"), bg="#FFFFFF").grid(row=1, column=0, sticky="w", pady=4)
        self.max_var = tk.IntVar(value=10)
        self.max_spinbox = tk.Spinbox(input_frame, from_=1, to=100, textvariable=self.max_var, font=("Segoe UI", 10), width=8, relief="solid", bd=1)
        self.max_spinbox.grid(row=1, column=1, padx=8, pady=4, sticky="w")

        self.headless_var = tk.BooleanVar(value=False)
        self.headless_chk = tk.Checkbutton(
            input_frame,
            text="Headless Mode (Hide Browser)",
            variable=self.headless_var,
            font=("Segoe UI", 9),
            bg="#FFFFFF"
        )
        self.headless_chk.grid(row=1, column=2, padx=5, pady=4, sticky="w")

        # Right: KPI Summary Cards
        kpi_frame = tk.Frame(top_frame, bg="#F8FAFC")
        kpi_frame.pack(side="right", fill="y")

        self.total_leads_var = tk.StringVar(value="0")
        self.phones_found_var = tk.StringVar(value="0")
        self.emails_found_var = tk.StringVar(value="0")

        self.create_kpi_card(kpi_frame, "TOTAL LEADS", self.total_leads_var, "#2563EB").pack(side="left", padx=4)
        self.create_kpi_card(kpi_frame, "PHONES FOUND", self.phones_found_var, "#059669").pack(side="left", padx=4)
        self.create_kpi_card(kpi_frame, "EMAILS FOUND", self.emails_found_var, "#7C3AED").pack(side="left", padx=4)

        # --- Action Buttons Bar ---
        btn_frame = tk.Frame(main_container, bg="#F8FAFC")
        btn_frame.pack(fill="x", pady=6)

        self.start_btn = tk.Button(
            btn_frame,
            text="▶ Start Extraction",
            font=("Segoe UI", 10, "bold"),
            bg="#16A34A",
            fg="white",
            padx=18,
            pady=6,
            relief="flat",
            cursor="hand2",
            command=self.start_scraping_thread
        )
        self.start_btn.pack(side="left")

        self.export_csv_btn = tk.Button(
            btn_frame,
            text="📄 Export CSV",
            font=("Segoe UI", 10, "bold"),
            bg="#475569",
            fg="white",
            padx=14,
            pady=6,
            relief="flat",
            cursor="hand2",
            state="disabled",
            command=self.save_csv
        )
        self.export_csv_btn.pack(side="right", padx=(8, 0))

        self.export_excel_btn = tk.Button(
            btn_frame,
            text="📥 Export Excel (.xlsx)",
            font=("Segoe UI", 10, "bold"),
            bg="#2563EB",
            fg="white",
            padx=16,
            pady=6,
            relief="flat",
            cursor="hand2",
            state="disabled",
            command=self.save_excel
        )
        self.export_excel_btn.pack(side="right")

        # --- Live Data Preview Table (Treeview) ---
        table_frame = tk.LabelFrame(
            main_container,
            text=" Live Extracted Leads Preview ",
            font=("Segoe UI", 10, "bold"),
            bg="#FFFFFF",
            fg="#1E293B",
            padx=8,
            pady=8
        )
        table_frame.pack(fill="both", expand=True, pady=(4, 8))

        columns = ("no", "name", "category", "rating", "phone", "email", "website")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=9)

        self.tree.heading("no", text="#")
        self.tree.heading("name", text="Business Name")
        self.tree.heading("category", text="Category")
        self.tree.heading("rating", text="Rating")
        self.tree.heading("phone", text="Phone Number")
        self.tree.heading("email", text="Email Address")
        self.tree.heading("website", text="Website")

        self.tree.column("no", width=35, anchor="center")
        self.tree.column("name", width=210)
        self.tree.column("category", width=130)
        self.tree.column("rating", width=55, anchor="center")
        self.tree.column("phone", width=115)
        self.tree.column("email", width=185)
        self.tree.column("website", width=170)

        tree_scroll_y = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=tree_scroll_y.set)

        self.tree.pack(side="left", fill="both", expand=True)
        tree_scroll_y.pack(side="right", fill="y")

        # --- Execution Log Console ---
        log_frame = tk.LabelFrame(
            main_container,
            text=" System Execution Log ",
            font=("Segoe UI", 9, "bold"),
            bg="#FFFFFF",
            fg="#1E293B",
            padx=8,
            pady=6
        )
        log_frame.pack(fill="x")

        self.log_text = tk.Text(log_frame, height=6, font=("Consolas", 9), bg="#0F172A", fg="#38BDF8", state="disabled", wrap="word")
        self.log_text.pack(side="left", fill="both", expand=True)

        log_scroll = ttk.Scrollbar(log_frame, command=self.log_text.yview)
        log_scroll.pack(side="right", fill="y")
        self.log_text.config(yscrollcommand=log_scroll.set)

    def create_kpi_card(self, parent, title, var, color):
        card = tk.Frame(parent, bg="#FFFFFF", bd=1, relief="solid", padx=14, pady=10)
        tk.Label(card, text=title, font=("Segoe UI", 8, "bold"), fg="#64748B", bg="#FFFFFF").pack()
        tk.Label(card, textvariable=var, font=("Segoe UI", 18, "bold"), fg=color, bg="#FFFFFF").pack()
        return card

    def append_log(self, message):
        timestamp = datetime.now().strftime("%H:%M:%S")
        formatted_msg = f"[{timestamp}] {message}\n"

        def _update():
            self.log_text.config(state="normal")
            self.log_text.insert(tk.END, formatted_msg)
            self.log_text.see(tk.END)
            self.log_text.config(state="disabled")

        self.root.after(0, _update)

    def update_table_and_kpis(self, data):
        def _refresh():
            # Clear existing rows
            for row in self.tree.get_children():
                self.tree.delete(row)

            phones_count = 0
            emails_count = 0

            for item in data:
                if item.get("Phone Number") and item.get("Phone Number") != "N/A":
                    phones_count += 1
                if item.get("Email") and item.get("Email") != "N/A":
                    emails_count += 1

                self.tree.insert("", tk.END, values=(
                    item.get("No.", ""),
                    item.get("Business Name", ""),
                    item.get("Category", ""),
                    item.get("Rating", ""),
                    item.get("Phone Number", ""),
                    item.get("Email", ""),
                    item.get("Website", "")
                ))

            self.total_leads_var.set(str(len(data)))
            self.phones_found_var.set(str(phones_count))
            self.emails_found_var.set(str(emails_count))

        self.root.after(0, _refresh)

    def start_scraping_thread(self):
        keyword = self.keyword_var.get().strip()
        if not keyword:
            messagebox.showwarning("Input Required", "Please enter a target search query.")
            return

        if self.is_running:
            return

        self.is_running = True
        self.scraped_data = []
        self.update_table_and_kpis([])

        self.start_btn.config(state="disabled", text="⏳ Extracting Leads...")
        self.export_excel_btn.config(state="disabled")
        self.export_csv_btn.config(state="disabled")

        self.log_text.config(state="normal")
        self.log_text.delete("1.0", tk.END)
        self.log_text.config(state="disabled")

        thread = threading.Thread(
            target=self.run_task,
            args=(keyword, self.max_var.get(), self.headless_var.get()),
            daemon=True
        )
        thread.start()

    def run_task(self, keyword, max_results, headless):
        data = run_google_maps_scraper(
            keyword=keyword,
            max_results=max_results,
            headless=headless,
            progress_callback=self.append_log
        )
        self.scraped_data = data
        self.is_running = False
        self.update_table_and_kpis(data)

        def _on_complete():
            self.start_btn.config(state="normal", text="▶ Start Extraction")
            if self.scraped_data:
                self.export_excel_btn.config(state="normal")
                self.export_csv_btn.config(state="normal")
                self.append_log(f"✅ Extraction complete! {len(self.scraped_data)} leads loaded into preview table.")
                messagebox.showinfo("Extraction Complete", f"Successfully extracted {len(self.scraped_data)} business leads!")
            else:
                self.append_log("⚠️ No leads found or an error occurred.")

        self.root.after(0, _on_complete)

    def save_excel(self):
        if not self.scraped_data:
            return

        default_name = f"Business_Leads_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"
        filepath = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel Files", "*.xlsx")],
            initialfile=default_name,
            title="Save Business Leads (Excel)"
        )

        if filepath:
            if export_to_excel(self.scraped_data, filepath):
                self.append_log(f"💾 Excel saved: {filepath}")
                messagebox.showinfo("Export Successful", "Excel file exported successfully!")

    def save_csv(self):
        if not self.scraped_data:
            return

        default_name = f"Business_Leads_{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
        filepath = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv")],
            initialfile=default_name,
            title="Save Business Leads (CSV)"
        )

        if filepath:
            df = pd.DataFrame(self.scraped_data)
            df.to_csv(filepath, index=False, encoding="utf-8-sig")
            self.append_log(f"💾 CSV saved: {filepath}")
            messagebox.showinfo("Export Successful", "CSV file exported successfully!")

if __name__ == "__main__":
    root = tk.Tk()
    app = LeadScraperApp(root)
    root.mainloop()