import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
import customtkinter as ctk
from popups import EditPopup
from utils import categorize_key, get_base_name
import re
import json
import logging

class EditorTab(ctk.CTkFrame):
    def __init__(self, parent, tab_name, data_dict, update_callback, delete_callback, app_settings, full_key_order, file_info=None):
        super().__init__(parent, corner_radius=0, fg_color="transparent")
        self.tab_name = tab_name
        self.data_dict = data_dict
        self.full_data_reference = data_dict.copy()
        self.update_main_data = update_callback
        self.delete_main_data = delete_callback
        self.app_settings = app_settings
        self.full_key_order = full_key_order
        self.file_info = file_info or {}
        self.search_timer = None
        
        self.fuzzy_key_map = {}
        self.refresh_fuzzy_map()
        
        self.is_rich_mode = (self.tab_name in ["Plants", "Zombies", "Narratives"])
        
        self.current_rich_base = None
        self.current_rich_prefix = ""
        self.current_rich_raw_desc = "" 
        self.rich_entities = {} 
        self.active_widgets = {} 
        self.suggestions_visible = False

        self._create_ui()
        if not self.is_rich_mode:
            self._create_context_menu()

    def _is_spanish_language(self):
        language = str(self.file_info.get("language", "")).lower()
        locale = str(self.file_info.get("locale", "")).upper()
        return language.startswith("span") or locale.startswith("ES")

    def _rich_labels(self):
        if self._is_spanish_language():
            return {
                "sections": {
                    "identity": "Identidad",
                    "quick": "Información Rápida",
                    "descriptions": "Descripciones",
                    "extra": "Propiedades Extra",
                    "scene": "Escena",
                    "orphans": "Relacionados / Huérfanos",
                },
                "fields": {
                    "plant_name": "NOMBRE DEL {entity}",
                    "scientific_name": "Nombre Científico",
                    "description_header": "Encabezado de Descripción",
                    "tooltip": "Consejo",
                    "plant_food": "Efecto del Alimento de Planta",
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
                "extra": "Extra Properties",
                "scene": "Scene",
                "orphans": "Related / Orphans",
            },
            "fields": {
                "plant_name": "{entity} NAME",
                "scientific_name": "Scientific Name",
                "description_header": "Description Header",
                "tooltip": "Tooltip",
                "plant_food": "Plant Food Effect",
                "usage": "Usage",
                "damage": "Damage",
                "special": "Special",
                "strength": "Strength",
                "weakness": "Weakness",
                "starlevel": "Genetic Amplification",
                "flavor": "Flavor Text",
            }
        }

    def _rich_label(self, label_key):
        return self._rich_labels()["fields"].get(label_key, label_key)

    def _rich_section(self, section_key):
        return self._rich_labels()["sections"].get(section_key, section_key)

    def _entity_label(self, entity_type):
        if self._is_spanish_language():
            return "PLANTA" if entity_type == "PLANT" else "ZOMBI"
        return entity_type

    def refresh_fuzzy_map(self):
        self.fuzzy_key_map = {}
        for k in self.full_data_reference.keys():
            self.fuzzy_key_map[k.lower()] = k
            self.fuzzy_key_map[k.lower().replace("_", "")] = k
            self.fuzzy_key_map[k.lower().replace(" ", "")] = k 

    def _create_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.content_container = ctk.CTkFrame(self, fg_color="transparent")
        self.content_container.grid(row=0, column=0, sticky="nsew", padx=20, pady=10)
        self.content_container.grid_columnconfigure(0, weight=1)
        self.content_container.grid_rowconfigure(1, weight=1)

        if self.is_rich_mode:
            self._create_rich_ui()
        else:
            self._create_list_ui()

    def _create_list_ui(self):
        header_frame = ctk.CTkFrame(self.content_container, fg_color="transparent")
        header_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        
        self.entry_search = ctk.CTkEntry(header_frame, placeholder_text=f"Search {self.tab_name}...", height=35)
        self.entry_search.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.entry_search.bind("<KeyRelease>", self.on_search_key_release)
        
        if self.tab_name not in ["Narratives", "Misc"]:
            self.btn_replace = ctk.CTkButton(header_frame, text="Replace", width=80, height=32, 
                                            fg_color="#3B8ED0", hover_color="#36719F",
                                            text_color="white", font=ctk.CTkFont(weight="bold"),
                                            command=self.open_replace_dialog)
            self.btn_replace.pack(side="left", padx=(0, 10))

        self.tree_frame = ctk.CTkFrame(self.content_container, corner_radius=10)
        self.tree_frame.grid(row=1, column=0, sticky="nsew")
        
        self._setup_tree_style()
        columns = ("key", "value")
        self.tree = ttk.Treeview(self.tree_frame, columns=columns, show="headings", style="Custom.Treeview", selectmode="browse")
        self.tree.heading("key", text="Key")
        self.tree.heading("value", text="Value Preview")
        self.tree.column("key", width=300)
        self.tree.column("value", width=600)
        
        scrollbar = ttk.Scrollbar(self.tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        scrollbar.pack(side="right", fill="y", pady=5)
        
        self.tree.bind("<Double-1>", self.on_item_double_click)
        self.tree.bind("<Button-3>", self.show_context_menu)
        
        self.refresh_list()

    def _create_rich_ui(self):
        self.search_frame = ctk.CTkFrame(self.content_container, fg_color="transparent")
        self.search_frame.grid(row=0, column=0, sticky="ew", pady=(0, 5))
        
        ph_text = f"Search a {self.tab_name[:-1]} to edit..."
        if self.tab_name == "Narratives":
            ph_text = "Search a Scene ID (e.g. MODERN_1_INTRO)..."
        
        self.entry_search = ctk.CTkEntry(self.search_frame, placeholder_text=ph_text, height=40, font=("Segoe UI", 14))
        self.entry_search.pack(side="left", fill="x", expand=True)
        self.entry_search.bind("<KeyRelease>", self.on_search_key_release)
        
        self.btn_show_all = ctk.CTkButton(self.search_frame, text="▼", width=40, height=40, 
                                          fg_color="#3B8ED0", hover_color="#36719F", 
                                          text_color="white", font=ctk.CTkFont(weight="bold"),
                                          command=self.toggle_suggestions)
        self.btn_show_all.pack(side="left", padx=(5, 0))

        self.editor_frame = ctk.CTkFrame(self.content_container, fg_color="transparent")
        self.editor_frame.grid(row=1, column=0, sticky="nsew") 
        self.editor_frame.grid_columnconfigure(0, weight=1)
        self.editor_frame.grid_rowconfigure(0, weight=1)

        self.main_scroll = ctk.CTkScrollableFrame(self.editor_frame, fg_color=("gray90", "gray13"), corner_radius=10)
        self.main_scroll.grid(row=0, column=0, sticky="nsew")
        self.main_scroll.grid_columnconfigure(0, weight=1)

        if self.tab_name == "Plants": self._build_plant_schema(None)
        elif self.tab_name == "Zombies": self._build_zombie_schema(None)
        elif self.tab_name == "Narratives": self._build_narrative_schema(None)

        self.suggestion_frame = ctk.CTkFrame(self, fg_color="transparent", height=300)
        self.suggestion_scroll = ctk.CTkScrollableFrame(self.suggestion_frame, fg_color=("gray85", "gray16"), corner_radius=8)
        self.suggestion_scroll.pack(fill="both", expand=True)
        
        self.refresh_list() 

    def _config_tags(self, textbox):
        try:
            textbox._textbox.tag_config("variable", foreground="#FFA500") 
            textbox._textbox.tag_config("colorcode", foreground="#DA70D6")
            textbox.bind("<KeyRelease>", lambda e=None: self.apply_highlighting(textbox), add="+")
            self.apply_highlighting(textbox)
        except Exception:
            pass

    def apply_highlighting(self, textbox):
        try:
            tk_text = textbox._textbox
            tk_text.tag_remove("variable", "1.0", "end")
            tk_text.tag_remove("colorcode", "1.0", "end")
            text_content = textbox.get("1.0", "end-1c")
            for match in re.finditer(r"\{[^}]+\}", text_content):
                start = f"1.0 + {match.start()} chars"
                end = f"1.0 + {match.end()} chars"
                tk_text.tag_add("variable", start, end)
            for match in re.finditer(r"\^[0-9A-Fa-f]{6}\^", text_content):
                start = f"1.0 + {match.start()} chars"
                end = f"1.0 + {match.end()} chars"
                tk_text.tag_add("colorcode", start, end)
        except Exception:
            pass

    def _setup_tree_style(self):
        row_h = self.app_settings.get("row_height", 40)
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Custom.Treeview", background="#2b2b2b", foreground="#dddddd", fieldbackground="#2b2b2b", rowheight=row_h, font=("Segoe UI", 10), borderwidth=0)
        style.map('Custom.Treeview', background=[('selected', '#1f538d')])
        style.configure("Custom.Treeview.Heading", background="#3a3a3a", foreground="white", font=("Segoe UI", 10, "bold"), relief="flat")
        style.map("Custom.Treeview.Heading", background=[('active', '#4a4a4a')])

    def update_style(self, row_height):
        if not self.is_rich_mode:
            style = ttk.Style()
            style.configure("Custom.Treeview", rowheight=row_height)

    def on_item_double_click(self, event):
        if self.is_rich_mode: return
        selected_item = self.tree.selection()
        if not selected_item: return
        item_values = self.tree.item(selected_item, "values")
        key = item_values[0]
        full_value = self.full_data_reference.get(key, "")
        EditPopup(self, key, full_value, self.handle_save_single, None, self.app_settings.get("font_size", 14))

    def handle_save_single(self, key, val):
        self.full_data_reference[key] = val
        self.update_main_data(key, val)
        self.refresh_list()

    def open_replace_dialog(self):
        query = simpledialog.askstring("Replace", "Find:")
        if not query: return
        replacement = simpledialog.askstring("Replace", f"Replace '{query}' with:")
        if replacement is None: return
        
        if not messagebox.askyesno("Confirm Replace", f"Replace '{query}' with '{replacement}'?", parent=self):
            return

        count = 0
        for k, v in self.full_data_reference.items():
            if query in v:
                new_v = v.replace(query, replacement)
                self.full_data_reference[k] = new_v
                self.update_main_data(k, new_v)
                count += 1
        self.refresh_list()
        messagebox.showinfo("Replace", f"Replaced {count} occurrences.")

    def _get_smart_value(self, target_key):
        if target_key in self.full_data_reference:
            return target_key, self.full_data_reference[target_key]
        lower = target_key.lower()
        if lower in self.fuzzy_key_map:
            actual_key = self.fuzzy_key_map[lower]
            return actual_key, self.full_data_reference[actual_key]
        stripped = lower.replace("_", "").replace(" ", "")
        if stripped in self.fuzzy_key_map:
            actual_key = self.fuzzy_key_map[stripped]
            return actual_key, self.full_data_reference[actual_key]
        return target_key, ""

    def add_external_item(self, key, value):
        self.data_dict[key] = value
        self.full_data_reference[key] = value
        self.refresh_fuzzy_map()
        self.refresh_list()

    def show_specific_keys(self, key_list):
        if not key_list: return
        if self.is_rich_mode:
            unique_bases = set()
            for k in key_list:
                base = get_base_name(k)
                if base: unique_bases.add(base)
            if not unique_bases: return
            self.suggestion_frame.place(in_=self.content_container, relx=0, y=50, relwidth=1.0)
            self.suggestion_frame.lift() 
            self.suggestions_visible = True
            self.btn_show_all.configure(text="▲")
            for widget in self.suggestion_scroll.winfo_children(): widget.destroy()
            sorted_bases = sorted(list(unique_bases), key=lambda x: x.lower())
            for base in sorted_bases:
                btn = ctk.CTkButton(self.suggestion_scroll, text=base, anchor="w", 
                                    fg_color="transparent", text_color=("gray10", "gray90"), 
                                    hover_color=("gray75", "gray30"), height=30, font=("Segoe UI", 13),
                                    command=lambda b=base: self.load_rich_entity(b))
                btn.pack(fill="x", padx=2, pady=1)
            if len(unique_bases) == 1:
                self.load_rich_entity(list(unique_bases)[0])
            if len(unique_bases) < 5:
                self.entry_search.delete(0, 'end')
                self.entry_search.insert(0, "|".join(sorted_bases))
        else:
            filtered = {k: self.full_data_reference[k] for k in key_list if k in self.full_data_reference}
            self._refresh_tree_list(filtered)
            self.entry_search.delete(0, 'end')
            self.entry_search.insert(0, "(Imported Keys)")

    def refresh_list(self, data=None):
        if data is None: data = self.full_data_reference
        if self.is_rich_mode:
            self.rich_entities = {}
            for key in data.keys():
                base = get_base_name(key)
                if base and base not in self.rich_entities:
                    self.rich_entities[base] = True
        else:
            self._refresh_tree_list(data)

    def _refresh_tree_list(self, data):
        self.tree.delete(*self.tree.get_children())
        items = list(data.items())
        limit = 300 if len(data) > 300 else len(data)
        for key, val in items[:limit]:
            val_preview = val.replace('\n', ' ')[:80]
            self.tree.insert("", "end", values=(key, val_preview))

    def on_search_key_release(self, event=None):
        if self.search_timer: self.after_cancel(self.search_timer)
        self.search_timer = self.after(300, self._perform_filter)

    def toggle_suggestions(self):
        if self.suggestions_visible:
            self.suggestion_frame.place_forget()
            self.suggestions_visible = False
            self.btn_show_all.configure(text="▼")
        else:
            self.entry_search.delete(0, 'end')
            self._perform_filter(force_show_all=True)

    def _normalize_string(self, s):
        return s.lower().replace("_", "").replace(" ", "")

    def _perform_filter(self, force_show_all=False):
        raw_query = self.entry_search.get().strip()
        if "|" in raw_query:
            queries = [self._normalize_string(q) for q in raw_query.split("|") if q]
        else:
            queries = [self._normalize_string(raw_query)]
            
        if self.is_rich_mode:
            if not raw_query and not force_show_all:
                self.suggestion_frame.place_forget()
                self.suggestions_visible = False
                return

            self.suggestion_frame.place(in_=self.content_container, relx=0, y=50, relwidth=1.0)
            self.suggestion_frame.lift() 
            self.suggestions_visible = True
            self.btn_show_all.configure(text="▲")

            matches = []
            if force_show_all:
                matches = list(self.rich_entities.keys())
            else:
                for base in self.rich_entities.keys():
                    norm_base = self._normalize_string(base)
                    if any(q in norm_base for q in queries):
                        matches.append(base)
            
            matches.sort(key=lambda x: x.lower())
            if len(matches) > 100: matches = matches[:100]

            for widget in self.suggestion_scroll.winfo_children(): widget.destroy()
            
            if not matches:
                ctk.CTkLabel(self.suggestion_scroll, text="No matches.", text_color="gray").pack(pady=10)
                return

            for base in matches:
                btn = ctk.CTkButton(self.suggestion_scroll, text=base, anchor="w", 
                                    fg_color="transparent", text_color=("gray10", "gray90"), 
                                    hover_color=("gray75", "gray30"), height=30, font=("Segoe UI", 13),
                                    command=lambda b=base: self.load_rich_entity(b))
                btn.pack(fill="x", padx=2, pady=1)
        else:
            if not raw_query:
                self.refresh_list(self.full_data_reference)
                return
            
            filtered = {}
            for k, v in self.full_data_reference.items():
                norm_key = self._normalize_string(k)
                if any(q in norm_key for q in queries) or any(q in v.lower() for q in queries):
                    filtered[k] = v
            self._refresh_tree_list(filtered)

    def load_rich_entity(self, base_name):
        self.current_rich_base = base_name
        self.suggestion_frame.place_forget()
        self.suggestions_visible = False
        self.btn_show_all.configure(text="▼")
        
        self.entry_search.delete(0, 'end')
        self.entry_search.insert(0, base_name)

        self._migrate_legacy_data(base_name)

        for widget in self.main_scroll.winfo_children(): widget.destroy()
        self.active_widgets = {} 

        if self.tab_name == "Plants": self._build_plant_schema(base_name)
        elif self.tab_name == "Zombies": self._build_zombie_schema(base_name)
        elif self.tab_name == "Narratives": self._build_narrative_schema(base_name)

    def _migrate_legacy_data(self, base_name):
        if self.tab_name == "Narratives": return

        desc_key = base_name + "_DESCRIPTION"
        actual_desc_key, raw_desc = self._get_smart_value(desc_key)
        self.current_rich_raw_desc = raw_desc if raw_desc else ""
        self.current_rich_prefix = self._extract_desc_prefix(self.current_rich_raw_desc)

        if not raw_desc: return

        migrations = [
            (r"(?:Scientific name:\s*)?\{SCIENTIFIC_NAME\}(.*?)(?=\{|\n|$)", "_SCIENTIFIC_NAME"),
            (r"\{PLANTFOOD_EFFECT\}(.*?)(?=\{|\n|$)", "_PLANTFOOD"),
        ]

        for pattern, suffix in migrations:
            match = re.search(pattern, raw_desc, re.DOTALL | re.IGNORECASE)
            if match:
                extracted = match.group(1).strip()
                target_key = base_name + suffix
                if extracted and target_key not in self.full_data_reference:
                    self.full_data_reference[target_key] = extracted
                    self.update_main_data(target_key, extracted)

    def _create_card(self, title):
        card = ctk.CTkFrame(self.main_scroll, fg_color=("gray95", "gray18"), corner_radius=8, border_width=1, border_color=("gray80", "gray25"))
        card.pack(fill="x", pady=10, padx=20)
        if title:
            ctk.CTkLabel(card, text=title.upper(), font=("Roboto", 11, "bold"), text_color="gray60").pack(anchor="w", padx=15, pady=(10, 5))
        return card

    def _parse_full_desc(self, raw_desc):
        all_tags = [
            "{FLAVOR}", "{USAGE}", "{SPECIAL}", 
            "{DAMAGE}", "{STRENGTH}", "{WEAKNESS}", "{STARLEVEL}", "{STAT}", 
            "{KEYWORD}" 
        ]
        pattern = "(" + "|".join(map(re.escape, all_tags)) + ")"
        parts = re.split(pattern, raw_desc)
        content_map = {}
        curr_tag = "_ORPHAN" 
        for part in parts:
            if not part: continue
            if part in all_tags: 
                curr_tag = part
            else:
                if curr_tag not in content_map: content_map[curr_tag] = []
                content_map[curr_tag].append(part)
        return {k: "".join(v) for k, v in content_map.items()}

    def _extract_desc_prefix(self, raw_desc):
        if not raw_desc:
            return ""

        first_tag_match = re.search(r"\{[A-Z]+\}", raw_desc)
        if first_tag_match:
            return raw_desc[:first_tag_match.start()]
        return raw_desc

    def _parse_narrative(self, raw_text):
        match = re.match(r"^(\{[^}]+\})+", raw_text)
        if match:
            tags = match.group(0)
            text = raw_text[len(tags):]
            return tags, text
        return "", raw_text

    def _build_narrative_schema(self, base_name):
        if not base_name: return

        scene_keys = []
        orphan_keys = []
        
        for k in self.full_data_reference.keys():
            if get_base_name(k) == base_name:
                if re.search(r"_(\d+)$", k):
                    scene_keys.append(k)
                else:
                    orphan_keys.append(k)
        
        def sort_key(k):
            m = re.search(r"_(\d+)$", k)
            return int(m.group(1)) if m else 0
        
        scene_keys.sort(key=sort_key)
        orphan_keys.sort() 

        card = self._create_card(f"{self._rich_section('scene')}: {base_name}")

        for key in scene_keys:
            val = self.full_data_reference[key]
            tags, text = self._parse_narrative(val)
            self._render_narrative_row(card, key, tags, text)
            
        if orphan_keys:
            orphan_card = self._create_card(self._rich_section("orphans"))
            for key in orphan_keys:
                val = self.full_data_reference[key]
                tags, text = self._parse_narrative(val)
                self._render_narrative_row(orphan_card, key, tags, text)

    def _render_narrative_row(self, parent, key, tags, text):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=10, pady=5)
        
        top = ctk.CTkFrame(row, fg_color="transparent")
        top.pack(fill="x")
        
        ctk.CTkLabel(top, text=key, font=("Consolas", 10), text_color="gray").pack(side="left")
        
        tag_entry = ctk.CTkEntry(top, width=300, font=("Consolas", 11))
        tag_entry.pack(side="right", padx=5)
        tag_entry.insert(0, tags)
        
        def update_tags(choice):
            tag_entry.insert("end", choice)
            save_change()

        actor_menu = ctk.CTkOptionMenu(top, width=100, values=["Actor...", "Dave", "Penny", "Zomboss"], 
                                       command=lambda c: update_tags("{NPC_ENTER:crazydave}" if c=="Dave" else "{NPC_ENTER:penny}" if c=="Penny" else "{NPC_ENTER:zomboss}"))
        actor_menu.pack(side="right", padx=2)

        emote_menu = ctk.CTkOptionMenu(top, width=100, values=["Emote...", "SAY", "SHOUT", "TIRED", "PLAYFUL"],
                                       command=lambda c: update_tags(f"{{{c}}}"))
        emote_menu.pack(side="right", padx=2)

        tb = ctk.CTkTextbox(row, height=50, font=("Segoe UI", 13), border_width=0, fg_color=("white", "gray22"))
        tb.pack(fill="x", pady=(2,0))
        tb.insert("1.0", text)
        self._config_tags(tb)

        def save_change(e=None):
            new_tags = tag_entry.get()
            new_text = tb.get("1.0", "end-1c")
            full_val = f"{new_tags}{new_text}"
            self.full_data_reference[key] = full_val
            self.update_main_data(key, full_val)
            self._config_tags(tb)

        tag_entry.bind("<KeyRelease>", save_change)
        tb.bind("<KeyRelease>", save_change)

    def _build_plant_schema(self, base_name):
        self._build_standard_entity_schema(base_name, "PLANT")

    def _build_zombie_schema(self, base_name):
        self._build_standard_entity_schema(base_name, "ZOMBIE")

    def _build_standard_entity_schema(self, base_name, entity_type):
        labels = self._rich_labels()
        id_card = self._create_card(labels["sections"]["identity"])
        
        if base_name:
            name_key, name_val = self._get_smart_value(base_name + "_Name")
            if not name_val: name_key, name_val = self._get_smart_value(base_name + "_NAME")
            if not name_val: name_key, name_val = self._get_smart_value(base_name)

            sci_key, sci_val = self._get_smart_value(base_name + "_SCIENTIFIC_NAME")
            head_key, head_val = self._get_smart_value(base_name + "_DESCRIPTION_HEADER")
            tool_key, tool_val = self._get_smart_value(base_name + "_TOOLTIP")
            pf_key, pf_val = self._get_smart_value(base_name + "_PLANTFOOD")
            desc_key = base_name + "_DESCRIPTION"
            actual_desc_key, raw_desc = self._get_smart_value(desc_key)
            
            used_keys = [name_key, sci_key, head_key, tool_key, pf_key, actual_desc_key]
            extra_keys = []
            for k in self.full_data_reference.keys():
                if k.startswith(base_name) and k not in used_keys:
                    extra_keys.append(k)
            extra_keys.sort()
        else:
            name_key, name_val = "", ""
            sci_key, sci_val = "", ""
            head_key, head_val = "", ""
            tool_key, tool_val = "", ""
            pf_key, pf_val = "", ""
            actual_desc_key, raw_desc = "", ""
            extra_keys = []

        self._add_field(id_card, labels["fields"]["plant_name"].format(entity=self._entity_label(entity_type)), name_val, name_key, height=30, font_size=16, is_bold=True)
        if entity_type == "PLANT":
            self._add_field(id_card, labels["fields"]["scientific_name"], sci_val, sci_key, height=28)
        
        info_card = self._create_card(labels["sections"]["quick"])
        self._add_field(info_card, labels["fields"]["description_header"], head_val, head_key, height=45)
        
        if entity_type == "PLANT":
            self._add_field(info_card, labels["fields"]["tooltip"], tool_val, tool_key, height=30)
            self._add_field(info_card, labels["fields"]["plant_food"], pf_val, pf_key, height=60)

        desc_card = self._create_card(labels["sections"]["descriptions"])
        parsed_data = self._parse_full_desc(raw_desc)
        self.current_rich_prefix = self._extract_desc_prefix(raw_desc)
        
        if entity_type == "ZOMBIE":
            field_order = [
                (labels["fields"]["special"], "{SPECIAL}", True, parsed_data.get("{SPECIAL}", "")),
                (labels["fields"]["flavor"], "{FLAVOR}", False, parsed_data.get("{FLAVOR}", ""))
            ]
        else:
            field_order = [
                (labels["fields"]["usage"], "{USAGE}", True, parsed_data.get("{USAGE}", "")),
                (labels["fields"]["damage"], "{DAMAGE}", False, parsed_data.get("{DAMAGE}", "")),
                (labels["fields"]["special"], "{SPECIAL}", True, parsed_data.get("{SPECIAL}", "")),
                (labels["fields"]["strength"], "{STRENGTH}", False, parsed_data.get("{STRENGTH}", "")),
                (labels["fields"]["weakness"], "{WEAKNESS}", False, parsed_data.get("{WEAKNESS}", "")),
                (labels["fields"]["starlevel"], "{STARLEVEL}", False, parsed_data.get("{STARLEVEL}", "")),
                (labels["fields"]["flavor"], "{FLAVOR}", False, parsed_data.get("{FLAVOR}", ""))
            ]

        for label, tag, is_multi, val in field_order:
            val = val.strip()
            self._render_field_row(desc_card, label, tag, is_multi, val, actual_desc_key)

        if extra_keys:
            extra_card = self._create_card(labels["sections"]["extra"])
            for k in extra_keys:
                val = self.full_data_reference[k]
                label = k.replace(base_name, "").strip("_").title()
                if not label: label = k
                self._add_field(extra_card, label, val, k, height=30)

    def _render_field_row(self, parent, label, tag, is_multi, val, desc_key):
        field_frame = ctk.CTkFrame(parent, fg_color="transparent")
        field_frame.pack(fill="x", padx=15, pady=5)
        
        head = ctk.CTkFrame(field_frame, fg_color="transparent")
        head.pack(fill="x")
        ctk.CTkLabel(head, text=label, font=("Roboto", 11, "bold"), text_color="#3B8ED0").pack(side="left")
        
        if is_multi:
            multi_container = ctk.CTkFrame(field_frame, fg_color="transparent")
            multi_container.pack(fill="x")
            self.active_widgets[tag] = []
            self._add_multi_line_row(multi_container, tag, desc_key, val)
            ctk.CTkButton(multi_container, text="+ Paragraph", width=100, height=24, 
                          fg_color="transparent", border_width=1, border_color="gray50", 
                          text_color="white",  
                          hover_color=("gray70", "gray30"),
                          command=lambda c=multi_container, t=tag, k=desc_key: self._add_multi_line_row(c, t, k, "")).pack(side="bottom", anchor="w", pady=5)
        else:
            h = 100 if "Flavor" in label else 40
            tb = ctk.CTkTextbox(field_frame, height=h, font=("Segoe UI", 13), border_width=0, fg_color=("white", "gray22"))
            tb.pack(fill="x", pady=(2,0))
            tb.insert("1.0", val)
            self._config_tags(tb)
            self.active_widgets[tag] = tb 
            tb.bind("<KeyRelease>", lambda e=None, dk=desc_key: self._reconstruct_desc_generic(dk))

    def _add_field(self, parent, label, value, key_ref, height, font_size=13, is_bold=False):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.pack(fill="x", padx=15, pady=5)
        
        head = ctk.CTkFrame(frame, fg_color="transparent")
        head.pack(fill="x")
        ctk.CTkLabel(head, text=label, font=("Roboto", 11, "bold"), text_color="#3B8ED0").pack(side="left")
        if key_ref:
            ctk.CTkButton(head, text="📋", width=25, height=20, fg_color="transparent", text_color="gray",
                          command=lambda: self.clipboard_append(value)).pack(side="right")
        
        tb = ctk.CTkTextbox(frame, height=height, font=("Segoe UI", font_size, "bold" if is_bold else "normal"), border_width=0, fg_color=("white", "gray22"))
        tb.pack(fill="x", pady=(2, 0))
        tb.insert("1.0", value)
        self._config_tags(tb)
        tb.bind("<KeyRelease>", lambda e=None, k=key_ref, w=tb: self._on_simple_field_change(k, w))

    def _add_multi_line_row(self, container, tag, desc_key, value):
        row = ctk.CTkFrame(container, fg_color="transparent")
        row.pack(fill="x", pady=2)
        tb = ctk.CTkTextbox(row, height=45, font=("Segoe UI", 13), border_width=0, fg_color=("white", "gray24"))
        tb.pack(side="left", fill="x", expand=True)
        tb.insert("1.0", value)
        self._config_tags(tb)
        
        if tag not in self.active_widgets or not isinstance(self.active_widgets[tag], list): 
            self.active_widgets[tag] = []
            
        widget_tuple = (tb, row)
        self.active_widgets[tag].append(widget_tuple)
        
        ctk.CTkButton(row, text="×", width=30, height=30, fg_color="transparent", text_color="#FF5555", hover_color=("mistyrose", "gray25"),
                      command=lambda: self._remove_multi_line_row(tag, widget_tuple, desc_key)).pack(side="right", padx=5)
        
        tb.bind("<KeyRelease>", lambda e=None, dk=desc_key: self._reconstruct_desc_generic(dk))

    def _remove_multi_line_row(self, tag, widget_tuple, desc_key):
        widget_tuple[1].destroy()
        self.active_widgets[tag].remove(widget_tuple)
        self._reconstruct_desc_generic(desc_key)

    def _reconstruct_desc_generic(self, desc_key):
        if not desc_key: return

        final_parts = []
        prefix = self.current_rich_prefix or self._extract_desc_prefix(self.current_rich_raw_desc)
        if prefix.strip():
            final_parts.append(prefix.rstrip())

        tag_order = ["{USAGE}", "{DAMAGE}", "{SPECIAL}", "{STRENGTH}", "{WEAKNESS}", "{STARLEVEL}", "{STAT}", "{FLAVOR}"]
        
        tag_labels = {
            "{USAGE}": self._rich_label("usage"),
            "{DAMAGE}": self._rich_label("damage"), 
            "{SPECIAL}": self._rich_label("special"),
            "{STRENGTH}": self._rich_label("strength"),
            "{WEAKNESS}": self._rich_label("weakness"),
            "{STARLEVEL}": self._rich_label("starlevel"),
            "{STAT}": "Stat" if not self._is_spanish_language() else "Estadística"
        }

        for tag in tag_order:
            if tag in self.active_widgets:
                widgets = self.active_widgets[tag]
                content = ""
                if isinstance(widgets, list):
                    for tb, _ in widgets:
                        val = tb.get("1.0", "end-1c").strip()
                        if val: content += ("\n" if content else "") + val
                else:
                    content = widgets.get("1.0", "end-1c").strip()

                if content:
                    if content.startswith(tag):
                        content = content[len(tag):].strip()

                    if tag == "{FLAVOR}":
                        final_parts.append(f"\n\n{tag}{content}")
                    else:
                        label = tag_labels.get(tag, "Info")
                        block = f"{{KEYWORD}}{label}: {tag}{content}"
                        final_parts.append(block)
                
        final_string = ""
        for i, part in enumerate(final_parts):
            if i == 0:
                final_string += part
            else:
                if part.startswith("\n"):
                    final_string += part
                else:
                    final_string += "\n" + part
        
        actual_key, _ = self._get_smart_value(desc_key)
        self.current_rich_raw_desc = final_string.strip()
        
        self.full_data_reference[actual_key] = final_string.strip()
        self.update_main_data(actual_key, final_string.strip())

    def _create_context_menu(self):
        self.context_menu = tk.Menu(self, tearoff=0)
        self.context_menu.add_command(label="Copy Key", command=self.copy_key)
        self.context_menu.add_command(label="Copy Value", command=self.copy_value)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Delete Entry", command=self.delete_entry)

    def show_context_menu(self, event):
        item = self.tree.identify_row(event.y)
        if item:
            self.tree.selection_set(item)
            self.context_menu.post(event.x_root, event.y_root)

    def copy_key(self):
        selected = self.tree.selection()
        if selected:
            val = self.tree.item(selected[0], "values")[0]
            self.clipboard_clear()
            self.clipboard_append(val)

    def copy_value(self):
        selected = self.tree.selection()
        if selected:
            key = self.tree.item(selected[0], "values")[0]
            full_val = self.full_data_reference.get(key, "")
            self.clipboard_clear()
            self.clipboard_append(full_val)

    def delete_entry(self):
        if self.is_rich_mode:
            if not self.current_rich_base: return
            if messagebox.askyesno("Confirm Deletion", f"Delete all data for {self.current_rich_base}?"):
                to_delete = [k for k in self.full_data_reference.keys() if get_base_name(k) == self.current_rich_base]
                for k in to_delete:
                    if k in self.full_data_reference: del self.full_data_reference[k]
                    self.delete_main_data(k)
                self.refresh_list()
                self.entry_search.delete(0, 'end')
                if self.tab_name == "Plants": self._build_plant_schema(None)
                elif self.tab_name == "Zombies": self._build_zombie_schema(None)
                elif self.tab_name == "Narratives": self._build_narrative_schema(None)

        else:
            selected = self.tree.selection()
            if not selected: return
            key = self.tree.item(selected[0], "values")[0]
            if messagebox.askyesno("Confirm Deletion", f"Permanently delete:\n'{key}'?"):
                if key in self.full_data_reference: del self.full_data_reference[key]
                self.tree.delete(selected[0])
                self.delete_main_data(key)

    def _on_simple_field_change(self, key, widget):
        if not key: return 
        val = widget.get("1.0", "end-1c").strip()
        if not val:
            self.full_data_reference[key] = "" 
            self.update_main_data(key, "")
        else:
            self.full_data_reference[key] = val
            self.update_main_data(key, val)