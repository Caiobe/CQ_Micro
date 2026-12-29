import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from db import get_conn, initialize_database, read_sql
from logica import verificar_vencimento_f2, bloquear_repique_invalido

VALIDADE_F1_DIAS = 28
VALIDADE_F2_DIAS = 7
PASSAGEM_BLOQUEIO = 3

st.set_page_config(page_title="CQ Micro", page_icon="🧬", layout="wide")
initialize_database()

def flash(msg, tipo="success"):
    """Guarda mensagem e forca rerun para o dashboard ler dados frescos."""
    st.session_state['_flash'] = (msg, tipo)
    st.rerun()

def criar_f1(seed_id, passagem, validade):
    conn = get_conn()
    conn.execute(text('''
        INSERT INTO linhagens_f1 (seed_lot_id, data_preparo, passagem_calculada, validade)
        VALUES (:seed_id, CURRENT_DATE, :passagem, :validade)
    '''), {"seed_id": int(seed_id), "passagem": passagem, "validade": validade})
    conn.commit()
    conn.close()


def criar_f2(f1_id, passagem, validade):
    conn = get_conn()
    conn.execute(text('''
        INSERT INTO culturas_trabalho_f2 (linhagem_f1_id, data_preparo, passagem_calculada, validade)
        VALUES (:f1_id, CURRENT_DATE, :passagem, :validade)
    '''), {"f1_id": int(f1_id), "passagem": passagem, "validade": validade})
    conn.commit()
    conn.close()


# ============ HEADER + BANNER DE ALERTAS ============
st.title("🧬 Sistema de CQ Microbiológico")
st.caption(f"Data/hora: {datetime.now():%d/%m/%Y %H:%M}")

if '_flash' in st.session_state:
    msg, tipo = st.session_state.pop('_flash')
    getattr(st, tipo)(msg)

f2s_alerta = verificar_vencimento_f2()
if f2s_alerta:
    st.error(f"🚨 {len(f2s_alerta)} cultura(s) F2 precisam de atenção")
    for id_f2, data_prep, validade, passagem in f2s_alerta:
        if passagem >= PASSAGEM_BLOQUEIO:
            st.warning(
                f"🚫 **BLOQUEIO** — F2 #{id_f2}: passagem limite ({passagem}/{PASSAGEM_BLOQUEIO}). "
                f"**NÃO repicar.** Abrir nova F1 a partir do Lote Semente."
            )
        else:
            st.warning(
                f"⚠️ **RENOVAR** — F2 #{id_f2}: vence em **{validade}**. "
                f"Preparar nova F2 a partir da F1 correspondente."
            )
else:
    st.success("✅ Nenhum alerta pendente.")

st.divider()

# ============ TABS ============
tab_dash, tab_seed, tab_f1, tab_f2, tab_ctrl, tab_ger = st.tabs([
    "📊 Dashboard",
    "🌱 Lote Semente",
    "🧫 Preparar F1",
    "🔄 Preparar F2",
    "🧪 Executar Controle",
    "🗂️ Gerenciar Culturas",
])

# ---- DASHBOARD ----
with tab_dash:
    st.header("Resumo do sistema")
    conn = get_conn()
    seed_ativos = read_sql("SELECT * FROM seed_lots WHERE status='Ativo'", conn)
    f1_ativas = read_sql("SELECT * FROM linhagens_f1 WHERE status='Ativa'", conn)
    f2_ativas = read_sql("SELECT * FROM culturas_trabalho_f2 WHERE status='Ativa'", conn)
    ctrl_7d = read_sql(
        "SELECT * FROM controles WHERE data_hora >= :cutoff",
        conn,
        {"cutoff": datetime.now() - timedelta(days=7)},
    )
    total_ctrl = read_sql("SELECT COUNT(*) AS n FROM controles", conn).iloc[0]['n']
    conformes = read_sql("SELECT COUNT(*) AS n FROM controles WHERE resultado='Conforme'", conn).iloc[0]['n']
    conn.close()

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Lotes Semente ativos", len(seed_ativos))
    col2.metric("Linhagens F1 ativas", len(f1_ativas))
    col3.metric("Culturas F2 ativas", len(f2_ativas))
    col4.metric("Controles (7 dias)", len(ctrl_7d))

    taxa = (conformes / total_ctrl * 100) if total_ctrl > 0 else 0
    st.metric("Taxa de conformidade (geral)", f"{taxa:.1f}%")

    st.subheader("Culturas F2 em alerta")
    if f2s_alerta:
        st.dataframe(
            pd.DataFrame(f2s_alerta, columns=["ID F2", "Data preparo", "Validade", "Passagem"]),
            width="stretch",
        )
    else:
        st.info("Nenhum alerta pendente.")


# ---- SEED LOT ----
with tab_seed:
    st.header("Cadastrar Lote Semente (reserva genética)")
    with st.form("form_seed", clear_on_submit=True):
        codigo = st.text_input("Código (ex.: SL-ECOLI-ATCC25922-2025-01)")
        microrganismo = st.text_input("Microrganismo (ex.: Escherichia coli)")
        cepa_original = st.text_input("Cepa de referência (ex.: ATCC 25922)")
        passagens_cert = st.number_input("Passagens declaradas no certificado", min_value=0, max_value=5, value=0)
        validade_seed = st.date_input("Validade do Lote Semente", value=datetime.now().date() + timedelta(days=730))

        if st.form_submit_button("Cadastrar Lote Semente"):
            if not codigo.strip() or not microrganismo.strip():
                st.error("Código e microrganismo são obrigatórios.")
            else:
                conn = get_conn()
                try:
                    conn.execute(text('''
                        INSERT INTO seed_lots
                          (codigo, microrganismo, cepa_original, passagens_certificado, data_recebimento, validade)
                        VALUES (:codigo, :microrganismo, :cepa, :passagens, CURRENT_DATE, :validade)
                    '''), {
                        "codigo": codigo.strip(),
                        "microrganismo": microrganismo.strip(),
                        "cepa": cepa_original.strip(),
                        "passagens": int(passagens_cert),
                        "validade": validade_seed,
                    })
                    conn.commit()
                    flash(f"Lote Semente '{codigo}' cadastrado.")
                except IntegrityError:
                    st.error(f"Já existe um Lote Semente com o código '{codigo}'.")
                finally:
                    conn.close()

    st.subheader("Lotes cadastrados")
    conn = get_conn()
    st.dataframe(read_sql("SELECT * FROM seed_lots ORDER BY id DESC", conn), width="stretch")
    conn.close()


# ---- F1 ----
with tab_f1:
    st.header("Preparar F1 (subcultura a partir do Lote Semente)")
    st.caption(f"Validade padrão: {VALIDADE_F1_DIAS} dias")

    conn = get_conn()
    seed_ativos = read_sql("SELECT * FROM seed_lots WHERE status='Ativo' ORDER BY id DESC", conn)
    conn.close()

    if seed_ativos.empty:
        st.warning("Nenhum Lote Semente ativo. Cadastre um primeiro na aba anterior.")
    else:
        seed_map = {f"{r['codigo']} - {r['microrganismo']}": r for _, r in seed_ativos.iterrows()}
        escolha = st.selectbox("Lote Semente", list(seed_map.keys()))
        seed = seed_map[escolha]

        passagem = int(seed['passagens_certificado']) + 1
        validade = datetime.now().date() + timedelta(days=VALIDADE_F1_DIAS)

        c1, c2, c3 = st.columns(3)
        c1.metric("Passagem calculada", passagem)
        c2.metric("Validade", validade.strftime("%d/%m/%Y"))
        c3.metric("Certificado", int(seed['passagens_certificado']))

        if passagem >= PASSAGEM_BLOQUEIO:
            st.warning(
                f"⚠️ Esta F1 estará com passagem {passagem} (limite {PASSAGEM_BLOQUEIO}). "
                f"Use para gerar F2 e programe uma nova F1."
            )

        if st.button("Preparar F1", key="btn_f1"):
            criar_f1(seed['id'], passagem, validade)
            flash(f"F1 preparada. Passagem: {passagem}, validade: {validade}.")

    st.subheader("F1 ativas")
    conn = get_conn()
    st.dataframe(read_sql('''
        SELECT f.id, s.codigo AS seed_lot, s.microrganismo,
               f.data_preparo, f.passagem_calculada, f.validade
        FROM linhagens_f1 f
        JOIN seed_lots s ON s.id = f.seed_lot_id
        WHERE f.status='Ativa'
        ORDER BY f.id DESC
    ''', conn), width="stretch")
    conn.close()


# ---- F2 ----
with tab_f2:
    st.header("Preparar F2 (cultura de trabalho semanal)")
    st.caption(f"Validade padrão: {VALIDADE_F2_DIAS} dias")

    conn = get_conn()
    f1_ativas = read_sql('''
        SELECT f.*, s.codigo AS seed_lot, s.microrganismo
        FROM linhagens_f1 f
        JOIN seed_lots s ON s.id = f.seed_lot_id
        WHERE f.status='Ativa'
        ORDER BY f.id DESC
    ''', conn)
    conn.close()

    if f1_ativas.empty:
        st.warning("Nenhuma F1 ativa. Prepare uma primeiro.")
    else:
        f1_map = {
            f"F1 #{r['id']} - {r['microrganismo']} "
            f"(passagem {r['passagem_calculada']}, válida até {r['validade']})": r
            for _, r in f1_ativas.iterrows()
        }
        escolha = st.selectbox("F1 de origem", list(f1_map.keys()))
        f1 = f1_map[escolha]

        passagem = int(f1['passagem_calculada']) + 1
        validade = datetime.now().date() + timedelta(days=VALIDADE_F2_DIAS)

        c1, c2, c3 = st.columns(3)
        c1.metric("Passagem da F2", passagem)
        c2.metric("Validade", validade.strftime("%d/%m/%Y"))
        c3.metric("F1 de origem", f"#{f1['id']}")

        if passagem > PASSAGEM_BLOQUEIO:
            st.error(
                f"🚫 BLOQUEIO: F2 com passagem {passagem} ultrapassaria o limite "
                f"({PASSAGEM_BLOQUEIO}/3 do CLSI). Prepare uma nova F1 a partir do Lote Semente."
            )
        else:
            if passagem == PASSAGEM_BLOQUEIO:
                st.warning(
                    f"⚠️ Esta F2 estará no limite de passagem ({passagem}). "
                    f"Use-a normalmente, mas prepare nova F1 para a próxima renovação."
                )
            if st.button("Preparar F2", key="btn_f2"):
                criar_f2(f1['id'], passagem, validade)
                flash(f"F2 preparada. Passagem: {passagem}, validade: {validade}.")

    st.subheader("F2 ativas")
    conn = get_conn()
    st.dataframe(read_sql('''
        SELECT c.id, s.codigo AS seed_lot, s.microrganismo,
               c.data_preparo, c.passagem_calculada, c.validade
        FROM culturas_trabalho_f2 c
        JOIN linhagens_f1 f ON f.id = c.linhagem_f1_id
        JOIN seed_lots s ON s.id = f.seed_lot_id
        WHERE c.status='Ativa'
        ORDER BY c.id DESC
    ''', conn), width="stretch")
    conn.close()


# ---- CONTROLE ----
with tab_ctrl:
    st.header("Executar Controle Semanal")

    conn = get_conn()
    f2_ativas = read_sql('''
        SELECT c.*, s.codigo AS seed_lot, s.microrganismo
        FROM culturas_trabalho_f2 c
        JOIN linhagens_f1 f ON f.id = c.linhagem_f1_id
        JOIN seed_lots s ON s.id = f.seed_lot_id
        WHERE c.status='Ativa'
        ORDER BY c.id DESC
    ''', conn)
    conn.close()

    if f2_ativas.empty:
        st.warning("Nenhuma F2 ativa.")
    else:
        f2_map = {
            f"F2 #{r['id']} - {r['microrganismo']} "
            f"(passagem {r['passagem_calculada']}, válida até {r['validade']})": r
            for _, r in f2_ativas.iterrows()
        }
        escolha = st.selectbox("Cultura F2", list(f2_map.keys()))
        f2 = f2_map[escolha]

        bloqueado, motivo = bloquear_repique_invalido(int(f2['id']))

        if bloqueado:
            st.error(f"🚫 {motivo}")
        else:
            st.success("✅ Cultura liberada para uso.")
            with st.form("form_ctrl", clear_on_submit=True):
                parametro = st.selectbox("Parâmetro", ["Pureza", "Viabilidade", "Sensibilidade", "Outro"])
                resultado = st.radio("Resultado", ["Conforme", "Não Conforme"], horizontal=True)
                lote_meio = st.text_input("Lote do meio de cultura (ex.: MC-TSA-2025-02)")
                responsavel = st.text_input("Responsável (iniciais)")
                observacao = st.text_area("Observação (opcional)")

                if st.form_submit_button("Registrar Controle"):
                    conn = get_conn()
                    conn.execute(text('''
                        INSERT INTO controles
                          (cultura_f2_id, data_hora, parametro, resultado, responsavel, lote_meio, observacao)
                        VALUES (:f2_id, CURRENT_TIMESTAMP, :parametro, :resultado, :responsavel, :lote_meio, :observacao)
                    '''), {
                        "f2_id": int(f2['id']),
                        "parametro": parametro,
                        "resultado": resultado,
                        "responsavel": responsavel,
                        "lote_meio": lote_meio,
                        "observacao": observacao,
                    })
                    conn.commit()
                    conn.close()
                    flash(f"Controle de {parametro} registrado: {resultado}.")

    st.subheader("Controles recentes")
    conn = get_conn()
    st.dataframe(read_sql('''
        SELECT c.id, c.data_hora, c.cultura_f2_id, c.parametro,
               c.resultado, c.responsavel, c.lote_meio
        FROM controles c
        ORDER BY c.id DESC
        LIMIT 20
    ''', conn), width="stretch")
    conn.close()

# ---- GERENCIAR CULTURAS ----
with tab_ger:
    st.header("Gerenciar Culturas")
    st.caption(
        "Descarte culturas vencidas, substituídas, contaminadas ou esgotadas. "
        "Culturas descartadas saem do dashboard e dos alertas automaticamente."
    )

    MOTIVOS = ["Esgotada", "Vencida", "Substituída por nova F2", "Substituída por nova F1",
               "Contaminada", "Controle falhou", "Outro"]

    def descartar(tabela, id_, motivo):
        if tabela not in {"seed_lots", "linhagens_f1", "culturas_trabalho_f2"}:
            raise ValueError(f"Tabela de descarte inválida: {tabela}")
        conn = get_conn()
        conn.execute(text(
            f"UPDATE {tabela} SET status='Descartada', data_descarte=CURRENT_DATE, "
            "motivo_descarte=:motivo WHERE id=:id"
        ), {"motivo": motivo, "id": int(id_)})
        conn.commit()
        conn.close()

    sub_seed, sub_f1, sub_f2 = st.tabs(["Lotes Semente ativos", "F1 ativas", "F2 ativas"])

    with sub_seed:
        conn = get_conn()
        df = read_sql("SELECT id, codigo, microrganismo, passagens_certificado, validade FROM seed_lots WHERE status='Ativo' ORDER BY id DESC", conn)
        conn.close()
        if df.empty:
            st.info("Nenhum Lote Semente ativo.")
        else:
            for _, row in df.iterrows():
                c1, c2 = st.columns([4, 1])
                c1.write(f"**#{row['id']}** — {row['codigo']} — {row['microrganismo']} — "
                         f"passagens cert.: {row['passagens_certificado']} — validade {row['validade']}")
                with c2.popover("Descartar"):
                    motivo = st.selectbox("Motivo", MOTIVOS, key=f"m_seed_{row['id']}")
                    if st.button("Confirmar", key=f"b_seed_{row['id']}"):
                        descartar("seed_lots", row['id'], motivo)
                        flash(f"Lote Semente #{row['id']} descartado ({motivo}).")

    with sub_f1:
        conn = get_conn()
        df = read_sql('''
            SELECT f.id, f.codigo, f.passagem_calculada, f.validade, s.codigo AS seed
            FROM linhagens_f1 f
            JOIN seed_lots s ON s.id = f.seed_lot_id
            WHERE f.status='Ativa' ORDER BY f.id DESC
        ''', conn)
        conn.close()
        if df.empty:
            st.info("Nenhuma F1 ativa.")
        else:
            for _, row in df.iterrows():
                c1, c2 = st.columns([4, 1])
                c1.write(f"**#{row['id']}** — F1 de {row['seed']} — passagem {row['passagem_calculada']} — validade {row['validade']}")
                with c2.popover("Descartar"):
                    motivo = st.selectbox("Motivo", MOTIVOS, key=f"m_f1_{row['id']}")
                    if st.button("Confirmar", key=f"b_f1_{row['id']}"):
                        descartar("linhagens_f1", row['id'], motivo)
                        flash(f"F1 #{row['id']} descartada ({motivo}).")

    with sub_f2:
        conn = get_conn()
        df = read_sql('''
            SELECT c.id, c.codigo, c.passagem_calculada, c.validade, s.codigo AS seed
            FROM culturas_trabalho_f2 c
            JOIN linhagens_f1 f ON f.id = c.linhagem_f1_id
            JOIN seed_lots s ON s.id = f.seed_lot_id
            WHERE c.status='Ativa' ORDER BY c.id DESC
        ''', conn)
        conn.close()
        if df.empty:
            st.info("Nenhuma F2 ativa.")
        else:
            for _, row in df.iterrows():
                c1, c2 = st.columns([4, 1])
                c1.write(f"**#{row['id']}** — F2 de {row['seed']} — passagem {row['passagem_calculada']} — validade {row['validade']}")
                with c2.popover("Descartar"):
                    motivo = st.selectbox("Motivo", MOTIVOS, key=f"m_f2_{row['id']}")
                    if st.button("Confirmar", key=f"b_f2_{row['id']}"):
                        descartar("culturas_trabalho_f2", row['id'], motivo)
                        flash(f"F2 #{row['id']} descartada ({motivo}).")