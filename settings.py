import customtkinter as ctk
import tkinter.messagebox as messagebox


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

class SettingsDialog(ctk.CTkToplevel):
    def __init__(self, parent, app_settings, callback_manager):
        super().__init__(parent)
        self.title("Preferences")
        self.geometry("450x650")
        self.attributes("-topmost", True)
        maximize_toplevel(self)
        self.app_settings = app_settings
        self.callbacks = callback_manager
        
        self.theme_map = {"Blue": "blue", "Green": "green", "Dark Blue": "dark-blue"}
        
        self._build_ui()
        self.focus_force()

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(self, text="Application Settings", font=ctk.CTkFont(size=20, weight="bold")).pack(pady=20)
        
        self.frame_appearance = ctk.CTkFrame(self)
        self.frame_appearance.pack(pady=10, padx=20, fill="x")
        
        ctk.CTkLabel(self.frame_appearance, text="Appearance", font=ctk.CTkFont(size=14, weight="bold")).pack(pady=5)
        
        ctk.CTkLabel(self.frame_appearance, text="Theme Mode:").pack(pady=(5,0))
        opt_theme = ctk.CTkOptionMenu(self.frame_appearance, values=["Dark", "Light", "System"], command=self.callbacks["appearance"])
        opt_theme.set(ctk.get_appearance_mode())
        opt_theme.pack(pady=5)

        ctk.CTkLabel(self.frame_appearance, text="Accent Color:").pack(pady=(5,0))
        opt_color = ctk.CTkOptionMenu(self.frame_appearance, values=list(self.theme_map.keys()), command=self.change_color)
        
        current_internal = self.app_settings.get("theme_color", "blue")
        display_color = next((k for k, v in self.theme_map.items() if v == current_internal), "Blue")
        opt_color.set(display_color)
        opt_color.pack(pady=5)
        
        ctk.CTkLabel(self.frame_appearance, text="UI Scale:").pack(pady=(5,0))
        opt_scale = ctk.CTkOptionMenu(self.frame_appearance, values=["80%", "90%", "100%", "110%", "125%"], command=self.callbacks["scale"])
        opt_scale.set(self.app_settings["ui_scale"])
        opt_scale.pack(pady=(5, 15))

        self.frame_editor = ctk.CTkFrame(self)
        self.frame_editor.pack(pady=10, padx=20, fill="x")
        
        ctk.CTkLabel(self.frame_editor, text="Editor & List", font=ctk.CTkFont(size=14, weight="bold")).pack(pady=5)

        ctk.CTkLabel(self.frame_editor, text="Editor Font Size:").pack(pady=(5,0))
        self.slider_font = ctk.CTkSlider(self.frame_editor, from_=10, to=30, number_of_steps=20, command=self.update_font)
        self.slider_font.set(self.app_settings["font_size"])
        self.slider_font.pack(pady=5)
        
        ctk.CTkLabel(self.frame_editor, text="List Row Height:").pack(pady=(5,0))
        self.slider_row = ctk.CTkSlider(self.frame_editor, from_=20, to=80, number_of_steps=60, command=self.callbacks["row_height"])
        self.slider_row.set(self.app_settings["row_height"])
        self.slider_row.pack(pady=(5, 15))
        
        self.frame_behavior = ctk.CTkFrame(self)
        self.frame_behavior.pack(pady=10, padx=20, fill="x")
        
        ctk.CTkLabel(self.frame_behavior, text="Saving & Backup", font=ctk.CTkFont(size=14, weight="bold")).pack(pady=5)

        self.switch_backup = ctk.CTkSwitch(self.frame_behavior, text="Create Backups in /LawnBackups", command=self.toggle_backup)
        if self.app_settings["auto_backup"]: self.switch_backup.select()
        else: self.switch_backup.deselect()
        self.switch_backup.pack(pady=10)

        self.switch_pretty = ctk.CTkSwitch(self.frame_behavior, text="JSON Pretty Print (Indented)", command=self.toggle_pretty)
        if self.app_settings["json_pretty"]: self.switch_pretty.select()
        else: self.switch_pretty.deselect()
        self.switch_pretty.pack(pady=(0, 15))

    def change_color(self, choice):
        internal = self.theme_map.get(choice, "blue")
        self.app_settings["theme_color"] = internal
        self.callbacks["color"](internal)

    def update_font(self, val):
        self.app_settings["font_size"] = int(val)

    def toggle_backup(self):
        self.app_settings["auto_backup"] = bool(self.switch_backup.get())

    def toggle_pretty(self):
        self.app_settings["json_pretty"] = bool(self.switch_pretty.get())