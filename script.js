document.addEventListener('DOMContentLoaded', () => {

    // Trava de segurança
    if (localStorage.getItem('usuarioLogado') !== 'true') {
        window.location.href = 'login.html';
        return;
    }

    function aplicarFiltros() {
        const cardsChamado = document.querySelectorAll('.card-chamado');
        const abaAtiva = document.querySelector('.btn-aba.ativo');
        const categoriaAtual = abaAtiva ? abaAtiva.getAttribute('data-alvo') : 'solicitacao';
        const selectUnidade = document.getElementById('unidade');
        const unidadeAtual = selectUnidade ? selectUnidade.value : 'todas';

        cardsChamado.forEach(card => {
            const passaCategoria = card.classList.contains(categoriaAtual);
            const passaUnidade = (unidadeAtual === 'todas' || unidadeAtual === card.getAttribute('data-unidade'));
            card.style.display = (passaCategoria && passaUnidade) ? 'flex' : 'none';
        });
    }

    function desenharCardNaTela(dados) {
        const container = document.querySelector('.container-chamados');
        if (!container) return;

        const nomesUnidades = {
            'unidade1': 'Unidade I - Vila Mariana',
            'unidade2': 'Unidade II - Domingos Magno',
            'unidade3': 'Unidade III - Timoteo Penteado',
            'unidade4': 'Unidade IV - Jardim Zaira'
        };
        
        const novoCard = document.createElement('div');
        novoCard.className = `card-chamado ${dados.categoria}`;
        novoCard.setAttribute('data-unidade', dados.unidade);

        novoCard.innerHTML = `
            <div class="cabecalho-card">
                <span class="tag-unidade">${nomesUnidades[dados.unidade] || 'Desconhecida'}</span>
                <span class="btn-deletar" style="cursor:pointer; color:red; font-size: 14px;">🗑️</span>
            </div>
            <h3>${dados.titulo}</h3>
            <p><strong>Paciente:</strong> ${dados.paciente}</p>
            <p>${dados.sintese}</p>
            <a href="${dados.url_pdf}" target="_blank" style="color: #3498db; text-decoration: none; font-size: 12px;">📄 Ver Guia Original</a>
            
            <p style="font-size: 11px; color: #7f8c8d; margin-top: 10px; border-top: 1px solid #eee; padding-top: 5px;">
                👤 Registrado por: <strong>${dados.autor || 'Desconhecido'}</strong>
            </p>

            <div class="rodape-card">
                <label>Status:</label>
                <input type="text" class="input-status" value="${dados.status || ''}" placeholder="Andamento...">
            </div>
        `;
        
        novoCard.querySelector('.input-status').addEventListener('blur', async (e) => {
            await fetch('http://localhost:5000/api/atualizar_status', {
                method: 'POST', headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ id: dados.id, status: e.target.value })
            });
        });

        novoCard.querySelector('.btn-deletar').addEventListener('click', async () => {
            if (confirm("Excluir este chamado?")) {
                const res = await fetch('http://localhost:5000/api/deletar_chamado', {
                    method: 'POST', headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ id: dados.id })
                });
                if (res.ok) novoCard.remove();
            }
        });

        container.prepend(novoCard);
    }

    async function carregarChamadosIniciais() {
        try {
            const res = await fetch('http://localhost:5000/api/chamados');
            const lista = await res.json();
            lista.forEach(d => desenharCardNaTela(d));
            aplicarFiltros();
        } catch (e) { console.error("Erro:", e); }
    }

    const inputArquivo = document.getElementById('arquivo-pdf');
    const displayNome = document.getElementById('nome-arquivo');
    if (inputArquivo) {
        inputArquivo.addEventListener('change', function() {
            displayNome.textContent = this.files.length > 0 ? this.files[0].name : "Nenhum arquivo selecionado";
        });
    }

    document.querySelectorAll('.btn-aba').forEach(b => {
        b.addEventListener('click', () => {
            document.querySelectorAll('.btn-aba').forEach(btn => btn.classList.remove('ativo'));
            b.classList.add('ativo');
            aplicarFiltros();
        });
    });

    const selectUnidade = document.getElementById('unidade');
    if (selectUnidade) selectUnidade.addEventListener('change', aplicarFiltros);

    const btnProcessar = document.querySelector('.btn-processar');
    if (btnProcessar && inputArquivo) {
        btnProcessar.addEventListener('click', async (e) => {
            e.preventDefault();
            const arquivo = inputArquivo.files[0];
            if (!arquivo) return alert("Selecione um PDF!");

            const formData = new FormData();
            formData.append("pdf", arquivo);
            // ENVIA O NOME DO USUÁRIO LOGADO PARA O PYTHON
            formData.append("autor", localStorage.getItem('nomeUsuario') || 'Desconhecido');

            btnProcessar.textContent = "Processando..."; btnProcessar.disabled = true;

            try {
                const res = await fetch('http://localhost:5000/api/upload', { method: 'POST', body: formData });
                const dados = await res.json();
                if (res.ok) {
                    desenharCardNaTela(dados);
                    aplicarFiltros();
                    inputArquivo.value = ""; displayNome.textContent = "Nenhum arquivo selecionado";
                } else alert("Erro: " + dados.erro);
            } catch (err) { alert("Erro de conexão!"); } 
            finally { btnProcessar.textContent = "Processar com IA"; btnProcessar.disabled = false; }
        });
    }

    carregarChamadosIniciais();
});