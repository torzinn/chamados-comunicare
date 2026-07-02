import os
import json
import uuid
import sqlite3
import pdfplumber
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from groq import Groq
from dotenv import load_dotenv
from werkzeug.security import check_password_hash

load_dotenv()
app = Flask(__name__)
CORS(app)

# Configurações de pasta e banco
if not os.path.exists("pdfs"):
    os.makedirs("pdfs")

def inicializar_banco():
    caminho_db = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'chamados.db')
    conn = sqlite3.connect(caminho_db)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS chamados (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            categoria TEXT,
            unidade TEXT,
            paciente TEXT,
            titulo TEXT,
            sintese TEXT,
            url_pdf TEXT,
            status TEXT,
            data_criacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    # --- NOVO: Tabela de Usuários ---
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            login TEXT UNIQUE,
            senha TEXT
        )
    ''')
    conn.commit()
    conn.close()

inicializar_banco()

# Funções auxiliares
def extrair_texto_pdf(caminho_pdf):
    try:
        with pdfplumber.open(caminho_pdf) as pdf:
            return "\n".join([pagina.extract_text() for pagina in pdf.pages if pagina.extract_text()])
    except: return None

def processar_texto_com_ia(texto_pdf):
    cliente_groq = Groq()
    
    prompt_sistema = """
    Você é um assistente especializado em triagem de chamados clínicos. 
    Sua tarefa é ler o texto do documento fornecido e extrair as seguintes informações:
    1. A categoria (deve ser exatamente: "solicitacao", "elogio" ou "reclamacao").
    2. A unidade (deve ser exatamente: "unidade1", "unidade2", "unidade3" ou "unidade4").
    3. O nome do paciente envolvido.
    4. Um título curto para o chamado.
    5. Uma síntese clara e objetiva do assunto.
    
    Responda EXCLUSIVAMENTE em formato JSON contendo apenas as chaves: categoria, unidade, paciente, titulo, sintese. Não adicione nenhum texto antes ou depois do JSON.
    """
    
    resposta = cliente_groq.chat.completions.create(
        messages=[
            {"role": "system", "content": prompt_sistema},
            {"role": "user", "content": f"Texto:\n\n{texto_pdf}"}
        ],
        model="llama-3.3-70b-versatile",
        temperature=0.1,
        response_format={"type": "json_object"}
    )
    return json.loads(resposta.choices[0].message.content)

# Rotas
@app.route('/api/upload', methods=['POST'])
def upload():
    arquivo = request.files['pdf']
    nome_seguro = f"{uuid.uuid4().hex[:8]}_{arquivo.filename}"
    caminho = os.path.join("pdfs", nome_seguro)
    arquivo.save(caminho)
    
    texto = extrair_texto_pdf(caminho)
    dados = processar_texto_com_ia(texto)
    dados["url_pdf"] = f"http://127.0.0.1:5000/pdfs/{nome_seguro}"
    
    conn = sqlite3.connect('chamados.db')
    cursor = conn.cursor()
    cursor.execute('INSERT INTO chamados (categoria, unidade, paciente, titulo, sintese, url_pdf) VALUES (?,?,?,?,?,?)',
                   (dados['categoria'], dados['unidade'], dados['paciente'], dados['titulo'], dados['sintese'], dados['url_pdf']))
    dados['id'] = cursor.lastrowid
    conn.commit()
    conn.close()
    return jsonify(dados), 200

@app.route('/api/chamados', methods=['GET'])
def listar():
    conn = sqlite3.connect('chamados.db')
    cursor = conn.cursor()
    cursor.execute('SELECT id, categoria, unidade, paciente, titulo, sintese, url_pdf, status FROM chamados')
    rows = cursor.fetchall()
    conn.close()
    return jsonify([{"id":r[0], "categoria":r[1], "unidade":r[2], "paciente":r[3], "titulo":r[4], "sintese":r[5], "url_pdf":r[6], "status":r[7]} for r in rows])

@app.route('/api/atualizar_status', methods=['POST'])
def atualizar():
    data = request.json
    conn = sqlite3.connect('chamados.db')
    cursor = conn.cursor()
    cursor.execute('UPDATE chamados SET status = ? WHERE id = ?', (data['status'], data['id']))
    conn.commit()
    conn.close()
    return jsonify({"msg": "ok"}), 200

@app.route('/pdfs/<path:filename>')
def servir_pdf(filename):
    return send_from_directory('pdfs', filename)

@app.route('/api/deletar_chamado', methods=['POST'])
def deletar_chamado():
    data = request.json
    chamado_id = data.get('id')
    
    conn = sqlite3.connect('chamados.db')
    cursor = conn.cursor()
    cursor.execute('DELETE FROM chamados WHERE id = ?', (chamado_id,))
    conn.commit()
    conn.close()
    return jsonify({"msg": "Chamado deletado com sucesso"}), 200

@app.route('/api/login', methods=['POST'])
def fazer_login():
    dados = request.json
    login_digitado = dados.get('login')
    senha_digitada = dados.get('senha')
    
    conn = sqlite3.connect('chamados.db')
    cursor = conn.cursor()
    
    # Busca apenas pelo login
    cursor.execute("SELECT senha FROM usuarios WHERE login=?", (login_digitado,))
    resultado = cursor.fetchone()
    conn.close()
    
    # Verifica se o usuário existe e se a senha digitada bate com o hash salvo
    if resultado and check_password_hash(resultado[0], senha_digitada):
        return jsonify({"msg": "Autorizado"}), 200
    else:
        return jsonify({"erro": "Credenciais inválidas"}), 401

if __name__ == '__main__':
    app.run(debug=True)