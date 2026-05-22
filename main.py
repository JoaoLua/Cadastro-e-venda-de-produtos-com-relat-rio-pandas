import tkinter as tk
from tkinter import messagebox, ttk
import sqlite3
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

#banco de dados

conexao = sqlite3.connect('sistema_vendas.db')
cursor = conexao.cursor()
cursor.execute(''' 
CREATE TABLE IF NOT EXISTS produtos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    preco REAL NOT NULL,
    estoque INTEGER NOT NULL
)
''')
cursor.execute(''' 
CREATE TABLE IF NOT EXISTS vendas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    produto TEXT NOT NULL,
    preco REAL NOT NULL,
    total REAL NOT NULL,
    data TEXT
)
''')
conexao.commit()

#funcoes 

def atualizar_produtos():
    tabela_produtos.delete(*tabela_produtos.get_children())
    cursor.execute("SELECT * FROM produtos")
    dados = cursor.fetchall()
    for linha in dados:
        tabela_produtos.insert("", tk.END, values=linha)
    carregar_combobox()

def atualizar_vendas():
    tabela_vendas.delete(*tabela_vendas.get_children())
    cursor.execute("SELECT * FROM vendas")
    dados = cursor.fetchall()
    for linha in dados:
        tabela_vendas.insert("", tk.END, values=linha)

def carregar_combobox():
    cursor.execute("SELECT nome FROM produtos")
    produtos = cursor.fetchall()
    lista = []
    for produto in produtos:
        lista.append(produto[0])
    combo_produtos['values'] = lista

def cadastrar_produto():
    nome = entry_nome.get()
    preco = entry_preco.get()
    estoque = entry_estoque.get()
    if nome == "" or preco == "" or estoque == "":
        messagebox.showerror("Erro", "Todos os campos devem ser preenchidos.")
        return
    try:
        preco = float(preco)
        estoque = int(estoque)
        cursor.execute("INSERT INTO produtos (nome, preco, estoque) VALUES (?, ?, ?)", (nome, preco, estoque))
        conexao.commit()
        messagebox.showinfo("Sucesso", "Produto cadastrado com sucesso.")
        entry_nome.delete(0, tk.END)
        entry_preco.delete(0, tk.END)  
        entry_estoque.delete(0, tk.END)
        atualizar_produtos()
    except ValueError:
        messagebox.showerror("Erro", "Digite valores válidos para preço e estoque.")

def registrar_venda():
    produto = combo_produtos.get()
    quantidade = entry_quantidade.get()
    if produto == "" or quantidade == "":
        messagebox.showerror("Erro", "Todos os campos devem ser preenchidos.")
        return
    try:
        quantidade = int(quantidade)
        cursor.execute("SELECT preco, estoque FROM produtos WHERE nome = ?", (produto,))
        resultado = cursor.fetchone()
        if resultado is None:
            messagebox.showerror("Erro", "Produto não encontrado.")
            return
        preco = resultado[0]
        estoque = resultado[1]
        if quantidade > estoque:
            messagebox.showerror("Erro", "Quantidade em estoque insuficiente.")
            return
        total = preco * quantidade
        data = pd.Timestamp.now().strftime("%d/%m/%Y %H:%M")
        cursor.execute("INSERT INTO vendas (produto, preco, total, data) VALUES (?, ?, ?, ?)", (produto, preco, total, data))
        novo_estoque = estoque - quantidade
        cursor.execute("UPDATE produtos SET estoque = ? WHERE nome = ?", (novo_estoque, produto))
        conexao.commit()
        messagebox.showinfo("Sucesso", "Venda registrada com sucesso.")
        entry_quantidade.delete(0, tk.END)
        atualizar_produtos()
        atualizar_vendas()
        atualizar_estatisticas()
    except:
        messagebox.showerror("Erro", "Digite um valor válido para a quantidade.")

def atualizar_estatisticas():
    cursor.execute("SELECT total FROM vendas")
    dados = cursor.fetchall()
    if len(dados) == 0:
        label_estatisticas.config(text="Total de Vendas: R$ 0.00")
        return
    valores = np.array([item[0] for item in dados])
    soma = np.sum(valores)
    media = np.mean(valores)
    maior = np.max(valores)
    menor = np.min(valores)
    texto = f"Total de Vendas: R$ {soma:.2f}\nMédia de Vendas: R$ {media:.2f}\nMaior Venda: R$ {maior:.2f}\nMenor Venda: R$ {menor:.2f}"
    label_estatisticas.config(text=texto)
    
def relatorio_pandas():
    df = pd.read_sql_query("SELECT * FROM vendas", conexao)
    if df.empty:
        messagebox.showinfo("Relatório", "Nenhuma venda registrada.")
        return
    resumo = df.groupby('produto')['total'].sum()
    print("\nRelatório de Vendas\n")
    print(resumo)
    messagebox.showinfo("Relatório", "Relatório gerado no console.")

def gerar_grafico():
    df = pd.read_sql_query("SELECT * FROM vendas", conexao)
    if df.empty:
        messagebox.showinfo("Gráfico", "Nenhuma venda registrada.")
        return
    agrupado = df.groupby('produto')['total'].sum()
    janela_grafico = tk.Toplevel()
    janela_grafico.title("Gráfico de Vendas")
    janela_grafico.geometry("700x500")
    figura, ax = plt.subplots(figsize=(7, 5))
    agrupado.plot(kind='bar', ax=ax)
    ax.set_label("Produtos")
    ax.set_ylabel("Valor Total")
    canvas = FigureCanvasTkAgg(figura, master=janela_grafico)
    canvas.draw()
    canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

#janela

janela = tk.Tk()
janela.title("Sistema de Vendas")
janela.geometry("1200x700")

# cadastro de produtos
frame1 = tk.LabelFrame(janela, text="Cadastro de Produtos")
frame1.place(x=10, y=10, width=350, height=250)
tk.Label(frame1, text="Nome:").pack()
entry_nome = tk.Entry(frame1, width=30)
entry_nome.pack()
tk.Label(frame1, text="Preço:").pack()
entry_preco = tk.Entry(frame1, width=30)
entry_preco.pack()
tk.Label(frame1, text="Estoque:").pack()
entry_estoque = tk.Entry(frame1, width=30)
entry_estoque.pack()
tk.Button(frame1, text="Cadastrar", command=cadastrar_produto, bg='green', fg='white').pack(pady=10)

#vendas

frame2 = tk.LabelFrame(janela, text="Registro de Vendas")
frame2.place(x=10, y=280, width=350, height=250)
tk.Label(frame2, text="Produto:").pack()
combo_produtos = ttk.Combobox(frame2, width=27)
combo_produtos.pack()
tk.Label(frame2, text="Quantidade:").pack()
entry_quantidade = tk.Entry(frame2, width=30)
entry_quantidade.pack()
tk.Button(frame2, text="Registrar Venda", command=registrar_venda, bg='blue', fg='white').pack(pady=5)
tk.Button(frame2, text="Gerar Relatório", command=relatorio_pandas, bg='orange', fg='white').pack(pady=5)
tk.Button(frame2, text="Gerar Gráfico", command=gerar_grafico, bg='purple', fg='white').pack(pady=5)

#tabela produtos
frame3 = tk.LabelFrame(janela, text="Produtos")
frame3.place(x=380, y=10, width=800, height=250)
colunas1 = ("ID", "Nome", "Preço", "Estoque")
tabela_produtos = ttk.Treeview(frame3, columns=colunas1, show='headings')
for coluna in colunas1:
    tabela_produtos.heading(coluna, text=coluna)
tabela_produtos.pack(fill=tk.BOTH, expand=True)

#tabela vendas
frame4 = tk.LabelFrame(janela, text="Vendas")
frame4.place(x=380, y=280, width=800, height=250)
colunas2 = ("ID", "Produto", "Preço", "Total", "Data")
tabela_vendas = ttk.Treeview(frame4, columns=colunas2, show='headings')
for coluna in colunas2:
    tabela_vendas.heading(coluna, text=coluna)
tabela_vendas.pack(fill=tk.BOTH, expand=True)

#estatisticas
frame5 = tk.LabelFrame(janela, text="Estatísticas")
frame5.place(x=10, y=550, width=1170, height=120)
label_estatisticas = tk.Label(frame5, text='', font=('Arial', 12), justify=tk.LEFT)
label_estatisticas.pack(anchor='w', padx=10, pady=10)

# inicialização
atualizar_produtos()
atualizar_vendas()
atualizar_estatisticas()
janela.mainloop()