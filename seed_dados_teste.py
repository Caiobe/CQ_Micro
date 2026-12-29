import sqlite3

conn = sqlite3.connect('lab_micro.db')
cursor = conn.cursor()

# Limpa dados de teste anteriores (se rodar mais de uma vez)
cursor.execute("DELETE FROM culturas_trabalho_f2")
cursor.execute("DELETE FROM linhagens_f1")
cursor.execute("DELETE FROM seed_lots")

# Seed lot de teste (ATCC 25922, 0 passagens no certificado)
cursor.execute('''
    INSERT INTO seed_lots (codigo, microrganismo, cepa_original, passagens_certificado, data_recebimento, validade)
    VALUES (?, ?, ?, ?, date('now'), date('now', '+2 years'))
''', ('SL-ECOLI-ATCC25922-2025-01', 'Escherichia coli', 'ATCC 25922', 0))
seed_id = cursor.lastrowid
print(f"Seed lot criado: id={seed_id}, codigo=SL-ECOLI-ATCC25922-2025-01")

# F1 a partir do seed lot (passagem = 0 + 1 = 1)
cursor.execute('''
    INSERT INTO linhagens_f1 (seed_lot_id, data_preparo, passagem_calculada, validade)
    VALUES (?, date('now'), 1, date('now', '+28 days'))
''', (seed_id,))
f1_id = cursor.lastrowid
print(f"F1 criada: id={f1_id}, passagem=1, validade=+28 dias")

# F2 valida (passagem 2, validade +7 dias) - deve ser LIBERADA
cursor.execute('''
    INSERT INTO culturas_trabalho_f2 (linhagem_f1_id, data_preparo, passagem_calculada, validade)
    VALUES (?, date('now'), 2, date('now', '+7 days'))
''', (f1_id,))
f2_valida_id = cursor.lastrowid
print(f"F2 valida criada: id={f2_valida_id}, passagem=2, validade=+7 dias")

# F2 vencida (validade = ontem) - deve ser BLOQUEADA
cursor.execute('''
    INSERT INTO culturas_trabalho_f2 (linhagem_f1_id, data_preparo, passagem_calculada, validade)
    VALUES (?, date('now', '-10 days'), 2, date('now', '-1 day'))
''', (f1_id,))
print(f"F2 vencida criada: id={cursor.lastrowid}, validade=ontem")

# F2 no limite de passagem (passagem 3) - deve ser BLOQUEADA
cursor.execute('''
    INSERT INTO culturas_trabalho_f2 (linhagem_f1_id, data_preparo, passagem_calculada, validade)
    VALUES (?, date('now'), 3, date('now', '+7 days'))
''', (f1_id,))
print(f"F2 no limite criada: id={cursor.lastrowid}, passagem=3, validade=+7 dias")

conn.commit()
conn.close()
print("\nDados de teste inseridos com sucesso!")