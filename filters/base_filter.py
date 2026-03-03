from abc import ABC, abstractmethod

class BaseFilter(ABC):
    @abstractmethod
    def extract(self, file_path, config):
        """
        Retorna:
            project_data: dict amb format { "0": {"source": "...", "target": "..."}, ... }
            raw_content: contingut original (string o path) per al merge
        """
        pass

    @abstractmethod
    def merge(self, original_content, project_data, output_path, config):
        """
        Genera el fitxer final traduït.
        """
        pass