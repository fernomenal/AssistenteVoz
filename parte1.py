import customtkinter as ctk
import tkinter as tk
import getpass

# Configuração do tema
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class AssistenteVozSeguro(ctk.CTk):
    def __init__(self):
        super().__init__()

	#Cor da Janela
        self.configure(bg="#808080")  # Cinza médio
        # Título da janela
        #self.title("Assistente de Voz : ")
        self.geometry("300x250")
        usuario_id = getpass.getuser()
        self.title(f"Assistente de Voz - ID da Máquina: {usuario_id}")
        self.geometry("500x400")
        
        # Campo de ID automático
        #usuario_id = getpass.getuser()
        #self.label_id = tk.Label(self, text=f"ID da Máquina: {usuario_id}", font=("Arial", 11), bg="#505050", fg="white")
        #self.label_id.place(x=10, y=10)     
        ctk.set_appearance_mode("System")  # ou "light" → Interface clara "dark" → Interface escura
        self.configure(bg="#808080")  # Cor de fundo cinza escuro
        # Botão de saída
        self.botao_sair = ctk.CTkButton(self, text="Sair", command=self.sair)
        self.botao_sair.place(x=190, y=210)  # Posicionado no canto inferior direito

    def sair(self):
        self.destroy()
# Descomente para executar localmente
root = AssistenteVozSeguro()
root.mainloop()
bg="#505050"
