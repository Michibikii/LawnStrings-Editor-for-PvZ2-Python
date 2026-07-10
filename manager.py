import json
import json5
import re
import os
import shutil
import chardet
import logging
import datetime
import copy
import io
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
        self.line_ending = "\n"
        self.analyzer = None
        self.preamble = [] 
        self.file_info = {}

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
        self.file_info = {}
        
        if not encoding:
            encoding = self.determine_default_encoding(filepath)
        
        path_obj = Path(filepath)
        self.file_type = path_obj.suffix.lower()
        
        content = None
        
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
                    with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
                        content = f.read()
                        self.current_encoding = 'utf-8'

        self.line_ending = "\r\n" if "\r\n" in content else "\r" if "\r" in content and "\n" not in content else "\n"

        is_json_file = self.file_type == '.json' or content.lstrip().startswith('{')

        if is_json_file:
            data = self._parse_json(content)
        else:
            data = self._parse_txt_lines(content)

        self.file_info = self._build_file_info(path_obj, data, is_json_file)
        self.analyzer = DataAnalyzer(data)
        return data, self.current_encoding

    def _build_file_info(self, path_obj, data, is_json_file):
        stem = path_obj.stem.lower()
        locale = None
        locale_source = None

        language, detected_locale, language_confidence = self._detect_language(data, stem)

        locale_match = re.search(r'(?i)lawnstrings[-_ ]*([a-z]{2}(?:[-_][a-z]{2})?)$', stem)
        if locale_match:
            locale = locale_match.group(1).replace('_', '-').upper()
            locale_source = "filename"

        if not locale and detected_locale:
            locale = detected_locale
            locale_source = "content"

        source_class = None
        if is_json_file and isinstance(self.original_json_structure, dict):
            objects = self.original_json_structure.get("objects", [])
            if objects:
                source_class = objects[0].get("objclass")

        return {
            "format": "JSON" if is_json_file else "TXT",
            "locale": locale,
            "locale_source": locale_source,
            "language": language,
            "language_confidence": language_confidence,
            "source_class": source_class,
            "entry_count": len(data),
        }

    def _detect_language(self, data, stem=""):
        sample_values = []
        for _, value in data:
            cleaned = str(value).strip()
            if cleaned:
                sample_values.append(cleaned)
            if len(sample_values) >= 250:
                break

        sample_text = " ".join(sample_values).lower()

        filename_hints = {
            "en-us": ("English", "EN-US"),
            "en_gb": ("English", "EN-GB"),
            "es-es": ("Spanish", "ES-ES"),
            "es_mx": ("Spanish", "ES-MX"),
            "pt-br": ("Portuguese", "PT-BR"),
            "fr-fr": ("French", "FR-FR"),
            "de-de": ("German", "DE-DE"),
            "it-it": ("Italian", "IT-IT"),
        }
        filename_language = None
        filename_locale = None
        for hint, (language, locale) in filename_hints.items():
            if hint in stem:
                filename_language = language
                filename_locale = locale
                break

        if not sample_text:
            return "Unknown", None, 0.0

        language_scores = {
            "English": 0.0,
            "Spanish": 0.0,
            "Portuguese": 0.0,
            "French": 0.0,
            "German": 0.0,
            "Italian": 0.0,
        }

        stopwords = {
            "English": ["the", "and", "to", "of", "you", "your", "with", "for", "are", "this", "that", "it", "have", "not", "but", "from", "when", "will", "can", "there"],
            "Spanish": ["de", "la", "el", "que", "y", "en", "los", "las", "por", "con", "una", "un", "para", "como", "pero", "cuando", "más", "no", "del", "al", "te", "tu", "sus", "su"],
            "Portuguese": ["de", "a", "o", "e", "que", "em", "para", "com", "não", "uma", "um", "por", "como", "mas", "quando", "dos", "das"],
            "French": ["le", "la", "les", "des", "de", "et", "en", "une", "un", "pour", "avec", "pas", "que", "sur", "dans"],
            "German": ["der", "die", "das", "und", "ist", "mit", "nicht", "ein", "eine", "für", "den", "dem", "auf", "im", "zu"],
            "Italian": ["di", "il", "la", "e", "che", "per", "con", "non", "una", "un", "del", "dei", "degli", "nel", "nelle"],
        }

        for language, words in stopwords.items():
            for word in words:
                language_scores[language] += len(re.findall(rf"\b{re.escape(word)}\b", sample_text))

        accent_bonus = {
            "Spanish": ["á", "é", "í", "ó", "ú", "ñ", "¡", "¿"],
            "Portuguese": ["á", "à", "ã", "â", "é", "ê", "í", "ó", "ô", "õ", "ú", "ç"],
            "French": ["à", "â", "ç", "é", "è", "ê", "ë", "î", "ï", "ô", "ù", "û", "ü"],
            "German": ["ä", "ö", "ü", "ß"],
            "Italian": ["à", "è", "é", "ì", "ò", "ù"],
        }
        for language, chars in accent_bonus.items():
            for char in chars:
                language_scores[language] += sample_text.count(char) * 2

        if any(ch in sample_text for ch in ["¡", "¿", "ñ"]):
            language_scores["Spanish"] += 4

        best_language = max(language_scores, key=language_scores.get)
        best_score = language_scores[best_language]
        sorted_scores = sorted(language_scores.values(), reverse=True)
        confidence = round(sorted_scores[0] / max(sum(sorted_scores), 1), 3) if sorted_scores[0] > 0 else 0.0

        locale_map = {
            "English": "EN-US",
            "Spanish": "ES-ES",
            "Portuguese": "PT-BR",
            "French": "FR-FR",
            "German": "DE-DE",
            "Italian": "IT-IT",
        }
        if best_score == 0:
            if filename_language:
                return filename_language, filename_locale, 0.5
            return "Unknown", None, 0.0

        if filename_language:
            if best_language != filename_language and confidence >= 0.55:
                return best_language, locale_map.get(best_language), confidence
            return filename_language, filename_locale, max(confidence, 0.5)

        return best_language, locale_map.get(best_language), confidence

    def _parse_json(self, content):
        try:
            try:
                data = json.loads(content)
            except Exception:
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
        key_pattern = re.compile(r"^\s*\[\s*(.*?)\s*\]\s*$")

        for line in lines:
            line_str = line.strip()
            match = key_pattern.match(line_str)
            
            if match:
                if current_key is not None:
                    tuples.append((current_key, "\n".join(current_value).strip()))
                elif current_value and not self.preamble:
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

    def save_file(self, filepath, data_tuples, encoding='utf-8', pretty=True, file_format=None):
        ext = Path(filepath).suffix.lower()
        save_as_json = (file_format == 'JSON') if file_format else (ext == '.json')
        
        enc = encoding
        if not enc:
            enc = 'utf-8' if save_as_json else 'utf-16'

        content = self.render_file_content(data_tuples, pretty=pretty, file_format='JSON' if save_as_json else 'TXT')

        try:
            with open(filepath, 'w', encoding=enc, newline='') as f:
                f.write(content)
        except Exception as e:
            raise Exception(f"Failed to save file: {e}")

    def render_file_content(self, data_tuples, pretty=True, file_format=None):
        if file_format == 'JSON':
            return self._render_json_text(data_tuples, pretty)
        return self._render_txt_text(data_tuples)

    def _render_json_text(self, data_tuples, pretty):
        flat_list = []
        for k, v in data_tuples:
            flat_list.append(k)
            flat_list.append(v)
        try:
            json_structure = copy.deepcopy(self.original_json_structure) if isinstance(self.original_json_structure, dict) and self.original_json_structure else {
                "version": 1,
                "objects": [{"objclass": "LawnStringsData", "objdata": {"LocStringValues": []}}]
            }

            if "objects" not in json_structure or not json_structure["objects"]:
                json_structure["objects"] = [{"objclass": "LawnStringsData", "objdata": {"LocStringValues": []}}]

            json_structure['objects'][0]['objdata']['LocStringValues'] = flat_list

            try:
                return json.dumps(
                    json_structure,
                    indent='\t' if pretty else None,
                    ensure_ascii=False
                )
            except Exception:
                buffer = io.StringIO()
                json5.dump(
                    json_structure, buffer,
                    indent='\t' if pretty else None,
                    quote_keys=True,
                    ensure_ascii=False,
                    trailing_commas=False
                )
                return buffer.getvalue()
        except Exception as e:
            raise Exception(f"Failed to render JSON: {e}")

    def _render_txt_text(self, data_tuples):
        nl = self.line_ending or "\n"
        parts = []
        try:
            if self.preamble:
                parts.append(nl.join(self.preamble))
                parts.append("")

            for key, value in data_tuples:
                parts.append(f"[{key}]{nl}{value}")
                parts.append("")

            return nl.join(parts).rstrip(nl)
        except Exception as e:
            raise Exception(f"Failed to render TXT: {e}")