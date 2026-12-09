"""Helios XML export, Python 3.13, Windows Authentication."""
import datetime
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import xml.etree.ElementTree as ET

# ZMEN POUZE NAZEV SERVERU / INSTANCE PODLE SSMS.
SQL_SERVER = r"EMCO\SQLEXPRESS"
DATABASE = "Emco_Helios"
PROCEDURE = "dbo.sp_export_dch_sumace_xml"


def export_xml():
    try:
        year = int(year_var.get())
        month = int(month_var.get())
        if not (2000 <= year <= 9998 and 1 <= month <= 12):
            raise ValueError("Neplatny rok nebo mesic.")
        import pyodbc
        drivers = pyodbc.drivers()
        candidates = [d for d in ("ODBC Driver 18 for SQL Server", "ODBC Driver 17 for SQL Server", "ODBC Driver 13 for SQL Server") if d in drivers]
        if not candidates:
            raise RuntimeError("Chybi Microsoft ODBC Driver 17 nebo 18 for SQL Server.")
        driver = candidates[0]
        # ODBC 18 vyzaduje sifrovani; duveryhodnost certifikatu resime konfiguraci.
        # Pro interni server s neoverenym certifikatem lze po schvaleni IT pouzit TrustServerCertificate=yes.
        connstr = (f"DRIVER={{{driver}}};SERVER={SQL_SERVER};DATABASE={DATABASE};"
                   "Trusted_Connection=yes;")
        status_var.set("Pripojuji se a nacitam XML...")
        root.update_idletasks()
        with pyodbc.connect(connstr, timeout=15) as conn:
            cursor = conn.cursor()
            cursor.execute(f"EXEC {PROCEDURE} @Rok=?, @Mesic=?", year, month)
            row = cursor.fetchone()
            if row is None or row[0] is None:
                raise RuntimeError("Procedura nevratila XML.")
            xml_text = str(row[0])
        xml_root = ET.fromstring(xml_text)
        if xml_root.tag != "TabPredzp":
            raise ValueError("Vystup nema korenovy element TabPredzp.")
        path = filedialog.asksaveasfilename(
            title="Ulozit XML pro Helios", defaultextension=".xml",
            filetypes=[("XML soubory", "*.xml")],
            initialfile=f"Dochazka_{year}_{month:02d}.xml")
        if not path:
            status_var.set("Ulozeni zruseno.")
            return
        tree = ET.ElementTree(xml_root)
        ET.indent(tree, space="  ")
        tree.write(path, encoding="windows-1250", xml_declaration=True, short_empty_elements=True)
        status_var.set("Export dokoncen.")
        messagebox.showinfo("Hotovo", f"XML ulozeno:\n{path}")
    except Exception as exc:
        status_var.set("Export se nezdaril.")
        messagebox.showerror("Chyba exportu", str(exc))


root = tk.Tk()
root.title("Helios Export | Dochazka")
root.geometry("400x220")
root.resizable(False, False)
frame = ttk.Frame(root, padding=20)
frame.pack(fill="both", expand=True)
today = datetime.date.today()
year_var = tk.StringVar(value=str(today.year))
month_var = tk.StringVar(value=str(today.month))
status_var = tk.StringVar(value="Pripraveno")
ttk.Label(frame, text="Export dochazky do Heliosu", font=("Segoe UI", 13, "bold")).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 16))
ttk.Label(frame, text="Rok").grid(row=1, column=0, sticky="w")
ttk.Spinbox(frame, from_=2000, to=9998, textvariable=year_var, width=12).grid(row=1, column=1, sticky="ew", padx=(12, 0))
ttk.Label(frame, text="Mesic").grid(row=2, column=0, sticky="w", pady=8)
ttk.Combobox(frame, textvariable=month_var, values=[str(x) for x in range(1, 13)], state="readonly", width=12).grid(row=2, column=1, sticky="ew", padx=(12, 0))
ttk.Button(frame, text="Stahnout XML", command=export_xml).grid(row=3, column=0, columnspan=2, sticky="ew", pady=(12, 8))
ttk.Label(frame, textvariable=status_var).grid(row=4, column=0, columnspan=2, sticky="w")
frame.columnconfigure(1, weight=1)
root.mainloop()
