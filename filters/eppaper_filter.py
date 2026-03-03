import os
import chardet
import codecs
from MTUOC_SRXSegmenter import InputSegmenter

class EPpaperFilter:
    def __init__(self):
        self.encoding = 'utf-8'

    def extract(self, file_path, config):
        # 1. DETECCIÓ BINÀRIA (Llegim un tros per seguretat)
        with open(file_path, 'rb') as f:
            raw_chunk = f.read(50000) # Amb 50KB en té de sobra per l'encoding
        
        detection = chardet.detect(raw_chunk)
        self.encoding = detection['encoding']
        
        # Si chardet no es decideix, tirem a utf-8
        if not self.encoding:
            self.encoding = 'utf-8'
            
        print(f"DEBUG: Chardet proposa {self.encoding} (Confiança: {detection['confidence']:.2f})")

        # 2. LECTURA AMB CODECS (O l'open natiu que ja usa codecs internament)
        try:
            # Usem 'utf-8-sig' si chardet diu 'utf-8' per netejar possibles BOMs de Windows
            current_enc = 'utf-8-sig' if self.encoding.lower() == 'utf-8' else self.encoding
            
            with codecs.open(file_path, 'r', encoding=current_enc, errors='replace') as f:
                content = f.read()
                
        except Exception as e:
            print(f"ERROR crític obrint amb {self.encoding}: {e}")
            return {}, ""

        # 3. VERIFICACIÓ DE DADES
        char_count = len(content)
        print(f"DEBUG: Caràcters llegits: {char_count}")
        
        if char_count == 0:
            print("AVÍS: El contingut ha sortit buit.")
            return {}, ""

        # 4. SEGMENTACIÓ
        project_data = {}
        seg_config = config.get('Segmentation', {})
        srx_file = seg_config.get('srxfile')
        srx_lang = seg_config.get('srxlang')

        if seg_config.get('segment') and srx_file and os.path.exists(srx_file):
            try:
                segmenter = InputSegmenter()
                segmenter.set_srx_file(srx_file, srx_lang)
                segments = segmenter.segment(content)
                print(f"DEBUG: Segments creats: {len(segments)}")
            except Exception as e:
                print(f"ERROR Segmentador: {e}")
                segments = [content]
        else:
            segments = content.splitlines(keepends=True)

        # 5. GENERACIÓ DEL DICCIONARI
        for i, seg in enumerate(segments):
            if not seg.strip(): continue
            is_translatable = any(c.isalnum() for c in seg)
            project_data[str(i)] = {
                "source": seg,
                "target": seg,
                "status": "todo" if is_translatable else "done",
                "translatable": is_translatable
            }
        
        return project_data, content

    def merge(self, original_content, project_data, output_path, config):
        # El merge utilitza el mateix encoding que hem detectat a l'extract
        # (Si l'editor ha mantingut la instància del filtre)
        try:
            with codecs.open(output_path, 'w', encoding=self.encoding) as f:
                ids = sorted([int(k) for k in project_data.keys() if k.isdigit()])
                for i in ids:
                    f.write(project_data[str(i)].get('target', ""))
            print(f"✅ Fitxer generat correctament en {self.encoding}")
        except Exception as e:
            print(f"ERROR en el merge: {e}")