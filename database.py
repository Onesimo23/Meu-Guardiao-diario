import sqlite3

def iniciar_db():
    conn = sqlite3.connect('guardiao.db')
    cursor = conn.cursor()
    # Criar tabela config se não existir
    cursor.execute('''CREATE TABLE IF NOT EXISTS config
                      (chave TEXT PRIMARY KEY, valor TEXT)''')

    # Criar tabela tarefas com esquema atual se não existir
    cursor.execute('''CREATE TABLE IF NOT EXISTS tarefas
                      (id INTEGER PRIMARY KEY AUTOINCREMENT,
                       tarefa TEXT,
                       dias TEXT,
                       hora_inicio TEXT,
                       hora_fim TEXT)''')

    # Verificar colunas existentes para suportar migração de esquemas antigos
    cursor.execute("PRAGMA table_info(tarefas)")
    cols = [row[1] for row in cursor.fetchall()]

    # Se esquema antigo (dia_semana, hora) existir, migrar para novo esquema
    if 'dia_semana' in cols and 'hora' in cols:
        # Garantir colunas novas existem
        if 'dias' not in cols:
            cursor.execute("ALTER TABLE tarefas ADD COLUMN dias TEXT")
        if 'hora_inicio' not in cols:
            cursor.execute("ALTER TABLE tarefas ADD COLUMN hora_inicio TEXT")
        if 'hora_fim' not in cols:
            cursor.execute("ALTER TABLE tarefas ADD COLUMN hora_fim TEXT")
        # Copiar valores antigos para novas colunas
        cursor.execute("UPDATE tarefas SET dias = dia_semana, hora_inicio = hora, hora_fim = hora WHERE (dias IS NULL OR dias = '')")

    conn.commit()
    conn.close()

def adicionar_tarefa(nome, dias, h_inicio, h_fim):
    conn = sqlite3.connect('guardiao.db')
    cursor = conn.cursor()
    cursor.execute("INSERT INTO tarefas (tarefa, dias, hora_inicio, hora_fim) VALUES (?, ?, ?, ?)",
                   (nome, dias, h_inicio, h_fim))
    conn.commit()
    conn.close()

def listar_tarefas():
    conn = sqlite3.connect('guardiao.db')
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM tarefas")
    rows = cursor.fetchall()
    conn.close()
    return rows
