import tkinter as tk
from tkinter import filedialog, messagebox
import os
import json
import re
import file_manager as fm
# Suposem que les funcions de MT i tags estan a utils_MTUOC
import utils_MTUOC as utils 
import codecs

def close_project(app):
    save_project(app)
    app.current_project_path=None
    app.contmax = 0
    app.cont = 0
    app.source_file_path = None
    app.current_filter = None
    app.SL_file_path=None
    app.TL_file_path=None
    app.projecte = {}
    app.gui.T1.config(state="normal")
    app.gui.T1.delete('1.0', tk.END)
    app.gui.T1.config(background="white")
    if not app.config['Behaviour'].get('allowEditSL', False):
        app.gui.T1.config(state="disabled")
    app.gui.T2.delete('1.0', tk.END)
    app.gui.T2.config(background="white")

def open_json_project(app):
    file_path = filedialog.askopenfilename(
    initialdir=app.config.get("default_path", "."),
    title="Open json project file",
    filetypes=[
        ("JSON Project Files", "*.json"),
        ("All Files", "*.*")
    ]
    )
    app.SL=app.config["Languages"].get("sourceLanguage", "en")
    app.TL=app.config["Languages"].get("targetLanguage", "en")
    if not file_path: return
    app.current_project_path=file_path
    if os.path.exists(app.current_project_path):
        with open(app.current_project_path, "r", encoding="utf-8") as f:
            app.projecte = json.load(f)
    app.contmax = len(app.projecte)
    app.cont = 0
    app.source_file_path = app.current_project_path.replace(".json","")
    app.current_filter = fm.get_filter(app.source_file_path, app.config)
    app.SL_file_path=app.source_file_path+"."+app.SL
    app.TL_file_path=app.source_file_path+"."+app.TL
    '''
    sortidaSL=codecs.open(app.SL_file_path,"w",encoding="utf-8")
    sortidaTL=codecs.open(app.TL_file_path,"w",encoding="utf-8")
    for sid in app.projecte:
        slsegment=app.projecte[sid]["source"]
        tlsegment=app.projecte[sid]["target"]
        sortidaSL.write(slsegment+"\n")
        sortidaTL.write(tlsegment+"\n")
    sortidaSL.close()
    sortidaTL.close()
    '''
        
        
        
    app.refresh_gui()
            
    

def open_source(app):
    """Gestiona l'obertura d'un fitxer. Si no és JSON, aplica el filtre modular."""
    file_path = filedialog.askopenfilename(
        initialdir=app.config.get("default_path", "."),
        title="Open source file"
    )
    if not file_path: return
    app.source_file_path = file_path
    app.current_project_path = os.path.abspath(file_path + ".json")
    rules = app.config.get('Segmentation', {}).get('non_translatable_patterns', [])
    
    
    if True:
        # 2. Si és nou, usem el file_manager per carregar el filtre correcte
        try:
            app.current_filter = fm.get_filter(file_path, app.config)
            print("***app.current_filter",app.current_filter)
            if not app.current_filter:
                raise ValueError("No s'ha pogut determinar el filtre.")
            
            app.projecte, app.raw_content = app.current_filter.extract(file_path, app.config)
        except Exception as e:
            messagebox.showerror("Error de Filtre", f"No s'ha pogut processar el fitxer: {e}")
            return

    app.contmax = len(app.projecte)
    app.cont = 0
    if True:
        for sid in app.projecte:
            sourcesegment=app.projecte[sid]["source"]
            targetsegment=app.projecte[sid]["target"]
            istranslatable = fm.is_translatable(sourcesegment, rules)
            app.projecte[sid]["translatable"]=istranslatable
            if istranslatable:
                app.projecte[sid]["status"]="todo"
            else:
                app.projecte[sid]["status"]="done"
            
            if app.config['Behaviour'].get('show_simple_tags'):
                m_src, t_src = utils.mask_any_tag(sourcesegment)
                app.projecte[sid]["display_source"] = m_src
                app.projecte[sid]["tags_source"] = t_src
                            
            
            if istranslatable and app.config['MTUOC-MT'].get('translate') and app.config['MTUOC-MT'].get('pretranslate') and (not app.projecte[sid].get("target") or targetsegment == sourcesegment or targetsegment ==""):
                res_mt = utils.translate_segment_MTUOC(app, sourcesegment)
                if res_mt:
                    targetsegment=res_mt
                    app.projecte[sid]["target"]=targetsegment
                    if app.config["QualityEstimation"].get("type", "None") in ("cosineQE","COMET"):
                        QE= app.QEestimator.score(sourcesegment, targetsegment)
                        print("*****QE:",QE,sourcesegment, targetsegment,app.QEestimator)
                    else:
                        QE=None
                    app.projecte[sid]["QE"]=QE
                else:
                    targetsegment=""
                    app.projecte[sid]["target"]=""
                    app.projecte[sid]["QE"]=None
                    
                    
                    
            #FEM EL MASK DEL TARGET
            if app.config['Behaviour'].get('show_simple_tags'):
                m_tgt, t_tgt = utils.mask_any_tag(targetsegment)
                app.projecte[sid]["display_target"] = m_tgt
                app.projecte[sid]["tags_target"] = t_tgt
                
        
    app.refresh_gui()

def process_segment_for_gui(app):
    sid = str(app.cont)
    if sid not in app.projecte: return
    segment = app.projecte[sid]
    
    # TRADUCCIÓ AUTOMÀTICA
    # Si translate és True i el target està buit o no s'ha tocat (és igual al source)
    if app.config['MTUOC-MT'].get('translate') and app.config['MTUOC-MT'].get('pretranslate') and (not segment.get("target") or segment["target"] == segment["source"]):
        res_mt = utils.translate_segment_MTUOC(app, segment["source"])
        if res_mt:
            segment["target"] = res_mt

    # MASKING (Tags simplificats <1>)
    if app.config['Behaviour'].get('show_simple_tags'):
        m_src, t_src = utils.mask_any_tag(segment["source"])
        segment["display_source"] = m_src
        segment["tags_source"] = t_src
        
        # També fem el mask del target per mostrar els números a l'usuari
        m_tgt, _ = utils.mask_any_tag(segment.get("target", ""))
        segment["display_target"] = m_tgt

def process_segment_before_display(app):
    """Aplica Traducció Automàtica i Protecció de Tags abans de mostrar."""
    if not app.projecte or str(app.cont) not in app.projecte:
        return

    segment = app.projecte[str(app.cont)]
    
    # A) Traducció Automàtica (MT) si el target està buit
    mt_conf = app.config.get('MTUOC-MT', {})
    if mt_conf.get('translate') and (segment.get("target") == segment.get("source") or segment.get("target"))=="":
        # Cridem al motor amb la IP i Port de la teva config
        source_text = segment["source"]
        try:
            traduccio = utils.get_mtuoc_translation(
                source_text, 
                mt_conf.get('IP'), 
                mt_conf.get('port'),
                mt_conf.get('srcLang'),
                mt_conf.get('tgtLang')
            )
            segment["target"] = traduccio
        except:
            pass # Si falla la MT, mantenim el source

    # B) Protecció de Tags (els <1>, <2>...)
    if app.config.get('Behaviour', {}).get('show_simple_tags'):
        # Aquesta funció ha de guardar la llista de tags reals per poder fer el merge després
        segment["display_source"], segment["tags_list"] = utils.mask_tags(segment["source"])
        segment["display_target"], _ = utils.mask_tags(segment["target"])

def next_segment(app, event=None):
    app.save_current_segment_to_memory()
    save_project(app)
    
    hide_nt = app.config['Behaviour'].get('hide_non_translatable', False)
    proxim = app.cont + 1
    while proxim < app.contmax:
        if not hide_nt or app.projecte[str(proxim)].get("translatable", True):
            app.cont = proxim
            # --- AQUÍ ESTÀ LA CLAU ---
            process_segment_for_gui(app) 
            app.refresh_gui()
            return
        proxim += 1
    messagebox.showinfo("End", "This is the last segment.")

def previous_segment(app, event=None):
    # 1. Guardem el que l'usuari estigui fent ara
    app.save_current_segment_to_memory()
    save_project(app)
    
    # 2. Llegim la configuració per saber si hem de saltar segments
    hide_nt = app.config.get('Behaviour', {}).get('hide_non_translatable', False)
    
    # 3. Busquem el segment anterior vàlid
    anterior = app.cont - 1
    while anterior >= 0:
        # Si no hem d'amagar els no traduïbles, o si el segment és traduïble
        if not hide_nt or app.projecte[str(anterior)].get("translatable", True):
            app.cont = anterior
            
            # 4. Preparem el segment (Tags + MT) abans de mostrar-lo
            process_segment_for_gui(app) 
            
            # 5. Actualitzem la interfície
            app.refresh_gui()
            return
        anterior -= 1
    
    messagebox.showinfo("Begining", "This is the first segment.")

def save_project(app):
    if not app.projecte: return
    app.save_current_segment_to_memory()
    try:
        with open(app.current_project_path, "w", encoding="utf-8") as f:
            json.dump(app.projecte, f, indent=4, ensure_ascii=False)
    except Exception as e:
        print(f"Error guardant JSON: {e}")

def create_translated_file(app):
    save_project(app)
    nom_base, extensio = os.path.splitext(app.source_file_path)
    suffix = app.config.get('Behaviour', {}).get('outfilesuffix', '-ca')
    fitxer_sortida = nom_base + suffix + extensio
    print("****fitxer_sortida",fitxer_sortida)

    try:
        # Abans de fer el merge, cal assegurar-se que els targets 
        # no tinguin els marcadors <1>, <2> sinó l'HTML original.
        # Això el filtre EPWebFilter ja ho gestionaria si guardem bé el JSON.
        app.current_filter.merge(app.source_file_path, app.projecte, fitxer_sortida, app.config)
        messagebox.showinfo("Èxit", f"Fitxer generat: {fitxer_sortida}")
    except Exception as e:
        messagebox.showerror("Error", f"Falla en el merge: {e}")
        
def go_to_segment(app):
    """Salta directament al segment indicat a la caixa d'entrada T5."""
    try:
        # Obtenim el valor de la caixa d'entrada de la GUI (T5)
        desti = int(app.gui.T5.get()) - 1 
        
        if 0 <= desti < app.contmax:
            app.save_current_segment_to_memory()
            app.cont = desti
            process_segment_for_gui(app)
            app.refresh_gui()
        else:
            messagebox.showwarning("Error", f"El segment ha d'estar entre 1 i {app.contmax}")
    except ValueError:
        messagebox.showwarning("Error", "Introdueix un número de segment vàlid.")
        
def accept_and_next(app, event=None):
    """Marca el segment com a 'done' i avança."""
    if not app.projecte: 
        return "break"
    
    # 1. Marquem l'estat al diccionari
    app.projecte[str(app.cont)]["status"] = "done"
    
    # 2. Guardem el text que hi hagi a la caixa actualment
    app.save_current_segment_to_memory()
    
    # 3. Avancem al següent (que ja cridarà a refresh_gui)
    next_segment(app)
    return "break"
    
def mark_to_revise(app, event=None):
    """Marca el segment com a 'torevise' però no avança"""
    app.projecte[str(app.cont)]["status"] = "torevise"
    app.save_current_segment_to_memory()
    app.refresh_gui()
    
def mark_to_do(app, event=None):
    """Marca el segment com a 'todo' però no avança"""
    app.projecte[str(app.cont)]["status"] = "todo"
    app.save_current_segment_to_memory()
    app.refresh_gui()
    
def mark_to_check(app, event=None):
    """Marca el segment com a 'tocheck' però no avança"""
    app.projecte[str(app.cont)]["status"] = "tocheck"
    app.save_current_segment_to_memory()
    app.refresh_gui()
    
def mark_done(app, event=None):
    """Marca el segment com a 'done' però no avança"""
    app.projecte[str(app.cont)]["status"] = "done"
    app.save_current_segment_to_memory()
    app.refresh_gui()