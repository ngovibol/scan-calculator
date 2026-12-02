# -*- coding: utf-8 -*-
"""Offline Excel name checker. Compares one workbook or two to four workbooks."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, font as tkfont
from pathlib import Path
from collections import defaultdict
from difflib import SequenceMatcher
import ctypes
import os
import sys
import unicodedata

from openpyxl import load_workbook, Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

BLUE = "#155e9a"
BG = "#f2f6fb"
FONT_FAMILY = "TkDefaultFont"
FONT_FILENAME = "Khmer OS Siemreap-Kh Auto.ttf"
RESULT_COLUMNS = ("#", "ប្រភេទលទ្ធផល", "ឈ្មោះពេញ ១", "ទីតាំង ១", "ឈ្មោះពេញ ២ / ចំនួន", "ទីតាំង ២", "ភាពស្រដៀង", "ទីតាំងកើតឡើងផ្សេងទៀត")


def load_bundled_font():
    """Load the bundled Khmer font privately so users need not install it."""
    if os.name != "nt":
        return
    bundle_dir = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    font_path = bundle_dir / FONT_FILENAME
    if font_path.is_file():
        # FR_PRIVATE keeps the font scoped to this process (0x10).
        try:
            add_font = ctypes.WinDLL("gdi32", use_last_error=True).AddFontResourceExW
            add_font.argtypes = (ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_void_p)
            add_font.restype = ctypes.c_int
            add_font(str(font_path), 0x10, None)
        except (AttributeError, OSError):
            pass


def choose_font_family(root):
    """Prefer the bundled Khmer font, then another installed Khmer font."""
    families = list(tkfont.families(root))
    for predicate in (
        lambda name: "siemreap" in name.casefold(),
        lambda name: "khmer" in name.casefold() or "battambang" in name.casefold(),
    ):
        match = next((name for name in families if predicate(name)), None)
        if match:
            return match
    return "TkDefaultFont"


def normalize(value):
    """Build a comparison key without altering or splitting the displayed name."""
    if value is None:
        return ""
    value = unicodedata.normalize("NFC", str(value)).casefold().strip()
    # Keep the full name as one phrase. Normalize spacing and punctuation,
    # but never split into or compare individual name tokens.
    normalized = "".join(" " if ch.isspace() or unicodedata.category(ch).startswith("P") else ch for ch in value)
    return " ".join(normalized.split())


def cell_location(sheet_name, cell_ref):
    """Return an Excel-style reference such as Sheet1!B12."""
    if all(ch.isalnum() or ch == "_" for ch in sheet_name):
        sheet = sheet_name
    else:
        sheet = "'" + sheet_name.replace("'", "''") + "'"
    return f"{sheet}!{cell_ref}"


def similarity(a, b):
    return SequenceMatcher(None, a, b).ratio() * 100


def get_sheet_columns(path, sheet_name):
    wb = load_workbook(path, read_only=True, data_only=True)
    try:
        ws = wb[sheet_name]
        first = next(ws.iter_rows(min_row=1, max_row=1, values_only=True), ())
        count = max(ws.max_column or 1, len(first))
        return [f"{get_column_letter(i + 1)} — {str(first[i]).strip()}" if i < len(first) and first[i] is not None else get_column_letter(i + 1) for i in range(count)]
    finally:
        wb.close()


def read_names(path, sheet_name, col_index, has_header):
    wb = load_workbook(path, read_only=True, data_only=True)
    try:
        ws = wb[sheet_name]
        found = []
        for row_num, row in enumerate(ws.iter_rows(values_only=True), start=1):
            if has_header and row_num == 1:
                continue
            value = row[col_index] if col_index < len(row) else None
            key = normalize(value)
            if key:
                # Keep the entire cell as one full name, including Khmer spaces.
                found.append((str(value).strip(), key, row_num, f"{get_column_letter(col_index + 1)}{row_num}"))
        return found
    finally:
        wb.close()


class NameChecker:
    def __init__(self, root):
        self.root = root
        self.root.title("កម្មវិធីស្វែងរកឈ្មោះស្ទួនក្នុង Excel")
        self.root.geometry("1380x820")
        self.root.minsize(1080, 700)
        self.root.configure(bg=BG)
        self.single_path = None
        self.multi_paths = []
        self.single_results = []
        self.multi_results = []
        self._build()

    def _build(self):
        header = tk.Frame(self.root, bg=BLUE, padx=18, pady=12)
        header.pack(fill="x")
        tk.Label(header, text="កម្មវិធីស្វែងរកឈ្មោះស្ទួនក្នុង Excel", font=(FONT_FAMILY, 20, "bold"), fg="white", bg=BLUE).pack(anchor="w")
        tk.Label(header, text="ដំណើរការក្រៅបណ្ដាញ · ពិនិត្យឈ្មោះពេញ · បង្ហាញលេខជួរដេក និងទីតាំងក្រឡា", font=(FONT_FAMILY, 12), fg="#e7f2ff", bg=BLUE).pack(anchor="w")
        self.tabs = ttk.Notebook(self.root)
        self.tabs.pack(fill="both", expand=True, padx=12, pady=12)
        self.one_tab = tk.Frame(self.tabs, bg=BG)
        self.many_tab = tk.Frame(self.tabs, bg=BG)
        self.tabs.add(self.one_tab, text="ពិនិត្យក្នុង File មួយ")
        self.tabs.add(self.many_tab, text="ប្រៀបធៀប ២–៤ Files")
        self._build_one()
        self._build_many()

    def _build_one(self):
        f = self.one_tab
        box = ttk.LabelFrame(f, text="ជ្រើសរើសឯកសារ Excel (.xlsx)", padding=12)
        box.pack(fill="x", padx=10, pady=8)
        self.one_label = tk.StringVar(value="មិនទាន់បានជ្រើសរើសឯកសារ")
        tk.Label(box, textvariable=self.one_label, bg="white", anchor="w", padx=10, pady=9, font=(FONT_FAMILY, 12)).pack(side="left", fill="x", expand=True, padx=(0, 8))
        ttk.Button(box, text="ជ្រើសរើស File", command=self.pick_one).pack(side="right")
        opts = ttk.LabelFrame(f, text="ការកំណត់ការពិនិត្យ", padding=12)
        opts.pack(fill="x", padx=10, pady=5)
        self.one_sheet = tk.StringVar()
        self.one_col = tk.StringVar()
        ttk.Label(opts, text="សន្លឹក (Sheet)").grid(row=0, column=0, sticky="w")
        self.one_sheet_cb = ttk.Combobox(opts, textvariable=self.one_sheet, state="readonly", width=26)
        self.one_sheet_cb.grid(row=0, column=1, padx=6, sticky="ew")
        self.one_sheet_cb.bind("<<ComboboxSelected>>", lambda _e: self.update_one_columns())
        ttk.Label(opts, text="ជួរឈរឈ្មោះ").grid(row=0, column=2, sticky="w")
        self.one_col_cb = ttk.Combobox(opts, textvariable=self.one_col, state="readonly", width=35)
        self.one_col_cb.grid(row=0, column=3, padx=6, sticky="ew")
        self.one_header = tk.BooleanVar(value=True)
        ttk.Checkbutton(opts, text="ជួរដេកទី១ ជាចំណងជើង", variable=self.one_header).grid(row=1, column=1, sticky="w", pady=7)
        ttk.Label(opts, text="កម្រិតស្រដៀង (%)").grid(row=1, column=2, sticky="e")
        self.one_threshold = tk.StringVar(value="80")
        ttk.Entry(opts, textvariable=self.one_threshold, width=8).grid(row=1, column=3, sticky="w", padx=6)
        opts.columnconfigure(1, weight=1)
        opts.columnconfigure(3, weight=2)
        bar = tk.Frame(f, bg=BG)
        bar.pack(fill="x", padx=10, pady=7)
        ttk.Button(bar, text="ស្វែងរកឈ្មោះស្ទួន", command=self.run_one).pack(side="left")
        ttk.Button(bar, text="នាំចេញលទ្ធផល", command=lambda: self.export(self.single_results)).pack(side="left", padx=8)
        self.one_tree = self.make_tree(f)

    def _build_many(self):
        f = self.many_tab
        box = ttk.LabelFrame(f, text="ជ្រើសរើស Excel (២–៤ Files)", padding=12)
        box.pack(fill="x", padx=10, pady=8)
        self.file_list = tk.Listbox(box, height=4, font=(FONT_FAMILY, 11))
        self.file_list.pack(side="left", fill="x", expand=True, padx=(0, 8))
        btns = tk.Frame(box)
        btns.pack(side="right", fill="y")
        ttk.Button(btns, text="បន្ថែម Files", command=self.pick_many).pack(fill="x", pady=3)
        ttk.Button(btns, text="លុប File ដែលជ្រើស", command=self.remove_many).pack(fill="x", pady=3)
        self.many_header = tk.BooleanVar(value=True)
        ttk.Checkbutton(f, text="ជួរដេកទី១ ជាចំណងជើងក្នុង File នីមួយៗ", variable=self.many_header).pack(anchor="w", padx=12)
        line = tk.Frame(f, bg=BG)
        line.pack(fill="x", padx=12, pady=6)
        ttk.Label(line, text="កម្រិតស្រដៀង (%)").pack(side="left")
        self.many_threshold = tk.StringVar(value="80")
        ttk.Entry(line, textvariable=self.many_threshold, width=8).pack(side="left", padx=6)
        ttk.Button(f, text="ប្រៀបធៀបឈ្មោះរវាង Files", command=self.run_many).pack(anchor="w", padx=12, pady=5)
        ttk.Label(f, text="បន្ទាប់មក សូមជ្រើស Sheet និងជួរឈរឈ្មោះសម្រាប់ File នីមួយៗ។", foreground="#65758a").pack(anchor="w", padx=12)
        ttk.Button(f, text="នាំចេញលទ្ធផល", command=lambda: self.export(self.multi_results)).pack(anchor="e", padx=12, pady=5)
        self.many_tree = self.make_tree(f)

    def make_tree(self, parent):
        frame = ttk.Frame(parent)
        frame.pack(fill="both", expand=True, padx=10, pady=6)
        widths = (55, 180, 240, 210, 230, 210, 120, 400)
        tree = ttk.Treeview(frame, columns=RESULT_COLUMNS, show="headings")
        for col, width in zip(RESULT_COLUMNS, widths):
            tree.heading(col, text=col)
            tree.column(col, width=width, anchor="center" if col in ("#", "ទីតាំង ១", "ទីតាំង ២", "ភាពស្រដៀង") else "w")
        tree.tag_configure("exact", background="#fff4d6")
        tree.tag_configure("similar", background="#eaf3ff")
        sy = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        sx = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        tree.grid(row=0, column=0, sticky="nsew")
        sy.grid(row=0, column=1, sticky="ns")
        sx.grid(row=1, column=0, sticky="ew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        return tree

    def pick_one(self):
        path = filedialog.askopenfilename(filetypes=[("Excel Workbook", "*.xlsx")])
        if not path:
            return
        try:
            wb = load_workbook(path, read_only=True, data_only=True)
            sheets = wb.sheetnames
            wb.close()
            self.single_path = path
            self.one_label.set(Path(path).name)
            self.one_sheet_cb["values"] = sheets
            self.one_sheet.set(sheets[0])
            self.update_one_columns()
        except Exception as exc:
            messagebox.showerror("មិនអាចបើក Excel", str(exc))

    def update_one_columns(self):
        if self.single_path:
            cols = get_sheet_columns(self.single_path, self.one_sheet.get())
            self.one_col_cb["values"] = cols
            if cols:
                self.one_col_cb.current(0)

    @staticmethod
    def parse_threshold(value):
        try:
            number = float(value)
            if 50 <= number <= 100:
                return number
        except ValueError:
            pass
        raise ValueError("Enter a threshold from 50 to 100.")

    def run_one(self):
        if not self.single_path or not self.one_col_cb.get():
            messagebox.showwarning("Missing selection", "Choose a workbook, sheet, and name column first.")
            return
        try:
            threshold = self.parse_threshold(self.one_threshold.get())
            data = read_names(self.single_path, self.one_sheet.get(), self.one_col_cb.current(), self.one_header.get())
        except Exception as exc:
            messagebox.showerror("មិនអាចពិនិត្យ Excel", str(exc))
            return
        grouped = defaultdict(list)
        for name, key, row, cell in data:
            grouped[key].append((name, row, cell))
        results = []
        for items in grouped.values():
            if len(items) > 1:
                refs = "; ".join(cell_location(self.one_sheet.get(), item[2]) for item in items)
                results.append(("ស្ទួនពេញលេញ", items[0][0], refs, f"កើតឡើង {len(items)} កន្លែង", "", "100%", Path(self.single_path).name, "exact"))
        unique = [(key, items[0]) for key, items in grouped.items()]
        for i, (ka, a) in enumerate(unique):
            for kb, b in unique[i + 1:]:
                score = similarity(ka, kb)
                if score >= threshold:
                    results.append(("ឈ្មោះពេញស្រដៀង (មិនមែនស្ទួនពិត)", a[0], cell_location(self.one_sheet.get(), a[2]), b[0], cell_location(self.one_sheet.get(), b[2]), f"{score:.1f}%", Path(self.single_path).name, "similar"))
        self.single_results = results
        self.fill_tree(self.one_tree, results)

    def pick_many(self):
        paths = filedialog.askopenfilenames(filetypes=[("Excel Workbook", "*.xlsx")])
        for path in paths:
            if path not in self.multi_paths and len(self.multi_paths) < 4:
                self.multi_paths.append(path)
        self.refresh_file_list()

    def refresh_file_list(self):
        self.file_list.delete(0, "end")
        for path in self.multi_paths:
            self.file_list.insert("end", Path(path).name)

    def remove_many(self):
        for idx in reversed(self.file_list.curselection()):
            self.multi_paths.pop(idx)
        self.refresh_file_list()

    def choose_columns(self):
        configs = []
        for path in self.multi_paths:
            wb = load_workbook(path, read_only=True, data_only=True)
            sheets = wb.sheetnames
            wb.close()
            dialog = tk.Toplevel(self.root)
            dialog.title(f"ជ្រើសរើសជួរឈរឈ្មោះ — {Path(path).name}")
            dialog.transient(self.root)
            dialog.grab_set()
            sheet_var = tk.StringVar(value=sheets[0])
            col_var = tk.StringVar()
            ttk.Label(dialog, text=Path(path).name).pack(padx=12, pady=8)
            sheet_cb = ttk.Combobox(dialog, textvariable=sheet_var, values=sheets, state="readonly", width=38)
            sheet_cb.pack(padx=12, pady=5)
            col_cb = ttk.Combobox(dialog, textvariable=col_var, state="readonly", width=48)
            col_cb.pack(padx=12, pady=5)
            def update(_event=None):
                values = get_sheet_columns(path, sheet_var.get())
                col_cb["values"] = values
                if values:
                    col_cb.current(0)
            sheet_cb.bind("<<ComboboxSelected>>", update)
            update()
            answer = {"accepted": False}
            def accept():
                answer["accepted"] = True
                dialog.destroy()
            ttk.Button(dialog, text="បន្ត", command=accept).pack(pady=10)
            self.root.wait_window(dialog)
            if not answer["accepted"]:
                return None
            columns = get_sheet_columns(path, sheet_var.get())
            configs.append({"path": path, "sheet": sheet_var.get(), "column_index": columns.index(col_var.get())})
        return configs

    def run_many(self):
        if not 2 <= len(self.multi_paths) <= 4:
            messagebox.showwarning("ចំនួន File មិនត្រឹមត្រូវ", "សូមជ្រើសរើស ២ ដល់ ៤ Files។")
            return
        try:
            threshold = self.parse_threshold(self.many_threshold.get())
        except ValueError as exc:
            messagebox.showwarning("កម្រិតមិនត្រឹមត្រូវ", str(exc))
            return
        configs = self.choose_columns()
        if not configs:
            return
        grouped = defaultdict(list)
        try:
            for cfg in configs:
                rows = read_names(cfg["path"], cfg["sheet"], cfg["column_index"], self.many_header.get())
                for name, key, row, cell in rows:
                    grouped[key].append((cfg["path"], name, row, cell, cfg["sheet"]))
        except Exception as exc:
            messagebox.showerror("មិនអាចពិនិត្យ Files", str(exc))
            return
        results = []
        for entries in grouped.values():
            files = {entry[0] for entry in entries}
            if len(files) > 1 or len(entries) > 1:
                refs = "; ".join(f"{Path(p).name}: {cell_location(sheet, cell)}" for p, name, row, cell, sheet in entries)
                kind = "ស្ទួនឆ្លង Files" if len(files) > 1 else "ស្ទួនក្នុង File"
                results.append((kind, entries[0][1], refs, f"កើតឡើង {len(entries)} កន្លែង", "", "100%", refs, "exact"))
        unique = list(grouped.items())
        for i, (ka, ea) in enumerate(unique):
            for kb, eb in unique[i + 1:]:
                score = similarity(ka, kb)
                if score >= threshold:
                    a, b = ea[0], eb[0]
                    refs = "; ".join(f"{Path(p).name}: {cell_location(sheet, cell)}" for p, name, row, cell, sheet in ea + eb)
                    results.append(("ឈ្មោះពេញស្រដៀង (មិនមែនស្ទួនពិត)", a[1], f"{Path(a[0]).name}: {cell_location(a[4], a[3])}", b[1], f"{Path(b[0]).name}: {cell_location(b[4], b[3])}", f"{score:.1f}%", refs, "similar"))
        self.multi_results = results
        self.fill_tree(self.many_tree, results)

    @staticmethod
    def fill_tree(tree, results):
        tree.delete(*tree.get_children())
        for number, result in enumerate(results, start=1):
            tree.insert("", "end", values=(number, *result[:7]), tags=(result[7],))

    def export(self, results):
        if not results:
            messagebox.showinfo("គ្មានលទ្ធផល", "សូមដំណើរការការពិនិត្យជាមុនសិន។")
            return
        path = filedialog.asksaveasfilename(defaultextension=".xlsx", initialfile="លទ្ធផលស្វែងរកឈ្មោះ.xlsx", filetypes=[("Excel Workbook", "*.xlsx")])
        if not path:
            return
        wb = Workbook()
        ws = wb.active
        ws.title = "លទ្ធផល"
        ws.append(list(RESULT_COLUMNS))
        for number, result in enumerate(results, start=1):
            ws.append([number, *result[:7]])
        for cell in ws[1]:
            cell.font = Font(name=FONT_FAMILY, size=12, bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="155E9A")
            cell.alignment = Alignment(horizontal="center")
        for row in ws.iter_rows(min_row=2):
            for cell in row:
                cell.font = Font(name=FONT_FAMILY, size=11)
                cell.alignment = Alignment(vertical="top", wrap_text=True)
        for col, width in {"A":8, "B":24, "C":32, "D":36, "E":32, "F":36, "G":16, "H":70}.items():
            ws.column_dimensions[col].width = width
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
        wb.save(path)
        messagebox.showinfo("នាំចេញរួចរាល់", f"បានរក្សាទុកលទ្ធផល៖\n{path}")


if __name__ == "__main__":
    load_bundled_font()
    root = tk.Tk()
    FONT_FAMILY = choose_font_family(root)
    style = ttk.Style()
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    style.configure("TButton", font=(FONT_FAMILY, 11))
    style.configure("TLabel", font=(FONT_FAMILY, 11))
    style.configure("TCheckbutton", font=(FONT_FAMILY, 11))
    style.configure("TCombobox", font=(FONT_FAMILY, 11))
    style.configure("TNotebook.Tab", font=(FONT_FAMILY, 12, "bold"), padding=(14, 8))
    style.configure("Treeview", rowheight=36, font=(FONT_FAMILY, 11))
    style.configure("Treeview.Heading", font=(FONT_FAMILY, 12, "bold"), padding=(6, 8))
    style.configure("TLabelframe.Label", font=(FONT_FAMILY, 12, "bold"))
    NameChecker(root)
    root.mainloop()
