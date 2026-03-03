from comet import download_model, load_from_checkpoint
import os

class MTUOC_COMET:
    def __init__(self, model_name="Unbabel/wmt20-comet-qe-da"):
        self.model_name = model_name
        try:
            print(f"Baixant/Carregant model {model_name}...")
            # En lloc de download_model + load_from_checkpoint manual,
            # provem el mètode que resol el path directament
            checkpoint_path = download_model(self.model_name)
            self.model = load_from_checkpoint(checkpoint_path)
            print("Model carregat amb èxit.")
        except Exception as e:
            print(f"Error: {e}")

    def score(self, source_segment, target_segment):
        """
        Calcula la puntuació de qualitat entre el source i el target.
        Retorna un float (normalment entre 0 i 1).
        """
        if self.model is None:
            return 0.0
            
        # El model espera una llista de diccionaris
        data = [
            {
                "src": source_segment,
                "mt": target_segment
            }
        ]
        
        # Calculem
        # gpus=0 farà servir la CPU. Si tens GPU, posa gpus=1
        model_output = self.model.predict(data, batch_size=8, gpus=0)
        
        # model_output.scores conté una llista de scores per cada segment
        return model_output.scores[0]

# Exemple d'ús
if __name__ == "__main__":
    comet_engine = MTUOC_COMET()
    src = "This is an example."
    tgt = "Esto es un ejemplo."
    
    resultat = comet_engine.score(src, tgt)
    print(f"Puntuació COMET (QE): {resultat:.4f}")