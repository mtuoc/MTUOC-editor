import tkinter as tk
import os
import atexit
import re

# Importem els nostres propis mòduls
from gui_manager import EditorGUI
import actions_manager as actions
import file_manager as fm
import utils_MTUOC as utils
from MTUOC_CosineQE import MTUOC_CosineQE
from MTUOC_COMET import MTUOC_COMET

class MTUOCEditor:
    def __init__(self):
        # 1. Carreguem la configuració inicial
        self.config = fm.load_config()        
        # 2. Inicialitzem l'estat de l'aplicació
        self.root = tk.Tk()
        self.root.title("MTUOC Editor - Modular Version")
        self.projecte = {}
        self.cont = 0
        self.contmax = 0
        self.current_project_path = ""
        self.source_file_path = ""
        self.raw_content = None    # Contingut original per al merge (string o path)
        self.current_filter = None # L'instància del filtre actiu (.xml, .docx, etc.)
        
        self.QEestimator=None
        if self.config["QualityEstimation"]["type"]=="cosineQE":
            self.QEestimator=MTUOC_CosineQE(model_name=self.config["QualityEstimation"]["model"])
        elif self.config["QualityEstimation"]["type"]=="COMET":
            self.QEestimator=MTUOC_COMET(model_name=self.config["QualityEstimation"]["model"])
        
        # 3. Definim els "callbacks" (interfície amb actions_manager)
        callbacks = {
            'on_open_json_project':           lambda: actions.open_json_project(self),
            'on_open':           lambda: actions.open_source(self),
            'on_save':           lambda: actions.save_project(self),
            'create_translated': lambda: actions.create_translated_file(self),
            'on_close_project': lambda: actions.close_project(self),
            'on_next':           lambda: actions.next_segment(self),
            'on_prev':           lambda: actions.previous_segment(self),
            'on_goto':           lambda: actions.go_to_segment(self),
            'on_accept':         lambda: actions.accept_and_next(self),
            'on_key':            self.on_key_release,
            'get_suggestions':   self.get_suggestions_at_pos,
            'apply_correction':  self.apply_correction
        }
        
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        # 4. Engeguem la interfície (gui_manager)
        self.gui = EditorGUI(self.root, self.config, callbacks)
        self.gui.T2.bind("<Control-Return>", lambda e: actions.accept_and_next(self, e))
        
        self.root.bind("<Control-n>", lambda e: actions.next_segment(self))
        self.root.bind("<Control-p>", lambda e: actions.previous_segment(self))
        self.root.bind("<Control-r>", lambda e: actions.mark_to_revise(self))
        self.root.bind("<Control-w>", lambda e: actions.mark_to_do(self))
        self.root.bind("<Control-g>", lambda e: actions.mark_done(self))
        self.root.bind("<Control-k>", lambda e: actions.mark_to_check(self))
        self.gui.T2.bind("<Control-Return>", lambda e: actions.accept_and_next(self, e))
        
        # 5. Inicialitzem el corrector gramatical
        self.languagetool = utils.setup_languagetool(self.config, os.path.dirname(__file__))

        # 6. Registrem el guardat automàtic de seguretat
        atexit.register(lambda: actions.save_project(self))
        
        # 7. Iniciem el bucle principal
        self.root.mainloop()

    # --- MÈTODES DE GESTIÓ D'ESTAT ---

    def on_closing(self):
        """Sincronitza i tanca l'aplicació."""
        try:
            if self.projecte and self.gui.T2.winfo_exists():
                self.save_current_segment_to_memory()
                if self.current_project_path:
                    fm.save_json(self.current_project_path, self.projecte)
        except Exception as e:
            print(f"Avís: No s'ha pogut desar en tancar: {e}")
        self.root.destroy()
        
    

    def save_current_segment_to_memory(self):
        """Guarda el contingut de les caixes T1 i T2 al diccionari del projecte."""
        if not self.projecte: return
        
        show_simple = self.config['Behaviour'].get('show_simple_tags', True)
        
        # Agafem el text de la GUI (Target és T2)
        tgt_text = self.gui.T2.get('1.0', 'end-1c').strip()
        
        if show_simple:
            # Tornem de <1> al format de Tikal <x id="1"/>
            self.projecte[str(self.cont)]["target"] = utils.revertir_etiquetes(tgt_text)
        else:
            self.projecte[str(self.cont)]["target"] = tgt_text
        
        # Si l'origen (T1) és editable, també el guardem
        if self.config['Behaviour'].get('allowEditSL', False):
            src_text = self.gui.T1.get('1.0', 'end-1c').strip()
            if show_simple:
                self.projecte[str(self.cont)]["source"] = utils.revertir_etiquetes(src_text)
            else:
                self.projecte[str(self.cont)]["source"] = src_text

    def refresh_gui(self):
        """Actualitza la interfície amb el text, colors i estat."""
        if not self.projecte: return
        sid = str(self.cont)
        segment = self.projecte[sid]

        # Netejar i desbloquejar per escriure
        self.gui.T1.config(state="normal")
        self.gui.T1.delete('1.0', tk.END)
        self.gui.T2.delete('1.0', tk.END)

        # Inserim el text preparat amb <1>, <2>...
        self.gui.T1.insert(tk.END, segment.get("display_source", segment["source"]))
        self.gui.T2.insert(tk.END, segment.get("display_target", segment.get("target", "")))

        if not self.config['Behaviour'].get('allowEditSL', False):
            self.gui.T1.config(state="disabled")

        # https://www.w3schools.com/colors/colors_hexadecimal.asp
        if segment.get("status") == "done":
            self.gui.T2.config(background=self.config["ColorCodes"]["green"]) 
        elif segment.get("status") == "torevise":
            self.gui.T2.config(background=self.config["ColorCodes"]["red"]) 
        elif segment.get("status") == "tocheck":
            self.gui.T2.config(background=self.config["ColorCodes"]["orange"]) 
        else:
            self.gui.T2.config(background="white")
            
        if not self.config["QualityEstimation"].get("type", "None") in (None,"None","none"):
            if segment.get("QE")>=self.config["QualityEstimation"]["good"]:
                self.gui.T1.config(background=self.config["ColorCodes"]["green"])
            elif segment.get("QE")<self.config["QualityEstimation"]["good"] and segment.get("QE")>=self.config["QualityEstimation"]["bad"]:
                self.gui.T1.config(background=self.config["ColorCodes"]["orange"])
            else:
                self.gui.T1.config(background=self.config["ColorCodes"]["red"])
            

        self.gui.tposition.set(f"{self.cont + 1} / {self.contmax}")
        self.gui.T2.focus_set()
        self.apply_tag_highlighting()

    def save_current_segment_to_memory(self):
        """Guarda el text de la pantalla i restaura els tags reals per al JSON."""
        if not self.projecte: return
        sid = str(self.cont)
        text_gui = self.gui.T2.get('1.0', 'end-1c').strip()
        
        # Guardem la versió que veu l'usuari
        self.projecte[sid]["display_target"] = text_gui
        
        # Restaurem l'HTML/Tikal real usant els tags guardats a process_segment_for_gui
        tags = self.projecte[sid].get("tags_source", [])
        if tags:
            # Per a filtres d'etiquetes genèriques (HTML)
            self.projecte[sid]["target"] = utils.unmask_any_tag(text_gui, tags)
        else:
            # Per a Tikal estàndard
            self.projecte[sid]["target"] = utils.revertir_etiquetes(text_gui)
        
        def apply_length_ratio_color(self, src, tgt):
            if not src or not tgt: return
            
            ratio = len(tgt) / len(src) if len(src) > 0 else 1
            max_ratio = self.config['LengthRatio'].get('maxL1L2', 1.2)
            warning_color = self.config['LengthRatio'].get('color', 'orange')

            if ratio > max_ratio or ratio < (1 / max_ratio):
                # Canviem el fons del giny target si el ràtio és perillós
                self.ttext.config(bg=warning_color)
            else:
                self.ttext.config(bg="white")
    
    def on_key_release(self, event):
        if hasattr(self, 'timer_id') and self.timer_id:
            self.root.after_cancel(self.timer_id)
        self.timer_id = self.root.after(500, self.perform_grammar_check)

    def perform_grammar_check(self):
        text = self.gui.T2.get('1.0', 'end-1c')
        self.errors_actuals = utils.check_grammar(text, self.languagetool)
        self.gui.highlight_errors(self.errors_actuals)
    
    def get_suggestions_at_pos(self, index):
        line, col = map(int, index.split('.'))
        offset_clicat = col 
        for error in self.errors_actuals:
            if error.offset <= offset_clicat <= (error.offset + error.error_length):
                self.error_actiu = error
                return error.replacements
        return []

    def apply_correction(self, nou_text):
        if self.error_actiu:
            text_actual = self.gui.T2.get('1.0', 'end-1c')
            nou_contingut = (
                text_actual[:self.error_actiu.offset] + 
                nou_text + 
                text_actual[self.error_actiu.offset + self.error_actiu.error_length:]
            )
            self.gui.T2.delete('1.0', tk.END)
            self.gui.T2.insert('1.0', nou_contingut)
            self.perform_grammar_check()

    def apply_tag_highlighting(self):
        for t in [self.gui.T1, self.gui.T2]:
            t.tag_config("tag_ok", foreground="green", font="courier 12 bold")
            t.tag_config("tag_err", foreground="red", font="courier 12 bold")
            t.tag_remove("tag_ok", "1.0", tk.END)
            t.tag_remove("tag_err", "1.0", tk.END)

        show_simple = self.config['Behaviour'].get('show_simple_tags', True)
        re_patro = r'<(\d+)>' if show_simple else r'<x id="(\d+)"\s?/>'
        
        src_text = self.gui.T1.get("1.0", tk.END)
        tgt_text = self.gui.T2.get("1.0", tk.END)
        src_ids = set(re.findall(re_patro, src_text))
        tgt_ids = set(re.findall(re_patro, tgt_text))

        def pintar_widget(widget, ids_propis, ids_contraris):
            idx = "1.0"
            while True:
                idx = widget.search(re_patro, idx, nocase=True, stopindex=tk.END, regexp=True)
                if not idx: break
                
                # Capturem el text real per extreure l'ID
                match_text = widget.get(idx, f"{idx} lineend")
                m = re.search(re_patro, match_text)
                if m:
                    tag_id = m.group(1)
                    final_idx = f"{idx}+{len(m.group(0))}c"
                    estil = "tag_ok" if tag_id in ids_contraris else "tag_err"
                    widget.tag_add(estil, idx, final_idx)
                    idx = final_idx
                else:
                    idx = f"{idx}+1c"

        pintar_widget(self.gui.T1, src_ids, tgt_ids)
        pintar_widget(self.gui.T2, tgt_ids, src_ids)

if __name__ == "__main__":
    MTUOCEditor()