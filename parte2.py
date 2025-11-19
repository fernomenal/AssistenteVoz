 # Importa os módulos necessários para obter informações do ambiente
import socket       # Para obter o nome da máquina (hostname)
import getpass      # Para obter o nome do usuário logado
import platform     # Para identificar o sistema operacional
import os           # Para verificar existência de arquivos
import customtkinter as ctk  # Interface gráfica moderna baseada em Tkinter

# Obtém o nome da máquina (hostname)
id_maquina = socket.gethostname()

# Obtém o nome do usuário logado no sistema
usuario_logado = getpass.getuser()

# Obtém o sistema operacional (ex: Windows, Linux)
sistema_operacional = platform.system()

# Função que retorna uma saudação personalizada com o nome do usuário
def saudacao():
    return f"Bem-vindo ao Assistente de Voz Seguro, {usuario_logado}!"

# Classe principal que define a interface gráfica do Assistente de Voz
class AssistenteVozSeguro:
    def __init__(self, master):
        # Define a janela principal da interface
        self.master = master
        self.master.title(f"Assistente de Voz - {usuario_logado}")
        self.master.geometry("400x400")

        # Tenta definir o ícone da janela, se o arquivo existir
        caminho_icone = "C:\\Users\\juliocesar\\Python\\icone_assistente.ico"
        if os.path.exists(caminho_icone):
            try:
                self.master.iconbitmap(caminho_icone)
            except Exception as e:
                print(f"Não foi possível carregar o ícone: {e}")
        else:
            print("Arquivo de ícone 'icone_assistente.ico' não encontrado.")

        # Botão para abrir a janela com informações do ambiente
        self.botao_info = ctk.CTkButton(master, text="Ver Informações", command=self.abrir_janela_info)
        self.botao_info.place(relx=0.5, rely=0.81, anchor="center")

        # Botão "Sair" que fecha a janela principal
        self.botao_sair = ctk.CTkButton(master, text="Sair", command=self.master.destroy)
        self.botao_sair.place(relx=0.5, rely=0.89, anchor="center")

        # Saudação final abaixo do botão "Sair"
        self.saudacao_final = ctk.CTkLabel(master, text=saudacao())
        self.saudacao_final.place(relx=0.5, rely=0.96, anchor="center")

    # Método que abre uma nova janela com as informações do ambiente
    def abrir_janela_info(self):
        nova_janela = ctk.CTkToplevel(self.master)
        nova_janela.title("Informações do Ambiente")
        nova_janela.geometry("200x100")

        info_texto = f"Sistema: {sistema_operacional}\nMáquina: {id_maquina}\nUsuário: {usuario_logado}"
        info_label = ctk.CTkLabel(nova_janela, text=info_texto)
        info_label.pack(pady=20)

# Executa a interface gráfica se o script for executado diretamente
if __name__ == "__main__":
    root = ctk.CTk()  # Cria a janela principal usando CustomTkinter
    app = AssistenteVozSeguro(root)  # Instancia a classe da interface
    root.mainloop()  # Descomente para executar localmente
