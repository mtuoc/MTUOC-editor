from sentence_transformers import SentenceTransformer, util
import torch
import sys

class MTUOC_CosineQE:
    def __init__(self, model_name='paraphrase-multilingual-MiniLM-L12-v2'):
        """
        Model multilingüe ràpid i eficient. 
        Ocupa poc espai i no té conflictes de dependències.
        """
        try:
            print(f"Carregant motor de similitud semàntica ({model_name})...")
            # Forcem l'ús de CPU si no vols embolics amb CUDA, o deixem que auto-detecti
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
            self.model = SentenceTransformer(model_name, device=self.device)
            print(f"✅ Motor a punt en {self.device}.")
        except Exception as e:
            print(f"❌ Error carregant el model: {e}")
            self.model = None

    def score(self, source, target):
        if self.model is None or not source or not target:
            return 0.0
        
        try:
            # Calculem les representacions vectorials (embeddings)
            emb1 = self.model.encode(source, convert_to_tensor=True)
            emb2 = self.model.encode(target, convert_to_tensor=True)
            
            # Calculem la similitud (angle) entre els dos vectors
            # El resultat va de -1 a 1, però en llenguatge sol anar de 0 a 1
            cosine_score = util.pytorch_cos_sim(emb1, emb2)
            return float(cosine_score[0][0])
        except Exception as e:
            print(f"Error en el càlcul: {e}")
            return 0.0

# --- PROVA DIRECTA ---
if __name__ == "__main__":
    checker = MTUOC_CosineQE()
    
    # Exemples per veure com reacciona
    proves = [
        ("El gat és a la teulada.", "El gato está en el tejado.", "Traducció bona"),
        ("El gat és a la teulada.", "La sopa està calenta.", "Traducció incorrecta"),
        ("Bon dia, com va tot?", "Buenos días, ¿cómo va todo?", "Frase feta"),
        ("Both terms mean that a person's weight is greater than what's considered healthy for his or her height.","Ambos términos significan que el peso de una persona está por encima de lo que se considera saludable según su estatura.","TT")
        ,
        ("Both terms mean that a person's weight is greater than what's considered healthy for his or her height.","Ambos términos significan que el peso.","TT")
    ]
    
    print("\nRESULTATS DE LA PROVA:")
    print("-" * 50)
    for src, tgt, desc in proves:
        s = checker.score(src, tgt)
        print(f"[{desc}]")
        print(f"  SRC: {src}")
        print(f"  TGT: {tgt}")
        print(f"  SCORE: {s:.4f}")
        print("-" * 50)