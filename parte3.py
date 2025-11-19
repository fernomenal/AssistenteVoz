import os
import sys
import json
import socket
import unicodedata
import subprocess
import shutil
import getpass
import wave
import sounddevice as sd
import json as _json
from pathlib import Path
from difflib import get_close_matches
import customtkinter as ctk
from tkinter import filedialog, messagebox

# Voz
import speech_recognition as sr

def norm(txt: str) -> str:
    txt = unicodedata.normalize("NFKD", txt).encode("ASCII", "ignore").decode("ASCII")
    return " ".join(txt.lower().strip().split())

def is_windows() -> bool:
    return sys.platform.startswith("win")

def is_macos() -> bool:
    return sys.platform == "darwin"

def is_linux() -> bool:
    return sys.platform.startswith("linux")

def run_command(cmd):
    try:
        # If action is a list, try to detect the program/executable and ensure it exists
        if isinstance(cmd, list):
            # If this is a Windows 'start' style invocation (['cmd','/c','start',...])
            # we should not require the target to be on PATH because 'start' is a shell builtin
            is_windows_start = False
            try:
                if is_windows() and len(cmd) >= 3 and str(cmd[0]).lower().endswith('cmd') and '/c' in [str(x).lower() for x in cmd] and any(str(x).lower() == 'start' for x in cmd):
                    is_windows_start = True
            except Exception:
                is_windows_start = False

            # heuristically find an executable name in the list (skip flags and empty strings)
            exe_candidate = None
            for part in cmd[::-1]:
                if not part:
                    continue
                p = str(part)
                # if this is a path to an exe, prefer it
                if p.lower().endswith('.exe') and os.path.exists(p):
                    exe_candidate = p
                    break
                if p.startswith("-") or p.lower().endswith(".lnk") or p.lower().endswith(".bat"):
                    continue
                # likely executable name
                exe_candidate = p
                break

            if not is_windows_start and exe_candidate:
                # if candidate is a bare name, check PATH; if it's a full path, check file exists
                if os.path.isabs(exe_candidate):
                    if not os.path.exists(exe_candidate):
                        messagebox.showerror("Erro", f"Executável '{exe_candidate}' não encontrado no caminho especificado.")
                        return
                else:
                    if shutil.which(exe_candidate) is None:
                        messagebox.showerror("Erro", f"Executável '{exe_candidate}' não encontrado no PATH. Verifique o comando nas configurações.")
                        return
            subprocess.Popen(cmd)
        else:
            # for string commands, check the first word
            first = str(cmd).split()[0]
            if first and shutil.which(first) is None and not is_windows():
                # on non-Windows, if executable missing, show error
                messagebox.showerror("Erro", f"Executável '{first}' não encontrado no PATH.")
                return
            subprocess.Popen(cmd, shell=True)
    except Exception as e:
        messagebox.showerror("Erro", f"Falha ao iniciar comando:\n{e}")

APP_DIR = Path.home() / ".assistente_voz"
APP_DIR.mkdir(parents=True, exist_ok=True)
COMANDOS_FILE = APP_DIR / "comandos.json"
CONFIG_FILE = APP_DIR / "config.json"
_config = {}

def load_config():
    global _config
    try:
        if CONFIG_FILE.exists():
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                _config = _json.load(f)
        else:
            _config = {}
    except Exception:
        _config = {}

def save_config():
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            _json.dump(_config, f, ensure_ascii=False, indent=2)
    except Exception:
        pass
comandos = {}

def carregar_comandos():
    global comandos
    if COMANDOS_FILE.exists():
        with open(COMANDOS_FILE, "r", encoding="utf-8") as f:
            comandos = json.load(f)
    else:
        comandos = {}
        salvar_comandos()

    # Migrate old 'winword' references to 'word' so saved commands keep working
    try:
        changed = False
        for k, v in list(comandos.items()):
            acao = v.get('acao')
            if isinstance(acao, list):
                new = []
                for item in acao:
                    try:
                        if isinstance(item, str) and item.lower() == 'winword':
                            new.append('word')
                            changed = True
                        else:
                            new.append(item)
                    except Exception:
                        new.append(item)
                if new != acao:
                    comandos[k]['acao'] = new
            elif isinstance(acao, str):
                try:
                    if 'winword' in acao.lower():
                        comandos[k]['acao'] = acao.lower().replace('winword', 'word')
                        changed = True
                except Exception:
                    pass
        if changed:
            salvar_comandos()
    except Exception:
        pass

def salvar_comandos():
    with open(COMANDOS_FILE, "w", encoding="utf-8") as f:
        json.dump(comandos, f, ensure_ascii=False, indent=2)

def garantir_defaults():
    changed = False
    if is_windows() and "word" not in comandos:
        comandos["word"] = {
            "acao": ["cmd", "/c", "start", "", "word"],
            "aliases": ["microsoft word", "abrir word"]
        }
        changed = True
    if is_linux() and "writer" not in comandos:
        comandos["writer"] = {
            "acao": ["libreoffice", "--writer"],
            "aliases": ["libre office writer", "editor de texto", "documentos"]
        }
        changed = True
    if is_macos() and "pages" not in comandos:
        comandos["pages"] = {
            "acao": ["open", "-a", "Pages"],
            "aliases": ["editor pages", "documentos"]
        }
        changed = True
    if changed:
        salvar_comandos()

def todas_chaves():
    items = []
    for k, v in comandos.items():
        items.append((norm(k), k))
        for a in v.get("aliases", []):
            items.append((norm(a), k))
    return items

def encontrar_comando(fala: str):
    if not comandos:
        return None
    fala_n = norm(fala)
    pares = todas_chaves()

    for n, orig in pares:
        if fala_n == n or n in fala_n or fala_n in n:
            return orig

    candidatos = [n for (n, _) in pares]
    close = get_close_matches(fala_n, candidatos, n=1, cutoff=0.72)
    if close:
        alvo = close[0]
        for n, orig in pares:
            if n == alvo:
                return orig
    return None

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

HOSTNAME = socket.gethostname()
USUARIO = getpass.getuser()

class AssistenteVozSeguro(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(f"Assistente de Voz – {HOSTNAME}")
        # Abrir com tamanho maior para mostrar todos os controles
        self.geometry("1100x700")
        self.minsize(900, 600)

        header = ctk.CTkFrame(self, corner_radius=16)
        header.pack(fill="x", padx=12, pady=(12, 6))

        titulo = ctk.CTkLabel(header, text="Assistente de Voz Seguro", font=ctk.CTkFont(size=20, weight="bold"))
        titulo.pack(side="left", padx=12, pady=10)

        self.user_label = ctk.CTkLabel(header, text=f"Usuário: {USUARIO}   •   Máquina: {HOSTNAME}", font=ctk.CTkFont(size=13))
        self.user_label.pack(side="right", padx=12)

        body = ctk.CTkFrame(self, corner_radius=16)
        body.pack(fill="both", expand=True, padx=12, pady=6)

        # Device selection area
        self.device_var = ctk.StringVar(value="(select)")
        dev_lbl = ctk.CTkLabel(body, text="Microfone (selecione):", anchor="w")
        dev_lbl.grid(row=0, column=3, sticky="w", padx=(6,12), pady=(12,6))

        # populate device list
        self.input_devices = []  # list of (display, index)
        try:
            devs = sd.query_devices()
            for d in devs:
                if d.get('max_input_channels', 0) > 0:
                    display = f"{d.get('name')} (index={d.get('index')})"
                    self.input_devices.append((display, d.get('index')))
        except Exception:
            self.input_devices = []

        values = [d[0] for d in self.input_devices] or ["Nenhum dispositivo de entrada encontrado"]
        try:
            self.device_menu = ctk.CTkOptionMenu(body, values=values, variable=self.device_var, command=self._device_selected)
        except Exception:
            # fallback name-only widget
            self.device_menu = ctk.CTkEntry(body, textvariable=self.device_var)
        self.device_menu.grid(row=1, column=3, sticky="we", padx=(6,12))

        self.btn_test_mic = ctk.CTkButton(body, text="Testar Microfone", command=self._test_microfone)
        self.btn_test_mic.grid(row=2, column=3, sticky="we", padx=(6,12), pady=(6,6))

        lbl_fale = ctk.CTkLabel(body, text="Fale o comando e pressione Enter ou clique em 'Ouvir':", anchor="w")
        lbl_fale.grid(row=0, column=0, columnspan=3, sticky="we", padx=12, pady=(12, 6))

        self.comando_entry = ctk.CTkEntry(body, placeholder_text="Ex.: word, abrir word, microsoft word")
        self.comando_entry.grid(row=1, column=0, columnspan=2, sticky="we", padx=12)
        self.comando_entry.bind("<Return>", self._enter_callback)

        self.btn_ouvir = ctk.CTkButton(body, text="Ouvir 🎤", command=self.ouvir_comando)
        self.btn_ouvir.grid(row=1, column=2, sticky="we", padx=(6, 12))

        sep = ctk.CTkFrame(body, height=2, fg_color=("gray25", "gray25"))
        sep.grid(row=2, column=0, columnspan=3, sticky="we", padx=12, pady=12)

        self.nome_entry = self._mk_linha_form(body, 3, "Novo comando (gatilho):", 25)
        self.alias_entry = self._mk_linha_form(body, 4, "Aliases (separe por ;):", 25)
        self.caminho_entry = self._mk_linha_form(body, 5, "Caminho/Comando (string ou lista JSON):", 60)

        self.btn_sel = ctk.CTkButton(body, text="Selecionar Arquivo…", command=self.selecionar_arquivo)
        self.btn_sel.grid(row=5, column=2, sticky="we", padx=(6, 12))

        self.btn_salvar = ctk.CTkButton(body, text="Salvar/Atualizar Comando", command=self.adicionar_comando)
        self.btn_salvar.grid(row=6, column=0, columnspan=3, sticky="we", padx=12, pady=(6, 6))

        lbl_lista = ctk.CTkLabel(body, text="Comandos salvos:")
        lbl_lista.grid(row=7, column=0, sticky="w", padx=12, pady=(6, 0))

        self.lista_box = ctk.CTkTextbox(body, height=180)
        self.lista_box.grid(row=8, column=0, columnspan=3, sticky="nsew", padx=12, pady=(0, 12))
        self.lista_box.configure(state="disabled")

        footer = ctk.CTkFrame(self, corner_radius=16)
        footer.pack(fill="x", padx=12, pady=(6, 12))

        self.status_var = ctk.StringVar(value="Pronto.")
        self.status_label = ctk.CTkLabel(footer, textvariable=self.status_var)
        self.status_label.pack(side="left", padx=12, pady=8)

        btn_sair = ctk.CTkButton(footer, text="Sair", fg_color="#8b0000", hover_color="#a40000", command=self.destroy)
        btn_sair.pack(side="right", padx=12, pady=8)

        body.grid_columnconfigure(0, weight=1)
        body.grid_columnconfigure(1, weight=1)
        body.grid_columnconfigure(2, weight=0)
        body.grid_rowconfigure(8, weight=1)

        carregar_comandos()
        garantir_defaults()
        self.atualizar_lista_comandos()

        # load saved device selection
        load_config()
        sel = _config.get('selected_device')
        if sel is not None and self.input_devices:
            # try to set the device menu to the saved one
            for disp, idx in self.input_devices:
                if idx == sel:
                    try:
                        self.device_var.set(disp)
                        # set sounddevice default input
                        try:
                            # set default input device to the selected index
                            sd.default.device = idx
                        except Exception:
                            pass
                    except Exception:
                        pass
                    break

    def _mk_linha_form(self, parent, row, label_text, width=30):
        lbl = ctk.CTkLabel(parent, text=label_text, anchor="w")
        lbl.grid(row=row, column=0, sticky="w", padx=12, pady=(0, 4))
        entry = ctk.CTkEntry(parent, width=width*8)
        entry.grid(row=row, column=1, sticky="we", padx=12, pady=(0, 4))
        return entry

    def _enter_callback(self, event):
        self.executar_comando_por_voz(self.comando_entry.get())

    def _device_selected(self, value):
        # Called when user picks a device from the dropdown
        try:
            for disp, idx in self.input_devices:
                if disp == value:
                    # set sounddevice default input device
                    try:
                        sd.default.device = idx
                    except Exception:
                        pass
                    _config['selected_device'] = idx
                    save_config()
                    self.status_var.set(f"Microfone selecionado: {disp}")
                    return
            # not found
            self.status_var.set("Dispositivo não encontrado")
        except Exception as e:
            self.status_var.set(f"Erro ao selecionar dispositivo: {e}")

    def _test_microfone(self):
        # Record a short test clip using sounddevice (honors sd.default.device)
        try:
            fs = 16000
            duration = 3
            self.status_var.set("Gravando teste... fale agora")
            self.update_idletasks()
            rec = sd.rec(int(duration * fs), samplerate=fs, channels=1, dtype='int16')
            sd.wait()
            p = Path.home() / '.assistente_voz' / 'test_record.wav'
            wf = wave.open(str(p), 'wb')
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(fs)
            wf.writeframes(rec.tobytes())
            wf.close()
            self.status_var.set(f"Gravado teste: {p.name}")
            try:
                # open with default player on Windows
                if sys.platform.startswith('win'):
                    os.startfile(str(p))
                else:
                    subprocess.Popen(['xdg-open', str(p)])
            except Exception:
                pass
            messagebox.showinfo("Teste gravado", f"Arquivo salvo: {p}")
        except Exception as e:
            self.status_var.set("Falha ao gravar teste")
            messagebox.showerror("Erro", f"Falha ao gravar teste:\n{e}")

    def atualizar_lista_comandos(self):
        self.lista_box.configure(state="normal")
        self.lista_box.delete("1.0", "end")
        if not comandos:
            self.lista_box.insert("end", "Nenhum comando cadastrado.\n")
        else:
            for nome, meta in comandos.items():
                aliases = ", ".join(meta.get("aliases", [])) or "-"
                self.lista_box.insert("end", f"- {nome}\n    aliases: {aliases}\n    acao: {meta['acao']}\n\n")
        self.lista_box.configure(state="disabled")

    def ouvir_comando(self):
        self.btn_ouvir.configure(state="disabled")
        self.status_var.set("Ouvindo... fale seu comando")
        self.update_idletasks()

        rec = sr.Recognizer()
        try:
            # Try the standard PyAudio-based Microphone first
            try:
                with sr.Microphone() as source:
                    try:
                        rec.adjust_for_ambient_noise(source, duration=0.6)
                    except Exception:
                        pass
                    audio = rec.listen(source, phrase_time_limit=5)
            except (AttributeError, OSError, ModuleNotFoundError):
                # Fallback: if PyAudio is missing, try recording with sounddevice
                try:
                    import sounddevice as sd
                    import numpy as np

                    self.status_var.set("Usando fallback de gravação (sounddevice)")
                    self.update_idletasks()

                    fs = 16000
                    duration = 5  # seconds
                    recording = sd.rec(int(duration * fs), samplerate=fs, channels=1, dtype="int16")
                    sd.wait()

                    audio_bytes = recording.tobytes()
                    # sample width 2 bytes (int16)
                    audio = sr.AudioData(audio_bytes, fs, 2)
                except Exception:
                    self.status_var.set("Microfone não disponível.")
                    raise

            try:
                # Save recorded audio for debugging
                try:
                    wav_path = APP_DIR / "last_recording.wav"
                    with open(wav_path, "wb") as wf:
                        wf.write(audio.get_wav_data())
                    size = wav_path.stat().st_size
                    self.status_var.set(f"Áudio gravado: {wav_path.name} ({size} bytes)")
                except Exception:
                    # if saving fails, continue but inform user
                    self.status_var.set("Áudio gravado (não foi possível salvar arquivo)")

                texto = rec.recognize_google(audio, language="pt-BR")
                # show recognized text so it's obvious what was captured
                self.comando_entry.delete(0, "end")
                self.comando_entry.insert(0, texto)
                self.executar_comando_por_voz(texto)
                try:
                    messagebox.showinfo("Texto reconhecido", f"{texto}")
                except Exception:
                    pass
            except sr.UnknownValueError:
                self.status_var.set("Não entendi. Tente novamente.")
                try:
                    messagebox.showwarning("Aviso", "Não consegui reconhecer a fala. Tente novamente.")
                except Exception:
                    pass
            except sr.RequestError as e:
                self.status_var.set("Falha ao conectar ao serviço de voz.")
                try:
                    messagebox.showerror("Erro de rede", f"Falha ao conectar ao serviço de voz:\n{e}")
                except Exception:
                    pass
            except Exception as e:
                # Generic fallback to inform user about unexpected issues
                self.status_var.set("Erro ao processar áudio")
                try:
                    messagebox.showerror("Erro", f"Erro ao processar áudio:\n{e}")
                except Exception:
                    pass
        finally:
            self.btn_ouvir.configure(state="normal")

    def executar_comando_por_voz(self, comando_voz):
        alvo = encontrar_comando(comando_voz)
        if alvo:
            acao = comandos[alvo]["acao"]
            run_command(acao)
            self.status_var.set(f"Iniciando: {alvo}")
        else:
            self.status_var.set("Comando não reconhecido.")

    def selecionar_arquivo(self):
        caminho = filedialog.askopenfilename()
        if caminho:
            if is_windows():
                self.caminho_entry.delete(0, "end")
                self.caminho_entry.insert(0, json.dumps([caminho]))
            else:
                self.caminho_entry.delete(0, "end")
                self.caminho_entry.insert(0, caminho)

    def adicionar_comando(self):
        nome = (self.nome_entry.get() or "").strip()
        alias = (self.alias_entry.get() or "").strip()
        caminho = (self.caminho_entry.get() or "").strip()

        if not nome or not caminho:
            messagebox.showwarning("Aviso", "Preencha pelo menos Nome e Caminho/Comando.")
            return

        if caminho.startswith("[") and caminho.endswith("]"):
            try:
                acao = json.loads(caminho)
                if not isinstance(acao, list):
                    raise ValueError
            except Exception:
                messagebox.showerror("Erro", "Formato de lista inválido em Caminho/Comando.")
                return
        else:
            acao = caminho

        entry = comandos.get(nome, {"acao": acao, "aliases": []})
        entry["acao"] = acao
        if alias:
            novos = [a.strip() for a in alias.split(";") if a.strip()]
            entry["aliases"] = sorted(set(entry.get("aliases", []) + novos))
        comandos[nome] = entry
        salvar_comandos()
        self.atualizar_lista_comandos()
        self.nome_entry.delete(0, "end")
        self.alias_entry.delete(0, "end")
        self.caminho_entry.delete(0, "end")
        self.status_var.set(f"Comando '{nome}' salvo.")

if __name__ == "__main__":
    app = AssistenteVozSeguro()
    app.mainloop()
