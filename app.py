import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import pandas as pd

class ComparadorProfesional(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Sistema de Auditoría Profesional")
        self.geometry("1200x700")
        self.data = {"t1": None, "t2": None, "resultado": None}
        self.setup_ui()

    def setup_ui(self):
        self.paned = tk.PanedWindow(self, orient=tk.HORIZONTAL, sashrelief=tk.RAISED, sashwidth=5)
        self.paned.pack(fill="both", expand=True, padx=5, pady=5)

        self.paneles = []
        for i in range(3):
            frame = tk.LabelFrame(self.paned, text=f"Cajón {i+1}")
            self.paned.add(frame, width=400)
            
            controls = tk.Frame(frame)
            controls.pack(fill="x", pady=2)
            
            btn_text = "Cargar" if i < 2 else "Guardar Resultado"
            tk.Button(controls, text=btn_text, command=lambda idx=i: self.manejar_accion(idx)).pack(fill="x")
            
            ttk.Label(controls, text="Tienda:").pack(side="left")
            combo_tienda = ttk.Combobox(controls, state="normal")
            combo_tienda.pack(side="left", fill="x", expand=True)
            combo_tienda.bind("<Return>", lambda e, idx=i: self.ejecutar_filtro_manual(idx))
            
            ttk.Label(controls, text="Col:").pack(side="left")
            combo_col = ttk.Combobox(controls, state="normal")
            combo_col.pack(side="left", fill="x", expand=True)
            
            lbl_count = tk.Label(frame, text="Reg: 0", font=("Arial", 9, "bold"))
            lbl_count.pack()
            
            tree = ttk.Treeview(frame, show="headings")
            # Configuración visual de los colores
            tree.tag_configure('blue_row', background='lightblue')
            tree.tag_configure('red_row', background='salmon')
            tree.bind('<<TreeviewSelect>>', lambda e, idx=i: self.resaltar_coincidencias(idx))
            
            v_scroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
            tree.configure(yscrollcommand=v_scroll.set)
            tree.pack(side="left", fill="both", expand=True)
            v_scroll.pack(side="right", fill="y")
            
            self.paneles.append({"tree": tree, "combo_tienda": combo_tienda, "combo_col": combo_col, "count": lbl_count})

        btn_action_frame = tk.Frame(self)
        btn_action_frame.pack(fill="x", pady=10)
        tk.Button(btn_action_frame, text="MOSTRAR COINCIDENCIAS", bg="lightblue", command=lambda: self.comparar("coincidencias")).pack(side="left", expand=True, fill="x")
        tk.Button(btn_action_frame, text="MOSTRAR DIFERENCIAS", bg="lightpink", command=lambda: self.comparar("diferencias")).pack(side="left", expand=True, fill="x")
        tk.Button(btn_action_frame, text="SALIR", bg="red", fg="white", command=self.destroy).pack(side="right", padx=10)

    def resaltar_coincidencias(self, idx_origen):
        tree_origen = self.paneles[idx_origen]["tree"]
        seleccion = tree_origen.selection()
        if not seleccion: return
        
        col_name = self.paneles[idx_origen]["combo_col"].get()
        if not col_name: return
        
        item = tree_origen.item(seleccion[0])
        col_idx = list(tree_origen["columns"]).index(col_name)
        val_buscado = str(item['values'][col_idx])
        
        # Iterar sobre todos los cajones para aplicar colores
        for i, p in enumerate(self.paneles):
            tree = p["tree"]
            col_name_i = p["combo_col"].get()
            
            for child in tree.get_children():
                # Limpiar tag actual
                tree.item(child, tags=())
                
                # Si es el registro seleccionado -> AZUL
                if i == idx_origen and child == seleccion[0]:
                    tree.item(child, tags=('blue_row',))
                # Si coincide el valor en la columna seleccionada -> ROJO
                elif col_name_i in tree["columns"]:
                    idx_i = list(tree["columns"]).index(col_name_i)
                    if str(tree.item(child, 'values')[idx_i]) == val_buscado:
                        tree.item(child, tags=('red_row',))

    def manejar_accion(self, idx):
        if idx < 2:
            archivo = filedialog.askopenfilename(filetypes=[("Excel", "*.xlsx")])
            if archivo:
                df = pd.read_excel(archivo)
                self.data[f"t{idx+1}"] = df
                self.actualizar_combo_tienda(idx, df)
                self.actualizar_tree(idx, df)
        else: self.guardar_resultado()

    def actualizar_combo_tienda(self, idx, df):
        cols = list(df.columns)
        self.paneles[idx]["combo_col"]["values"] = cols
        col_t = next((c for c in cols if "Tienda" in c or "Sucursal" in c), cols[0])
        tiendas = sorted([str(x) for x in df[col_t].dropna().unique().tolist()])
        self.paneles[idx]["combo_tienda"]["values"] = tiendas

    def ejecutar_filtro_manual(self, idx):
        df = self.data.get(f"t{idx+1}") if idx < 2 else self.data.get("resultado")
        if df is None: return
        val = self.paneles[idx]["combo_tienda"].get()
        col_t = next((c for c in df.columns if "Tienda" in c or "Sucursal" in c), df.columns[0])
        filtrado = df[df[col_t].astype(str) == val] if val else df
        self.actualizar_tree(idx, filtrado)

    def actualizar_tree(self, idx, df):
        tree = self.paneles[idx]["tree"]
        tree.delete(*tree.get_children())
        tree["columns"] = list(df.columns)
        for col in df.columns:
            tree.heading(col, text=col)
            tree.column(col, width=80)
        for _, row in df.iterrows():
            tree.insert("", "end", values=list(row))
        self.paneles[idx]["count"].config(text=f"Reg: {len(df)}")

    def comparar(self, tipo):
        if self.data["t1"] is None or self.data["t2"] is None: return
        c1, c2 = self.paneles[0]["combo_col"].get(), self.paneles[1]["combo_col"].get()
        if not c1 or not c2: return
        if tipo == "coincidencias":
            self.data["resultado"] = self.data["t1"][self.data["t1"][c1].isin(self.data["t2"][c2])]
        else:
            self.data["resultado"] = self.data["t1"][~self.data["t1"][c1].isin(self.data["t2"][c2])]
        self.actualizar_combo_tienda(2, self.data["resultado"])
        self.actualizar_tree(2, self.data["resultado"])

    def guardar_resultado(self):
        if self.data["resultado"] is None: return
        archivo = filedialog.asksaveasfilename(defaultextension=".xlsx")
        if archivo:
            self.data["resultado"].to_excel(archivo, index=False)
            messagebox.showinfo("Éxito", "Guardado")

if __name__ == "__main__":
    app = ComparadorProfesional()
    app.mainloop()