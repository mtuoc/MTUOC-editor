import re
import os
from .base_filter import BaseFilter
from MTUOC_SRXSegmenter import InputSegmenter
import file_manager as fm

class EPWebFilter(BaseFilter):
    def extract(self, file_path, config):
    
        rules = config.get('Segmentation', {}).get('non_translatable_patterns', [])
        # 1. Carreguem la configuració del YAML
        ext = os.path.splitext(file_path)[1]
        f_config = config.get('Filters', {}).get(ext, config.get('Filters', {}).get('default', {}))
        tag = f_config.get('tag', 'trad')
        
        # Dades de segmentació (ara incloent srxlang)
        seg_config = config.get('Segmentation', {})
        do_segment = seg_config.get('segment', False)
        srx_file = seg_config.get('srxfile')
        srx_lang = seg_config.get('srxlang') # <--- Nova dada del YAML
        print("**************",do_segment,srx_file,srx_lang)
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # 2. Preparem el segmentador amb la llengua específica
        self.input_segmenter = None
        if do_segment and srx_file and srx_lang and os.path.exists(srx_file):
            try:
                self.input_segmenter = InputSegmenter()
                self.input_segmenter.set_srx_file(srx_file, srx_lang)
                print(f"INFO: Segmentador carregat amb fitxer '{srx_file}' i idioma '{srx_lang}'")
            except Exception as e:
                print(f"ERROR: No s'ha pogut inicialitzar el segmentador: {e}")

        # 3. Extracció de blocs
        pattern = f"<{tag}>(.*?)</{tag}>"
        matches = list(re.finditer(pattern, content, re.DOTALL))

        project_data = {}
        segment_id = 0
        self.block_map = [] 

        for match in matches:
            block_text = match.group(1)
            
            # Segmentació directa (el teu SRX gestiona l'HTML si les regles ho permeten)
            if self.input_segmenter and block_text.strip():
                try:
                    segments = self.input_segmenter.segment(block_text)
                except Exception as e:
                    print(f"AVÍS: Error segmentant bloc, s'agafa sencer: {e}")
                    segments = [block_text]
            else:
                segments = [block_text]

            # Registrem quants segments surten d'aquest bloc per al merge
            self.block_map.append(len(segments))

            for seg in segments:
                if not seg.strip(): continue # Evitem segments buits

                # Determinem si és traduïble (si conté algun caràcter alfanumèric)
                is_translatable = fm.is_translatable(seg, rules)
                print("***is_translatable",is_translatable,seg)
                project_data[str(segment_id)] = {
                    "source": seg,
                    "target": seg,
                    "status": "todo" if is_translatable else "done",
                    "translatable": is_translatable
                }
                segment_id += 1
        
        return project_data, content

    def merge(self, original_file_path, project_data, output_path, config):
        # 1. Obtenim la configuració de les etiquetes i segmentació
        ext = os.path.splitext(output_path)[1]
        f_config = config.get('Filters', {}).get(ext, config.get('Filters', {}).get('default', {}))
        tag = f_config.get('tag', 'trad')
        
        seg_config = config.get('Segmentation', {})
        do_segment = seg_config.get('segment', False)
        srx_file = seg_config.get('srxfile')
        srx_lang = seg_config.get('srxlang')

        # 2. Llegim l'arxiu original
        try:
            with open(original_file_path, 'r', encoding='utf-8') as f:
                original_text = f.read()
        except Exception as e:
            print(f"ERROR: No es pot obrir l'original: {e}")
            return

        # 3. RECONSTRUCCIÓ DEL BLOCK_MAP (La clau de l'èxit)
        # Tornem a inicialitzar el segmentador per saber quants segments hi ha per bloc
        temp_segmenter = None
        if do_segment and srx_file and srx_lang and os.path.exists(srx_file):
            try:
                temp_segmenter = InputSegmenter()
                temp_segmenter.set_srx_file(srx_file, srx_lang)
            except Exception:
                temp_segmenter = None

        # 4. Busquem els blocs per saber quants segments té cadascun
        pattern = f"<{tag}>(.*?)</{tag}>"
        matches = list(re.finditer(pattern, original_text, re.DOTALL))
        
        # Re-calculem el block_map sobre la marxa
        current_block_map = []
        for match in matches:
            block_text = match.group(1)
            if temp_segmenter and block_text.strip():
                try:
                    segs = temp_segmenter.segment(block_text)
                    current_block_map.append(len(segs))
                except:
                    current_block_map.append(1)
            else:
                current_block_map.append(1)

        # 5. PROCÉS DE SUBSTITUCIÓ
        state = {'block_idx': 0, 'seg_ptr': 0}

        def replace_block(match):
            if state['block_idx'] >= len(current_block_map):
                return match.group(0)
            
            num_segs = current_block_map[state['block_idx']]
            new_block_text = ""
            
            for _ in range(num_segs):
                sid = str(state['seg_ptr'])
                if sid in project_data:
                    new_block_text += project_data[sid].get('target', "")
                state['seg_ptr'] += 1
                
            state['block_idx'] += 1
            return f"<{tag}>{new_block_text}</{tag}>"

        # 6. Apliquem i guardem
        new_content = re.sub(pattern, replace_block, original_text, flags=re.DOTALL)
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(new_content)
        
        print(f"✅ Merge finalitzat fent servir l'original com a plantilla.")