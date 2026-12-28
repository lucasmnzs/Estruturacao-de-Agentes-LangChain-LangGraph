"""A loja ao vivo: a pessoa escreve uma reclamação no navegador e a equipe resolve na hora.

python -m tela.ao_vivo

Só aceita conexões deste computador. A equipe é a mesma da prova.
"""
import argparse
import json
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from equipe import registro
from equipe.grafo import montar as montar_equipe
from equipe.grafo import numero_na_mensagem
from equipe.modelo import ENDERECO, PADRAO, Modelo
from equipe.registro import execucao
from loja.dados import REGRA, consultar_pedido
from tela.gerar import SAIDA, montar, reais

PORTA = 8765
MAXIMO = 600  # letras na mensagem
AGENTES = {"coordenador", "pedidos", "politicas", "atendente", "supervisor"}
# Pedidos variados, pelo menos um de cada situação do sistema.
PEDIDOS = [1042, 1057, 1071, 1088, 1094, 1102, 1119, 1125, 1141, 1158, 1186, 1201, 1219, 1238, 1257, 1276, 1283]


def dias(n):
    return "1 dia" if n == 1 else f"{n} dias"


def descrever(numero):
    p = consultar_pedido(numero)
    if p["situacao"] in ("cancelado", "reembolsado"):
        situacao = p["situacao_em_palavras"]
    elif p["entregue"]:
        situacao = f"entregue há {dias(p['dias_desde_a_entrega'])}"
    elif p["dias_de_atraso"]:
        situacao = f"não chegou, com atraso de {dias(p['dias_de_atraso'])}"
    else:
        situacao = "a caminho, dentro do prazo"
    detalhes = [f"faltou: {p['item_que_falta']}"] if p["situacao"] == "parcial" else []
    detalhes += ["cobrado 2 vezes"] if p["quantidade_de_cobrancas"] > 1 else []
    detalhes += ["uma cobrança repetida já estornada"] if p.get("cobrancas_ja_estornadas") else []
    detalhes += ["uma segunda cobrança ainda não confirmada"] if p.get("cobrancas_ainda_nao_confirmadas") else []
    return {"numero": numero, "texto": ", ".join([p["produto"], reais(p["valor_total_do_pedido"]), situacao, *detalhes])}


class Recusa(Exception):
    def __init__(self, codigo, texto):
        super().__init__(texto)
        self.codigo = codigo


def conferir_ollama(nome):
    try:
        modelos = [m["name"] for m in json.load(urllib.request.urlopen(ENDERECO + "/api/tags", timeout=5))["models"]]
    except (urllib.error.URLError, OSError):
        raise Recusa(503, "O Ollama não está ligado. Abra o Ollama e envie de novo.") from None
    if nome not in modelos:
        raise Recusa(503, f"O modelo não está neste computador. No PowerShell, rode: ollama pull {nome}")


def esquentar(modelo):
    """Abre o modelo quando a página abre, para a primeira pessoa não esperar. Se falhar, o aviso aparece ao enviar."""
    corpo = json.dumps({"model": modelo.nome, "options": {"num_ctx": modelo.ia.num_ctx}}).encode()
    try:
        modelo.ficar_sozinho()
        urllib.request.urlopen(urllib.request.Request(ENDERECO + "/api/generate", corpo), timeout=120).read()
    except OSError:
        pass


class Atendimento:
    """Um caso por vez: o computador só aguenta um modelo trabalhando."""

    def __init__(self, modelo, conferir=lambda: None):
        self.grafo = montar_equipe("equipe", modelo)
        self.conferir = conferir
        self.trava = threading.Lock()
        self.caso = None

    def comecar(self, mensagem, numero):
        mensagem = mensagem.strip() if isinstance(mensagem, str) else ""
        if not 5 <= len(mensagem) <= MAXIMO:
            raise Recusa(400, f"Escreva a reclamação com 5 a {MAXIMO} letras.")
        if numero is not None and numero not in PEDIDOS:
            raise Recusa(400, "Escolha um pedido da lista.")
        if numero is not None and not numero_na_mensagem(numero, mensagem):
            mensagem = f"{mensagem} (Pedido {numero})"  # sem o número, a equipe só pode pedir o número
        with self.trava:
            if self.caso and not self.caso["fim"]:
                raise Recusa(409, "A equipe ainda está atendendo outra reclamação. Espere ela terminar.")
            self.conferir()
            self.caso = {"id": f"ao-vivo_{time.time_ns()}", "mensagem": mensagem, "andando": [], "fim": False, "erro": None,
                         "linhas": None, "inicio": time.perf_counter(), "segundos": None}
            threading.Thread(target=self._atender, args=(self.caso,), daemon=True).start()
        return {"id": self.caso["id"], "mensagem": mensagem}

    def _atender(self, caso):
        execucao.set(caso["id"])
        arquivo = registro.PASTA / f"{caso['id']}.jsonl"
        try:
            entrada = {"id": caso["id"], "mensagem": caso["mensagem"], "falhas": []}
            for aviso in self.grafo.stream(entrada, stream_mode="tasks"):
                if aviso["name"] in AGENTES:
                    outros = [a for a in caso["andando"] if a != aviso["name"]]
                    caso["andando"] = [*outros, aviso["name"]] if "triggers" in aviso else outros
        except Exception as e:  # a tela precisa saber que parou
            caso["erro"] = f"O atendimento parou: {type(e).__name__}."
        caso["linhas"] = self._ler(arquivo)
        self._apagar(arquivo)  # a mensagem da pessoa não fica guardada
        caso["segundos"] = round(time.perf_counter() - caso["inicio"], 1)
        caso["andando"], caso["fim"] = [], True

    @staticmethod
    def _apagar(arquivo):
        for _ in range(100):  # o Windows não apaga um arquivo que a página está lendo
            try:
                return arquivo.unlink(missing_ok=True)
            except PermissionError:
                time.sleep(.05)
        print(f"Não consegui apagar {arquivo.name}. Ele será apagado quando a loja abrir de novo.", flush=True)

    @staticmethod
    def _ler(arquivo):
        try:
            texto = arquivo.read_text(encoding="utf-8")
        except (FileNotFoundError, PermissionError):  # ainda não existe, ou está sendo apagado
            return []
        return [json.loads(l) for l in texto.splitlines(keepends=True) if l.endswith("\n")]

    def ver(self, id):
        caso = self.caso
        if not caso or caso["id"] != id:
            raise Recusa(404, "Este atendimento não existe mais.")
        fim, andando = caso["fim"], list(caso["andando"])  # lidos antes das linhas, para nunca faltar um passo pronto
        linhas = caso["linhas"] if caso["linhas"] is not None else self._ler(registro.PASTA / f"{id}.jsonl")
        passos = montar(linhas, {})[0]["passos"] if linhas else []
        if passos and "supervisor" in andando:
            if passos[-1]["agente"] == "atendente":  # só chega ao supervisor o que a checagem aprovou
                passos.append({"agente": "checagem", "texto": "Regra, decisão e valor combinam."})
            else:  # ele já leu e discordou: agora é o coordenador que desempata
                andando = ["coordenador"]
        propostas = [json.loads(l["saida"]) for l in linhas if l["agente"] == "atendente" and not l["erro"]]
        regra = propostas[-1]["regra"] if propostas else None
        return {"passos": passos, "andando": andando, "fim": fim, "erro": caso["erro"], "segundos": caso["segundos"],
                "regra": f"{regra}: {REGRA[regra]['texto']}" if fim and regra in REGRA else None}


class Servidor(ThreadingHTTPServer):
    allow_reuse_address = False  # no Windows, True deixaria duas lojas abertas na mesma porta


def criar_servidor(atendimento, porta=PORTA, ao_abrir=lambda: None):
    class Pedido(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def responder(self, codigo, corpo, tipo="application/json"):
            dados = corpo if isinstance(corpo, bytes) else json.dumps(corpo, ensure_ascii=False).encode()
            self.send_response(codigo)
            self.send_header("Content-Type", f"{tipo}; charset=utf-8")
            self.send_header("Content-Length", str(len(dados)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(dados)

        def tratar(self, funcao):
            """Só a própria página pode usar o programa: outro site aberto no navegador é recusado."""
            casa = {f"{h}:{self.server.server_port}" for h in ("127.0.0.1", "localhost")}
            origem = self.headers.get("Origin")
            try:
                if self.headers.get("Host") not in casa or (origem and origem.removeprefix("http://") not in casa):
                    raise Recusa(403, "Endereço não permitido.")
                funcao()
            except Recusa as e:
                self.responder(e.codigo, {"erro": str(e)})

        def do_GET(self):
            self.tratar(self._ler)

        def _ler(self):
            if self.path == "/":
                self.responder(200, SAIDA.read_bytes(), "text/html")
                threading.Thread(target=ao_abrir, daemon=True).start()
            elif self.path == "/api/pedidos":
                self.responder(200, {"pedidos": [descrever(n) for n in PEDIDOS], "maximo": MAXIMO})
            elif self.path.startswith("/api/caso/"):
                self.responder(200, atendimento.ver(self.path.rsplit("/", 1)[1]))
            else:
                raise Recusa(404, "Página não encontrada.")

        def do_POST(self):
            self.tratar(self._enviar)

        def _enviar(self):
            tamanho = self.headers.get("Content-Length", "")
            if self.path != "/api/atender" or self.headers.get("Content-Type") != "application/json":
                raise Recusa(404, "Página não encontrada.")
            if not tamanho.isdigit() or int(tamanho) > 10_000:
                raise Recusa(413, "Mensagem grande demais.")
            try:
                dados = json.loads(self.rfile.read(int(tamanho)))
                mensagem, numero = dados["mensagem"], dados["numero"]
            except (ValueError, KeyError, TypeError):
                raise Recusa(400, "Pedido fora do formato.") from None
            self.responder(200, atendimento.comecar(mensagem, numero))

    return Servidor(("127.0.0.1", porta), Pedido)


def principal():
    a = argparse.ArgumentParser()
    a.add_argument("--porta", type=int, default=PORTA)
    a.add_argument("--sem-navegador", action="store_true")
    a = a.parse_args()
    for resto in registro.PASTA.glob("ao-vivo_*.jsonl"):  # sobra de um atendimento interrompido
        resto.unlink()
    modelo = Modelo(PADRAO)

    def conferir():
        conferir_ollama(PADRAO)
        modelo.ficar_sozinho()

    try:
        servidor = criar_servidor(Atendimento(modelo, conferir), a.porta, lambda: esquentar(modelo))
    except OSError:
        raise SystemExit(f"A porta {a.porta} já está em uso. Se for uma loja aberta antes, feche-a com Ctrl + C, ou use --porta {a.porta + 1}.") from None
    endereco = f"http://127.0.0.1:{a.porta}"
    print(f"A loja está aberta em {endereco}\nPara fechar, aperte Ctrl + C.", flush=True)
    if not a.sem_navegador:
        webbrowser.open(endereco)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("Loja fechada.")


if __name__ == "__main__":
    principal()
