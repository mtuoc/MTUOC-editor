import tkinter as tk
from tkinter import scrolledtext, Menu

class EditorGUI:
    def __init__(self, root, config, callbacks):
        self.root = root
        self.config = config
        self.callbacks = callbacks

        # 1. Configuració de la finestra principal
        self.root.title("MTUOC Post-Editor")
        
        # 2. Extreure preferències de TEXT del YAML
        # Només usarem aquestes fonts per als quadres de text T1 i T2
        font_text = self.config.get('Font', {}).get('font', 'courier 12')
        
        h_main = self.config.get('Size', {}).get('height', 10)
        w_main = self.config.get('Size', {}).get('width', 80)

        # 3. Creació del Menú Superior (Noms originals restaurats)
        self.menu_bar = Menu(self.root)
        self.root.config(menu=self.menu_bar)
        
        file_menu = Menu(self.menu_bar, tearoff=0)
        file_menu.add_command(label="Open Source File...", command=callbacks['on_open'])
        file_menu.add_command(label="Open json Project File...", command=callbacks['on_open_json_project'])
        file_menu.add_command(label="Save Project", command=callbacks['on_save'])
        file_menu.add_command(label="Create translated file", command=callbacks['create_translated'])
        file_menu.add_command(label="Close project", command=callbacks['on_close_project'])
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)
        self.menu_bar.add_cascade(label="File", menu=file_menu)

        # 4. Zona de Text d'ORIGEN (T1) - Aquí sí apliquem la font del YAML
        #tk.Label(self.root, text="Source Language:").pack(anchor="w", padx=10)
        self.T1 = scrolledtext.ScrolledText(self.root, height=h_main, width=w_main, font=font_text)
        self.T1.pack(pady=5, padx=10, fill="both", expand=True)
        
        # 5. Zona de Text de DESTÍ (T2) - Aquí sí apliquem la font del YAML
        #tk.Label(self.root, text="Target Language:").pack(anchor="w", padx=10)
        self.T2 = scrolledtext.ScrolledText(self.root, height=h_main, width=w_main, font=font_text, undo=True)
        self.T2.pack(pady=5, padx=10, fill="both", expand=True)
        
        # Bindings per al corrector i menú contextual
        self.T2.bind("<KeyRelease>", callbacks['on_key'])
        self.T2.bind("<Button-3>", self.show_context_menu)

        # 6. Panell de Control (Botons amb font de sistema per defecte)
        control_frame = tk.Frame(self.root)
        control_frame.pack(pady=10, fill="x")

        tk.Button(control_frame, text="◀ Previous", command=callbacks['on_prev']).pack(side="left", padx=5)
        tk.Button(control_frame, text="Next ▶", command=callbacks['on_next']).pack(side="left", padx=5)
        tk.Button(control_frame, text="Accept", command=callbacks['on_accept']).pack(side="left", padx=20)

        # Comptador de posició
        self.tposition = tk.StringVar(value="0/0")
        callbacks['tposition'] = self.tposition
        tk.Label(control_frame, textvariable=self.tposition, fg="blue").pack(side="left", padx=10)

        # Anar a segment
        tk.Label(control_frame, text="Go to:").pack(side="left", padx=2)
        self.T5 = tk.Entry(control_frame, width=5)
        self.T5.pack(side="left")
        tk.Button(control_frame, text="GOTO", command=callbacks['on_goto']).pack(side="left", padx=2)

    # --- Mètodes de marcatge i menú contextual (imprescindibles pel corrector) ---

    def highlight_errors(self, errors):
        self.T2.tag_remove("grammar_error", "1.0", tk.END)
        for error in errors:
            start = f"1.{error.offset}"
            end = f"1.{error.offset + error.error_length}"
            self.T2.tag_add("grammar_error", start, end)
            self.T2.tag_config("grammar_error", underline=True, underlinefg="red")

    def show_context_menu(self, event):
        index = self.T2.index(f"@{event.x},{event.y}")
        suggeriments = self.callbacks['get_suggestions'](index)
        if suggeriments:
            popup = Menu(self.root, tearoff=0)
            for sug in suggeriments[:5]:
                popup.add_command(label=f"Change to: '{sug}'", 
                                  command=lambda s=sug: self.callbacks['apply_correction'](s))
            popup.post(event.x_root, event.y_root)