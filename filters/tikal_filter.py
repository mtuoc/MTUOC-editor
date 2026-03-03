import os
import subprocess
from .base_filter import BaseFilter
import codecs
import file_manager as fm

class TikalFilter(BaseFilter):
    def extract(self, file_path, config,toFile=None, pretranslate=False):
        sl = config['Languages']['sourceLanguage']
        tl = config['Languages']['targetLanguage']
        segment = config['Segmentation']['segment']
        srxfile = config['Segmentation']['srxfile']
        srxlang = config['Segmentation']['srxlang']
        
        rules = config.get('Segmentation', {}).get('non_translatable_patterns', [])
        
        tikal_path = "tikalMTUOC.bat" # O el path que tinguis configurat
        ####LÒGICA ANTIGA###
        
        command = [tikal_path, '-xm', file_path, '-sl', sl, '-tl',  tl]
        if segment:
            extension=['-seg',srxfile]
            command.extend(extension)
            
        #if not okf==None:
        #    extension=['-fc',okf]
        #    command.extend(extension)
        if not toFile==None:
            extension=['-to',toFile]
            command.extend(extension)
        if pretranslate:
            self.transURL="http://"+str(self.ip)+":"+str(self.port)
            extension=['-mtuoc',self.transURL]
            command.extend(extension)
        # Run the command
        print("TIKAL Command: ",command)
        subprocess.run(command, check=True)
        #output_file=input_file+".xlf"
        #print(f"Successfully converted {input_file} to {output_file}")
        
        project_data = {}
        filemoses=file_path+"."+sl
        entrada=codecs.open(filemoses,"r",encoding="utf-8")
        id=0
        for linia in entrada:
            linia=linia.rstrip()
            sid=str(id)
            project_data[sid]={}
            project_data[sid]["source"]=linia
            project_data[sid]["target"]=""  
            '''
            ####AQUI SI HO DEMANEN PRETRADUIM
            istranslatable = fm.is_translatable(linia, rules)
            if istranslatable:
                project_data[sid]["status"]="todo"
                project_data[sid]["translatable"]=True
            else:   
                project_data[sid]["status"]="done"
                project_data[sid]["translatable"]=False
            '''
            id+=1
            
        
        
        '''
        # 1. Extreure amb Tikal (genera el .xlf)
        subprocess.run([tikal_path, '-xm', file_path, '-sl', sl, '-tl', tl], check=True)
        
        # 2. Aquí aniria la teva lògica per llegir el .xlf i omplir el project_data
        # (Aprofita el codi que ja tens escrit al teu file_manager actual)
        
        # ... lectura del fitxer ...
        '''
        return project_data, file_path # En Tikal, el raw_content és el path original

    def merge(self, originalfile, project_data, output_path, config):
        sl = config['Languages']['sourceLanguage']
        tl = config['Languages']['targetLanguage']
        tikal_path = "tikalMTUOC.bat"
        
        # 1. Crear el fitxer .ca (text pla) per a Tikal
        translatedfile = originalfile + "." + tl
        with open(translatedfile, 'w', encoding='utf-8') as f:
            for i in range(len(project_data)):
                line = project_data[str(i)].get('target', '')
                f.write(line.replace('\n', ' ') + "\n")
        
        # 2. Executar el merge de Tikal
        # -lm (merge), -to (output), -overtrg (forçar traducció)
        command=[]
        #tikalMTUOC.bat -lm prova.docx.ca -sl es -tl ca
        command.append(tikal_path)
        command.append("-lm")
        command.append(originalfile)
        command.extend(["-sl",sl])
        command.extend(["-tl",tl])
        command.extend(["-to",output_path])
        print("MERGE COMMAND:",command)
        subprocess.run(command, check=True)
        
        #subprocess.run([
        #    tikal_path, '-lm', original_content, 
        #    '-sl', sl, '-tl', tl, 
        #    '-to', output_path, '-overtrg'
        #], check=True)