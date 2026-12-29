import time
from datetime import datetime, timedelta
from logica import verificar_vencimento_f2
from notificador import enviar_alerta_f2

# ============ CONFIGURACAO ============
INTERVALO_VERIFICACAO_MIN = 30    # checa o banco a cada 30 min
INTERVALO_ENTRE_TOASTS_MIN = 120  # no maximo 1 toast a cada 2h por cultura
HORARIO_INICIO = 6                # so dispara entre 6h...
HORARIO_FIM = 22                  # ...e 22h
# ======================================

# Guarda o ultimo toast enviado por cultura (evita spam)
_ultimo_toast = {}


def _deve_mostrar(id_f2):
    agora = datetime.now()
    if not (HORARIO_INICIO <= agora.hour < HORARIO_FIM):
        return False
    ultimo = _ultimo_toast.get(id_f2)
    if ultimo is None:
        return True
    return (agora - ultimo) >= timedelta(minutes=INTERVALO_ENTRE_TOASTS_MIN)


def verificar_e_notificar():
    f2s = verificar_vencimento_f2()
    if not f2s:
        return
    for id_f2, data_prep, validade, passagem in f2s:
        if not _deve_mostrar(id_f2):
            continue
        bloqueio = passagem >= 3
        enviar_alerta_f2(id_f2, validade, passagem, bloqueio)
        _ultimo_toast[id_f2] = datetime.now()
        tipo = "BLOQUEIO" if bloqueio else "RENOVAR"
        print(f"[{datetime.now():%H:%M}] Toast {tipo} enviado - F2 #{id_f2}")


if __name__ == "__main__":
    print("=" * 60)
    print("Monitor de alertas de Cultura F2 iniciado")
    print(f"  Verificacao a cada {INTERVALO_VERIFICACAO_MIN} min")
    print(f"  Toast no maximo a cada {INTERVALO_ENTRE_TOASTS_MIN} min por cultura")
    print(f"  Horario ativo: {HORARIO_INICIO}h as {HORARIO_FIM}h")
    print("  Pressione Ctrl+C para encerrar")
    print("=" * 60)

    # Primeira verificacao imediata (nao espera 30 min)
    try:
        verificar_e_notificar()
    except Exception as e:
        print(f"Erro na primeira verificacao: {e}")

    # Loop continuo
    while True:
        try:
            time.sleep(INTERVALO_VERIFICACAO_MIN * 60)
            verificar_e_notificar()
        except KeyboardInterrupt:
            print("\nMonitor encerrado.")
            break
        except Exception as e:
            print(f"Erro na verificacao: {e}")