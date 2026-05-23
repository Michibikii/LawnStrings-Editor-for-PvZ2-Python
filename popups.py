import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox # Needed for direct calls in popups if parent ref fails
from utils import categorize_key
import re
import json

class EditPopup(ctk.CTkToplevel):
    def __init__(self, parent, key, value, on_save_callback, neighbor_callback=None, font_size=14):
        super().__init__(parent)
        self.on_save = on_save_callback
        self.neighbor_callback = neighbor_callback
        self.current_key = key
        self.current_value = value
        self.font_size = font_size
        
        self.title("Edit Entry")
        self.geometry("750x550")
        self.attributes("-topmost", True)
        
        self._build_ui()
        self.focus_force()

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Header
        info_frame = ctk.CTkFrame(self, fg_color="transparent")
        info_frame.grid(row=0, column=0, padx=20, pady=(15, 5), sticky="ew")
        ctk.CTkLabel(info_frame, text=self.current_key, font=("Roboto", 16, "bold"), anchor="w").pack(side="left", fill="x", expand=True)
        cat = categorize_key(self.current_key)
        ctk.CTkLabel(info_frame, text=cat, text_color="gray").pack(side="right")

        # Text Area
        self.txt_val = ctk.CTkTextbox(self, font=("Segoe UI", self.font_size), wrap="word")
        self.txt_val.grid(row=1, column=0, padx=20, pady=5, sticky="nsew")
        self.txt_val.insert("1.0", self.current_value)

        # Actions
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.grid(row=2, column=0, padx=20, pady=15, sticky="e")
        
        ctk.CTkButton(btn_frame, text="Cancel", command=self.destroy, width=140, height=35, fg_color="transparent", border_width=1).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="Save", command=self.save, width=140, height=35).pack(side="left", padx=5)

    def save(self):
        # CONFIRMATION ADDED
        if not messagebox.askyesno("Confirm Save", "Apply changes to this entry?", parent=self):
            return

        val = self.txt_val.get("1.0", "end-1c")
        self.on_save(self.current_key, val)
        self.destroy()

class AddStringPopup(ctk.CTkToplevel):
    def __init__(self, parent, on_add_callback, tab_type="Misc"):
        super().__init__(parent)
        self.on_add = on_add_callback
        self.tab_type = tab_type
        self.is_rich = (tab_type in ["Plants", "Zombies"])
        self.is_narrative = (tab_type == "Narratives")
        
        title_map = {
            "Plants": "Add New Plant",
            "Zombies": "Add New Zombie",
            "Narratives": "Add Narrative Sequence"
        }
        self.title(title_map.get(tab_type, "Add New String"))
        
        if self.is_narrative: self.geometry("500x350")
        else: self.geometry("500x250")
        
        self.attributes("-topmost", True)
        self._build_ui()
        self.focus_force()

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        
        helper_text = "Enter a unique Key/ID."
        if self.is_rich: helper_text = "Enter base ID (e.g. PEASHOOTER)."
        if self.is_narrative: helper_text = "Enter Scene ID (e.g. LEVEL1_INTRO)."
        
        ctk.CTkLabel(self, text=helper_text, text_color="gray").pack(pady=(20, 5))
        
        self.ent_key = ctk.CTkEntry(self, placeholder_text="KEY_NAME_HERE", width=300)
        self.ent_key.pack(pady=5)
        self.ent_key.bind("<KeyRelease>", self.update_category_preview)

        if self.is_narrative:
            ctk.CTkLabel(self, text="Number of Lines:", text_color="gray").pack(pady=(10, 0))
            self.ent_lines = ctk.CTkEntry(self, width=100)
            self.ent_lines.pack(pady=5)
            self.ent_lines.insert(0, "5")

        self.lbl_cat = ctk.CTkLabel(self, text="Category: Unknown", font=("Arial", 11))
        self.lbl_cat.pack(pady=5)

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(pady=20, fill="x")
        
        btn_text = f"Create {self.tab_type[:-1]}" if self.is_rich else "Add String"
        if self.is_narrative: btn_text = "Generate Sequence"

        ctk.CTkButton(btn_frame, text=btn_text, command=self.submit, width=140, height=35, fg_color="#2CC985", hover_color="#229A65", text_color="white").pack(side="right", padx=10)
        ctk.CTkButton(btn_frame, text="Cancel", command=self.destroy, width=140, height=35, fg_color="#FF5555", hover_color="#AA3333", text_color="white").pack(side="right", padx=10)

    def update_category_preview(self, event=None):
        key = self.ent_key.get()
        cat = categorize_key(key)
        self.lbl_cat.configure(text=f"Detected Category: {cat}")

    def submit(self):
        key = self.ent_key.get().strip().upper()
        if not key:
            tk.messagebox.showwarning("Input Error", "ID/Key cannot be empty!", parent=self)
            return

        # CONFIRMATION ADDED
        if not messagebox.askyesno("Confirm Add", f"Are you sure you want to add '{key}'?", parent=self):
            return

        new_data = {}

        if self.is_rich:
            base = key
            new_data[f"{base}_NAME"] = f"{base.title().replace('_', ' ')}"
            new_data[f"{base}_DESCRIPTION_HEADER"] = f"About {base.title()}"
            new_data[f"{base}_DESCRIPTION"] = "{FLAVOR}Enter flavor text here."
            new_data[f"{base}_TOOLTIP"] = "Short tooltip."
            if self.tab_type == "Plants":
                new_data[f"{base}_PLANTFOOD"] = "Plant food effect."

        elif self.is_narrative:
            try:
                count = int(self.ent_lines.get())
                if count < 1: raise ValueError
            except:
                count = 1
            
            base = key
            for i in range(1, count + 1):
                seq_key = f"{base}_{i}"
                if i == 1:
                    new_data[seq_key] = "{NPC_ENTER:crazydave}{SAY}Hello neighbor!"
                else:
                    new_data[seq_key] = "{SAY}..."
        else:
            new_data[key] = ""

        self.on_add(new_data)
        self.destroy()

class ImportNarrativePopup(ctk.CTkToplevel):
    def __init__(self, parent, on_import_callback):
        super().__init__(parent)
        self.on_import = on_import_callback
        self.title("Import Narrative Block")
        self.geometry("600x550")
        self.attributes("-topmost", True)
        self._build_ui()
        self.focus_force()

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(self, text="Paste Narrative Block", font=("Arial", 14, "bold")).grid(row=0, column=0, pady=10)
        ctk.CTkLabel(self, text="Supports: \"Key\", \"Value\" (JSON) OR [Key]\\nValue (TXT)", text_color="gray").grid(row=0, column=0, pady=(35, 0))

        self.txt_input = ctk.CTkTextbox(self, font=("Consolas", 12))
        self.txt_input.grid(row=1, column=0, padx=20, pady=10, sticky="nsew")

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.grid(row=2, column=0, pady=10)

        ctk.CTkButton(btn_frame, text="Import & Parse", command=self.parse_and_submit, width=140, height=35, fg_color="#5F9EA0", hover_color="#4F8E90", text_color="white").pack(side="left", padx=10)
        ctk.CTkButton(btn_frame, text="Cancel", command=self.destroy, width=140, height=35, fg_color="transparent", border_width=1).pack(side="left", padx=10)

    def parse_and_submit(self):
        raw_text = self.txt_input.get("1.0", "end-1c")
        new_data = {}

        # METHOD 1: Try JSON first (more robust)
        try:
            parsed = json.loads(raw_text)
            if isinstance(parsed, dict):
                new_data = {str(k): str(v) for k, v in parsed.items()}
            elif isinstance(parsed, list):
                # If it's a flat list like ["KEY","VAL","KEY2","VAL2"]
                if len(parsed) % 2 == 0:
                    for i in range(0, len(parsed), 2):
                        new_data[str(parsed[i])] = str(parsed[i+1])
            # If we have data from JSON, confirm and import
            if new_data:
                if not messagebox.askyesno("Confirm Import", f"Found {len(new_data)} entries in JSON. Import them?", parent=self):
                    return
                self.on_import(new_data)
                self.destroy()
                return
        except Exception:
            # Not JSON or invalid JSON — continue to TXT parsing
            pass

        # METHOD 2: Check for [KEY] format (TXT)
        # Use same tolerance as FileManager._parse_txt_lines: allow many non-space characters inside brackets
        key_pattern = re.compile(r"^\s*\[\s*([^\]\s]+)\s*\]\s*$")

        if "[" in raw_text and "]" in raw_text:
            lines = raw_text.splitlines()
            current_key = None
            current_value = []
            
            found_txt_format = False
            
            for line in lines:
                line_stripped = line.strip()
                match = key_pattern.match(line_stripped)
                
                if match:
                    if current_key:
                        new_data[current_key] = "\n".join(current_value).strip()
                        found_txt_format = True
                    current_key = match.group(1)
                    current_value = []
                else:
                    if current_key is not None:
                        current_value.append(line)
            
            if current_key:
                new_data[current_key] = "\n".join(current_value).strip()
                found_txt_format = True
                
            if found_txt_format and new_data:
                # CONFIRMATION ADDED
                if not messagebox.askyesno("Confirm Import", f"Found {len(new_data)} entries in TXT format. Import them?", parent=self):
                    return
                self.on_import(new_data)
                self.destroy()
                return

        # METHOD 3: Try to extract quoted pairs as fallback (last resort)
        matches = re.findall(r'"((?:[^"\\]|\\.)*)"', raw_text)
        if matches and len(matches) % 2 == 0:
            for i in range(0, len(matches), 2):
                key = matches[i]
                val = matches[i+1]
                key = key.replace('\\"', '"').replace('\\n', '\n').strip() 
                val = val.replace('\\"', '"').replace('\\n', '\n')
                new_data[key] = val
            
            if new_data:
                if not messagebox.askyesno("Confirm Import", f"Found {len(new_data)} entries in quoted-pairs format. Import them?", parent=self):
                    return
                self.on_import(new_data)
                self.destroy()
                return

        tk.messagebox.showwarning("Parse Error", "Could not detect a valid format.\n\nExpected:\n[KEY_NAME]\nValue\n\nOR\n\nA JSON object like {\"KEY\":\"VALUE\", ...}", parent=self)