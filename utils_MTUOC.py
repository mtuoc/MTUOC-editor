import re
import requests
import os
import sys
import random

def mask_tags(text):
    """Troba qualsevol etiqueta HTML o XML i la numera."""
    if not text: return "", []
    patro = r'<[^>]+>'
    tags = re.findall(patro, text)
    
    def repl(m):
        repl.i += 1
        return f"<{repl.i}>"
    repl.i = 0
    return re.sub(patro, repl, text), tags

def unmask_tags(text, tags):
    """Restaura les etiquetes originals."""
    for i, t in enumerate(tags):
        text = text.replace(f"<{i+1}>", t, 1)
    return text

def transformar_etiquetes(text):
    """
    Converteix el format de Tikal <x id="1"/> al format simplificat <1>.
    """
    # El patró cerca: <x id=" seguit de dígits (\d+) seguit de "/>
    patro = r'<x id="(\d+)"\s?/>'
    # Substituïm pel número entre claudàtors angulars
    return re.sub(patro, r'<\1>', text)

def revertir_etiquetes(text):
    """
    Torna les etiquetes simplificades <1> al format original de Tikal.
    """
    patro = r'<(\d+)>'
    return re.sub(patro, r'<x id="\1"/>', text)

def translate_mt(segment, config):
    """
    Connecta amb l'API de MTUOC per obtenir una traducció automàtica.
    """
    import random
    url = f"http://{config['MTUOC-MT']['IP']}:{config['MTUOC-MT']['port']}/translate"
    
    try:
        params = {
            "id": random.randint(0, 10000),
            "src": segment,
            "srcLang": config['MTUOC-MT']['srcLang'],
            "tgtLang": config['MTUOC-MT']['tgtLang']
        }
        headers = {'content-type': 'application/json'}
        
        response = requests.post(url, json=params, headers=headers, timeout=5)
        if response.status_code == 200:
            target = response.json()
            return target.get("tgt", "")
    except Exception as e:
        print(f"Error de connexió amb MTUOC: {e}")
    
    return ""
    
def translate_segment_MTUOC(app, segment):
        """
        Versió actualitzada de la teva funció original.
        """
        mt_cfg = app.config.get('MTUOC-MT', {})
        
        # Construïm la URL des del config
        url = f"http://{mt_cfg['IP']}:{mt_cfg['port']}/translate"
        
        try:
            headers = {'content-type': 'application/json'}
            # Usem les claus del teu YAML: srcLang i tgtLang
            params = {
                "id": random.randint(0, 10000), 
                "src": segment, 
                "srcLang": mt_cfg['srcLang'], 
                "tgtLang": mt_cfg['tgtLang']
            }
            
            response = requests.post(url, json=params, headers=headers, timeout=5)
            
            # El servidor MTUOC sol retornar el resultat a la clau "tgt"
            return response.json().get("tgt", "")
        except Exception as e:
            print(f"Error MTUOC: {e}")
            return ""

def setup_languagetool(config, base_path):
    """
    Configura l'entorn de Java portable i inicialitza LanguageTool.
    """
    if not config['LanguageTool']['use']:
        return None

    try:
        # Definim la ruta al Java portable (JDK)
        java_home = os.path.join(base_path, 'jdk-25.0.1+8')
        java_bin = os.path.join(java_home, 'bin')

        # Configurem variables d'entorn per a aquesta sessió
        os.environ['JAVA_HOME'] = java_home
        os.environ['PATH'] = java_bin + os.pathsep + os.environ['PATH']

        import language_tool_python
        lang = config['LanguageTool']['language']
        return language_tool_python.LanguageTool(lang)
    except Exception as e:
        print(f"Error inicialitzant LanguageTool: {e}")
        return None
        
def check_grammar(text, lt_instance):
    """Revisa el text i retorna una llista de matches d'error."""
    if not lt_instance or not text.strip():
        return []
    try:
        return lt_instance.check(text)
    except:
        return []
        
def mask_any_tag(text):
    """Converteix <etiqueta> en <1>."""
    if not text: return "", []
    patro = r'<[^>]+>'
    tags = re.findall(patro, text)
    def repl(m):
        repl.i += 1
        return f"<{repl.i}>"
    repl.i = 0
    return re.sub(patro, repl, text), tags

def unmask_any_tag(text, tags):
    """Converteix <1> en <etiqueta>."""
    for i, t in enumerate(tags):
        text = text.replace(f"<{i+1}>", t, 1)
    return text