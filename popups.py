import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox
from utils import categorize_key
import re
import json


def maximize_toplevel(window):
    window.after(0, lambda: _maximize_toplevel(window))


def _maximize_toplevel(window):
    try:
        if window.winfo_exists():
            if window.tk.call("tk", "windowingsystem") == "win32":
                try:
                    window.state("zoomed")
                except Exception:
                    window.attributes("-fullscreen", True)
            else:
                window.attributes("-zoomed", True)
    except Exception:
        pass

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
        maximize_toplevel(self)
        
        self._build_ui()
        self.focus_force()

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        info_frame = ctk.CTkFrame(self, fg_color="transparent")
        info_frame.grid(row=0, column=0, padx=20, pady=(15, 5), sticky="ew")
        ctk.CTkLabel(info_frame, text=self.current_key, font=("Roboto", 16, "bold"), anchor="w").pack(side="left", fill="x", expand=True)
        cat = categorize_key(self.current_key)
        ctk.CTkLabel(info_frame, text=cat, text_color="gray").pack(side="right")

        self.txt_val = ctk.CTkTextbox(self, font=("Segoe UI", self.font_size), wrap="word")
        self.txt_val.grid(row=1, column=0, padx=20, pady=5, sticky="nsew")
        self.txt_val.insert("1.0", self.current_value)

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.grid(row=2, column=0, padx=20, pady=15, sticky="e")
        
        ctk.CTkButton(btn_frame, text="Cancel", command=self.destroy, width=140, height=35, fg_color="transparent", border_width=1).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="Save", command=self.save, width=140, height=35).pack(side="left", padx=5)

    def save(self):
        if not messagebox.askyesno("Confirm Save", "Apply changes to this entry?", parent=self):
            return

        val = self.txt_val.get("1.0", "end-1c")
        self.on_save(self.current_key, val)
        self.destroy()

class AddStringPopup(ctk.CTkToplevel):
    def __init__(self, parent, on_add_callback, tab_type="Misc", language="English", locale=None):
        super().__init__(parent)
        self.on_add = on_add_callback
        self.tab_type = tab_type
        self.language = language or "English"
        self.locale = locale
        self.is_rich = (tab_type in ["Plants", "Zombies"])
        self.is_narrative = (tab_type == "Narratives")
        self.rich_fields = {}
        self.rich_textboxes = {}
        
        title_map = {
            "Plants": "Add New Plant",
            "Zombies": "Add New Zombie",
            "Narratives": "Add Narrative Sequence"
        }
        self.title(title_map.get(tab_type, "Add New String"))
        
        if self.is_rich:
            self.geometry("940x780")
        elif self.is_narrative:
            self.geometry("500x350")
        else:
            self.geometry("500x250")
        
        self.attributes("-topmost", True)
        maximize_toplevel(self)
        self._build_ui()
        self.focus_force()

    def _is_spanish_language(self):
        language = str(self.language).lower()
        locale = str(self.locale).upper()
        return language.startswith("span") or locale.startswith("ES")

    def _rich_labels(self):
        if self._is_spanish_language():
            return {
                "sections": {
                    "identity": "Identidad",
                    "quick": "Información Rápida",
                    "descriptions": "Descripciones",
                },
                "fields": {
                    "name": "Nombre",
                    "scientific_name": "Nombre Científico",
                    "description_header": "Encabezado de Descripción",
                    "tooltip": "Consejo",
                    "plantfood": "Efecto del Alimento de Planta",
                    "usage": "Uso",
                    "damage": "Daño",
                    "special": "Especial",
                    "strength": "Fortaleza",
                    "weakness": "Debilidad",
                    "starlevel": "Amplificación Genética",
                    "flavor": "Texto de Sabor",
                }
            }

        return {
            "sections": {
                "identity": "Identity",
                "quick": "Quick Info",
                "descriptions": "Descriptions",
            },
            "fields": {
                "name": "Name",
                "scientific_name": "Scientific Name",
                "description_header": "Description Header",
                "tooltip": "Tooltip",
                "plantfood": "Plant Food Effect",
                "usage": "Usage",
                "damage": "Damage",
                "special": "Special",
                "strength": "Strength",
                "weakness": "Weakness",
                "starlevel": "Genetic Amplification",
                "flavor": "Flavor Text",
            }
        }

    def _entity_label(self):
        if self._is_spanish_language():
            return "PLANTA" if self.tab_type == "Plants" else "ZOMBI"
        return self.tab_type[:-1]

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        if self.is_rich:
            self._build_rich_ui()
            return

        helper_text = "Enter a unique Key/ID."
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

    def _build_rich_ui(self):
        labels = self._rich_labels()
        top_frame = ctk.CTkFrame(self, fg_color="transparent")
        top_frame.grid(row=0, column=0, padx=20, pady=(15, 10), sticky="ew")
        top_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(top_frame, text="Base ID", text_color="gray").grid(row=0, column=0, sticky="w", padx=(0, 10))
        self.ent_key = ctk.CTkEntry(top_frame, placeholder_text="PEASHOOTER", width=360)
        self.ent_key.grid(row=0, column=1, sticky="ew")
        self.ent_key.bind("<KeyRelease>", self.update_category_preview)

        self.lbl_cat = ctk.CTkLabel(top_frame, text="Detected Category: Unknown", font=("Arial", 11))
        self.lbl_cat.grid(row=1, column=1, sticky="w", pady=(5, 0))

        self.scroll = ctk.CTkScrollableFrame(self, fg_color=("gray90", "gray13"), corner_radius=10)
        self.scroll.grid(row=1, column=0, padx=20, pady=(0, 10), sticky="nsew")
        self.scroll.grid_columnconfigure(0, weight=1)

        identity_fields = [
            ("NAME", labels["fields"]["name"], 45),
        ]
        if self.tab_type == "Plants":
            identity_fields.append(("SCIENTIFIC_NAME", labels["fields"]["scientific_name"], 45))
        self._build_card(self.scroll, labels["sections"]["identity"], identity_fields)

        quick_fields = [
            ("DESCRIPTION_HEADER", labels["fields"]["description_header"], 45),
        ]
        if self.tab_type == "Plants":
            quick_fields.extend([
                ("TOOLTIP", labels["fields"]["tooltip"], 45),
                ("PLANTFOOD", labels["fields"]["plantfood"], 65),
            ])
        self._build_card(self.scroll, labels["sections"]["quick"], quick_fields)

        if self.tab_type == "Zombies":
            desc_fields = [
                ("SPECIAL", labels["fields"]["special"], 120),
                ("FLAVOR", labels["fields"]["flavor"], 120),
            ]
        else:
            desc_fields = [
                ("USAGE", labels["fields"]["usage"], 120),
                ("DAMAGE", labels["fields"]["damage"], 80),
                ("SPECIAL", labels["fields"]["special"], 120),
                ("STRENGTH", labels["fields"]["strength"], 80),
                ("WEAKNESS", labels["fields"]["weakness"], 80),
                ("STARLEVEL", labels["fields"]["starlevel"], 80),
                ("FLAVOR", labels["fields"]["flavor"], 140),
            ]
        self._build_card(self.scroll, labels["sections"]["descriptions"], desc_fields)

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.grid(row=2, column=0, padx=20, pady=15, sticky="e")
        ctk.CTkButton(btn_frame, text="Create", command=self.submit_rich, width=140, height=35, fg_color="#2CC985", hover_color="#229A65", text_color="white").pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="Cancel", command=self.destroy, width=140, height=35, fg_color="#FF5555", hover_color="#AA3333", text_color="white").pack(side="left", padx=5)

    def _build_card(self, parent, title, fields):
        card = ctk.CTkFrame(parent, fg_color=("gray95", "gray18"), corner_radius=8, border_width=1, border_color=("gray80", "gray25"))
        card.pack(fill="x", pady=10, padx=20)
        ctk.CTkLabel(card, text=title.upper(), font=("Roboto", 11, "bold"), text_color="gray60").pack(anchor="w", padx=15, pady=(10, 5))
        for key, label, height in fields:
            self._add_rich_field(card, key, label, height)

    def _add_rich_field(self, parent, key, label, height):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.pack(fill="x", padx=15, pady=5)
        ctk.CTkLabel(frame, text=label, font=("Roboto", 11, "bold"), text_color="#3B8ED0").pack(anchor="w")
        textbox = ctk.CTkTextbox(frame, height=height, font=("Segoe UI", 13), border_width=0, fg_color=("white", "gray22"), wrap="word")
        textbox.pack(fill="x", pady=(2, 0))
        self.rich_textboxes[key] = textbox

    def _get_rich_text(self, key):
        widget = self.rich_textboxes.get(key)
        if not widget:
            return ""
        return widget.get("1.0", "end-1c").strip()

    def _build_rich_description(self):
        defaults = self._language_defaults()
        labels = self._rich_labels()
        if self.tab_type == "Zombies":
            tag_order = [("SPECIAL", "{SPECIAL}", labels["fields"]["special"]), ("FLAVOR", "{FLAVOR}", None)]
        else:
            tag_order = [
                ("USAGE", "{USAGE}", labels["fields"]["usage"]),
                ("DAMAGE", "{DAMAGE}", labels["fields"]["damage"]),
                ("SPECIAL", "{SPECIAL}", labels["fields"]["special"]),
                ("STRENGTH", "{STRENGTH}", labels["fields"]["strength"]),
                ("WEAKNESS", "{WEAKNESS}", labels["fields"]["weakness"]),
                ("STARLEVEL", "{STARLEVEL}", labels["fields"]["starlevel"]),
                ("FLAVOR", "{FLAVOR}", None),
            ]

        parts = []
        for key, tag, label in tag_order:
            content = self._get_rich_text(key)
            if not content:
                continue
            if tag == "{FLAVOR}":
                parts.append(f"\n\n{tag}{content}")
            else:
                parts.append(f"{{KEYWORD}}{label}: {tag}{content}")

        final_text = ""
        for index, part in enumerate(parts):
            if index == 0:
                final_text += part
            elif part.startswith("\n"):
                final_text += part
            else:
                final_text += "\n" + part
        return final_text.strip()

    def submit_rich(self):
        key = self.ent_key.get().strip().upper()
        if not key:
            messagebox.showwarning("Input Error", "Base ID cannot be empty!", parent=self)
            return

        defaults = self._language_defaults()

        if not messagebox.askyesno("Confirm Add", defaults["confirm_create"].format(entity=self._entity_label(), key=key), parent=self):
            return

        new_data = {}
        name_val = self._get_rich_text("NAME") or f"{key.title().replace('_', ' ')}"
        new_data[f"{key}_NAME"] = name_val
        new_data[f"{key}_DESCRIPTION_HEADER"] = self._get_rich_text("DESCRIPTION_HEADER") or defaults["about"].format(name=key.title())
        new_data[f"{key}_DESCRIPTION"] = self._build_rich_description()

        if self.tab_type == "Plants":
            new_data[f"{key}_SCIENTIFIC_NAME"] = self._get_rich_text("SCIENTIFIC_NAME")
            new_data[f"{key}_TOOLTIP"] = self._get_rich_text("TOOLTIP")
            new_data[f"{key}_PLANTFOOD"] = self._get_rich_text("PLANTFOOD")
        elif self.tab_type == "Zombies":
            pass

        self.on_add(new_data)
        self.destroy()

    def _language_defaults(self):
        spanish = str(self.language).lower().startswith("span") or str(self.locale).upper().startswith("ES")
        if spanish:
            return {
                "confirm_create": "¿Crear un nuevo {entity} usando el ID base '{key}'?",
                "about": "Acerca de {name}",
                "flavor": "{FLAVOR}Escribe el texto de sabor aquí.",
                "tooltip": "Pista corta.",
                "plantfood": "Efecto del alimento de planta.",
                "narrative_first": "{NPC_ENTER:crazydave}{SAY}¡Hola, vecino!",
                "narrative_more": "{SAY}...",
            }
        return {
            "confirm_create": "Create a new {entity} using base ID '{key}'?",
            "about": "About {name}",
            "flavor": "{FLAVOR}Enter flavor text here.",
            "tooltip": "Short tooltip.",
            "plantfood": "Plant food effect.",
            "narrative_first": "{NPC_ENTER:crazydave}{SAY}Hello neighbor!",
            "narrative_more": "{SAY}...",
        }

    def update_category_preview(self, event=None):
        key = self.ent_key.get()
        cat = categorize_key(key)
        self.lbl_cat.configure(text=f"Detected Category: {cat}")

    def submit(self):
        key = self.ent_key.get().strip().upper()
        if not key:
            messagebox.showwarning("Input Error", "ID/Key cannot be empty!", parent=self)
            return

        if not messagebox.askyesno("Confirm Add", f"Are you sure you want to add '{key}'?", parent=self):
            return

        new_data = {}

        if self.is_rich:
            base = key
            defaults = self._language_defaults()
            new_data[f"{base}_NAME"] = f"{base.title().replace('_', ' ')}"
            new_data[f"{base}_DESCRIPTION_HEADER"] = defaults["about"].format(name=base.title())
            new_data[f"{base}_DESCRIPTION"] = defaults["flavor"]
            new_data[f"{base}_TOOLTIP"] = defaults["tooltip"]
            if self.tab_type == "Plants":
                new_data[f"{base}_PLANTFOOD"] = defaults["plantfood"]

        elif self.is_narrative:
            defaults = self._language_defaults()
            try:
                count = int(self.ent_lines.get())
                if count < 1: raise ValueError
            except:
                count = 1
            
            base = key
            for i in range(1, count + 1):
                seq_key = f"{base}_{i}"
                if i == 1:
                    new_data[seq_key] = defaults["narrative_first"]
                else:
                    new_data[seq_key] = defaults["narrative_more"]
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
        maximize_toplevel(self)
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

        try:
            parsed = json.loads(raw_text)
            if isinstance(parsed, dict):
                new_data = {str(k): str(v) for k, v in parsed.items()}
            elif isinstance(parsed, list):
                if len(parsed) % 2 == 0:
                    for i in range(0, len(parsed), 2):
                        new_data[str(parsed[i])] = str(parsed[i+1])
            if new_data:
                if not messagebox.askyesno("Confirm Import", f"Found {len(new_data)} entries in JSON. Import them?", parent=self):
                    return
                self.on_import(new_data)
                self.destroy()
                return
        except Exception:
            pass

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
                if not messagebox.askyesno("Confirm Import", f"Found {len(new_data)} entries in TXT format. Import them?", parent=self):
                    return
                self.on_import(new_data)
                self.destroy()
                return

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

        messagebox.showwarning("Parse Error", "Could not detect a valid format.\n\nExpected:\n[KEY_NAME]\nValue\n\nOR\n\nA JSON object like {\"KEY\":\"VALUE\", ...}", parent=self)

class SavePreviewPopup(ctk.CTkToplevel):
    def __init__(self, parent, title, summary, preview_text, confirm_callback):
        super().__init__(parent)
        self.confirm_callback = confirm_callback
        self.title(title)
        self.geometry("1100x800")
        self.attributes("-topmost", True)
        self.transient(parent)
        maximize_toplevel(self)
        self._build_ui(summary, preview_text)
        self.grab_set()
        self.focus_force()

    def _build_ui(self, summary, preview_text):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, padx=20, pady=(15, 10), sticky="ew")
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(header, text="Save Preview", font=("Roboto", 18, "bold"), anchor="w").grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(header, text=summary, text_color="gray", anchor="w", justify="left", wraplength=1020).grid(row=1, column=0, sticky="w", pady=(5, 0))

        body = ctk.CTkFrame(self, fg_color=("gray95", "gray18"), corner_radius=10)
        body.grid(row=1, column=0, padx=20, pady=10, sticky="nsew")
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(0, weight=1)

        self.txt_preview = ctk.CTkTextbox(body, font=("Consolas", 12), wrap="none")
        self.txt_preview.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        self.txt_preview.insert("1.0", preview_text or "No differences detected.")
        self.txt_preview.configure(state="disabled")

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.grid(row=2, column=0, padx=20, pady=15, sticky="e")

        ctk.CTkButton(btn_frame, text="Cancel", command=self.destroy, width=140, height=35, fg_color="transparent", border_width=1).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="Save", command=self._confirm, width=140, height=35, fg_color="#2CC985", hover_color="#229A65", text_color="white").pack(side="left", padx=5)

    def _confirm(self):
        try:
            self.confirm_callback()
        finally:
            self.destroy()