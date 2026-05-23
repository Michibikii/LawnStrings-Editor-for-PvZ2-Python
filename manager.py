import json5
import re
import os
import shutil
import chardet
import logging
import datetime
from pathlib import Path

class DataAnalyzer:
    def __init__(self, data_tuples):
        self.data_map = dict(data_tuples)
        self.has_embedded_scientific = False
        self.has_keyword_tags = False
        self.analyze()

    def analyze(self):
        sample_count = 0
        for key, val in self.data_map.items():
            if key.endswith("_DESCRIPTION"):
                if "{SCIENTIFIC_NAME}" in val or "{PLANTFOOD_EFFECT}" in val:
                    self.has_embedded_scientific = True
                if "{KEYWORD}" in val:
                    self.has_keyword_tags = True
                sample_count += 1
                if sample_count > 50: break

class FileManager:
    def __init__(self):
        self.current_data = [] 
        self.file_type = None
        self.original_json_structure = {} 
        self.current_encoding = 'utf-8'
        self.analyzer = None
        self.preamble = [] 

    def determine_default_encoding(self, filepath):
        ext = Path(filepath).suffix.lower()
        if ext == '.json':
            return 'utf-8'
        return 'utf-16'

    def create_backup(self, filepath):
        path_obj = Path(filepath)
        if not path_obj.exists(): return False

        backup_folder = path_obj.parent / "LawnBackups"
        try:
            backup_folder.mkdir(exist_ok=True)
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_name = f"{path_obj.name}_{timestamp}.bak"
            backup_path = backup_folder / backup_name
            
            shutil.copy2(filepath, backup_path)
            logging.info(f"Backup created: {backup_path}")
            
            backups = sorted(backup_folder.glob(f"{path_obj.name}_*.bak"), key=os.path.getmtime)
            while len(backups) > 10:
                os.remove(backups[0])
                backups.pop(0)
                
            return True
        except Exception as e:
            logging.warning(f"Backup failed: {e}")
            return False

    def load_file(self, filepath, encoding=None):
        self.preamble = [] 
        
        if not encoding:
            encoding = self.determine_default_encoding(filepath)
        
        path_obj = Path(filepath)
        self.file_type = path_obj.suffix.lower()
        
        content = None
        
        # Priority: UTF-16 > CP1252 (Western) > UTF-8 > Fallback
        try:
            with open(filepath, 'r', encoding='utf-16') as f:
                content = f.read()
                self.current_encoding = 'utf-16'
        except (UnicodeError, LookupError):
            try:
                with open(filepath, 'r', encoding='cp1252') as f:
                    content = f.read()
                    self.current_encoding = 'cp1252'
            except (UnicodeError, LookupError):
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        content = f.read()
                        self.current_encoding = 'utf-8'
                except:
                    # Last Resort: Decode ignoring errors
                    with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
                        content = f.read()
                        self.current_encoding = 'utf-8'

        if self.file_type == '.json':
            data = self._parse_json(content)
        else:
            data = self._parse_txt_lines(content)
            
        self.analyzer = DataAnalyzer(data)
        return data, self.current_encoding

    def _parse_json(self, content):
        try:
            data = json5.loads(content)
            self.original_json_structure = data
            
            if "objects" in data and len(data["objects"]) > 0:
                obj_data = data["objects"][0].get("objdata", {})
                flat_list = obj_data.get("LocStringValues", [])
                
                tuples = []
                for i in range(0, len(flat_list), 2):
                    if i + 1 < len(flat_list):
                        key = str(flat_list[i])
                        val = str(flat_list[i+1])
                        tuples.append((key, val))
                return tuples
            return []
        except Exception as e:
            logging.error(f"JSON Parse Error: {e}")
            raise Exception("Invalid JSON structure")

    def _parse_txt_lines(self, content):
        lines = content.splitlines()
        tuples = []
        current_key = None
        current_value = []
        
        # Regex for keys: [KEY_NAME] (allows spaces inside keys if necessary)
        key_pattern = re.compile(r"^\s*\[\s*(.*?)\s*\]\s*$")

        for line in lines:
            line_str = line.strip()
            match = key_pattern.match(line_str)
            
            if match:
                if current_key is not None:
                    tuples.append((current_key, "\n".join(current_value).strip()))
                elif current_value and not self.preamble:
                    # Capture header info before first key
                    self.preamble = list(current_value)
                
                current_key = match.group(1)
                current_value = []
            else:
                current_value.append(line)
                    
        if current_key is not None:
            tuples.append((current_key, "\n".join(current_value).strip()))
        elif current_value and not self.preamble:
             self.preamble = list(current_value)
            
        return tuples

    def save_file(self, filepath, data_tuples, encoding='utf-8', pretty=True):
        ext = Path(filepath).suffix.lower()
        save_as_json = (ext == '.json')
        
        enc = encoding
        if not enc:
            enc = 'utf-8' if save_as_json else 'utf-16'

        if save_as_json:
            self._save_json(filepath, data_tuples, enc, pretty)
        else:
            self._save_txt(filepath, data_tuples, enc)

    def _save_json(self, filepath, data_tuples, encoding, pretty):
        flat_list = []
        for k, v in data_tuples:
            flat_list.append(k)
            flat_list.append(v)
        try:
            if not self.original_json_structure or "objects" not in self.original_json_structure:
                 self.original_json_structure = {
                    "version": 1,
                    "objects": [{"objclass": "LawnStringsData", "objdata": {"LocStringValues": []}}]
                 }
            
            self.original_json_structure['objects'][0]['objdata']['LocStringValues'] = flat_list
            
            with open(filepath, 'w', encoding=encoding) as f:
                json5.dump(
                    self.original_json_structure, f, 
                    indent='\t' if pretty else None, 
                    quote_keys=True, 
                    ensure_ascii=False, 
                    trailing_commas=False
                )
        except Exception as e:
            raise Exception(f"Failed to save JSON: {e}")

    def _save_txt(self, filepath, data_tuples, encoding):
        path_obj = Path(filepath)
        path_obj.parent.mkdir(exist_ok=True, parents=True)
        
        try:
            with open(filepath, 'w', encoding=encoding, newline='') as f:
                if self.preamble:
                    f.write("\n".join(self.preamble))
                    f.write("\n\n")
                
                for key, value in data_tuples:
                    f.write(f"[{key}]\n")
                    f.write(value)
                    f.write("\n\n")
        except Exception as e:
            raise Exception(f"Failed to save TXT: {e}")