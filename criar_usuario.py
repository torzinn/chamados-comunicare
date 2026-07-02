import sqlite3
import os
from werkzeug.security import generate_password_hash

def cadastrar_usuario_manual():
    caminho_db = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'chamados.db')
    if not os.path.exists(caminho_db):
        print("ERRO: O arquivo 'chamados.db' não foi encontrado.")
        return

    print("=== CADASTRO DE USUÁRIOS ===")
    nome_completo = input("Digite o NOME COMPLETO do funcionário: ").strip()
    novo_login = input("Digite o LOGIN: ").strip()
    nova_senha = input("Digite a SENHA: ").strip()

    if not nome_completo or not novo_login or not nova_senha:
        return

    senha_criptografada = generate_password_hash(nova_senha)
    conn = sqlite3.connect(caminho_db)
    cursor = conn.cursor()

    try:
        # Agora salva o nome junto
        cursor.execute("INSERT INTO usuarios (nome_completo, login, senha) VALUES (?, ?, ?)", 
                       (nome_completo, novo_login, senha_criptografada))
        conn.commit()
        print(f"\n>>> SUCESSO: Funcionário '{nome_completo}' cadastrado!")
    except sqlite3.IntegrityError:
        print(f"\nERRO: O login '{novo_login}' já existe.")
    finally:
        conn.close()

if __name__ == '__main__':
    cadastrar_usuario_manual()