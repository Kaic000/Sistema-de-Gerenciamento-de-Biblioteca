
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from typing import Optional, List, Tuple

DB = "biblioteca.db"

@dataclass
class Livro:
    titulo: str
    autor: str
    ano: int
    id: Optional[int] = None

@dataclass
class Usuario:
    nome: str
    email: str
    id: Optional[int] = None

class BibliotecaRepo:
    def __init__(self, db_path: str = DB):
        self.db_path = db_path
        self._criar_tabelas()

    def _criar_tabelas(self):
        with sqlite3.connect(self.db_path) as conn, closing(conn.cursor()) as cur:
            cur.execute("""CREATE TABLE IF NOT EXISTS livros(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                titulo TEXT NOT NULL,
                autor TEXT NOT NULL,
                ano INTEGER NOT NULL
            )""")
            cur.execute("""CREATE TABLE IF NOT EXISTS usuarios(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL
            )""")
            cur.execute("""CREATE TABLE IF NOT EXISTS emprestimos(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                livro_id INTEGER NOT NULL,
                usuario_id INTEGER NOT NULL,
                data_emprestimo TEXT NOT NULL DEFAULT (date('now')),
                data_devolucao TEXT,
                FOREIGN KEY(livro_id) REFERENCES livros(id),
                FOREIGN KEY(usuario_id) REFERENCES usuarios(id)
            )""")
            conn.commit()

    # Livros
    def add_livro(self, livro: Livro) -> int:
        with sqlite3.connect(self.db_path) as conn, closing(conn.cursor()) as cur:
            cur.execute("INSERT INTO livros (titulo, autor, ano) VALUES (?,?,?)",
                        (livro.titulo, livro.autor, livro.ano))
            conn.commit()
            return cur.lastrowid

    def buscar_livros(self, termo: str = "") -> List[Tuple]:
        termo = f"%{termo.strip()}%"
        with sqlite3.connect(self.db_path) as conn, closing(conn.cursor()) as cur:
            cur.execute("""SELECT id, titulo, autor, ano FROM livros
                           WHERE titulo LIKE ? OR autor LIKE ? ORDER BY titulo""", (termo, termo))
            return cur.fetchall()

    def atualizar_livro(self, livro_id: int, **campos):
        if not campos:
            return
        cols = ", ".join([f"{k}=?" for k in campos.keys()])
        vals = list(campos.values()) + [livro_id]
        with sqlite3.connect(self.db_path) as conn, closing(conn.cursor()) as cur:
            cur.execute(f"UPDATE livros SET {cols} WHERE id=?", vals)
            conn.commit()

    def remover_livro(self, livro_id: int):
        with sqlite3.connect(self.db_path) as conn, closing(conn.cursor()) as cur:
            cur.execute("DELETE FROM livros WHERE id=?", (livro_id,))
            conn.commit()

    # Usuários
    def add_usuario(self, usuario: Usuario) -> int:
        with sqlite3.connect(self.db_path) as conn, closing(conn.cursor()) as cur:
            cur.execute("INSERT INTO usuarios (nome, email) VALUES (?,?)",
                        (usuario.nome, usuario.email))
            conn.commit()
            return cur.lastrowid

    def listar_usuarios(self) -> List[Tuple]:
        with sqlite3.connect(self.db_path) as conn, closing(conn.cursor()) as cur:
            cur.execute("SELECT id, nome, email FROM usuarios ORDER BY nome")
            return cur.fetchall()

    # Empréstimos
    def emprestar(self, livro_id: int, usuario_id: int):
        if self.livro_emprestado(livro_id):
            raise ValueError("Livro já emprestado.")
        with sqlite3.connect(self.db_path) as conn, closing(conn.cursor()) as cur:
            cur.execute("INSERT INTO emprestimos (livro_id, usuario_id) VALUES (?,?)",
                        (livro_id, usuario_id))
            conn.commit()

    def devolver(self, livro_id: int):
        with sqlite3.connect(self.db_path) as conn, closing(conn.cursor()) as cur:
            cur.execute("""UPDATE emprestimos
                           SET data_devolucao = date('now')
                           WHERE livro_id=? AND data_devolucao IS NULL""", (livro_id,))
            conn.commit()

    def livro_emprestado(self, livro_id: int) -> bool:
        with sqlite3.connect(self.db_path) as conn, closing(conn.cursor()) as cur:
            cur.execute("""SELECT 1 FROM emprestimos
                           WHERE livro_id=? AND data_devolucao IS NULL""", (livro_id,))
            return cur.fetchone() is not None

    def relatorio_emprestimos_abertos(self) -> List[Tuple]:
        with sqlite3.connect(self.db_path) as conn, closing(conn.cursor()) as cur:
            cur.execute("""SELECT e.id, l.titulo, u.nome, e.data_emprestimo
                           FROM emprestimos e
                           JOIN livros l ON l.id = e.livro_id
                           JOIN usuarios u ON u.id = e.usuario_id
                           WHERE e.data_devolucao IS NULL
                           ORDER BY e.data_emprestimo DESC""")
            return cur.fetchall()

def menu():
    repo = BibliotecaRepo()
    opcoes = {
        "1": "Adicionar livro",
        "2": "Buscar/Listar livros",
        "3": "Atualizar livro",
        "4": "Remover livro",
        "5": "Adicionar usuário",
        "6": "Listar usuários",
        "7": "Emprestar livro",
        "8": "Devolver livro",
        "9": "Relatório de empréstimos em aberto",
        "0": "Sair"
    }
    while True:
        print("\n=== Biblioteca ===")
        for k, v in opcoes.items():
            print(f"[{k}] {v}")
        esc = input("Escolha: ").strip()
        try:
            if esc == "1":
                t = input("Título: "); a = input("Autor: "); ano = int(input("Ano: "))
                livro_id = repo.add_livro(Livro(t, a, ano))
                print(f"✅ Livro cadastrado com id {livro_id}.")
            elif esc == "2":
                termo = input("Buscar por (vazio = todos): ")
                for (i, t, a, y) in repo.buscar_livros(termo):
                    flag = " (EMPRESTADO)" if repo.livro_emprestado(i) else ""
                    print(f"- {i}: {t} — {a} ({y}){flag}")
            elif esc == "3":
                lid = int(input("ID do livro: "))
                nv_t = input("Novo título (enter p/ manter): ").strip()
                nv_a = input("Novo autor (enter p/ manter): ").strip()
                nv_ano = input("Novo ano (enter p/ manter): ").strip()
                campos = {}
                if nv_t: campos["titulo"] = nv_t
                if nv_a: campos["autor"] = nv_a
                if nv_ano: campos["ano"] = int(nv_ano)
                repo.atualizar_livro(lid, **campos)
                print("✅ Livro atualizado.")
            elif esc == "4":
                lid = int(input("ID do livro: "))
                repo.remover_livro(lid)
                print("🗑️ Livro removido.")
            elif esc == "5":
                nome = input("Nome: "); email = input("Email: ")
                uid = repo.add_usuario(Usuario(nome, email))
                print(f"✅ Usuário cadastrado com id {uid}.")
            elif esc == "6":
                for (i, n, e) in repo.listar_usuarios():
                    print(f"- {i}: {n} <{e}>")
            elif esc == "7":
                lid = int(input("ID do livro: "))
                uid = int(input("ID do usuário: "))
                repo.emprestar(lid, uid)
                print("📚 Empréstimo registrado.")
            elif esc == "8":
                lid = int(input("ID do livro: "))
                repo.devolver(lid)
                print("↩️ Devolução registrada.")
            elif esc == "9":
                for (eid, titulo, nome, data) in repo.relatorio_emprestimos_abertos():
                    print(f"#{eid} | {titulo} | {nome} | desde {data}")
            elif esc == "0":
                print("Até mais!")
                break
            else:
                print("Opção inválida.")
        except Exception as e:
            print("Erro:", e)

if __name__ == "__main__":
    menu()
