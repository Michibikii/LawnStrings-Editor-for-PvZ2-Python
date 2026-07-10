import sys
import traceback
import tkinter as tk
from tkinter import filedialog, messagebox
import os
from pathlib import Path
import datetime
import logging
import threading
import time
import difflib
import customtkinter as ctk
import json

from manager import FileManager
from tabs import EditorTab
from utils import categorize_key
from settings import SettingsDialog
from popups import AddStringPopup, ImportNarrativePopup, SavePreviewPopup

logging.basicConfig(
    filename="ProgramLoc.txt", 
    level=logging.INFO, 
    format="%(asctime)s - %(levelname)s - %(message)s", 
    filemode="w"
)

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("green") 

try:
    from ctypes import windll
    windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass

class LoadingPopup(ctk.CTkToplevel):
    def __init__(self, parent, filename):
        super().__init__(parent)
        self.title("")
        self.resizable(False, False)
        self.attributes("-topmost", True)
        self.protocol("WM_DELETE_WINDOW", lambda: None)
        self.after(0, self._maximize_window)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.pack(expand=True)
        self.lbl_header = ctk.CTkLabel(self.content, text=f"Loading {filename}...", font=("Roboto", 14, "bold"), wraplength=650)
        self.lbl_header.pack(pady=(20, 5))
        self.progress = ctk.CTkProgressBar(self.content, width=320, mode="indeterminate")
        self.progress.pack(pady=10)
        self.progress.start()
        self.lbl_status = ctk.CTkLabel(self.content, text="Initializing...", font=("Roboto", 12), text_color="gray")
        self.lbl_status.pack(pady=(0, 20))
        self.transient(parent)
        self.grab_set() 

    def _maximize_window(self):
        if os.name == "nt":
            try:
                self.state("zoomed")
            except Exception:
                self.attributes("-fullscreen", True)
        else:
            self.attributes("-zoomed", True)

    def update_status(self, text):
        self.lbl_status.configure(text=text)
        self.update_idletasks()

class LawnStringEditorApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("LawnEditor Pro")
        self.geometry("1200x800")
        self.file_manager = FileManager()
        self.all_data_map = {}
        self.keys_order = []
        self.current_filepath = None 
        self.current_file_info = {}
        self.loaded_raw_data = []
        self.unsaved_changes = False
        self.loading_overlay = None
        self.settings_window = None
        self.add_popup_window = None
        self.import_popup_window = None
        self.tabs_instances = {}
        self.app_settings = {
            "font_size": 14, 
            "row_height": 40, 
            "ui_scale": "100%", 
            "auto_backup": True, 
            "theme_color": "green", 
            "json_pretty": True
        }
        self.enc_map = {
            "UTF-8": "utf-8", 
            "UTF-16 LE": "utf-16", 
            "CP1252": "cp1252", 
            "Latin-1": "latin-1", 
            "ASCII": "ascii"
        }
        self.enc_map_rev = {v: k for k, v in self.enc_map.items()}
        self.encodings_display = list(self.enc_map.keys())
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._setup_sidebar()
        self._setup_main_area()
        
        self.after(200, self._maximize_window)
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

    def _maximize_window(self):
        if os.name == 'nt':
            try:
                self.state("zoomed")
            except:
                self.attributes("-fullscreen", True)
        else:
            self.attributes("-zoomed", True)

    def _setup_sidebar(self):
        self.sidebar = ctk.CTkFrame(self, width=300, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(14, weight=1) 
        
        BTN_HEIGHT = 40
        PAD_Y = 8
        FONT_BOLD = ctk.CTkFont(weight="bold")

        ctk.CTkLabel(self.sidebar, text="LawnEditor", font=ctk.CTkFont(size=26, weight="bold")).grid(row=0, column=0, padx=20, pady=(30, 20))
        
        self.btn_open = ctk.CTkButton(
            self.sidebar, text="OPEN FILE", command=self.open_file, height=BTN_HEIGHT,
            fg_color="#3B8ED0", hover_color="#36719F", text_color="white", font=FONT_BOLD
        )
        self.btn_open.grid(row=1, column=0, padx=20, pady=PAD_Y)

        self.btn_save = ctk.CTkButton(
            self.sidebar, text="SAVE", command=self.save_current_file, height=BTN_HEIGHT, 
            state="disabled", font=FONT_BOLD, text_color="white"
        )
        self.btn_save.grid(row=2, column=0, padx=20, pady=PAD_Y)

        self.btn_save_as = ctk.CTkButton(
            self.sidebar, text="SAVE AS", command=self.save_as_file, height=BTN_HEIGHT, 
            state="disabled", font=FONT_BOLD, text_color="white"
        )
        self.btn_save_as.grid(row=3, column=0, padx=20, pady=PAD_Y)

        self.btn_json = ctk.CTkButton(
            self.sidebar, text="CONVERT TO JSON AND SAVE", command=self.convert_and_save_json, 
            height=BTN_HEIGHT, state="disabled", font=ctk.CTkFont(size=12, weight="bold"), text_color="white"
        )
        self.btn_json.grid(row=4, column=0, padx=20, pady=PAD_Y)
        self.btn_json.grid_remove() 

        self.lbl_editing = ctk.CTkLabel(self.sidebar, text="EDITING", text_color="gray", font=ctk.CTkFont(size=12, weight="bold"))
        self.lbl_editing.grid(row=5, column=0, padx=20, pady=(20,0), sticky="w")
        
        self.btn_add = ctk.CTkButton(
            self.sidebar, text="Add String", command=self.open_add_string_popup, 
            height=BTN_HEIGHT, state="disabled", text_color="white", font=FONT_BOLD
        )
        self.btn_add.grid(row=6, column=0, padx=20, pady=PAD_Y)
        
        self.btn_import_narrative = ctk.CTkButton(
            self.sidebar, text="Import Narrative Block/s", command=self.open_import_narrative_popup, 
            state="disabled", height=BTN_HEIGHT, fg_color="#5F9EA0", hover_color="#4F8E90", 
            text_color="white", font=FONT_BOLD
        )
        self.btn_import_narrative.grid(row=7, column=0, padx=20, pady=PAD_Y)

        self.btn_delete = ctk.CTkButton(
            self.sidebar, text="Delete Selected", command=self.trigger_delete_on_tab, 
            height=BTN_HEIGHT, fg_color="#FF5555", hover_color="#AA3333", 
            state="disabled", text_color="white", font=FONT_BOLD
        )
        self.btn_delete.grid(row=8, column=0, padx=20, pady=PAD_Y)
        
        self.lbl_editing.grid_remove()
        self.btn_add.grid_remove()
        self.btn_import_narrative.grid_remove()
        self.btn_delete.grid_remove()
        
        ctk.CTkLabel(self.sidebar, text="SETTINGS", text_color="gray", font=ctk.CTkFont(size=12, weight="bold")).grid(row=9, column=0, padx=20, pady=(20,0), sticky="w")
        
        ctk.CTkLabel(self.sidebar, text="Encoding:", anchor="w").grid(row=10, column=0, padx=20, pady=(5, 0), sticky="w")
        self.opt_encoding = ctk.CTkOptionMenu(self.sidebar, values=self.encodings_display, height=30)
        self.opt_encoding.grid(row=11, column=0, padx=20, pady=(0, 10))
        self.opt_encoding.set("") 
        self.opt_encoding.configure(state="disabled") 
        
        ctk.CTkButton(self.sidebar, text="Preferences...", height=BTN_HEIGHT, command=self.open_settings, fg_color="#555555", hover_color="#444444", text_color="white", font=FONT_BOLD).grid(row=12, column=0, padx=20, pady=20)

    def _setup_main_area(self):
        self.main_frame = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.main_frame.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        
        self.start_screen = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.start_screen.pack(fill="both", expand=True)
        ctk.CTkLabel(self.start_screen, text="No File Loaded", font=ctk.CTkFont(size=32, weight="bold"), text_color="gray").pack(expand=True, pady=(0, 10))
        ctk.CTkLabel(self.start_screen, text="Open a .json or .txt file to start editing.", font=ctk.CTkFont(size=18), text_color="gray").pack(expand=True, pady=(0, 200))

        self.tabview = ctk.CTkTabview(self.main_frame, width=800, command=self.on_tab_change, corner_radius=10)
        self.tabview._segmented_button.configure(font=ctk.CTkFont(size=14, weight="bold"), height=40)

        self.lbl_status = ctk.CTkLabel(
            self.main_frame, text="Ready.", anchor="w", text_color="white",
            fg_color="#2B2B2B", corner_radius=8, height=30
        )
        self.lbl_status.pack(side="bottom", fill="x", pady=5)
        self.lbl_status.configure(text="   Ready.") 

    def on_closing(self):
        if self.unsaved_changes:
            if messagebox.askyesno("Exit", "You have unsaved changes. Exit anyway?"):
                self.destroy()
        else:
            self.destroy()

    def on_tab_change(self):
        current_tab = self.tabview.get()
        if not current_tab: return
        
        color_map = {
            "Plants": ("#2CC985", "#229A65"),      
            "Zombies": ("#BE93D4", "#9b59b6"),     
            "Narratives": ("#1E90FF", "#187bcd"),  
            "Misc": ("#D2B48C", "#A0522D")         
        }
        
        btn_color, hover_color = color_map.get(current_tab, ("#3B8ED0", "#36719F"))
        
        self.btn_add.configure(fg_color=btn_color, hover_color=hover_color)
        self.btn_import_narrative.grid_remove() 
        
        if current_tab == "Plants": self.btn_add.configure(text="Add New Plant")
        elif current_tab == "Zombies": self.btn_add.configure(text="Add New Zombie")
        elif current_tab == "Narratives": 
            self.btn_add.configure(text="Add Narrative")
            self.btn_import_narrative.grid()
            self.btn_import_narrative.configure(state="normal")
        else: 
            self.btn_add.configure(text="Add String")
            
        self.tabview._segmented_button.configure(selected_color=btn_color, selected_hover_color=hover_color)

    def trigger_delete_on_tab(self):
        current_tab = self.tabview.get()
        if current_tab and current_tab in self.tabs_instances:
            self.tabs_instances[current_tab].delete_entry()

    def open_settings(self):
        if self.settings_window is None or not self.settings_window.winfo_exists():
            callbacks = {
                "appearance": lambda m: ctk.set_appearance_mode(m), 
                "color": lambda c: None, 
                "scale": self.change_ui_scale, 
                "row_height": self.update_row_height
            }
            self.settings_window = SettingsDialog(self, self.app_settings, callbacks)
        else:
            self.settings_window.focus()

    def change_ui_scale(self, new_scale: str):
        self.app_settings["ui_scale"] = new_scale
        scale_float = int(new_scale.replace("%", "")) / 100
        ctk.set_widget_scaling(scale_float)

    def update_row_height(self, value):
        self.app_settings["row_height"] = int(value)
        for tab in self.tabs_instances.values():
            tab.update_style(int(value))

    def set_unsaved_indicator(self, changed):
        self.unsaved_changes = changed
        if self.current_filepath:
            fname = Path(self.current_filepath).name
            title = f"LawnEditor Pro - {fname}"
            if changed: title += " *"
            self.title(title)

    def open_file(self):
        if self.unsaved_changes:
            if not messagebox.askyesno("Unsaved Changes", "You have unsaved changes. Are you sure you want to open a new file?", parent=self):
                return
        
        file_path = filedialog.askopenfilename(filetypes=[("LawnStrings", "*.json *.txt"), ("All Files", "*.*")])
        if not file_path: return
        self.load_file_internal(file_path)

    def load_file_internal(self, file_path):
        logging.info(f"Opening file: {file_path}")
        
        if self.loading_overlay: 
            self.loading_overlay.destroy()
        self.loading_overlay = LoadingPopup(self, Path(file_path).name)
        self.update() 

        thread = threading.Thread(target=self._worker_load_file, args=(file_path,), daemon=True)
        thread.start()

    def _worker_load_file(self, file_path):
        try:
            raw_data, used_encoding = self.file_manager.load_file(file_path, encoding=None)
            if self.loading_overlay:
                self.after(0, lambda: self.loading_overlay.update_status("Analyzing File Structure..."))
            
            tabs_data = {"Plants": {}, "Zombies": {}, "Narratives": {}, "Misc": {}}
            keys_order = []
            
            for key, val in raw_data:
                keys_order.append(key)
                category = categorize_key(key)
                tabs_data[category][key] = val
            
            result = {
                "success": True,
                "raw_data": raw_data,
                "tabs_data": tabs_data,
                "keys_order": keys_order,
                "encoding": used_encoding,
                "path": file_path,
                "file_info": self.file_manager.file_info
            }
            self.after(0, lambda: self._on_file_loaded(result))
            
        except Exception as e:
            self.after(0, lambda: self._on_load_error(str(e)))

    def _on_load_error(self, error_msg):
        if self.loading_overlay: self.loading_overlay.destroy()
        logging.error(f"Load error: {error_msg}")
        messagebox.showerror("Error", f"Failed to load file:\n{error_msg}")
        self.lbl_status.configure(text="   Error loading file.")

    def _on_file_loaded(self, result):
        self.current_filepath = result["path"]
        self.current_file_info = result.get("file_info", {})
        self.loaded_raw_data = list(result.get("raw_data", []))
        self.keys_order = result["keys_order"]
        self.all_data_map = {k: v for k, v in result["raw_data"]}
        self._refresh_language_metadata()
        
        self.set_unsaved_indicator(False)
        
        display_name = self.enc_map_rev.get(result["encoding"], "UTF-8")
        self.opt_encoding.set(display_name)
        self.opt_encoding.configure(state="normal")
        
        self.start_screen.pack_forget()
        self.tabview.pack(fill="both", expand=True)
        self.btn_save.configure(state="normal")
        self.btn_save_as.configure(state="normal")
        
        if self.current_file_info.get("format") == "TXT":
            self.btn_json.grid()
            self.btn_json.configure(state="normal")
        else:
            self.btn_json.grid_remove()
        
        self.lbl_editing.grid()
        self.btn_add.grid()
        self.btn_delete.grid()
        self.btn_add.configure(state="normal")
        self.btn_delete.configure(state="normal")

        for name in ["Plants", "Zombies", "Narratives", "Misc"]:
            try: self.tabview.delete(name)
            except: pass

        self.tabs_instances = {}
        for name in ["Plants", "Zombies", "Narratives", "Misc"]:
            self.tabview.add(name)
            parent_frame = self.tabview.tab(name)
            parent_frame.grid_columnconfigure(0, weight=1)
            parent_frame.grid_rowconfigure(0, weight=1)
            
            tab_specific_data = result["tabs_data"][name]
            
            editor = EditorTab(
                parent_frame, name, tab_specific_data, 
                self.update_data_entry, self.delete_data_entry, 
                self.app_settings, self.keys_order, self.current_file_info
            )
            editor.grid(row=0, column=0, sticky="nsew")
            self.tabs_instances[name] = editor

        self._update_status_label()
        self.on_tab_change()
        self._sync_tab_file_info()
        
        if self.loading_overlay: self.loading_overlay.destroy()

    def _sync_tab_file_info(self):
        current_info = dict(self.current_file_info)
        for tab in self.tabs_instances.values():
            tab.file_info = current_info

    def update_data_entry(self, key, new_value):
        if new_value is None:
            self.delete_data_entry(key)
        else:
            self.all_data_map[key] = new_value
            if key not in self.keys_order:
                self.keys_order.append(key)
            self.set_unsaved_indicator(True)
            self._update_status_label()

    def delete_data_entry(self, key):
        if key in self.all_data_map: del self.all_data_map[key]
        if key in self.keys_order: self.keys_order.remove(key)
        self.set_unsaved_indicator(True)
        self._update_status_label()

    def open_add_string_popup(self):
        if self.add_popup_window is None or not self.add_popup_window.winfo_exists():
            self.add_popup_window = AddStringPopup(
                self,
                self.complete_add_string,
                tab_type=self.tabview.get(),
                language=self.current_file_info.get("language", "English"),
                locale=self.current_file_info.get("locale")
            )
        else:
            self.add_popup_window.focus()

    def open_import_narrative_popup(self):
        if self.import_popup_window is None or not self.import_popup_window.winfo_exists():
            self.import_popup_window = ImportNarrativePopup(self, self.complete_add_string)
        else:
            self.import_popup_window.focus()

    def complete_add_string(self, new_data_dict):
        for new_key, new_value in new_data_dict.items():
            category = categorize_key(new_key)
            self.all_data_map[new_key] = new_value
            
            if new_key not in self.keys_order:
                self.keys_order.append(new_key)
                
            if category in self.tabs_instances:
                self.tabs_instances[category].add_external_item(new_key, new_value)
                
        current_tab = self.tabview.get()
        if current_tab in self.tabs_instances:
            self.tabs_instances[current_tab].show_specific_keys(list(new_data_dict.keys()))

        self._refresh_language_metadata()
        self.set_unsaved_indicator(True)
        self.lbl_status.configure(text=f"   Success: Imported/Updated {len(new_data_dict)} keys.")

    def convert_and_save_json(self):
        if not self.all_data_map: return
        
        file_path = filedialog.asksaveasfilename(
            defaultextension=".json", 
            filetypes=[("JSON", "*.json")],
            title="Convert to JSON and Save"
        )
        if not file_path: return

        preview = self._build_save_preview(file_path, target_format="JSON")
        SavePreviewPopup(
            self,
            "Convert Preview",
            preview["summary"],
            preview["diff_text"],
            lambda: self._perform_convert_json(file_path)
        )

    def _perform_convert_json(self, file_path):
        
        try:
            self.configure(cursor="watch")
            self.update_idletasks()
            
            sorted_dict = dict(sorted(self.all_data_map.items()))
            save_data = list(sorted_dict.items())
            json_structure = {
                "version": 1,
                "objects": [
                    {
                        "objclass": "LawnStringsData",
                        "objdata": {
                            "LocStringValues": []
                        }
                    }
                ]
            }

            self.file_manager.original_json_structure = json_structure
            self.file_manager.save_file(
                file_path,
                save_data,
                encoding="utf-8",
                pretty=self.app_settings.get("json_pretty", True),
                file_format="JSON"
            )
            
            messagebox.showinfo("Success", f"Data converted and saved to:\n{file_path}")
            self.current_filepath = file_path
            self.current_file_info = {
                "format": "JSON",
                "locale": self.current_file_info.get("locale"),
                "language": self.current_file_info.get("language"),
                "source_class": "LawnStringsData",
                "entry_count": len(self.keys_order),
            }
            self.loaded_raw_data = list(save_data)
            self.file_manager.file_info = dict(self.current_file_info)
            self.file_manager.current_encoding = "utf-8"
            self.set_unsaved_indicator(False)
            self._update_status_label()
            self._sync_tab_file_info()
            
        except Exception as e:
            logging.error(traceback.format_exc())
            messagebox.showerror("Error", f"Failed to convert:\n{str(e)}")
        finally:
            self.configure(cursor="")

    def save_current_file(self):
        if not self.all_data_map: return False

        if not self.current_filepath: return self.save_as_file()
        preview = self._build_save_preview(self.current_filepath, target_format=self.current_file_info.get("format"))
        SavePreviewPopup(
            self,
            "Save Preview",
            preview["summary"],
            preview["diff_text"],
            lambda: self._perform_save(self.current_filepath)
        )
        return True

    def save_as_file(self):
        if not self.all_data_map: return False

        curr_ext = ".json"
        ftypes = [("JSON", "*.json"), ("Text File", "*.txt")]
        
        if self.current_filepath and str(self.current_filepath).lower().endswith(".txt"):
            curr_ext = ".txt"
            ftypes = [("Text File", "*.txt"), ("JSON", "*.json")]

        file_path = filedialog.asksaveasfilename(
            defaultextension=curr_ext, 
            filetypes=ftypes
        )
        if not file_path: return False

        target_format = "JSON" if str(file_path).lower().endswith(".json") else "TXT"
        preview = self._build_save_preview(file_path, target_format=target_format)
        SavePreviewPopup(
            self,
            "Save As Preview",
            preview["summary"],
            preview["diff_text"],
            lambda: self._perform_save(file_path)
        )
        return True

    def _perform_save(self, path):
        internal_enc = self.enc_map.get(self.opt_encoding.get(), "utf-8")
        try:
            self.configure(cursor="watch")
            self.update_idletasks()
            
            if self.app_settings["auto_backup"]:
                self.file_manager.create_backup(path)
                
            save_data = [(k, self.all_data_map.get(k, "")) for k in self.keys_order]
            
            self.file_manager.save_file(
                path, save_data, 
                encoding=internal_enc, 
                pretty=self.app_settings.get("json_pretty", True),
                file_format=self.current_file_info.get("format") if path == self.current_filepath else None
            )

            saved_format = self.current_file_info.get("format") if path == self.current_filepath else ("JSON" if str(path).lower().endswith(".json") else "TXT")
            self.current_file_info = {
                "format": saved_format,
                "locale": self.current_file_info.get("locale"),
                "language": self.current_file_info.get("language"),
                "source_class": self.current_file_info.get("source_class") if saved_format == "JSON" else None,
                "entry_count": len(self.keys_order),
            }
            self.loaded_raw_data = list(save_data)
            self.file_manager.file_info = dict(self.current_file_info)
            self.file_manager.current_encoding = internal_enc
            self.current_filepath = path
            self.title(f"LawnEditor Pro - {Path(path).name}")
            self._refresh_language_metadata()
            self._sync_tab_file_info()
            
            messagebox.showinfo("Success", "File saved!")
            self.set_unsaved_indicator(False)
            self._update_status_label()
            return True
        except Exception as e:
            logging.error(traceback.format_exc())
            messagebox.showerror("Error", f"Failed to save file:\n{str(e)}")
            return False
        finally:
            self.configure(cursor="")

    def _build_save_preview(self, target_path, target_format=None):
        target_format = target_format or ("JSON" if str(target_path).lower().endswith(".json") else "TXT")
        pretty = self.app_settings.get("json_pretty", True)

        old_tuples = None
        target_exists = Path(target_path).exists()
        if target_exists:
            try:
                preview_manager = FileManager()
                old_tuples, _ = preview_manager.load_file(str(target_path))
                old_text_manager = preview_manager
            except Exception:
                old_tuples = None

        if old_tuples is None:
            old_tuples = self.loaded_raw_data if self.loaded_raw_data else [(k, self.all_data_map.get(k, "")) for k in self.keys_order]
            old_text_manager = self.file_manager

        new_tuples = [(k, self.all_data_map.get(k, "")) for k in self.keys_order]

        old_text = old_text_manager.render_file_content(old_tuples, pretty=pretty, file_format=target_format)
        new_text = self.file_manager.render_file_content(new_tuples, pretty=pretty, file_format=target_format)

        old_map = dict(old_tuples)
        new_map = dict(new_tuples)

        added = [k for k in new_map if k not in old_map]
        removed = [k for k in old_map if k not in new_map]
        changed = [k for k in new_map if k in old_map and old_map[k] != new_map[k]]

        summary_parts = [f"Target: {Path(target_path).name}", f"Format: {target_format}"]
        if target_exists:
            summary_parts.append("Existing file will be compared against its current contents.")
        if self.current_file_info.get("language"):
            summary_parts.append(f"Language: {self.current_file_info.get('language')}")
        if added:
            summary_parts.append(f"Added: {len(added)}")
        if removed:
            summary_parts.append(f"Removed: {len(removed)}")
        if changed:
            summary_parts.append(f"Changed: {len(changed)}")

        if added or removed or changed:
            summary_parts.append("Only affected lines are shown below.")
        else:
            summary_parts.append("No textual differences detected.")

        diff_lines = list(difflib.unified_diff(
            old_text.splitlines(),
            new_text.splitlines(),
            fromfile="Before",
            tofile="After",
            n=0,
            lineterm=""
        ))

        return {
            "summary": "\n".join(summary_parts),
            "diff_text": "\n".join(diff_lines),
        }

    def _refresh_language_metadata(self):
        if not self.all_data_map:
            return

        stem = Path(self.current_filepath).stem.lower() if self.current_filepath else ""
        language, locale, confidence = self.file_manager._detect_language(list(self.all_data_map.items()), stem)

        if language and language != "Unknown":
            self.current_file_info["language"] = language
            self.current_file_info["language_confidence"] = confidence

        if locale and (not self.current_file_info.get("locale") or self.current_file_info.get("locale_source") == "content"):
            self.current_file_info["locale"] = locale

        self.file_manager.file_info = dict(self.current_file_info)

    def _confirm_data_loss(self, action_label):
        if not self.loaded_raw_data:
            return True

        original_map = dict(self.loaded_raw_data)
        current_map = dict(self.all_data_map)

        removed_keys = [key for key in original_map if key not in current_map]
        emptied_keys = [key for key, original_value in original_map.items() if str(original_value).strip() and not str(current_map.get(key, "")).strip()]

        if not removed_keys and not emptied_keys:
            return True

        parts = [f"Potential data loss detected before you {action_label}."]
        if removed_keys:
            parts.append(f"- {len(removed_keys)} keys would be removed.")
        if emptied_keys:
            parts.append(f"- {len(emptied_keys)} values would become empty.")
        parts.append("")
        parts.append("Do you want to continue anyway?")

        return messagebox.askyesno("Potential Data Loss", "\n".join(parts), parent=self)

    def _update_status_label(self):
        if self.current_filepath and self.all_data_map:
            p = Path(self.current_filepath)
            mod_time = datetime.datetime.fromtimestamp(p.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S")
            info_bits = []
            file_format = self.current_file_info.get("format")
            locale = self.current_file_info.get("locale")
            language = self.current_file_info.get("language")
            source_class = self.current_file_info.get("source_class")

            if file_format:
                info_bits.append(f"Format: {file_format}")
            if locale:
                info_bits.append(f"Locale: {locale}")
            if language:
                info_bits.append(f"Language: {language}")
            if source_class:
                info_bits.append(f"Class: {source_class}")

            info_text = "  |  ".join(info_bits)
            if info_text:
                info_text = f"  |  {info_text}"

            self.lbl_status.configure(
                text=f"   File: {p.name}{info_text}  |  Keys: {len(self.keys_order)}  |  Last Saved: {mod_time}"
            )

if __name__ == "__main__":
    try:
        app = LawnStringEditorApp()
        app.mainloop()
    except Exception as e:
        with open("ProgramLoc.txt", "a") as f:
            f.write(f"\nCRITICAL CRASH: {e}\n{traceback.format_exc()}")
        messagebox.showerror("Fatal Crash", f"Application Crashed.\n{e}")