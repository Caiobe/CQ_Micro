from datetime import date, datetime, timedelta

from sqlalchemy import text

from db import get_conn


def calcular_passagem(passagem_pai, passagem_certificado=0):
    """
    Calcula a passagem acumulada.
    - Primeira F1 a partir do seed lot: certificado + 1
    - F2 a partir de F1: passagem da F1 + 1
    """
    return passagem_pai + 1


def verificar_vencimento_f2():
    """
    Retorna F2 com status Ativa que atendam a pelo menos uma condicao:
      (a) validade em ate 2 dias (alerta de renovacao)
      (b) passagem calculada >= 3 (bloqueio critico, independente da validade)
    """
    limite = (datetime.now() + timedelta(days=2)).date().isoformat()
    with get_conn() as conn:
        resultados = conn.execute(text('''
        SELECT id, data_preparo, validade, passagem_calculada
        FROM culturas_trabalho_f2
        WHERE status = 'Ativa'
          AND (validade <= :limite OR passagem_calculada >= 3)
        '''), {"limite": limite}).fetchall()
    return [tuple(row) for row in resultados]

def bloquear_repique_invalido(cultura_f2_id):
    """
    Verifica se uma F2 pode ser usada para um novo controle.
    Retorna (True, motivo) se BLOQUEADO, (False, None) se LIBERADO.
    """
    with get_conn() as conn:
        resultado = conn.execute(text('''
        SELECT passagem_calculada, validade, status
        FROM culturas_trabalho_f2
        WHERE id = :id
        '''), {"id": cultura_f2_id}).fetchone()

    if not resultado:
        return True, "Cultura F2 não encontrada."

    passagem, validade, status = resultado
    if status != 'Ativa':
        return True, f"Cultura F2 com status '{status}' não pode ser usada."
    if passagem >= 3:
        return True, f"BLOQUEIO: Passagem limite atingida ({passagem}/3). Abrir nova F1 do Lote Semente."
    validade_data = validade if isinstance(validade, date) else date.fromisoformat(validade)
    if validade_data < datetime.now().date():
        return True, f"Cultura F2 vencida em {validade}."
    return False, None