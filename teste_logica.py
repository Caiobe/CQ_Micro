from logica import verificar_vencimento_f2

print("F2 em alerta (vencimento ou bloqueio):")
for f2 in verificar_vencimento_f2():
    print(f"  id={f2[0]}  validade={f2[2]}  passagem={f2[3]}")