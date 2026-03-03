import yaml
import json
import os
import re
import importlib

def get_filter(file_path, config):
    """
    Retorna una instància de la classe de filtre configurada al YAML.
    Si no n'hi ha cap de específica, intenta carregar la 'default'.
    """
    ext = os.path.splitext(file_path)[1]
    print("***EXT:",ext)
    filters_config = config.get('Filters', {})
    
    # Busquem la config per extensió o la 'default'
    f_config = filters_config.get(ext, filters_config.get('default'))
    
    if not f_config:
        raise ValueError(f"No s'ha trobat cap configuració de filtre per a {ext}")

    try:
        # Importació dinàmica
        module = importlib.import_module(f_config['module'])
        filter_class = getattr(module, f_config['class'])
        return filter_class()
    except Exception as e:
        print(f"Error carregant el filtre dinàmic ({f_config.get('class')}): {e}")
        return None

def load_config():
    """Carrega la configuració des del fitxer YAML."""
    if not os.path.isfile("config-Editor.yaml"):
        raise FileNotFoundError("No s'ha trobat el fitxer config-Editor.yaml")
        
    with open('config-Editor.yaml', 'r', encoding='utf-8') as stream:
        return yaml.load(stream, Loader=yaml.FullLoader)

def save_json(ruta, dades):
    """Escriu el diccionari del projecte en un fitxer JSON."""
    try:
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump(dades, f, indent=4, ensure_ascii=False)
    except Exception as e:
        print(f"Error tècnic en desar el JSON a {ruta}: {e}")

def is_translatable(text, rules):
    """
    Comprova si el text és traduïble basant-se en les regles del YAML.
    Aquesta funció pot ser utilitzada pels filtres per marcar el 'status'.
    """
    if not text or not text.strip():
        return False
        
    for pattern in rules:
        try:
            if re.match(pattern, text.strip(), re.IGNORECASE):
                return False
        except Exception as e:
            print(f"Error en la regex {pattern}: {e}")
            
    return True

# Les funcions process_new_file i process_translated_file 
# s'eliminen d'aquí perquè ara són mètodes dels filtres (extract i merge).